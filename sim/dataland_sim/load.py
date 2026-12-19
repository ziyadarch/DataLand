"""Load generated data into Postgres (ticketing) and MySQL (pos). Re-running replaces the tables, so it is idempotent."""
import os
import pandas as pd
from sqlalchemy import create_engine, text

from .config import Config

PG_TABLES = ["guests", "orders", "tickets", "ticket_types", "rides"]
MY_TABLES = ["pos_transactions", "outlets"]


def load(cfg: Config) -> None:
    pg = create_engine(os.environ["POSTGRES_URL"])
    my = create_engine(os.environ["MYSQL_URL"])

    with pg.begin() as c:
        c.execute(text("CREATE SCHEMA IF NOT EXISTS ticketing"))
    for t in PG_TABLES:
        df = pd.read_parquet(cfg.out_dir / f"{t}.parquet")
        df.to_sql(t, pg, schema="ticketing", if_exists="replace", index=False, chunksize=20000, method="multi")
        print(f"[postgres] ticketing.{t}: {len(df):,} rows")

    for t in MY_TABLES:
        df = pd.read_parquet(cfg.out_dir / f"{t}.parquet")
        df.to_sql(t, my, if_exists="replace", index=False, chunksize=20000, method="multi")
        print(f"[mysql] pos.{t}: {len(df):,} rows")
