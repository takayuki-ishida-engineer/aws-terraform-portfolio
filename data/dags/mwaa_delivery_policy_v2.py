"""Offline review of one immutable PROD MWAA release. Nothing here publishes or activates it.

Independent pins come from the review channel. Neither a delivery manifest nor an object
may supply its own approval. Even a structurally complete review leaves B-01 on HOLD.
"""

import json
from pathlib import Path
import re

import data_jobs
import mwaa_delivery_policy as v1
from render_mwaa_startup_v2 import canonical, digest, record, render, require
from warehouse_dbt_deployment import _digest, _instant, _scope
from warehouse_dbt_discovery import MWAA_DAG_DIRECTORY, PACKAGE_FILE


CODE = (*v1.RUNTIME_FILES, "data_jobs.py", "data_operations.py")
WRITERS = ("Code", "Package", "JobConfig", "Trust")
RUNTIME_HASHES = {"constraints_sha256", "lock_sha256", "requirements_sha256", "providers_sha256", "b01_receipt_sha256"}
RUNTIME_FIELDS = RUNTIME_HASHES | {"environment_name", "build", "airflow", "python"}
PLAN = "warehouse-dbt-publication-plan-v2"
DELIVERY = "warehouse-dbt-delivery-v2"
POLICY_VERSION = "2012-10-17"
PROTECTIONS = {
    "deny_insecure_transport": True, "block_public_acls": True, "ignore_public_acls": True,
    "block_public_policy": True, "restrict_public_buckets": True, "versioning": "Enabled",
    "object_ownership": "BucketOwnerEnforced", "encryption": "AES256", "deletion_protected": True,
}


def matches(pattern, value):
    return isinstance(value, str) and re.fullmatch(pattern, value) is not None


def role(value, scope):
    return matches(rf"arn:aws:iam::{scope['account_id']}:role/(?:[A-Za-z0-9+=,.@_-]+/)*[A-Za-z0-9+=,.@_-]{{1,64}}", value)


def independent(roles, scope):
    require(all(role(arn, scope) for arn in roles)
            and len({arn.rsplit("/", 1)[1].lower() for arn in roles}) == len(roles), "independent scoped identities")


def keys(generation):
    require(type(generation) is int and 0 < generation <= 2**53 - 1, "invalid release generation")
    prefix = f"releases/{generation}/dags"
    return {
        "Code": [f"{prefix}/{name}" for name in CODE],
        "Package": [f"{prefix}/{PACKAGE_FILE}"],
        "JobConfig": [f"{prefix}/{data_jobs.JOB_FILE}"],
        "Trust": [f"trust/{generation}/startup.sh"],
        "Supply": [f"supply/{generation}/requirements.txt"],
    }


def _policies(bucket, prefix, destinations, writers, inventory):
    """Construct every statement. The independent supply key is outside all four write sets."""
    sync = f"{bucket}/{prefix}/*"
    common = {"Effect": "Deny", "Principal": "*"}
    statements = [
        dict(common, Sid="RejectUnassignedDagPublisher", Action="s3:PutObject", Resource=sync,
             Condition={"ArnNotEquals": {"aws:PrincipalArn": [writers[k] for k in ("Code", "Package", "JobConfig")]}}),
        dict(common, Sid="RejectRemovalAndReplication",
             Action=["s3:DeleteObject", "s3:DeleteObjectVersion", "s3:ReplicateObject", "s3:ReplicateDelete"],
             Resource=[sync, *destinations["Trust"], *destinations["Supply"]]),
    ]
    identities = {}
    for name in WRITERS:
        objects, principal = destinations[name], writers[name]
        same = {"ArnEquals": {"aws:PrincipalArn": principal}}
        statements.extend((
            dict(common, Sid=f"Reject{name}WritesOutsideExactObjects", Action="s3:*", NotResource=objects, Condition=same),
            dict(common, Sid=f"RejectOther{name}Publishers", Action="s3:PutObject", Resource=objects,
                 Condition={"ArnNotEquals": {"aws:PrincipalArn": principal}}),
            dict(common, Sid=f"{name}PutOnly", NotAction="s3:PutObject", Resource=objects, Condition=same),
        ))
        identities[principal] = {"Version": POLICY_VERSION, "Statement": [
            {"Effect": "Allow", "Action": "s3:PutObject", "Resource": objects},
            {"Effect": "Deny", "Action": "s3:*", "NotResource": objects},
            {"Effect": "Deny", "NotAction": "s3:PutObject", "Resource": "*"},
        ]}
    policy = {"Version": POLICY_VERSION, "Statement": statements}
    require(len(canonical(policy)) <= 20480, "bucket policy too large")
    synced = [obj for group in ("Code", "Package", "JobConfig") for obj in destinations[group]]
    read = {"Version": POLICY_VERSION, "Statement": [
        {"Sid": "DeliveryBucketLocation", "Effect": "Allow", "Action": "s3:GetBucketLocation", "Resource": bucket},
        {"Sid": "ListSyncedDags", "Effect": "Allow", "Action": "s3:ListBucket", "Resource": bucket,
         "Condition": {"StringLike": {"s3:prefix": prefix + "/*"}}},
        {"Sid": "ReadSealedDags", "Effect": "Allow", "Action": "s3:GetObject", "Resource": synced},
    ] + [
        {"Effect": "Allow", "Action": "s3:GetObjectVersion", "Resource": bucket + "/" + key,
         "Condition": {"StringEquals": {"s3:VersionId": inventory[key]["version_id"]}}}
        for key in sorted(inventory)
    ]}
    require(all(len(canonical(policy_doc)) <= 10240 for policy_doc in (read, *identities.values())),
            "role policy too large")
    return {"bucket_policy": policy, "writer_identity_policies": identities, "execution_read_policy": read}


def _spark_targets(manifest, spark, scope):
    """Only the versioned handoff from the warehouse contract may name the two Spark inputs."""
    require(type(manifest) is dict and set(manifest) == {
        "schema", "scope", "execution_role_arn", "bucket_arn", "key", "version_id", "sha256",
        "contract_bucket_arn", "contract_key", "contract_version_id", "contract_sha256", "contract_filename",
    } and manifest["schema"] == "emr-spark-versioned-job-v1" and manifest["scope"] == scope
            and manifest["execution_role_arn"] == spark["execution_role_arn"]
            and matches(r"[A-Za-z0-9_-]+[.]json", manifest["contract_filename"]), "Spark handoff")
    for prefix, filename, uri in (
        ("", "validate_parquet.py", spark["contract"]["entry_point"]),
        ("contract_", manifest["contract_filename"], spark["manifest_uri"]),
    ):
        bucket, key = manifest[prefix + "bucket_arn"], manifest[prefix + "key"]
        version, sha = manifest[prefix + "version_id"], manifest[prefix + "sha256"]
        require(matches(r"arn:aws:s3:::[a-z0-9][a-z0-9-]{1,61}[a-z0-9]", bucket)
                and matches(r"[A-Za-z0-9._~+/-]{1,1024}", version) and version != "null" and _digest(sha)
                and isinstance(key, str) and len(key) <= 1024 and key.endswith(f"/{sha}/{filename}")
                and uri == "s3://" + bucket.removeprefix("arn:aws:s3:::") + "/" + key, "Spark target mismatch")


def job_config(authority, reviewed_sha256, *, scope, generation, execution_role, audit_role, writer_roles):
    """Only the data owner's independent exact rows can determine names, SQL, roles and destinations."""
    approved = record(authority, reviewed_sha256, "mwaa-job-authority-v2",
                      {"scope", "generation", "execution_role_arn", "audit_role_arn", "jobs", "spark_manifest"},
                      data_jobs.JOB_LIMIT)
    require(_scope(scope) and scope["region"] == "ca-central-1" and scope["environment"] == "prod"
            and type(generation) is int and 0 < generation <= 2**53 - 1
            and type(writer_roles) is dict and set(writer_roles) == set(WRITERS)
            and approved["scope"] == scope and type(approved["generation"]) is int and approved["generation"] == generation
            and approved["execution_role_arn"] == execution_role and approved["audit_role_arn"] == audit_role,
            "job authority binding")
    rows = approved["jobs"]
    require(type(rows) is list and len(rows) == 3, "three reviewed jobs required")
    checked = [data_jobs.check(row) for row in rows]
    jobs = {row["kind"]: row for row in checked}
    require(jobs.keys() == data_jobs.SHAPES.keys() and len({row["name"] for row in checked}) == 3, "job inventory")
    glue, spark = jobs["quality"]["input"], jobs["spark"]["input"]
    independent([*writer_roles.values(), execution_role, audit_role, glue["role_arn"], spark["execution_role_arn"]], scope)
    require(jobs["migration"]["input"]["workgroup"] == scope["project"] + "-prod-redshift-wg",
            "wrong Redshift workgroup")
    _spark_targets(approved["spark_manifest"], spark, scope)
    return canonical([jobs[k] for k in ("quality", "migration", "spark")])


def runtime_identity(runtime, materials):
    """Compare the exact opaque supply records. This cannot authenticate a vendor backport."""
    require(type(runtime) is dict and runtime.keys() == RUNTIME_FIELDS
            and matches(r"[A-Za-z][A-Za-z0-9_-]{0,79}", runtime["environment_name"])
            and matches(r"[A-Za-z0-9][A-Za-z0-9._:+/-]{0,191}", runtime["build"])
            and matches(r"[0-9]+\.[0-9]+\.[0-9]+", runtime["airflow"])
            and matches(r"[0-9]+\.[0-9]+(?:\.[0-9]+)?", runtime["python"])
            and all(_digest(runtime[key]) for key in RUNTIME_HASHES), "runtime identity")
    require(type(materials) is dict and set(materials) == {key.removesuffix("_sha256") for key in RUNTIME_HASHES}
            and all(isinstance(raw, bytes) and raw and digest(raw) == runtime[name + "_sha256"]
                    for name, raw in materials.items()), "missing or mismatched supply record")


def publication_plan(raw, reviewed_sha256, *, scope, generation, runtime, source_dir, payloads, materials,
                     authority, authority_sha256, trust, trust_sha256, pin, now):
    """Return an inert review plan from reviewed inputs. The publisher has no approval field."""
    doc = record(raw, reviewed_sha256, DELIVERY, {
        "scope", "generation", "runtime", "bucket_arn", "bucket_owner_account_id", "writer_roles",
        "execution_role_arn", "audit_role_arn", "code_sha256", "job_config_sha256", "reviewed_objects",
    }, 32768)
    require(_scope(scope) and scope["region"] == "ca-central-1" and scope["environment"] == "prod"
            and doc["scope"] == scope and type(doc["generation"]) is int and doc["generation"] == generation,
            "scope or generation mismatch")
    layout = keys(generation)
    runtime_identity(runtime, materials)
    require(doc["runtime"] == runtime, "wrong reviewed runtime")
    bucket, writers = doc["bucket_arn"], doc["writer_roles"]
    require(matches(r"arn:aws:s3:::[a-z0-9][a-z0-9-]{1,61}[a-z0-9]", bucket)
            and matches(r"[0-9]{12}", doc["bucket_owner_account_id"]), "delivery bucket")
    require(type(writers) is dict and set(writers) == set(WRITERS), "four independent writers required")
    execution, audit = doc["execution_role_arn"], doc["audit_role_arn"]
    independent([*writers.values(), execution, audit], scope)

    objects = doc["reviewed_objects"]
    inventory = {path for group in layout.values() for path in group}
    require(type(objects) is dict and type(payloads) is dict and set(objects) == set(payloads) == inventory,
            "exact nine-object inventory required")
    for path in inventory:
        item, body = objects[path], payloads[path]
        require(type(item) is dict and set(item) == {"sha256", "version_id"}
                and matches(r"[A-Za-z0-9._~+/=-]{1,1024}", item["version_id"]) and item["version_id"] != "null"
                and isinstance(body, bytes) and body and digest(body) == item["sha256"], "object identity")
    code = doc["code_sha256"]
    require(type(code) is dict and set(code) == set(CODE), "exact five-file executable inventory")
    for name, key in zip(CODE, layout["Code"], strict=True):
        path = Path(source_dir) / name
        require(path.is_file() and not path.is_symlink() and path.read_bytes() == payloads[key]
                and code[name] == objects[key]["sha256"], "changed executable source")
    jobs = payloads[layout["JobConfig"][0]]
    require(jobs == job_config(authority, authority_sha256, scope=scope, generation=generation,
                               execution_role=execution, audit_role=audit, writer_roles=writers), "job authority mismatch")
    rows = data_jobs.decode(jobs, doc["job_config_sha256"])
    trusted = record(trust, trust_sha256, "mwaa-startup-trust-v2", {
        "scope", "generation", "pin_sha256", "job_config_sha256", "authority_sha256", "runtime_sha256", "expires_at",
    })
    require(trusted["authority_sha256"] == authority_sha256 and trusted["job_config_sha256"] == digest(jobs)
            and trusted["runtime_sha256"] == digest(canonical(runtime)), "independent Trust binding")
    package = payloads[layout["Package"][0]]
    mwaa = {"execution_role_arn": execution, "dag_bucket_arn": bucket,
            "environment_arn": f"arn:aws:airflow:{scope['region']}:{scope['account_id']}:environment/{runtime['environment_name']}"}
    script = render(pin, trust, reviewed_trust_sha256=trust_sha256, scope=scope, generation=generation,
                    package=package, now=now, dag_sha256=code["warehouse_dbt.py"], mwaa=mwaa)
    # The pinned package binds the dbt Pod role. It cannot double as a writer or a job role.
    dbt_role = json.loads(package)["edges"]["E072"]["payload"]["role_arn"]
    independent([*writers.values(), execution, audit, dbt_role,
                 rows[0]["input"]["role_arn"], rows[2]["input"]["execution_role_arn"]], scope)
    require(payloads[layout["Trust"][0]] == script and payloads[layout["Supply"][0]] == materials["requirements"],
            "wrong startup or requirements")
    prefix = layout["Code"][0].rsplit("/", 1)[0]
    destinations = {group: [bucket + "/" + key for key in group_keys] for group, group_keys in layout.items()}
    startup, requirements = layout["Trust"][0], layout["Supply"][0]
    plan = {
        **doc, "schema": PLAN, "status": "HOLD", "dag_s3_path": prefix, "runtime_directory": MWAA_DAG_DIRECTORY,
        "package_s3_key": layout["Package"][0], "job_config_s3_key": layout["JobConfig"][0],
        "startup_script_s3_path": startup, "startup_script_s3_object_version": objects[startup]["version_id"],
        "requirements_s3_path": requirements, "requirements_s3_object_version": objects[requirements]["version_id"],
        "trust_sha256": trust_sha256, "authority_sha256": authority_sha256, "expires_at": trusted["expires_at"],
        "destinations": destinations, **_policies(bucket, prefix, destinations, writers, objects),
    }
    require(len(canonical(plan)) <= 32768, "review plan too large")
    return plan


def select(schema, *, legacy=None, candidate=None):
    """Select the complete original call or the complete new call. Never project away extra fields."""
    if schema == "warehouse-dbt-delivery-v1" and type(legacy) is dict and candidate is None:
        return v1.publication_plan(**legacy)
    if schema == DELIVERY and type(candidate) is dict and legacy is None:
        return publication_plan(**candidate)
    raise ValueError("select one explicit MWAA delivery schema")


def applied_policy(plan):
    """The existing TLS deny is in addition to the 14 publication denies."""
    bucket = plan["bucket_arn"]
    tls = {"Sid": "DenyInsecureTransport", "Effect": "Deny", "Principal": "*", "Action": "s3:*",
           "Resource": [bucket, bucket + "/*"], "Condition": {"Bool": {"aws:SecureTransport": "false"}}}
    return {"Version": POLICY_VERSION, "Statement": [*plan["bucket_policy"]["Statement"], tls]}


def review(candidate, *, release_raw, release_sha256, owner_raw):
    """Reconstruct, then bind the exact plan and owner observation to a separate review.

    Review pins must come from outside the bucket. The caller remains responsible for
    authenticating the issuer, the signed generation and B-01 evidence before any use.
    """
    plan = publication_plan(**candidate)
    release = record(release_raw, release_sha256, "mwaa-release-review-v2", {
        "scope", "generation", "runtime", "plan_sha256", "owner_sha256", "expires_at",
    })
    plan_bytes, now = canonical(plan), candidate["now"]
    require(type(release["generation"]) is int and release["plan_sha256"] == digest(plan_bytes)
            and all(release[k] == plan[k] for k in ("scope", "generation", "runtime", "expires_at")), "review binding")
    owner = record(owner_raw, release["owner_sha256"], "mwaa-owner-observation-v2", {
        "plan_sha256", "owner_account_id", "generation", "objects", "protections", "applied_policy",
        "writer_policies", "read_policy", "checked_at", "valid_until", "sealed",
    }, 65536)
    require(type(owner["generation"]) is int and owner["generation"] == plan["generation"]
            and owner["plan_sha256"] == release["plan_sha256"] and owner["owner_account_id"] == plan["bucket_owner_account_id"]
            and owner["objects"] == plan["reviewed_objects"] and owner["sealed"] is True
            and canonical(owner["protections"]) == canonical(PROTECTIONS)
            and owner["applied_policy"] == applied_policy(plan) and len(canonical(owner["applied_policy"])) <= 20480
            and owner["writer_policies"] == plan["writer_identity_policies"] and owner["read_policy"] == plan["execution_read_policy"]
            and isinstance(owner["checked_at"], str) and isinstance(owner["valid_until"], str)
            and _instant(owner["checked_at"]) <= now < _instant(owner["valid_until"])
            and _instant(release["expires_at"]) <= _instant(owner["valid_until"]), "incomplete owner observation")
    return {"generation": plan["generation"], "runtime": plan["runtime"],
            "release_sha256": release_sha256, "release_json": release_raw.decode(),
            "plan_json": plan_bytes.decode(), "owner_json": owner_raw.decode()}


def stopped_fleet(candidate, *, observations, workers, previous_drained, rollback, **evidence):
    """Only a complete stopped fleet may be reviewed. Rollback always requires a fresh review."""
    require(rollback is False and previous_drained is True, "stop and reassess the whole generation")
    reviewed = review(candidate, **evidence)
    plan = json.loads(reviewed["plan_json"])
    require(type(workers) is list and workers and all(matches(r"worker-[A-Za-z0-9_-]+", w) for w in workers)
            and len(set(workers)) == len(workers), "worker inventory")
    # The actual worker inventory is an independent observation, never derived from the reporting workers.
    names = ["a3_warehouse_dbt"] + ["data_" + row["name"] for row in data_jobs.decode(
        candidate["payloads"][keys(plan["generation"])["JobConfig"][0]], plan["job_config_sha256"]
    )]
    stopped = {"paused": True, "blocked": True, "schedule": None, "catchup": False, "max_active_runs": 1,
               "retries": 0, "active_runs": 0, "queued_runs": 0}
    expected = {"release_sha256": evidence["release_sha256"], "generation": plan["generation"],
                "imports_ok": True, "objects": plan["reviewed_objects"], "runtime": plan["runtime"],
                "job_config_sha256": plan["job_config_sha256"], "dags": {name: stopped for name in names}}
    require(type(observations) is dict and set(observations) == {"scheduler", *workers}
            and all(canonical(row) == canonical(expected) for row in observations.values()),
            "mixed or active fleet")
    return "HOLD"
