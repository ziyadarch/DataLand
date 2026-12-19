COMPOSE = docker compose --env-file .env -f infra/compose.yaml

.PHONY: setup up-phase0 down-phase0 generate load phase0 test stats clean

setup:            ## create venv, install simulator, create .env
	test -f .env || cp .env.example .env
	python3 -m venv .venv
	.venv/bin/pip install -r sim/requirements.txt

up-phase0:        ## start Postgres, MySQL, MinIO
	$(COMPOSE) --profile phase0 up -d

down-phase0:
	$(COMPOSE) --profile phase0 down

generate:         ## write data/generated/* (no database needed)
	cd sim && ../.venv/bin/python -m dataland_sim generate

load:             ## load generated data into Postgres and MySQL (safe to re-run)
	set -a && . ./.env && set +a && cd sim && ../.venv/bin/python -m dataland_sim load

phase0: up-phase0 generate load   ## everything for phase 0

test:
	cd sim && ../.venv/bin/python -m pytest -q

stats:            ## measured RAM per container (record it in the tool cards)
	docker stats --no-stream --format "table {{.Name}}\t{{.MemUsage}}\t{{.CPUPerc}}"

clean:            ## delete generated data (keeps DB volumes)
	rm -rf data/generated data/raw
