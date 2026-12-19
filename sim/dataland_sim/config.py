from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # repo root


@dataclass(frozen=True)
class Config:
    seed: int = 42
    start: str = "2025-01-01"
    end: str = "2025-03-31"
    avg_daily_guests: int = 1000
    city: str = "Riyadh"          # change to any city; weather is fetched for lat/lon
    lat: float = 24.71
    lon: float = 46.68
    weekend_days: tuple = (4, 5)  # Mon=0 ... Fri=4, Sat=5
    out_dir: Path = ROOT / "data" / "generated"
    cache_dir: Path = ROOT / "data" / "raw"
