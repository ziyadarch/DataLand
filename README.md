# DataLand

A deliberately over-engineered data platform for a fictional theme park. See `docs/CHARTER.md`.

## Phase 0: foundation
Simulated park data lands in Postgres (ticketing), MySQL (POS), plus files (CSV, JSONL, Parquet). MinIO is up for Phase 1.

### Prerequisites (Windows)
1. WSL2 + Docker Desktop (WSL2 backend). Put the WSL2 disk on an SSD.
2. Copy `infra/wslconfig.example` to `C:\Users\<you>\.wslconfig`, then `wsl --shutdown`.
3. Work inside WSL (Ubuntu) with the repo in the Linux filesystem (`~/dataland`), not `/mnt/c`.
4. `sudo apt install make python3-venv`

### Run
```bash
make setup      # venv + .env
make phase0     # start databases, generate data, load it
make test       # simulator tests
make stats      # measured RAM per container -> tool cards
make down-phase0
```
`make generate` alone needs no Docker.

### Check it worked
- Postgres: `docker exec -it dataland-postgres-1 psql -U dataland -c "select count(*) from ticketing.tickets;"`
- MySQL: `docker exec -it dataland-mysql-1 mysql -udataland -pdataland pos -e "select count(*) from pos_transactions;"`
- MinIO console: http://localhost:9001 (buckets: landing, bronze, silver, gold)

### What the simulator does
- One seeded run (`--seed`) creates every source, so keys and totals agree across systems.
- Demand = baseline x weekend x weather (rain and heat reduce attendance). Weather comes from Open-Meteo (cached raw JSON in `data/raw/`); if the API is unreachable it falls back to synthetic and says so in the `source` column.
- Change city in `sim/dataland_sim/config.py` (lat/lon). Default is Riyadh; weekends are Fri/Sat.
- Scale: `python -m dataland_sim generate --avg-daily 3000 --start 2024-01-01 --end 2024-12-31` (run from `sim/`).
- Contracts in `contracts/sources.yaml` are enforced by tests, including a reconciliation check (order total = sum of ticket prices).

## Tool count
| Phase | Tools |
|---|---|
| 0 | Docker Compose, Postgres, MySQL, MinIO, Python/pandas, pytest |
