import argparse
import dataclasses

from .config import Config
from .generate import generate, write


def main() -> None:
    p = argparse.ArgumentParser(prog="dataland_sim")
    p.add_argument("command", choices=["generate", "load"])
    p.add_argument("--start", default=Config.start)
    p.add_argument("--end", default=Config.end)
    p.add_argument("--avg-daily", type=int, default=Config.avg_daily_guests)
    p.add_argument("--seed", type=int, default=Config.seed)
    p.add_argument("--offline", action="store_true", help="skip the weather API, use synthetic weather")
    a = p.parse_args()
    cfg = dataclasses.replace(Config(), start=a.start, end=a.end, avg_daily_guests=a.avg_daily, seed=a.seed)

    if a.command == "generate":
        data = generate(cfg, offline=a.offline)
        write(cfg, data)
        for k, v in data.items():
            print(f"{k}: {len(v):,} rows")
        print(f"written to {cfg.out_dir}")
    else:
        from .load import load
        load(cfg)


main()
