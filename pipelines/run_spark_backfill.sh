#!/usr/bin/env bash
set -euo pipefail

exec /opt/spark/bin/spark-submit \
  --master "${SPARK_MASTER:-local[*]}" \
  --conf spark.sql.session.timeZone=UTC \
  --conf spark.ui.enabled=false \
  /workspace/src/velocisync/cli/spark_mysql_backfill.py "$@"
