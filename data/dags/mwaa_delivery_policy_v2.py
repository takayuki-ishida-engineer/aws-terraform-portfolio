"""Offline review of one immutable PROD MWAA release. Nothing here publishes or activates it.

Independent pins come from the review channel. Neither a delivery manifest nor an object
may supply its own approval. Even a structurally complete review leaves B-01 on HOLD.
"""

from datetime import datetime
import json
from pathlib import Path
import re

import data_jobs
import data_operations
import mwaa_delivery_policy as v1
from render_mwaa_startup_v2 import canonical, digest, record, render, require
from warehouse_dbt_deployment import _digest, _instant, _scope, reviewed_quality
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


def _spark_targets(manifest, spark, scope, targets):
    """Compare BOTH the job and its manifest with the separately pinned warehouse selection."""
    from data_contracts import catalog

    rule = catalog()["emr_serverless"]
    require(spark["contract"]["release_label"] == rule["release_label"]
            and spark["contract"]["execution_timeout_minutes"] <= rule["execution_timeout_minutes"]
            and role(spark["execution_role_arn"], scope), "Spark application contract")
    fields = {"scope", "execution_role_arn", "bucket_arn", "key", "version_id", "sha256",
              "contract_bucket_arn", "contract_key", "contract_version_id", "contract_sha256", "contract_filename"}
    raw = targets["manifest_json"]
    require(type(raw) is str, "Spark manifest bytes")
    selected = record(raw.encode(), targets["manifest_sha256"], "emr-spark-versioned-job-v1", fields, 16384)
    bucket = targets["data_artifacts_bucket_arn"]
    require(manifest == selected and selected["scope"] == scope and type(bucket) is str
            and matches(r"arn:aws:s3:::[a-z0-9][a-z0-9-]{1,61}[a-z0-9]", bucket)
            and selected["bucket_arn"] == selected["contract_bucket_arn"] == bucket
            and selected["execution_role_arn"] == spark["execution_role_arn"] == targets["execution_role_arn"]
            and targets["application_id"] == spark["application_id"], "Spark warehouse selection")
    handoff = data_operations.spark_handoff(spark["execution_role_arn"], spark["contract"], spark["manifest_uri"])
    require(type(selected["key"]) is str and handoff["entry_point"] ==
            "s3://" + bucket.removeprefix("arn:aws:s3:::") + "/" + selected["key"]
            and handoff["entry_point_version_id"] == selected["version_id"]
            and handoff["entry_point_sha256"] == selected["sha256"]
            and handoff["contract_object"] == {
                "bucket_arn": bucket, "key": selected["contract_key"], "version_id": selected["contract_version_id"],
                "sha256": selected["contract_sha256"], "staged_filename": selected["contract_filename"],
            }, "Spark handoff mismatch")
    return handoff


def _staged_spark(targets, spark, folder):
    """Review the two local exports outside the DAG prefix. Never fetch or execute them."""
    from verify_staged_handoff import verify_staged_handoff

    require(isinstance(folder, Path) and folder.is_dir() and folder.absolute() == folder.resolve(),
            "missing or unsafe Spark staging directory")
    # The filename and both object coordinates have already matched the independent selection.
    verify_staged_handoff(targets["manifest_json"].encode(), targets["manifest_sha256"],
                          folder / "validate_parquet.py", folder / spark["contract"]["contract_filename"])


def _migration_targets(candidate, job, targets):
    """Rebuild DAT-01 from the independent warehouse record. Do not send SQL."""
    from operation_contract import digest as source_digest
    from render_migration import Migration, execution_manifest, render_migration

    order = ("schema", "external_schema", "target_table", "after_target_table")
    require(type(candidate) is dict and candidate.keys() == {"status", "authorization", "phases"}
            and type(candidate["phases"]) is dict and set(candidate["phases"]) == set(order)
            and all(type(stmts) is list and stmts for stmts in candidate["phases"].values()),
            "migration phase inventory")
    ordered = {key: candidate["phases"][key] for key in order}
    receipt = execution_manifest({**candidate, "phases": ordered},
                                 expected_statement_sha256=targets["migration_statement_sha256"])
    design = targets["migration_design"]
    require(type(design) is dict and set(design) == {
        "spec", "version", "source_namespace", "restore_namespace", "bucket", "observed", "role_matrix",
        "expected_principals", "bootstrap_secret_arn", "target_schema"
    } and type(design["spec"]) is dict and set(design["spec"]) == set(Migration.__dataclass_fields__)
        and all(type(value) is str and value for value in design["spec"].values())
        and all(matches(r"[A-Za-z0-9_-]{1,128}", design[key])
                for key in ("source_namespace", "restore_namespace"))
        and design["target_schema"] is not None and design["version"] == job["version"]
        and job["database"] == design["spec"]["database"]
        and job["workgroup"] == targets["scope"]["project"] + "-prod-redshift-wg", "migration design")
    spec = Migration(**design["spec"])
    # The caller pins the complete warehouse bytes externally. Derive sub-digests
    # only within that authenticated envelope, never from the job being compared.
    generated = render_migration(
        spec=spec, expected_spec_sha256=source_digest(design["spec"]), scope=targets["scope"],
        expected_readback_sha256=source_digest(design["observed"]),
        role_matrix_sha256=source_digest(design["role_matrix"]),
        target_schema_sha256=source_digest(design["target_schema"]),
        **{k: v for k, v in design.items() if k not in {"spec", "version"}})
    require(canonical(generated) == canonical(candidate) and receipt["authorization"] is False
            and receipt["schema"] == "warehouse-migration-review-v1"
            and [len(ordered[k]) for k in order] == [1, 1, 1, 4], "migration renderer differs")
    sql = [statement for phase in receipt["phases"] for statement in phase["statements"]]
    require(sql == job["statements"] and data_operations.migration_checksum(sql) == job["checksum"],
            "migration statements differ from reviewed phases")
    # Position is part of the exact, independently rendered contract. Do not split text on semicolons.
    ddl, copy = sql[:-1], sql[-1]
    require(copy.startswith("COPY ") and copy.endswith(' JOB CREATE "' + spec.copy_job + '" AUTO OFF;'),
            "missing stopped COPY job")
    data_operations.transaction_only(ddl)
    return {
        "schema": "migration-split-review-v1", "authorization": False, "scope": targets["scope"],
        "generation": targets["generation"], "statement_sha256": receipt["statement_sha256"],
        "full_checksum": job["checksum"], "order": ["TRANSACTION", "SEPARATE_COPY_REVIEW"],
        "transaction": {**job, "statements": ddl, "checksum": data_operations.migration_checksum(ddl)},
        "copy_intent": {"sql": copy, "approved_bucket": design["bucket"],
                        "source_namespace": design["source_namespace"], "restore_namespace": design["restore_namespace"],
                        "job": {"name": spec.copy_job, "spec_sha256": source_digest(design["spec"])}},
    }


def review_migration_state(plan, plan_sha256, raw, observation_sha256):
    """Compare an independent stopped snapshot. Never create a job, retry or grant execution."""
    from operation_contract import digest as source_digest, plan_copy_restore

    require(_digest(plan_sha256) and digest(canonical(plan)) == plan_sha256
            and plan["schema"] == "migration-split-review-v1" and plan["authorization"] is False,
            "migration plan changed")
    seen = record(raw, observation_sha256, "migration-observation-v1", {
        "plan_sha256", "scope", "generation", "database", "workgroup", "version", "ledger",
        "copy_readback", "attempt"
    }, 65536)
    tx = plan["transaction"]
    require(seen["plan_sha256"] == plan_sha256 and seen["scope"] == plan["scope"]
            and type(seen["generation"]) is int and seen["generation"] == plan["generation"]
            and all(seen[k] == tx[k] for k in ("database", "workgroup", "version"))
            and seen["attempt"] in ("NONE", "UNKNOWN", "FAILED", "REPORTED_SUCCESS"),
            "migration snapshot binding")
    ledger = seen["ledger"]
    require(ledger == [] or ledger == [tx["checksum"]], "conflicting or unclassified ledger")
    intent = plan["copy_intent"]
    observed = seen["copy_readback"]
    step = plan_copy_restore(observed, expected_sha256=source_digest(observed), scope=plan["scope"],
                             **{k: v for k, v in intent.items() if k != "sql"})
    if not ledger:
        require(step == "SQL_MIGRATION_CANDIDATE" and seen["attempt"] == "NONE", "reconcile ledger first")
        status = "DDL_PENDING"
    elif step == "NO_OP":
        status = "BOTH_OBSERVED"
    elif step == "SQL_MIGRATION_CANDIDATE" and seen["attempt"] == "NONE":
        status = "DDL_OBSERVED_COPY_PENDING"
    else:
        status = "RECONCILE_NO_RETRY"
    return {"state": status, "status": "HOLD", "authorization": False}


def _warehouse(raw, expected, scope, generation):
    selected = record(raw, expected, "mwaa-warehouse-targets-v2", {
        "scope", "generation", "data_artifacts_bucket_arn", "execution_role_arn", "application_id",
        "manifest_json", "manifest_sha256", "migration_statement_sha256", "migration_design", "migration_plan_sha256", "network",
    }, 32768)
    require(type(selected["generation"]) is int and selected["generation"] == generation
            and selected["scope"] == scope, "warehouse target scope")
    return selected


def job_config(authority, reviewed_sha256, *, scope, generation, execution_role, audit_role, writer_roles,
               warehouse, warehouse_sha256):
    """Only the data owner's independent exact rows can determine names, SQL, roles and destinations."""
    approved = record(authority, reviewed_sha256, "mwaa-job-authority-v2",
                      {"scope", "generation", "execution_role_arn", "audit_role_arn", "jobs", "spark_manifest",
                       "migration_candidate"},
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
    targets = _warehouse(warehouse, warehouse_sha256, scope, generation)
    _spark_targets(approved["spark_manifest"], spark, scope, targets)
    split = _migration_targets(approved["migration_candidate"], jobs["migration"]["input"], targets)
    require(digest(canonical(split)) == targets["migration_plan_sha256"], "migration execution boundary")
    return canonical([jobs[k] for k in ("quality", "migration", "spark")])


def runtime_identity(runtime, materials):
    """Bind the reviewed inventory projection to the original bytes. No installation or dependency solving."""
    require(type(runtime) is dict and runtime.keys() == RUNTIME_FIELDS
            and matches(r"[A-Za-z][A-Za-z0-9_-]{0,79}", runtime["environment_name"])
            and matches(r"[A-Za-z0-9][A-Za-z0-9._:+/-]{0,191}", runtime["build"])
            and matches(r"[0-9]+\.[0-9]+\.[0-9]+", runtime["airflow"])
            and matches(r"[0-9]+\.[0-9]+(?:\.[0-9]+)?", runtime["python"])
            and all(_digest(runtime[key]) for key in RUNTIME_HASHES), "runtime identity")
    require(type(materials) is dict and set(materials) == {key.removesuffix("_sha256") for key in RUNTIME_HASHES}
            and all(isinstance(raw, bytes) and raw and digest(raw) == runtime[name + "_sha256"]
                    for name, raw in materials.items()), "missing or mismatched supply record")
    identity = {"environment_name", "build", "airflow", "python", "constraints_sha256", "requirements_sha256", "lock_sha256"}
    projection = record(materials["providers"], runtime["providers_sha256"], "mwaa-runtime-inventory-v2",
                        identity | {"locked", "installed", "operator"}, 65536)
    require(all(projection[k] == runtime[k] for k in identity), "inventory runtime mismatch")
    locked = projection["locked"]
    required = {"apache-airflow", "apache-airflow-core", "apache-airflow-providers-amazon",
                "apache-airflow-providers-cncf-kubernetes"}
    require(type(locked) is dict and required <= locked.keys() and projection["installed"] == locked
            and all(matches(r"[a-z0-9]+(?:-[a-z0-9]+)*", k) and matches(r"[0-9]+(?:\.[0-9]+)+(?:[a-z0-9.+-]*)", v)
                    for k, v in locked.items())
            and locked["apache-airflow"] == locked["apache-airflow-core"] == runtime["airflow"]
            and projection["operator"] == "airflow.providers.cncf.kubernetes.operators.pod.KubernetesPodOperator",
            "missing or inconsistent managed packages")
    # Compare the four direct dependencies only. Do not resolve or fetch other dependencies.
    for source in ("constraints", "requirements"):
        pins = {}
        for line in materials[source].decode("utf-8").splitlines():
            spec = line.split("#", 1)[0].strip()
            name = re.match(r"[A-Za-z0-9][A-Za-z0-9._-]*", spec)
            if not name:
                continue
            package = re.sub(r"[-_.]+", "-", name[0]).lower()
            if package in required:
                require(package not in pins and spec[name.end():].strip() == "==" + locked[package],
                        "conflicting or ambiguous runtime pin in " + source)
                pins[package] = locked[package]
        if source == "constraints":
            require({"apache-airflow-providers-cncf-kubernetes", "apache-airflow-providers-amazon"} <= pins.keys(),
                    "provider missing from constraints")


def _network_status(network):
    """Reuse the catalog's job-specific checks. A pending catalog cannot be filled from review inputs."""
    from data_contracts import Refused, catalog, workflow_network

    require(type(network) is dict and set(network) == {"interfaces", "s3_gateway", "private_cluster_port"}
            and network["s3_gateway"] is True and type(network["private_cluster_port"]) is int
            and network["private_cluster_port"] == 443, "missing S3 gateway or private Kubernetes route")
    interfaces = network["interfaces"]
    require(type(interfaces) is list and all(matches(r"[a-z0-9-]+", name) for name in interfaces)
            and len(interfaces) == len(set(interfaces)), "ambiguous endpoint inventory")
    rules = catalog()
    try:
        workflow_network(rules, interfaces, ("quality", "migration", "spark", "dbt"))
    except Refused as error:
        if str(error) == "AIRFLOW_CONSTRAINTS_NOT_CONFIRMED" and rules["mwaa"]["constraints"] is None:
            return "AIRFLOW_CONSTRAINTS_NOT_CONFIRMED"
        raise ValueError("workflow endpoints: " + str(error)) from error
    return "HOLD"


def publication_plan(raw, reviewed_sha256, *, scope, generation, runtime, source_dir, payloads, materials,
                     authority, authority_sha256, trust, trust_sha256, pin, now, warehouse, warehouse_sha256,
                     quality_evidence, staged_spark):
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
                               execution_role=execution, audit_role=audit, writer_roles=writers,
                               warehouse=warehouse, warehouse_sha256=warehouse_sha256), "job authority mismatch")
    targets = _warehouse(warehouse, warehouse_sha256, scope, generation)
    network_status = _network_status(targets["network"])
    rows = data_jobs.decode(jobs, doc["job_config_sha256"])
    _staged_spark(targets, rows[2]["input"], staged_spark)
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
    package_doc = json.loads(package)
    dbt_role = package_doc["edges"]["E072"]["payload"]["role_arn"]
    deployment = package_doc["deployment"]
    cap = reviewed_quality(quality_evidence, deployment["quality_evidence_sha256"], scope, generation,
                           deployment["dbt_vars_sha256"], now)
    glue = rows[0]["input"]
    require(quality_evidence["ruleset_sha256"] == glue["ruleset_sha256"]
            and set(quality_evidence["required_rules"]) == set(glue["required_rules"])
            and _instant(quality_evidence["issued_at"]) <= _instant(package_doc["issued_at"])
            and _instant(trusted["expires_at"]) <= cap, "quality evidence differs from job or window")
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
        "trust_sha256": trust_sha256, "authority_sha256": authority_sha256,
        "issued_at": package_doc["issued_at"], "expires_at": trusted["expires_at"],
        "warehouse_sha256": warehouse_sha256, "network_status": network_status,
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


def mutation_deny(plan):
    """Cover new keys as well as overwrites, deletes, ACL changes and multipart completion, for every principal."""
    root, gen = plan["bucket_arn"], plan["generation"]
    return {"Sid": "FreezePublishedGeneration", "Effect": "Deny", "Principal": "*",
            "NotAction": ["s3:GetObject", "s3:GetObjectVersion"],
            "Resource": [f"{root}/{group}/{gen}/*" for group in ("releases", "trust", "supply")]}


def applied_policy(plan):
    """Preserve all 14 publish-time restrictions and TLS. Seal before allowing synchronization."""
    bucket = plan["bucket_arn"]
    tls = {"Sid": "DenyInsecureTransport", "Effect": "Deny", "Principal": "*", "Action": "s3:*",
           "Resource": [bucket, bucket + "/*"], "Condition": {"Bool": {"aws:SecureTransport": "false"}}}
    return {"Version": POLICY_VERSION, "Statement": [*plan["bucket_policy"]["Statement"], tls, mutation_deny(plan)]}


def _seal(plan, release, owner, raw, expected, now):
    """The auditor, independently pinned outside the publisher and owner channels, observes after the freeze."""
    seal = record(raw, expected, "mwaa-seal-observation-v2", {
        "scope", "generation", "audit_role_arn", "owner_sha256", "plan_sha256", "bucket_arn", "owner_account_id",
        "objects", "current_sync", "writer_effective_puts", "mutation_deny", "active_uploads", "delete_markers",
        "changed_keys", "frozen_at", "checked_at", "valid_until",
    }, 65536)
    layout = keys(plan["generation"])
    sync = {key: plan["reviewed_objects"][key] for group in ("Code", "Package", "JobConfig") for key in layout[group]}
    require(release["seal_sha256"] == expected and type(seal["generation"]) is int
            and all(seal[k] == plan[k] for k in ("scope", "bucket_arn", "audit_role_arn", "generation"))
            and seal["owner_account_id"] == plan["bucket_owner_account_id"]
            and seal["owner_sha256"] == release["owner_sha256"] and seal["plan_sha256"] == release["plan_sha256"],
            "independent seal binding")
    require(seal["objects"] == plan["reviewed_objects"] and seal["current_sync"] == sync
            and seal["writer_effective_puts"] == {arn: [] for arn in plan["writer_roles"].values()}
            and seal["mutation_deny"] == mutation_deny(plan)
            and seal["active_uploads"] == seal["delete_markers"] == seal["changed_keys"] == [],
            "unsealed, mutable or mixed generation")
    require(all(type(seal[k]) is str for k in ("frozen_at", "checked_at", "valid_until"))
            and _instant(plan["issued_at"]) <= _instant(seal["frozen_at"])
            <= _instant(owner["checked_at"]) <= _instant(seal["checked_at"])
            <= now < _instant(plan["expires_at"]) <= _instant(seal["valid_until"]), "stale seal")


def review(candidate, *, release_raw, release_sha256, owner_raw, seal_raw, seal_sha256):
    """Reconstruct, then bind the exact plan and owner observation to a separate review.

    Review pins must come from outside the bucket. The caller remains responsible for
    authenticating the issuer, the signed generation and B-01 evidence before any use.
    """
    plan = publication_plan(**candidate)
    release = record(release_raw, release_sha256, "mwaa-release-review-v2", {
        "scope", "generation", "runtime", "plan_sha256", "owner_sha256", "seal_sha256", "expires_at",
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
    _seal(plan, release, owner, seal_raw, seal_sha256, now)
    return {"generation": plan["generation"], "runtime": plan["runtime"],
            "seal_sha256": seal_sha256, "seal_json": seal_raw.decode(),
            "release_sha256": release_sha256, "release_json": release_raw.decode(),
            "plan_json": plan_bytes.decode(), "owner_json": owner_raw.decode()}


def stopped_fleet(candidate, *, observations, workers, previous_drained, rollback, inventory_raw,
                  inventory_sha256, checked_at, **evidence):
    """Compare a synthetic, stopped fleet. This is not an Airflow registration receipt."""
    require(rollback is False and previous_drained is True, "stop and reassess the whole generation")
    require(isinstance(checked_at, datetime) and checked_at.utcoffset() is not None
            and checked_at >= candidate["now"], "missing current observation time")
    # Re-evaluate package, pin, Trust, quality, owner, seal and release at the end of the update.
    reviewed = review({**candidate, "now": checked_at}, **evidence)
    plan, seal = json.loads(reviewed["plan_json"]), json.loads(reviewed["seal_json"])
    require(type(workers) is list and workers and all(matches(r"worker-[A-Za-z0-9_-]+", w) for w in workers)
            and len(set(workers)) == len(workers), "worker inventory")
    inventory = record(inventory_raw, inventory_sha256, "mwaa-fleet-inventory-v2", {
        "scope", "generation", "release_sha256", "instances", "captured_at", "valid_until",
        "confirmed_instances", "confirmed_at",
    }, 65536)
    instances = inventory["instances"]
    require(type(instances) is dict and set(instances) == {"scheduler", *workers}
            and inventory["confirmed_instances"] == instances and type(inventory["confirmed_at"]) is str
            and _instant(inventory["confirmed_at"]) == checked_at
            and all(matches(r"[A-Za-z0-9_-]{1,128}", boot) for boot in instances.values())
            and len(set(instances.values())) == len(instances)
            and type(inventory["generation"]) is int and inventory["generation"] == plan["generation"]
            and inventory["scope"] == plan["scope"] and inventory["release_sha256"] == evidence["release_sha256"]
            and type(inventory["captured_at"]) is str and type(inventory["valid_until"]) is str
            and _instant(seal["checked_at"]) <= _instant(inventory["captured_at"]) <= checked_at
            < _instant(inventory["valid_until"]) <= _instant(plan["expires_at"]), "stale or changed fleet inventory")
    # The four expected descriptions model the stopped target, not four observed DAG registrations.
    names = ["a3_warehouse_dbt"] + ["data_" + row["name"] for row in data_jobs.decode(
        candidate["payloads"][keys(plan["generation"])["JobConfig"][0]], plan["job_config_sha256"]
    )]
    stopped = {"paused": True, "blocked": True, "schedule": None, "catchup": False, "max_active_runs": 1,
               "retries": 0, "active_runs": 0, "queued_runs": 0}
    expected = {"release_sha256": evidence["release_sha256"], "generation": plan["generation"],
                "imports_ok": True, "objects": plan["reviewed_objects"], "runtime": plan["runtime"],
                "job_config_sha256": plan["job_config_sha256"], "dags": {name: stopped for name in names}}
    require(type(observations) is dict and set(observations) == set(instances), "missing or replaced worker")
    for name, boot in instances.items():
        row = observations[name]
        require(type(row) is dict and type(row.get("synchronized_at")) is str
                and _instant(inventory["captured_at"]) <= _instant(row["synchronized_at"]) <= checked_at,
                "incomplete resynchronization")
        require(canonical(row) == canonical({
            **expected, "basis": "SYNTHETIC", "registered_data_dags": [], "boot_id": boot,
            "synchronized_at": row["synchronized_at"],
        }), "mixed, restarted or active fleet")
    return "HOLD"
