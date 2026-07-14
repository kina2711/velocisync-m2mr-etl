"""Local Spark runtime setup with an explicit, actionable environment check."""

from __future__ import annotations

import os
import shutil


class SparkEnvironmentError(RuntimeError):
    pass


def require_spark_runtime() -> None:
    try:
        import pyspark  # noqa: F401
    except ImportError as error:
        raise SparkEnvironmentError("PySpark is missing; install with: pip install -e '.[spark]'") from error
    if not os.environ.get("JAVA_HOME") and shutil.which("java") is None:
        raise SparkEnvironmentError("Java 17+ is required. Use the Spark Docker profile or install a JDK and set JAVA_HOME.")


def create_spark_session(master: str = "local[*]"):
    require_spark_runtime()
    from pyspark.sql import SparkSession
    return (SparkSession.builder.appName("velocisync-spark-backfill").master(master)
            .config("spark.sql.session.timeZone", "UTC").config("spark.ui.enabled", "false").getOrCreate())
