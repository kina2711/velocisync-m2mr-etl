.DEFAULT_GOAL := help

COMPOSE = docker compose -f docker/docker-compose.yml --env-file .env
DATA_ROOT = data/raw/github-archive

.PHONY: help init config test compile clean up down ps migrate register-connector build-spark spark-backfill build-runner project verify profile notebook

help:
	@echo "Targets: init config test compile clean up down ps migrate register-connector build-spark spark-backfill build-runner project verify profile notebook"

init:
	powershell -NoProfile -Command "if (!(Test-Path .env)) { Copy-Item config/.env.example .env }"

config:
	$(COMPOSE) config --quiet

test:
	python -m pytest -q

compile:
	python -m compileall -q src

clean:
	powershell -NoProfile -Command "Get-ChildItem -Recurse -Directory -Filter __pycache__ | Remove-Item -Recurse -Force; Remove-Item .pytest_cache -Recurse -Force -ErrorAction SilentlyContinue; Get-ChildItem var -File -ErrorAction SilentlyContinue | Remove-Item -Force"

up:
	$(COMPOSE) up -d

down:
	$(COMPOSE) down

ps:
	$(COMPOSE) ps

migrate:
	powershell -NoProfile -Command "Get-Content -Raw migrations/001_canonical_schema.sql | docker compose -f docker/docker-compose.yml --env-file .env exec -T mysql sh -c 'mysql -u root -p\"$$MYSQL_ROOT_PASSWORD\" \"$$MYSQL_DATABASE\"'"
	powershell -NoProfile -Command "Get-Content -Raw migrations/002_spark_batch_audit.sql | docker compose -f docker/docker-compose.yml --env-file .env exec -T mysql sh -c 'mysql -u root -p\"$$MYSQL_ROOT_PASSWORD\" \"$$MYSQL_DATABASE\"'"
	powershell -NoProfile -Command "Get-Content -Raw migrations/003_spark_staging_merge.sql | docker compose -f docker/docker-compose.yml --env-file .env exec -T mysql sh -c 'mysql -u root -p\"$$MYSQL_ROOT_PASSWORD\" \"$$MYSQL_DATABASE\"'"

register-connector:
	powershell -ExecutionPolicy Bypass -File scripts/register_debezium_connector.ps1

build-spark:
	$(COMPOSE) --profile spark build spark-backfill

spark-backfill:
	$(COMPOSE) --profile spark run --rm spark-backfill --input $(DATA_ROOT)/2015-03-01-0.json

build-runner:
	$(COMPOSE) --profile runner build projection-runner

project:
	$(COMPOSE) --profile runner run --rm projection-runner --checkpoint-db var/cdc-checkpoints.db --max-messages 1000 --batch-size 100

verify:
	python -m velocisync.cli.verify_projections --event-id $(EVENT_ID)

profile:
	python src/velocisync/etl/extract/profile_source.py $(DATA_ROOT) --output docs/data/source-profile.json

notebook:
	jupyter notebook notebooks/github_activity_analysis.ipynb
