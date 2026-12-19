import dataclasses
import yaml
import pytest

from dataland_sim.config import Config, ROOT
from dataland_sim.generate import generate

CFG = dataclasses.replace(Config(), start="2025-01-01", end="2025-01-21", avg_daily_guests=200)


@pytest.fixture(scope="module")
def data():
    return generate(CFG, offline=True)


def test_deterministic(data):
    again = generate(CFG, offline=True)
    assert data["orders"].equals(again["orders"])
    assert data["pos_transactions"].equals(again["pos_transactions"])


def test_contracts_match_columns(data):
    contracts = yaml.safe_load((ROOT / "contracts" / "sources.yaml").read_text())
    for name, c in contracts.items():
        assert list(data[name].columns) == c["columns"], name


def test_keys_unique(data):
    contracts = yaml.safe_load((ROOT / "contracts" / "sources.yaml").read_text())
    for name, c in contracts.items():
        if c["key"]:
            assert data[name][c["key"]].is_unique, name


def test_referential_integrity(data):
    g, o, t, p = data["guests"], data["orders"], data["tickets"], data["pos_transactions"]
    assert o["guest_id"].isin(g["guest_id"]).all()
    assert t["order_id"].isin(o["order_id"]).all()
    assert t["ticket_type_id"].isin(data["ticket_types"]["ticket_type_id"]).all()
    assert p["guest_id"].isin(g["guest_id"]).all()
    assert p["outlet_id"].isin(data["outlets"]["outlet_id"]).all()


def test_reconciliation(data):
    """Order totals must equal the sum of their tickets (the first 'two systems agree' check)."""
    s = data["tickets"].groupby("order_id")["price"].sum()
    o = data["orders"].set_index("order_id")["total_amount"]
    assert (s.reindex(o.index) - o).abs().max() < 1e-6


def test_visitors_match_tickets(data):
    per_day = data["tickets"].groupby("visit_date").size()
    w = data["weather_daily"].set_index("date")["visitors"]
    assert (per_day.sort_index().to_numpy() >= w.sort_index().to_numpy()).all()
