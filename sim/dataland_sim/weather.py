"""Daily weather. Real (Open-Meteo archive) when reachable, cached raw; synthetic fallback otherwise.

The `source` column says which one you got, so downstream checks can tell.
"""
import json
import numpy as np
import pandas as pd
import requests

from .config import Config

API = "https://archive-api.open-meteo.com/v1/archive"


def _fetch(cfg: Config) -> dict:
    cache = cfg.cache_dir / f"weather_{cfg.city}_{cfg.start}_{cfg.end}.json"
    if cache.exists():
        return json.loads(cache.read_text())
    params = {
        "latitude": cfg.lat, "longitude": cfg.lon,
        "start_date": cfg.start, "end_date": cfg.end,
        "daily": "temperature_2m_max,precipitation_sum", "timezone": "auto",
    }
    r = requests.get(API, params=params, timeout=15)
    r.raise_for_status()
    cfg.cache_dir.mkdir(parents=True, exist_ok=True)
    cache.write_text(r.text)  # raw response kept as-is for replay
    return r.json()


def _synthetic(cfg: Config) -> pd.DataFrame:
    rng = np.random.default_rng(cfg.seed + 1)
    days = pd.date_range(cfg.start, cfg.end, freq="D")
    doy = days.dayofyear.to_numpy()
    temp = 27 + 12 * np.sin((doy - 100) / 365 * 2 * np.pi) + rng.normal(0, 2, len(days))
    rain = np.where(rng.random(len(days)) < 0.08, rng.exponential(5, len(days)), 0.0)
    return pd.DataFrame({"date": days.date, "temp_max_c": temp.round(1),
                         "precip_mm": rain.round(1), "source": "synthetic"})


def get_weather(cfg: Config, offline: bool = False) -> pd.DataFrame:
    if not offline:
        try:
            d = _fetch(cfg)["daily"]
            df = pd.DataFrame({
                "date": pd.to_datetime(d["time"]).date,
                "temp_max_c": d["temperature_2m_max"],
                "precip_mm": d["precipitation_sum"],
            })
            df["source"] = "open-meteo"
            return df.fillna({"precip_mm": 0.0}).dropna(subset=["temp_max_c"]).reset_index(drop=True)
        except Exception as e:  # network down, API change, etc.
            print(f"[weather] real data unavailable ({type(e).__name__}); using synthetic")
    return _synthetic(cfg)
