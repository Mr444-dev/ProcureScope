from __future__ import annotations

import logging
import subprocess
from datetime import timedelta

import pendulum
from airflow.decorators import dag, task

LOGGER = logging.getLogger(__name__)
LOCAL_TZ = pendulum.timezone("Europe/Warsaw")


def log_failure(context):
    task_info = context["task_instance"]
    LOGGER.error(
        "pipeline_failure dag=%s task=%s run=%s attempt=%s",
        task_info.dag_id, task_info.task_id, task_info.run_id, task_info.try_number,
    )


@dag(
    dag_id="procurescope_daily",
    description="Daily TED IT procurement ingestion with a 14-day correction window.",
    schedule="30 10 * * *",
    start_date=pendulum.datetime(2025, 1, 1, tz=LOCAL_TZ),
    catchup=False,
    max_active_runs=1,
    dagrun_timeout=timedelta(hours=5),
    default_args={
        "owner": "procurescope",
        "retries": 3,
        "on_failure_callback": log_failure,
        "retry_exponential_backoff": True,
        "retry_delay": timedelta(minutes=5),
        "execution_timeout": timedelta(hours=2),
    },
    tags=["ted", "procurement", "data-quality"],
)
def procurescope_daily():
    @task
    def ingest(**context) -> dict:
        from procurescope.pipeline import run_pipeline

        end = context["data_interval_end"].date()
        start = end - timedelta(days=14)
        result = run_pipeline(start, end)
        LOGGER.info("Ingestion summary: %s", result)
        return result

    @task
    def transform(ingestion_summary: dict) -> None:
        LOGGER.info("Starting dbt after ingestion: %s", ingestion_summary["run_id"])
        subprocess.run(
            [
                "dbt",
                "build",
                "--project-dir",
                "/opt/airflow/app/dbt",
                "--profiles-dir",
                "/opt/airflow/app/dbt",
            ],
            check=True,
            text=True,
        )

    transform(ingest())


procurescope_daily()

