"""Backfill generator. One seeded run produces every source, so all sources agree.

Live mode (Phase 3) will reuse the same park model and demand function.
"""
import json
import numpy as np
import pandas as pd

from .config import Config
from .park import RIDES, OUTLETS, TICKET_TYPES, OUTLET_AVG_SPEND
from .weather import get_weather

FIRST = ["Omar", "Sara", "Ali", "Noor", "Khalid", "Lina", "Yusuf", "Maya", "Hassan", "Dana",
         "Faisal", "Reem", "Tariq", "Huda", "Zaid", "Layla", "Nasser", "Amal", "Sami", "Rana"]
LAST = ["Alharbi", "Alotaibi", "Alqahtani", "Aldosari", "Almutairi", "Alshehri", "Alghamdi",
        "Alzahrani", "Alanazi", "Albishi"]
CITIES = ["Riyadh", "Jeddah", "Dammam", "Mecca", "Medina", "Khobar", "Abha", "Tabuk"]
CHANNELS = ["web", "mobile_app", "gate"]
PAYMENTS = ["card", "cash", "wallet"]


def demand(cfg: Config, w: pd.DataFrame, rng: np.random.Generator) -> pd.Series:
    """Daily visitors: weekends up, rain and extreme heat down, noise on top."""
    dow = pd.to_datetime(w["date"]).dt.dayofweek
    f = np.where(dow.isin(cfg.weekend_days), 1.4, 1.0)
    f = f * np.where(w["precip_mm"] > 1, 0.6, 1.0) * np.where(w["temp_max_c"] > 40, 0.7, 1.0)
    noise = rng.lognormal(0, 0.1, len(w))
    return pd.Series((cfg.avg_daily_guests * f * noise).round().astype(int), index=w.index)


def generate(cfg: Config, offline: bool = False) -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(cfg.seed)
    weather = get_weather(cfg, offline=offline)
    weather["visitors"] = demand(cfg, weather, rng)

    guests, orders, tickets, pos, shifts, events = [], [], [], [], [], []
    next_guest = next_order = next_ticket = next_txn = 1
    pool: list[int] = []  # guest ids that can return
    tt = TICKET_TYPES

    for _, day in weather.iterrows():
        d = pd.Timestamp(day["date"])
        n = int(day["visitors"])

        # orders = groups of 1..6 people
        sizes = []
        while sum(sizes) < n:
            sizes.append(int(rng.choice([1, 2, 3, 4, 5, 6], p=[.15, .25, .2, .25, .1, .05])))
        k = len(sizes)

        # purchaser: 30% returning guest (if any exist), else new
        returning = (rng.random(k) < 0.3) & (len(pool) > 0)
        gids = np.empty(k, dtype=int)
        n_new = int((~returning).sum())
        gids[~returning] = np.arange(next_guest, next_guest + n_new)
        if returning.any():
            gids[returning] = rng.choice(pool, int(returning.sum()))
        new_ids = gids[~returning]
        guests.append(pd.DataFrame({
            "guest_id": new_ids,
            "first_name": rng.choice(FIRST, n_new),
            "last_name": rng.choice(LAST, n_new),
            "home_city": rng.choice(CITIES, n_new, p=[.4, .2, .12, .06, .06, .06, .05, .05]),
            "created_at": d,
        }))
        pool.extend(new_ids.tolist())
        next_guest += n_new

        # orders
        oids = np.arange(next_order, next_order + k)
        lead = rng.integers(0, 15, k)
        channel = rng.choice(CHANNELS, k, p=[.45, .35, .2])
        lead = np.where(channel == "gate", 0, lead)
        order_ts = d - pd.to_timedelta(lead, unit="D") + pd.to_timedelta(rng.integers(8 * 60, 22 * 60, k), unit="m")
        order_ts = np.where(channel == "gate", d + pd.to_timedelta(rng.integers(9 * 60, 14 * 60, k), unit="m"), order_ts)
        next_order += k

        # tickets
        t_order = np.repeat(oids, sizes)
        t_type = rng.choice(tt["ticket_type_id"], len(t_order), p=tt["share"])
        price = tt.set_index("ticket_type_id").loc[t_type, "price"].to_numpy()
        tickets.append(pd.DataFrame({
            "ticket_id": np.arange(next_ticket, next_ticket + len(t_order)),
            "order_id": t_order, "ticket_type_id": t_type, "visit_date": d.date(), "price": price,
        }))
        next_ticket += len(t_order)
        totals = pd.Series(price).groupby(t_order).sum().reindex(oids).to_numpy()
        orders.append(pd.DataFrame({
            "order_id": oids, "guest_id": gids, "order_ts": pd.to_datetime(order_ts),
            "channel": channel, "party_size": sizes, "total_amount": totals,
        }))

        # POS: ~2.5 purchases per person-group-member /2
        n_txn = int(rng.poisson(n * 1.2))
        oid = rng.choice(OUTLETS["outlet_id"], n_txn)
        cat = OUTLETS.set_index("outlet_id").loc[oid, "category"].to_numpy()
        mean = np.array([OUTLET_AVG_SPEND[c] for c in cat])
        amt = (mean * rng.lognormal(0, 0.4, n_txn)).round(2)
        pos.append(pd.DataFrame({
            "txn_id": np.arange(next_txn, next_txn + n_txn),
            "outlet_id": oid,
            "guest_id": rng.choice(gids, n_txn),
            "txn_ts": d + pd.to_timedelta(rng.integers(10 * 60, 22 * 60, n_txn), unit="m"),
            "item_count": rng.integers(1, 6, n_txn),
            "amount": amt, "payment_method": rng.choice(PAYMENTS, n_txn, p=[.6, .1, .3]),
        }))
        next_txn += n_txn

        # staff: 1 staff per ~25 visitors, per ride/outlet roughly
        staff = max(20, n // 25)
        shifts.append(pd.DataFrame({
            "shift_date": d.date(), "staff_id": rng.integers(1, 400, staff),
            "role": rng.choice(["ride_op", "cashier", "cook", "security", "cleaner"], staff),
            "hours": rng.choice([6, 8, 10], staff, p=[.2, .6, .2]),
        }))

        # app events: 40% of purchasers use the app; nested JSON payloads
        app_g = gids[rng.random(k) < 0.4]
        for g in app_g:
            for _ in range(int(rng.integers(3, 9))):
                et = rng.choice(["app_open", "queue_view", "ride_favorite", "map_view", "food_order"],
                                p=[.25, .35, .1, .2, .1])
                ev = {"guest_id": int(g), "event_type": str(et),
                      "event_ts": (d + pd.Timedelta(minutes=int(rng.integers(9 * 60, 22 * 60)))).isoformat(),
                      "payload": {}}
                if et in ("queue_view", "ride_favorite"):
                    ev["payload"]["ride_id"] = int(rng.choice(RIDES["ride_id"], p=RIDES["popularity"] / RIDES["popularity"].sum()))
                if et == "food_order":
                    ev["payload"]["outlet_id"] = int(rng.choice(OUTLETS["outlet_id"]))
                events.append(ev)

    out = {
        "guests": pd.concat(guests, ignore_index=True),
        "orders": pd.concat(orders, ignore_index=True),
        "tickets": pd.concat(tickets, ignore_index=True),
        "pos_transactions": pd.concat(pos, ignore_index=True),
        "staff_shifts": pd.concat(shifts, ignore_index=True),
        "weather_daily": weather,
        "rides": RIDES, "outlets": OUTLETS, "ticket_types": TICKET_TYPES,
    }
    out["_app_events"] = events  # list of dicts, written as JSONL
    return out


def write(cfg: Config, data: dict) -> None:
    cfg.out_dir.mkdir(parents=True, exist_ok=True)
    for name, df in data.items():
        if name == "_app_events":
            with open(cfg.out_dir / "app_events.jsonl", "w") as f:
                for e in df:
                    f.write(json.dumps(e) + "\n")
        elif name == "staff_shifts":
            df.to_csv(cfg.out_dir / "staff_shifts.csv", index=False)
        else:
            df.to_parquet(cfg.out_dir / f"{name}.parquet", index=False)
