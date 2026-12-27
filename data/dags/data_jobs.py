"""Workflows of the three data jobs: quality check, warehouse migration and Spark run (functions: data_operations.py).

Loading a candidate is separate from registering it. Only an empty discovery directory with no digest is idle.
While B-01 is open, even an intact candidate cannot register a DAG or construct a service client.
"""
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import re

import data_operations
from warehouse_dbt_discovery import _read_file, _unique_pairs

ROLE = r"arn:aws:iam::[0-9]{12}:role/[A-Za-z0-9+=,.@_/-]+"
SHAPES = {
    "quality": {"database": r"[a-z][a-z0-9_]{0,62}", "table": r"[a-z][a-z0-9_]{0,62}", "partition": r"[a-z0-9_]+='[A-Za-z0-9_.:-]+'( AND [a-z0-9_]+='[A-Za-z0-9_.:-]+')*",
                "ruleset": r"[A-Za-z0-9_-]{1,64}", "ruleset_sha256": r"[0-9a-f]{64}", "role_arn": ROLE, "dbt_tables": list},
    "migration": {"workgroup": r"[a-z0-9-]{3,64}", "database": r"[a-z][a-z0-9_]{0,62}", "version": r"[A-Za-z0-9._-]{1,64}", "statements": list, "checksum": r"[0-9a-f]{64}"},
    "spark": {"application_id": r"[0-9a-z]{16,32}", "execution_role_arn": ROLE, "contract": dict, "manifest_uri": r"s3://[a-z0-9.-]+/[A-Za-z0-9/_.-]+"},
}
JOB_FILE = "data_jobs.json"
JOB_LIMIT = 65536
S3 = r"s3://[a-z0-9][a-z0-9-]{1,61}[a-z0-9]/(?:[A-Za-z0-9_-][A-Za-z0-9_.-]*/)*[A-Za-z0-9_-][A-Za-z0-9_.-]*"


def check(row):
    """Exact fields and forms. A wrong row registers nothing."""
    if type(row) is not dict or not isinstance(row.get("kind"), str) or type(row.get("input")) is not dict:
        raise ValueError("job shape")
    shape = SHAPES.get(row.get("kind"))
    if shape is None or set(row) != {"kind", "name", "minutes", "blocked", "input"} or set(row["input"]) != set(shape):
        raise ValueError("job fields")
    if (not isinstance(row["name"], str) or not re.fullmatch(r"[a-z][a-z0-9_]{2,40}", row["name"])
            or row["name"] == "operations" or type(row["minutes"]) is not int
            or not 1 <= row["minutes"] <= 720 or row["blocked"] is not True):
        raise ValueError("job frame")
    for field, form in shape.items():
        value = row["input"][field]
        if not (isinstance(value, form) if isinstance(form, type) else isinstance(value, str) and re.fullmatch(form, value)):
            raise ValueError("job input " + field)
    args = row["input"]
    if row["kind"] == "quality":
        tables = args["dbt_tables"]
        if (not tables or not all(isinstance(item, str) and re.fullmatch(r"[a-z][a-z0-9_]{0,62}\.[a-z][a-z0-9_]{0,62}", item)
                    for item in tables) or len(tables) != len(set(tables))
                or f"{args['database']}.{args['table']}" in tables):
            raise ValueError("overlapping or ambiguous quality ownership")
    elif row["kind"] == "migration":
        statements = args["statements"]
        if (not 1 <= len(statements) <= 38
                or not all(isinstance(s, str) and s.strip() and "\x00" not in s for s in statements)
                or hashlib.sha256("\n".join(statements).encode()).hexdigest() != args["checksum"]):
            raise ValueError("migration statements")
    else:
        contract = args["contract"]
        if (set(contract) != {"release_label", "entry_point", "execution_timeout_minutes"}
                or contract["release_label"] != "emr-spark-8.2.0"
                or type(contract["execution_timeout_minutes"]) is not int
                or contract["execution_timeout_minutes"] != row["minutes"] or row["minutes"] > 120
                or not isinstance(contract["entry_point"], str) or not contract["entry_point"].endswith(".py")
                or not re.fullmatch(S3, contract["entry_point"]) or not re.fullmatch(S3, args["manifest_uri"])
                or not args["manifest_uri"].endswith(".json")):
            raise ValueError("spark contract")
    return row


def run(row, run_key, client=None):
    """The injected-client seam is for offline fixtures. No ambient client or activation path."""
    if row.get("blocked") is not False or client is None:
        raise RuntimeError("the job is not activated")
    check({**row, "blocked": True})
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


def decode(raw, wanted):
    """Read candidate bytes only. A matching hash alone never authorizes an input or an operation."""
    if (not isinstance(raw, bytes) or not 0 < len(raw) <= JOB_LIMIT
            or not isinstance(wanted, str) or hashlib.sha256(raw).hexdigest() != wanted):
        raise ValueError("data_jobs.json differs from the reviewed digest")
    rows = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_pairs)
    if type(rows) is not list or not 1 <= len(rows) <= len(SHAPES):
        raise ValueError("job inventory")
    checked = [check(row) for row in rows]
    if len({row["name"] for row in checked}) != len(checked) or len({row["kind"] for row in checked}) != len(checked):
        raise ValueError("job names repeat")
    return checked


def load(folder, environment):
    """An offline reader. Partial delivery, unsafe paths and duplicated fields are errors."""
    path = Path(folder) / JOB_FILE
    try:
        path.lstat()
    except FileNotFoundError:
        if "DATA_JOBS_SHA256" in environment:
            raise ValueError("missing data_jobs.json") from None
        return []
    if path.absolute() != path.resolve(strict=True) or not path.is_file():
        raise ValueError("invalid job path")
    return decode(_read_file(path, JOB_LIMIT), environment.get("DATA_JOBS_SHA256"))


def discover(folder, environment):
    """No implicit registration, including when a previously unpaused DAG still exists."""
    if load(folder, environment):
        raise RuntimeError("B-01 HOLD: data job registration and execution are disabled")


discover(Path(__file__).resolve().parent, os.environ)
