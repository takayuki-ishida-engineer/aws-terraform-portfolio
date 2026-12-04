"""Render the E072 S3 publication boundary from an independently approved manifest."""

from hashlib import sha256
import json
from pathlib import Path
import re

from warehouse_dbt_discovery import MWAA_DAG_DIRECTORY, PACKAGE_FILE, _unique_pairs


RUNTIME_FILES = (
    "warehouse_dbt.py",
    "warehouse_dbt_discovery.py",
    "warehouse_dbt_deployment.py",
)
DAG_PREFIX = re.compile(r"[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*")
STARTUP_KEY = re.compile(r"(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+[.]sh")
DIGEST = re.compile(r"[a-f0-9]{64}")


def publication_plan(raw, reviewed_sha256, *, scope, source_dir):
    """Return exact destinations and a bucket policy. No AWS calls are made."""
    if not 0 < len(raw) <= 16384 or sha256(raw).hexdigest() != reviewed_sha256:
        raise ValueError("independent delivery approval required")
    doc = json.loads(raw, object_pairs_hook=_unique_pairs)
    if not isinstance(doc, dict) or doc.keys() != {
        "schema", "bucket_arn", "dag_prefix", "startup_key", "runtime_directory", "writers", "code_sha256",
    } or doc["schema"] != "warehouse-dbt-delivery-v1":
        raise ValueError("invalid delivery manifest")
    partition, account = scope["partition"], scope["account_id"]
    ident = re.escape(partition)
    bucket = doc["bucket_arn"]
    if not re.fullmatch(rf"arn:{ident}:s3:::[a-z0-9][a-z0-9.-]{{1,61}}[a-z0-9]", bucket):
        raise ValueError("expected an exact bucket in the approved partition")
    dag, startup, directory = (doc[key] for key in ("dag_prefix", "startup_key", "runtime_directory"))
    if (not DAG_PREFIX.fullmatch(dag) or not STARTUP_KEY.fullmatch(startup)
            or startup.startswith(dag + "/") or directory != MWAA_DAG_DIRECTORY
            or max(len(dag) + len(PACKAGE_FILE) + 1, len(startup)) > 1024):
        raise ValueError("invalid separated startup and DAG destinations")
    writers = doc["writers"]
    role = rf"arn:{ident}:iam::{re.escape(account)}:role/[a-zA-Z0-9+=,.@_/-]+"
    if (not isinstance(writers, dict) or writers.keys() != {"Code", "Trust", "Package"}
            or not all(isinstance(value, str) and re.fullmatch(role, value) for value in writers.values())
            or len(set(writers.values())) != 3):
        raise ValueError("independent approved Code, Trust, and Package roles are required")
    code = doc["code_sha256"]
    if not isinstance(code, dict) or code.keys() != set(RUNTIME_FILES):
        raise ValueError("incomplete reviewed executable source inventory")
    for name, expected in code.items():
        path = Path(source_dir) / name
        if (path.is_symlink() or not path.is_file() or not isinstance(expected, str)
                or not DIGEST.fullmatch(expected) or sha256(path.read_bytes()).hexdigest() != expected):
            raise ValueError("unreviewed executable source: " + name)

    package_key = f"{dag}/{PACKAGE_FILE}"
    destinations = {
        "Code": [f"{bucket}/{dag}/{name}" for name in RUNTIME_FILES],
        "Trust": [f"{bucket}/{startup}"],
        "Package": [f"{bucket}/{package_key}"],
    }
    dag_objects = f"{bucket}/{dag}/*"
    controlled = [dag_objects, *destinations["Trust"]]
    statements = [
        # Only Code and Package can PUT into the sync prefix. Further exact-key
        # denies below apply even when their identity policies are broader.
        {"Sid": "RejectUnassignedDagPublisher", "Effect": "Deny", "Principal": "*",
         "Action": "s3:PutObject", "Resource": dag_objects,
         "Condition": {"ArnNotEquals": {"aws:PrincipalArn": [writers["Code"], writers["Package"]]}}},
        {"Sid": "RejectRemovalAndReplication", "Effect": "Deny", "Principal": "*",
         "Action": ["s3:DeleteObject", "s3:DeleteObjectVersion", "s3:ReplicateObject", "s3:ReplicateDelete"],
         "Resource": controlled},
    ]
    for name, objects in destinations.items():
        principal = writers[name]
        statements.extend((
            {"Sid": "Reject" + name + "WritesOutsideExactObjects", "Effect": "Deny", "Principal": "*",
             "Action": "s3:*", "NotResource": objects,
             "Condition": {"ArnEquals": {"aws:PrincipalArn": principal}}},
            {"Sid": "RejectOther" + name + "Publishers", "Effect": "Deny", "Principal": "*",
             "Action": "s3:PutObject", "Resource": objects,
             "Condition": {"ArnNotEquals": {"aws:PrincipalArn": principal}}},
            {"Sid": name + "PutOnly", "Effect": "Deny", "Principal": "*",
             "NotAction": "s3:PutObject", "Resource": objects,
             "Condition": {"ArnEquals": {"aws:PrincipalArn": principal}}},
        ))
    identity_policies = {
        writers[name]: {
            "Version": "2012-10-17",
            "Statement": [
                {"Effect": "Allow", "Action": "s3:PutObject", "Resource": objects},
                # Carry the same hard boundary across buckets when attached to
                # the dedicated writer role, not merely an allowlist grant.
                {"Effect": "Deny", "Action": "s3:*", "NotResource": objects},
                {"Effect": "Deny", "NotAction": "s3:PutObject", "Resource": "*"},
            ],
        }
        for name, objects in destinations.items()
    }
    return {
        "schema": "warehouse-dbt-publication-plan-v1",
        "scope": {key: scope[key] for key in ("project", "environment", "partition", "account_id", "region")},
        "source_bucket_arn": bucket,
        "dag_s3_path": dag,
        "startup_script_s3_path": startup,
        "package_s3_key": package_key,
        "package_local_path": f"{MWAA_DAG_DIRECTORY}/{PACKAGE_FILE}",
        "writer_roles": writers,
        "destinations": destinations,
        "code_sha256": code,
        "bucket_policy": {"Version": "2012-10-17", "Statement": statements},
        "writer_identity_policies": identity_policies,
    }
