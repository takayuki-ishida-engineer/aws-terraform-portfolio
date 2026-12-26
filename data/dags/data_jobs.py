"""Workflows of the three data jobs: quality check, warehouse migration and Spark run (functions: data_operations.py).

A workflow exists only when the reviewed file data_jobs.json lies beside this module and its SHA-256 equals the environment
variable DATA_JOBS_SHA256 of the MWAA environment. Without both nothing is registered. Airflow parameters cannot change a
job. Every workflow is created paused, runs once at a time and has no automatic retry: a repeated run is a decision.

`"blocked": true` keeps the task from starting anything. It is removed by the activation step, never here.
"""
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import re

import data_operations

ROLE = r"arn:aws:iam::[0-9]{12}:role/[A-Za-z0-9+=,.@_/-]+"
SHAPES = {
    "quality": {"database": r"[a-z][a-z0-9_]{0,62}", "table": r"[a-z][a-z0-9_]{0,62}", "partition": r"[a-z0-9_]+='[A-Za-z0-9_.:-]+'( AND [a-z0-9_]+='[A-Za-z0-9_.:-]+')*",
                "ruleset": r"[A-Za-z0-9_-]{1,64}", "ruleset_sha256": r"[0-9a-f]{64}", "role_arn": ROLE, "dbt_tables": list},
    "migration": {"workgroup": r"[a-z0-9-]{3,64}", "database": r"[a-z][a-z0-9_]{0,62}", "version": r"[A-Za-z0-9._-]{1,64}", "statements": list, "checksum": r"[0-9a-f]{64}"},
    "spark": {"application_id": r"[0-9a-z]{16,32}", "execution_role_arn": ROLE, "contract": dict, "manifest_uri": r"s3://[a-z0-9.-]+/[A-Za-z0-9/_.-]+"},
}
SERVICES = {"quality": "glue", "migration": "redshift-data", "spark": "emr-serverless"}


def check(row):
    """Exact fields and forms. A wrong row registers nothing."""
    shape = SHAPES.get(row.get("kind"))
    if shape is None or set(row) != {"kind", "name", "minutes", "blocked", "input"} or set(row["input"]) != set(shape):
        raise ValueError("job fields")
    if not re.fullmatch(r"[a-z][a-z0-9_]{2,40}", row["name"]) or type(row["minutes"]) is not int or not 1 <= row["minutes"] <= 720 or type(row["blocked"]) is not bool:
        raise ValueError("job frame")
    for field, form in shape.items():
        value = row["input"][field]
        if not (isinstance(value, form) if isinstance(form, type) else isinstance(value, str) and re.fullmatch(form, value)):
            raise ValueError("job input " + field)
    return row


def run(row, run_key, client=None):
    if row["blocked"]:
        raise RuntimeError("the job is not activated")
    if client is None:
        import boto3
        client = boto3.client(SERVICES[row["kind"]])
    values, limit = dict(row["input"]), row["minutes"] * 60
    if row["kind"] == "quality":
        return data_operations.data_quality(client, **{**values, "dbt_tables": set(values["dbt_tables"])}, run_key=run_key, timeout_seconds=limit)
    if row["kind"] == "migration":
        return data_operations.migration(client, **values, run_key=run_key, timeout_seconds=limit)
    return data_operations.spark_job(client, **values, run_key=run_key)


def build(row):
    check(row)
    from airflow.sdk import DAG, task

    with DAG(dag_id="data_" + row["name"], schedule=None, start_date=datetime(2026, 1, 1, tzinfo=timezone.utc), catchup=False, is_paused_upon_creation=True, max_active_runs=1) as dag:
        @task(task_id=row["kind"], retries=0, execution_timeout=timedelta(minutes=row["minutes"] + 10))
        def start(run_id=None):
            return run(row, run_id)
        start()
    return dag


def load(folder, environment):
    """The reviewed jobs, or nothing. A file without the matching digest is an error, not an empty list."""
    path, wanted = Path(folder) / "data_jobs.json", environment.get("DATA_JOBS_SHA256")
    if wanted is None:
        return []
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != wanted:
        raise ValueError("data_jobs.json differs from the reviewed digest")
    rows = json.loads(raw)
    if len({row["name"] for row in rows}) != len(rows):
        raise ValueError("job names repeat")
    return [check(row) for row in rows]


for _row in load(Path(__file__).resolve().parent, os.environ):
    globals()["data_" + _row["name"]] = build(_row)
