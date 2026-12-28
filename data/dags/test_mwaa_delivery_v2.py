"""Synthetic PROD review fixtures only. No MWAA environment, signer, real Lock or upload."""

from copy import deepcopy
from dataclasses import asdict
from datetime import timedelta
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import data_jobs
import data_operations
import mwaa_delivery_policy as v1
import mwaa_delivery_policy_v2 as v2
from render_mwaa_startup_v2 import canonical, digest, render
import test_data_jobs as offline
import test_warehouse_dbt_prod as prod
from warehouse_dbt_deployment import _stamp
from warehouse_dbt_discovery import MWAA_DAG_DIRECTORY, PACKAGE_FILE


SOURCE = Path(__file__).resolve().parent
ACCOUNT = "000000000000"
ROLE = f"arn:aws:iam::{ACCOUNT}:role/"
EXECUTION = ROLE + "fixture-mwaa"
AUDIT = ROLE + "fixture-audit"
BUCKET = "arn:aws:s3:::fixture-warehouse-dags"
PREFIX = "releases/7/dags/"
CONFIG = PREFIX + "data_jobs.json"
STARTUP = "trust/7/startup.sh"
SUPPLY = "supply/7/requirements.txt"
FILES = ("warehouse_dbt.py", "warehouse_dbt_discovery.py", "warehouse_dbt_deployment.py", "data_jobs.py", "data_operations.py")


ARTIFACTS = "fixture-prod-s3-data-artifacts"
SPARK_ROLE = ROLE + "fixture-prod-role-emr-execution"
ENTRY = (SOURCE.parent / "spark/validate_parquet.py").read_bytes()
CONTRACT = canonical({"source": "s3://fixture-raw/orders/", "destination": "s3://fixture-processed/orders/",
                      "columns": [{"name": "id", "type": "int", "nullable": False}]})


def migration_fixture(scope):
    """Use the production renderer with a synthetic, already-associated restore target."""
    from operation_contract import CAPABILITIES, digest as source_digest
    from render_migration import Migration, render_migration

    spec = Migration("example", "synthetic_example", "synthetic_external", "fixture", "orders",
                     "fixture_copy", "staging/orders/", ROLE + "fixture-copy", ROLE + "fixture-catalog", "PARQUET")
    names = {k: "fixture-" + k for k in CAPABILITIES}
    secret = f"arn:aws:secretsmanager:{scope['region']}:{ACCOUNT}:secret:fixture-master"
    matrix = {"database": spec.database, "tls_mode": "verify-full", "principals": {
        k: {"principal": names[k], "grants": sorted(rights), "auth": "SERVICE_MANAGED_SECRET" if k == "bootstrap" else "IAM",
            "secret_ref": secret if k == "bootstrap" else None} for k, rights in CAPABILITIES.items()}}
    bucket = scope["project"] + "-prod-source"
    observed = {"bucket": bucket, "region": scope["region"], "bucket_owner": scope["account_id"],
                "namespace": "restored", "notification_writers": ["S3_EVENT_INTEGRATION"], "associated": True, "jobs": []}
    table = {"schema": spec.local_schema, "table": spec.target_table,
             "columns": [{"name": "id", "type": "INTEGER", "nullable": False}]}
    args = dict(source_namespace="original", restore_namespace="restored", bucket=bucket, observed=observed,
                role_matrix=matrix, expected_principals=names, bootstrap_secret_arn=secret, target_schema=table)
    generated = render_migration(spec=spec, expected_spec_sha256=source_digest(asdict(spec)), scope=scope,
                                 expected_readback_sha256=source_digest(observed), role_matrix_sha256=source_digest(matrix),
                                 target_schema_sha256=source_digest(table), **args)
    return args | {"spec": asdict(spec), "version": "first"}, {k: list(v) for k, v in generated["phases"].items()}


def example_jobs(phases):
    sql = [statement for statements in phases.values() for statement in statements]
    migration = {
        "kind": "migration", "name": "schema_step", "minutes": 10, "blocked": True,
        "input": {"workgroup": "fixture-prod-redshift-wg", "database": "example", "version": "first",
                  "statements": sql, "checksum": data_operations.migration_checksum(sql)},
    }
    spark = {
        "kind": "spark", "name": "prepare_partition", "minutes": 120, "blocked": True,
        "input": {"application_id": "0123456789abcdef", "execution_role_arn": SPARK_ROLE,
                  "contract": {"release_label": "emr-spark-8.2.0", "execution_timeout_minutes": 120,
                               "entry_point": f"s3://{ARTIFACTS}/spark/jobs/{digest(ENTRY)}/validate_parquet.py",
                               "entry_point_version_id": "synthetic-entry", "entry_point_sha256": digest(ENTRY),
                               "contract_version_id": "synthetic-contract", "contract_sha256": digest(CONTRACT),
                               "contract_filename": "contract.json"},
                  "manifest_uri": f"s3://{ARTIFACTS}/spark/contracts/{digest(CONTRACT)}/contract.json"},
    }
    quality = deepcopy(offline.QUALITY)
    quality["input"]["role_arn"] = ROLE + "fixture-quality"
    quality["input"]["ruleset_sha256"] = digest(b"fixture quality rules")
    return [quality, migration, spark]


def example_runtime():
    # These bytes model a closed synthetic review. They do not identify an installed build.
    versions = {"apache-airflow": "3.3.1", "apache-airflow-core": "3.3.1",
                "apache-airflow-providers-amazon": "9.34.0", "apache-airflow-providers-cncf-kubernetes": "10.21.0"}
    pins = b"apache-airflow-providers-amazon==9.34.0\napache-airflow-providers-cncf-kubernetes==10.21.0\n"
    materials = {"requirements": pins, "constraints": pins, "lock": canonical({"synthetic": versions}),
                 "b01_receipt": b"synthetic only - no B-01 decision"}
    identity = {"airflow": "3.3.1", "python": "3.12", "environment_name": "fixture", "build": "fixture-only",
                **{k + "_sha256": digest(materials[k]) for k in ("constraints", "requirements", "lock")}}
    materials["providers"] = canonical({
        "schema": "mwaa-runtime-inventory-v2", **identity, "installed": versions, "locked": versions,
        "operator": "airflow.providers.cncf.kubernetes.operators.pod.KubernetesPodOperator",
    })
    return {**identity, **{k + "_sha256": digest(v) for k, v in materials.items()}}, materials


class Delivery(unittest.TestCase):
    def setUp(self):
        # Reuse the PROD dbt fixture without altering the permanent FU cases.
        self.enterContext(patch.object(sys, "path", [str(SOURCE.parent / "redshift-migrations"),
                                                    str(SOURCE.parent / "spark"),
                                                    str(SOURCE.parents[1] / "cicd/contracts"), *sys.path]))
        fixture = prod.ProdProjectionTests()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        f = fixture.fixture
        fixture.quality["ruleset_sha256"] = digest(b"fixture quality rules")
        fixture.reviewed_quality_sha = digest(canonical(fixture.quality))
        package = f.package(projection=fixture.approved, reviewed_projection_sha256=fixture.expected,
                            quality=fixture.quality, reviewed_quality_sha256=fixture.reviewed_quality_sha)
        pin = asdict(f.pin(package))
        pin["expires_at"] = _stamp(pin["expires_at"])
        pin_bytes = canonical(dict(pin, schema="warehouse-dbt-active-pin-v1"))
        self.scope, self.now, self.until = f.scope, f.now, fixture.quality["valid_until"]
        design, phases = migration_fixture(self.scope)
        self.rows = example_jobs(phases)
        runtime, materials = example_runtime()
        handoff = {
            "schema": "emr-spark-versioned-job-v1", "scope": self.scope, "execution_role_arn": SPARK_ROLE,
            "bucket_arn": "arn:aws:s3:::" + ARTIFACTS, "version_id": "synthetic-entry",
            "key": f"spark/jobs/{digest(ENTRY)}/validate_parquet.py", "sha256": digest(ENTRY),
            "contract_bucket_arn": "arn:aws:s3:::" + ARTIFACTS, "contract_version_id": "synthetic-contract",
            "contract_key": f"spark/contracts/{digest(CONTRACT)}/contract.json",
            "contract_sha256": digest(CONTRACT), "contract_filename": "contract.json",
        }
        authority = canonical({"schema": "mwaa-job-authority-v2", "generation": 7, "scope": self.scope,
                               "execution_role_arn": EXECUTION, "audit_role_arn": AUDIT, "jobs": self.rows,
                               "spark_manifest": handoff, "migration_candidate": {
                                   "status": "SQL_MIGRATION_CANDIDATE", "authorization": False, "phases": phases,
                               }})
        self.target = {
            "schema": "mwaa-warehouse-targets-v2", "scope": self.scope, "generation": 7,
            "execution_role_arn": SPARK_ROLE, "data_artifacts_bucket_arn": "arn:aws:s3:::" + ARTIFACTS,
            "application_id": "0123456789abcdef", "manifest_json": canonical(handoff).decode(),
            "manifest_sha256": digest(canonical(handoff)),
            "migration_design": design,
            "migration_statement_sha256": digest(canonical([{"phase": k, "statements": v} for k, v in phases.items()])),
            "network": {"interfaces": ["kms", "logs", "monitoring", "sqs", "glue", "redshift-data", "sts",
                                       "emr-serverless", "eks"], "s3_gateway": True, "private_cluster_port": 443},
        }
        self.split = v2._migration_targets(json.loads(authority)["migration_candidate"], self.rows[1]["input"], self.target)
        self.target["migration_plan_sha256"] = digest(canonical(self.split))
        warehouse = canonical(self.target)
        config = canonical(self.rows)
        self.trust = {"schema": "mwaa-startup-trust-v2", "scope": self.scope, "generation": 7,
                      "expires_at": self.until, "authority_sha256": digest(authority), "pin_sha256": digest(pin_bytes),
                      "job_config_sha256": digest(config), "runtime_sha256": digest(canonical(runtime))}
        trust = canonical(self.trust)
        code = {name: (SOURCE / name).read_bytes() for name in FILES}
        mwaa = {"execution_role_arn": EXECUTION, "dag_bucket_arn": BUCKET,
                "environment_arn": f"arn:aws:airflow:ca-central-1:{ACCOUNT}:environment/fixture"}
        script = render(pin_bytes, trust, reviewed_trust_sha256=digest(trust), scope=self.scope, generation=7,
                        now=self.now, package=package, dag_sha256=digest(code["warehouse_dbt.py"]), mwaa=mwaa)
        payloads = {**{PREFIX + name: raw for name, raw in code.items()}, CONFIG: config,
                    PREFIX + PACKAGE_FILE: package, STARTUP: script, SUPPLY: materials["requirements"]}
        self.doc = {
            "schema": "warehouse-dbt-delivery-v2", "generation": 7, "scope": self.scope, "runtime": runtime,
            "bucket_arn": BUCKET, "bucket_owner_account_id": ACCOUNT, "execution_role_arn": EXECUTION, "audit_role_arn": AUDIT,
            "writer_roles": {name: ROLE + name for name in ("Code", "Package", "JobConfig", "Trust")},
            "code_sha256": {name: digest(value) for name, value in code.items()}, "job_config_sha256": digest(config),
            "reviewed_objects": {key: {"version_id": f"fixture-{i}", "sha256": digest(value)}
                                 for i, (key, value) in enumerate(payloads.items())},
        }
        staged = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        (staged / "validate_parquet.py").write_bytes(ENTRY)
        (staged / "contract.json").write_bytes(CONTRACT)
        self.args = dict(scope=self.scope, generation=7, runtime=runtime, source_dir=SOURCE, payloads=payloads,
                         materials=materials, authority=authority, authority_sha256=digest(authority),
                         trust=trust, trust_sha256=digest(trust), pin=pin_bytes, now=self.now,
                         warehouse=warehouse, warehouse_sha256=digest(warehouse), quality_evidence=fixture.quality,
                         staged_spark=staged)
        self.candidate = self.request(self.doc)

    def request(self, doc):
        raw = canonical(doc)
        return dict(self.args, raw=raw, reviewed_sha256=digest(raw))

    def legacy(self):
        raw = canonical({"schema": "warehouse-dbt-delivery-v1", "bucket_arn": BUCKET,
                         "dag_prefix": "prior/dags", "startup_key": "prior/trust.sh",
                         "runtime_directory": MWAA_DAG_DIRECTORY,
                         "writers": {k: ROLE + k for k in ("Code", "Package", "Trust")},
                         "code_sha256": {k: self.doc["code_sha256"][k] for k in FILES[:3]}})
        return dict(raw=raw, reviewed_sha256=digest(raw), scope=self.scope, source_dir=SOURCE)

    def job_config(self, authority, target=None):
        raw = canonical(authority)
        warehouse = canonical(self.target if target is None else target)
        return v2.job_config(raw, digest(raw), scope=self.scope, generation=7, execution_role=EXECUTION,
                             audit_role=AUDIT, writer_roles=self.doc["writer_roles"], warehouse=warehouse,
                             warehouse_sha256=digest(warehouse))

    def evidence(self, plan, mutate=None, change_seal=None):
        owner = {
            "schema": "mwaa-owner-observation-v2", "generation": 7, "owner_account_id": ACCOUNT,
            "plan_sha256": digest(canonical(plan)), "objects": deepcopy(self.doc["reviewed_objects"]),
            "protections": dict(v2.PROTECTIONS), "applied_policy": deepcopy(v2.applied_policy(plan)),
            "writer_policies": deepcopy(plan["writer_identity_policies"]), "read_policy": deepcopy(plan["execution_read_policy"]),
            "checked_at": _stamp(self.now), "valid_until": self.until, "sealed": True,
        }
        if mutate:
            mutate(owner)
        seal = {
            "schema": "mwaa-seal-observation-v2", "generation": 7, "scope": self.scope,
            "owner_account_id": ACCOUNT, "bucket_arn": BUCKET, "audit_role_arn": AUDIT,
            "plan_sha256": digest(canonical(plan)), "owner_sha256": digest(canonical(owner)),
            "objects": deepcopy(self.doc["reviewed_objects"]),
            "current_sync": {k: deepcopy(v) for k, v in self.doc["reviewed_objects"].items() if k.startswith(PREFIX)},
            "writer_effective_puts": {arn: [] for arn in self.doc["writer_roles"].values()},
            "mutation_deny": {"Sid": "FreezePublishedGeneration", "Effect": "Deny", "Principal": "*",
                              "NotAction": ["s3:GetObject", "s3:GetObjectVersion"],
                              "Resource": [BUCKET + "/" + k + "/7/*" for k in ("releases", "trust", "supply")]},
            "active_uploads": [], "delete_markers": [], "changed_keys": [],
            "frozen_at": _stamp(self.now), "checked_at": _stamp(self.now), "valid_until": self.until,
        }
        if change_seal:
            change_seal(seal)
        release = canonical({"schema": "mwaa-release-review-v2", "scope": self.scope, "generation": 7,
                             "runtime": plan["runtime"], "plan_sha256": digest(canonical(plan)),
                             "owner_sha256": digest(canonical(owner)), "expires_at": self.until,
                             "seal_sha256": digest(canonical(seal))})
        return dict(release_raw=release, release_sha256=digest(release), owner_raw=canonical(owner),
                    seal_raw=canonical(seal), seal_sha256=digest(canonical(seal)))

    def fleet(self, elapsed=0):
        plan = v2.publication_plan(**self.candidate)
        review = self.evidence(plan)
        state = {"paused": True, "blocked": True, "schedule": None, "catchup": False, "max_active_runs": 1,
                 "retries": 0, "active_runs": 0, "queued_runs": 0}
        row = {"release_sha256": review["release_sha256"], "generation": 7, "objects": plan["reviewed_objects"],
               "imports_ok": True, "runtime": plan["runtime"], "job_config_sha256": plan["job_config_sha256"],
               "dags": {name: dict(state) for name in ("a3_warehouse_dbt", "data_orders_quality",
                                                       "data_schema_step", "data_prepare_partition")}}
        instances = {"scheduler": "scheduler-01", "worker-a": "boot-001", "worker-b": "boot-002"}
        checked_at = self.now + timedelta(seconds=elapsed)
        inventory = canonical({"schema": "mwaa-fleet-inventory-v2", "scope": self.scope, "generation": 7,
                               "release_sha256": review["release_sha256"], "instances": instances,
                               "confirmed_instances": instances, "confirmed_at": _stamp(checked_at),
                               "captured_at": _stamp(self.now), "valid_until": self.until})
        return dict(review, workers=["worker-a", "worker-b"], previous_drained=True, rollback=False,
                    inventory_raw=inventory, inventory_sha256=digest(inventory), checked_at=checked_at,
                    observations={name: dict(deepcopy(row), boot_id=boot, synchronized_at=_stamp(self.now),
                                             basis="SYNTHETIC", registered_data_dags=[])
                                  for name, boot in instances.items()})

    def test_01_dbt_alone_is_not_v2(self):
        doc = deepcopy(self.doc)
        doc["code_sha256"] = {k: doc["code_sha256"][k] for k in FILES[:3]}
        with self.assertRaisesRegex(ValueError, "five-file"):
            v2.publication_plan(**self.request(doc))

    def test_02_complete_review_is_inert(self):
        plan = v2.publication_plan(**self.candidate)
        reviewed = v2.review(self.candidate, **self.evidence(plan))
        self.assertEqual(json.loads(reviewed["plan_json"]), plan)
        self.assertEqual(plan["status"], "HOLD")
        self.assertEqual(plan["dag_s3_path"], PREFIX[:-1])
        self.assertEqual(plan["package_s3_key"], PREFIX + PACKAGE_FILE)
        self.assertEqual(plan["job_config_s3_key"], CONFIG)
        self.assertEqual(plan["startup_script_s3_object_version"], plan["reviewed_objects"][STARTUP]["version_id"])
        self.assertEqual(plan["requirements_s3_object_version"], plan["reviewed_objects"][SUPPLY]["version_id"])
        self.assertEqual(len(plan["reviewed_objects"]), 9)
        self.assertEqual(set(plan["writer_roles"]), {"Code", "Package", "JobConfig", "Trust"})
        self.assertEqual(len(plan["bucket_policy"]["Statement"]), 14)
        self.assertEqual(plan["destinations"]["JobConfig"], [BUCKET + "/" + CONFIG])
        self.assertEqual(data_jobs.decode(self.args["payloads"][CONFIG], plan["job_config_sha256"]), self.rows)
        script = self.args["payloads"][STARTUP].decode()
        for field in ("V17_WAREHOUSE_DELIVERY_ROOT", "V17_WAREHOUSE_TRUST_ROOT", "V17_WAREHOUSE_PIN_SHA256", "DATA_JOBS_SHA256"):
            self.assertIn(field, script.splitlines()[1])
            self.assertIn("export " + field + "=", script)
            self.assertIn(field, script.split("else\n")[-1])
        self.assertIn(self.trust["job_config_sha256"], script)
        self.assertLess(script.index("unset "), script.index("date -u +%s"))
        self.assertLess(script.index(' -lt '), script.index("export DATA_JOBS_SHA256"))
        self.assertNotIn("data_jobs.json", script)
        self.assertFalse(any("data_" + row["name"] in vars(data_jobs) for row in self.rows))

    def test_03_nine_objects_exactly_once(self):
        for key in self.doc["reviewed_objects"]:
            doc = deepcopy(self.doc)
            item = doc["reviewed_objects"].pop(key)
            with self.subTest(missing=key), self.assertRaises(ValueError):
                v2.publication_plan(**self.request(doc))
            raw = self.candidate["raw"]
            pair = canonical(key) + b":" + canonical(item)
            duplicate = raw.replace(pair, pair + b"," + pair, 1)
            with self.subTest(duplicate=key), self.assertRaisesRegex(ValueError, "duplicate"):
                v2.publication_plan(**(self.candidate | {"raw": duplicate, "reviewed_sha256": digest(duplicate)}))
            payloads = dict(self.args["payloads"])
            del payloads[key]
            with self.subTest(body=key), self.assertRaises(ValueError):
                v2.publication_plan(**(self.candidate | {"payloads": payloads}))
        unexpected = PREFIX + "extra.py"
        doc = deepcopy(self.doc)
        doc["reviewed_objects"][unexpected] = {"sha256": digest(b"extra"), "version_id": "extra"}
        with self.assertRaises(ValueError):
            v2.publication_plan(**(self.request(doc) | {"payloads": self.args["payloads"] | {unexpected: b"extra"}}))

    def test_04_object_cannot_issue_its_own_pin(self):
        for key, old in self.args["payloads"].items():
            changed = bytes([old[0] ^ 1]) + old[1:]
            doc = deepcopy(self.doc)
            doc["reviewed_objects"][key]["sha256"] = digest(changed)
            if key.startswith(PREFIX) and key.endswith(".py"):
                doc["code_sha256"][key[len(PREFIX):]] = digest(changed)
            with self.subTest(key=key), self.assertRaises(ValueError):
                v2.publication_plan(**(self.request(doc) | {"payloads": self.args["payloads"] | {key: changed}}))
        changed_trust = canonical(self.trust | {"job_config_sha256": digest(b"replacement")})
        with self.assertRaises(ValueError):
            v2.publication_plan(**(self.candidate | {"trust": changed_trust}))

    def test_05_principals_keys_and_effects(self):
        roles = self.doc["writer_roles"]
        for key, arn in roles.items():
            for other in [a for a in roles.values() if a != arn] + [
                EXECUTION, AUDIT, ROLE + "fixture-quality", SPARK_ROLE, ROLE + "fixture-warehouse-dbt",
                ROLE + "path/" + arn.split("/")[-1].lower(),
            ]:
                # IAM paths and case do not create a second identity. Compare against a different slot.
                target = key if not other.startswith(ROLE + "path/") else next(k for k in roles if k != key)
                doc = deepcopy(self.doc)
                doc["writer_roles"][target] = other
                with self.subTest(slot=target, other=other), self.assertRaises(ValueError):
                    v2.publication_plan(**self.request(doc))
        plan = v2.publication_plan(**self.candidate)
        statements = plan["bucket_policy"]["Statement"]
        self.assertEqual(statements[0]["Condition"]["ArnNotEquals"]["aws:PrincipalArn"],
                         [roles[k] for k in ("Code", "Package", "JobConfig")])
        reads = plan["execution_read_policy"]["Statement"]
        self.assertEqual(reads[1]["Condition"], {"StringLike": {"s3:prefix": PREFIX + "*"}})
        self.assertEqual(set(reads[2]["Resource"]),
                         {BUCKET + "/" + key for key in self.doc["reviewed_objects"] if key.startswith(PREFIX)})
        self.assertEqual(reads[3:], [
            {"Effect": "Allow", "Action": "s3:GetObjectVersion", "Resource": BUCKET + "/" + key,
             "Condition": {"StringEquals": {"s3:VersionId": self.doc["reviewed_objects"][key]["version_id"]}}}
            for key in sorted(self.doc["reviewed_objects"])
        ])
        for name, arn in roles.items():
            objects = plan["destinations"][name]
            self.assertNotIn(BUCKET + "/" + SUPPLY, objects)
            self.assertEqual(plan["writer_identity_policies"][arn]["Statement"][0],
                             {"Action": "s3:PutObject", "Resource": objects, "Effect": "Allow"})
            for target in roles.keys() - {name} | {"Supply"}:
                def cross_write(owner):
                    owner["writer_policies"][arn]["Statement"][0]["Resource"] = plan["destinations"][target]
                with self.subTest(writer=name, target=target), self.assertRaises(ValueError):
                    v2.review(self.candidate, **self.evidence(plan, cross_write))
        for index in range(16):
            def alter(owner):
                owner["applied_policy"]["Statement"][index]["Effect"] = "Allow"
            with self.subTest(statement=index), self.assertRaises(ValueError):
                v2.review(self.candidate, **self.evidence(plan, alter))
        for change in (lambda o: o["read_policy"]["Statement"][2].update(Resource="*"),
                       lambda o: o["read_policy"]["Statement"][3].pop("Condition"),
                       lambda o: o["applied_policy"]["Statement"][8].update(Action="s3:GetObject"),
                       lambda o: o["applied_policy"]["Statement"][9].update(Condition={}),
                       lambda o: o["objects"][STARTUP].update(version_id="other"),
                       lambda o: o["objects"][SUPPLY].update(version_id="other"),
                       lambda o: o["protections"].update(versioning="Suspended"),
                       lambda o: o.update(sealed=False)):
            with self.assertRaises(ValueError):
                v2.review(self.candidate, **self.evidence(plan, change))

    def test_06_no_mixed_expired_or_unavailable_generation(self):
        for field, value in (("generation", 6), ("generation", True), ("expires_at", _stamp(self.now)),
                             ("schema", "warehouse-dbt-active-pin-v1"), ("pin_sha256", digest(b"stale pin"))):
            trust = canonical(self.trust | {field: value})
            with self.subTest(field=field), self.assertRaises(ValueError):
                v2.publication_plan(**(self.candidate | {"trust": trust, "trust_sha256": digest(trust)}))
        for key in self.doc["reviewed_objects"]:
            doc = deepcopy(self.doc)
            doc["reviewed_objects"][key]["version_id"] = "null"
            with self.subTest(key=key), self.assertRaises(ValueError):
                v2.publication_plan(**self.request(doc))
        plan = v2.publication_plan(**self.candidate)
        for change in (lambda o: o.update(generation=6), lambda o: o.update(valid_until=_stamp(self.now)),
                       lambda o: o.update(checked_at=self.until)):
            with self.assertRaises(ValueError):
                v2.review(self.candidate, **self.evidence(plan, change))

    def test_07_absence_is_not_delivery(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(data_jobs, "build") as build:
            file = Path(folder, data_jobs.JOB_FILE)
            env = {"DATA_JOBS_SHA256": self.trust["job_config_sha256"]}
            self.assertEqual(data_jobs.load(folder, {}), [])
            self.assertIsNone(data_jobs.discover(folder, {}))
            with self.assertRaises(ValueError):
                data_jobs.discover(folder, env)
            file.write_bytes(self.args["payloads"][CONFIG])
            with self.assertRaises(ValueError):
                data_jobs.discover(folder, {})
            with self.assertRaisesRegex(RuntimeError, "HOLD"):
                data_jobs.discover(folder, env)
            file.rename(file.with_suffix(".elsewhere"))
            file.symlink_to(file.with_suffix(".elsewhere"))
            with self.assertRaises(ValueError):
                data_jobs.load(folder, env)
            build.assert_not_called()

    def test_08_all_or_nothing_exact_authority(self):
        raw = canonical(self.rows)
        for bad in (b"", b"[]", b"{}", raw.replace(b'"minutes":30', b'"minutes":30,"minutes":30'),
                    raw.replace(b'"table":"orders"', b'"table":"orders","table":"orders"'),
                    canonical([self.rows[0], self.rows[1] | {"name": self.rows[0]["name"]}]),
                    canonical([self.rows[0], self.rows[0] | {"name": "other"}]),
                    canonical([self.rows[0], self.rows[1] | {"minutes": True}]),
                    canonical([self.rows[0], self.rows[1] | {"kind": "unknown"}])):
            with self.subTest(bad=digest(bad)), self.assertRaises(ValueError):
                data_jobs.decode(bad, digest(bad))
        sql = "CREATE TABLE other_synthetic (id integer)"
        for i, change in ((0, {"database": "unreviewed"}), (0, {"role_arn": AUDIT}),
                          (1, {"statements": [sql], "checksum": data_operations.migration_checksum([sql])}),
                          (1, {"workgroup": "other-prod-redshift-wg"}),
                          (2, {"manifest_uri": "s3://other-prod-input/outside.json"}),
                          (2, {"execution_role_arn": EXECUTION})):
            rows = deepcopy(self.rows)
            rows[i]["input"].update(change)
            replacement = canonical(rows)
            doc = deepcopy(self.doc)
            doc["job_config_sha256"] = doc["reviewed_objects"][CONFIG]["sha256"] = digest(replacement)
            with self.subTest(i=i, change=change), self.assertRaisesRegex(ValueError, "authority"):
                v2.publication_plan(**(self.request(doc) | {"payloads": self.args["payloads"] | {CONFIG: replacement}}))
        for change in ({"version_id": "null"}, {"contract_version_id": ""}, {"key": "other/validate_parquet.py"},
                       {"contract_sha256": digest(b"other")}, {"execution_role_arn": AUDIT}):
            doc = json.loads(self.args["authority"])
            doc["spark_manifest"].update(change)
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "Spark"):
                self.job_config(doc)

    def test_09_import_errors_and_missing_or_substituted_dependencies(self):
        with patch.dict(sys.modules, {"airflow": None, "airflow.sdk": None}):
            with self.assertRaises(ImportError):
                data_jobs.build(self.rows[0])
        for key in self.args["materials"]:
            materials = dict(self.args["materials"])
            del materials[key]
            for change in (materials, materials | {key: b"unreviewed replacement"}, materials | {key: b""}):
                with self.subTest(key=key), self.assertRaises(ValueError):
                    v2.publication_plan(**(self.candidate | {"materials": change}))

    def test_10_all_workers_and_scheduler_must_agree(self):
        fleet = self.fleet()
        self.assertEqual(v2.stopped_fleet(self.candidate, **fleet), "HOLD")
        for instance in fleet["observations"]:
            for change in (None, {"generation": 6}, {"objects": {}}, {"runtime": {}}, {"imports_ok": False},
                           {"job_config_sha256": digest(b"prior jobs")}, {"dags": {}}):
                mixed = deepcopy(fleet)
                if change is None:
                    del mixed["observations"][instance]
                else:
                    mixed["observations"][instance].update(change)
                with self.subTest(instance=instance, change=change), self.assertRaises(ValueError):
                    v2.stopped_fleet(self.candidate, **mixed)
        for changes in ({"previous_drained": False}, {"workers": []}, {"workers": ["worker-a", "worker-a"]},
                        {"workers": ["worker-b"]}):
            with self.assertRaises(ValueError):
                v2.stopped_fleet(self.candidate, **(fleet | changes))

    def test_11_rollback_always_needs_fresh_review(self):
        fleet = self.fleet()
        with self.assertRaisesRegex(ValueError, "reassess"):
            v2.stopped_fleet(self.candidate, **(fleet | {"rollback": True}))
        with self.assertRaises(ValueError):
            v2.stopped_fleet(self.candidate | {"generation": 6}, **fleet)
        with self.assertRaises(ValueError):
            v2.stopped_fleet(self.candidate, **(fleet | {"release_sha256": digest(b"old release")}))

    def test_12_reject_live_or_scheduled_jobs_and_existing_state(self):
        fleet = self.fleet()
        for name in fleet["observations"]["scheduler"]["dags"]:
            for field, value in (("paused", False), ("blocked", False), ("schedule", "@once"), ("max_active_runs", 2),
                                 ("catchup", True), ("active_runs", 1), ("queued_runs", 1), ("retries", 1)):
                live = deepcopy(fleet)
                live["observations"]["scheduler"]["dags"][name][field] = value
                with self.subTest(dag=name, field=field), self.assertRaises(ValueError):
                    v2.stopped_fleet(self.candidate, **live)
        for job in self.rows:
            with self.assertRaises(RuntimeError):
                data_jobs.run(job, "synthetic", client=object())
            with self.assertRaises(RuntimeError):
                data_jobs.run(job | {"blocked": False}, "synthetic")
            for override in ({"blocked": False}, {"schedule": None}, {"retries": 0}, {"max_active_runs": 1}):
                with self.assertRaises(ValueError):
                    data_jobs.check(job | override)

    def test_13_do_not_convert_or_infer_schema(self):
        v1_name = "warehouse-dbt-delivery-v1"
        legacy = self.legacy()
        for schema in (None, "", "v3", v1_name, v2.DELIVERY):
            with self.subTest(schema=schema), self.assertRaises(ValueError):
                v2.select(schema, legacy=legacy, candidate=self.candidate)
        for schema, request in ((None, {"legacy": legacy}), (None, {"candidate": self.candidate}),
                                (v1_name, {"candidate": self.candidate}), (v2.DELIVERY, {"legacy": legacy})):
            with self.assertRaises(ValueError):
                v2.select(schema, **request)
        for method, original, wrong in ((v1.publication_plan, legacy, self.candidate),
                                        (v2.publication_plan, self.candidate, legacy)):
            incomplete = json.loads(original["raw"])
            del incomplete["schema"]
            for raw in (wrong["raw"], canonical(incomplete)):
                with self.assertRaises(ValueError):
                    method(**(original | {"raw": raw, "reviewed_sha256": digest(raw)}))

    def test_14_reject_valid_looking_runtime_drift(self):
        plan = v2.publication_plan(**self.candidate)
        for key in self.doc["runtime"]:
            other = {"airflow": "3.3.2", "build": "another-build", "python": "3.14", "environment_name": "other"}
            value = other.get(key, digest(b"other material"))
            doc = deepcopy(self.doc)
            doc["runtime"][key] = value
            with self.subTest(field=key), self.assertRaises(ValueError):
                v2.publication_plan(**self.request(doc))
            evidence = self.evidence(plan)
            release = json.loads(evidence["release_raw"])
            release["runtime"][key] = value
            raw = canonical(release)
            with self.subTest(receipt=key), self.assertRaises(ValueError):
                v2.review(self.candidate, **(evidence | {"release_raw": raw, "release_sha256": digest(raw)}))

    def test_15_independent_original_and_review_calls(self):
        old = v2.select("warehouse-dbt-delivery-v1", legacy=self.legacy())
        self.assertEqual(old, v1.publication_plan(**self.legacy()))
        new = v2.select(v2.DELIVERY, candidate=self.candidate)
        self.assertEqual(set(old["code_sha256"]), set(FILES[:3]))
        self.assertEqual(set(new["code_sha256"]), set(FILES))
        self.assertEqual(len(old["writer_roles"]), 3)
        self.assertEqual(len(old["bucket_policy"]["Statement"]), 11)
        self.assertEqual(new["status"], "HOLD")

    def test_sealed_flag_and_owner_alone_never_suffice(self):
        plan = v2.publication_plan(**self.candidate)
        evidence = self.evidence(plan)
        seal = json.loads(evidence["seal_raw"])
        self.assertEqual((len(seal["objects"]), len(seal["current_sync"])), (9, 7))
        policy = json.loads(evidence["owner_raw"])["applied_policy"]["Statement"]
        self.assertEqual(policy[:14], plan["bucket_policy"]["Statement"])
        self.assertEqual(policy[14]["Sid"], "DenyInsecureTransport")
        self.assertEqual(policy[15], seal["mutation_deny"])
        for field, replacement in (("seal_raw", b""), ("seal_sha256", digest(b"self-declared"))):
            with self.assertRaises(ValueError):
                v2.review(self.candidate, **(evidence | {field: replacement}))
        for change in (lambda s: s.update(generation=6), lambda s: s.update(audit_role_arn=EXECUTION),
                       lambda s: s.update(bucket_arn=BUCKET + "-other"), lambda s: s.update(owner_account_id="111111111111"),
                       lambda s: s.update(owner_sha256=digest(b"another owner")),
                       lambda s: s.update(plan_sha256=digest(b"another plan")),
                       lambda s: s.update(valid_until=_stamp(self.now + timedelta(seconds=1))),
                       lambda s: s.update(frozen_at=_stamp(self.now - timedelta(seconds=1))),
                       lambda s: s.update(frozen_at=_stamp(self.now + timedelta(seconds=1))),
                       lambda s: s.update(checked_at=self.until),
                       lambda s: s.update(active_uploads=["open"]), lambda s: s.update(delete_markers=[SUPPLY]),
                       lambda s: s.update(changed_keys=[STARTUP]), lambda s: s["mutation_deny"].update(Principal=AUDIT),
                       lambda s: s["mutation_deny"]["Resource"].pop(),
                       lambda s: s["mutation_deny"]["NotAction"].append("s3:PutObject"),
                       lambda s: s["current_sync"].update({PREFIX + "extra.py": s["objects"][CONFIG]})):
            with self.assertRaises(ValueError):
                v2.review(self.candidate, **self.evidence(plan, change_seal=change))
        for role in self.doc["writer_roles"].values():
            for permission in (None, [BUCKET + "/" + CONFIG]):
                def alter(seen):
                    grants = seen["writer_effective_puts"]
                    if permission is None:
                        del grants[role]
                    else:
                        grants[role] = permission
                with self.subTest(role=role, grant=permission), self.assertRaises(ValueError):
                    v2.review(self.candidate, **self.evidence(plan, change_seal=alter))

    def test_current_and_versioned_inventories_are_independently_pinned(self):
        plan = v2.publication_plan(**self.candidate)
        for group in ("objects", "current_sync"):
            for key in json.loads(self.evidence(plan)["seal_raw"])[group]:
                for bad in (None, {"version_id": "another"}, {"sha256": digest(b"changed")}):
                    def alter(seen):
                        if bad is None:
                            del seen[group][key]
                        else:
                            seen[group][key].update(bad)
                    with self.subTest(group=group, key=key, bad=bad), self.assertRaises(ValueError):
                        v2.review(self.candidate, **self.evidence(plan, change_seal=alter))

    def test_migration_receipt_preserves_both_phase_and_sql_boundaries(self):
        doc = json.loads(self.args["authority"])
        self.assertEqual(self.job_config(doc), canonical(self.rows))
        for change in ("reorder", "combine", "phase", "authorize", "omit"):
            bad = deepcopy(doc)
            row = bad["jobs"][1]["input"]
            candidate = bad["migration_candidate"]
            phases = candidate["phases"]
            if change == "reorder":
                row["statements"].reverse()
            elif change == "combine":
                row["statements"] = ["\n".join(row["statements"])]
            elif change == "phase":
                phases["schema"].extend(phases["external_schema"])
                phases["external_schema"] = []
            elif change == "authorize":
                candidate["authorization"] = True
            else:
                del phases["target_table"]
            row["checksum"] = data_operations.migration_checksum(row["statements"])
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.job_config(bad)

    def test_real_render_and_separate_transaction(self):
        plan = self.split
        self.assertIs(plan["authorization"], False)
        self.assertEqual(plan["order"], ["TRANSACTION", "SEPARATE_COPY_REVIEW"])
        tx, intent = plan["transaction"], plan["copy_intent"]
        full = self.rows[1]["input"]
        self.assertEqual(tx["statements"] + [intent["sql"]], full["statements"])
        self.assertTrue(intent["sql"].endswith('JOB CREATE "fixture_copy" AUTO OFF;'))
        self.assertEqual(len(tx["statements"]), 6)
        self.assertFalse(any(statement.startswith("COPY ") for statement in tx["statements"]))
        self.assertEqual(tx["checksum"], data_operations.migration_checksum(tx["statements"]))
        self.assertNotEqual(tx["checksum"], plan["full_checksum"])
        with self.assertRaisesRegex(data_operations.JobFailed, "MIXED_COPY_JOB"):
            data_operations.migration(object(), **full, run_key="offline")
        with self.assertRaisesRegex(RuntimeError, "HOLD"):
            data_jobs.run(self.rows[1] | {"blocked": False}, "run", client=object())
        with self.assertRaisesRegex(ValueError, "execution boundary"):
            self.job_config(json.loads(self.args["authority"]), self.target | {"migration_plan_sha256": "0" * 64})

    def test_rendered_ddl_uses_one_locked_batch_and_no_copy(self):
        from test_data_operations import Service

        tx = self.split["transaction"]
        data = Service(execute_statement=[{"Id": "before"}, {"Id": "after"}], batch_execute_statement={"Id": "batch"},
                       get_statement_result=[{"Records": []}, {"Records": [[{"stringValue": tx["checksum"]}]]}],
                       describe_statement=[{"Id": "before", "Status": "FINISHED"},
                                           {"Id": "batch", "Status": "FINISHED", "ExecutionMode": "TRANSACTION"},
                                           {"Id": "after", "Status": "FINISHED"}])
        result = data_operations.migration(data, **tx, run_key="fixture", sleep=lambda seconds: None)
        self.assertEqual(result["status"], "APPLIED")  # DDL only
        self.assertEqual(data.names().count("batch_execute_statement"), 1)
        request = dict(data.calls)["batch_execute_statement"]
        self.assertEqual(request["ExecutionMode"], "TRANSACTION")
        self.assertEqual(request["Sqls"][0], "LOCK TABLE migration_ledger")
        self.assertIn(tx["checksum"], request["Sqls"][1])
        self.assertEqual(request["Sqls"][2:], tx["statements"])
        self.assertNotIn(self.split["copy_intent"]["sql"], request["Sqls"])
        self.assertEqual(self.reconcile(self.snapshot([tx["checksum"]], self.target["migration_design"]["observed"])),
                         "DDL_OBSERVED_COPY_PENDING")

    def test_rehashed_copy_drift_does_not_replace_renderer(self):
        for change in ("omit", "duplicate", "reorder", "substitute", "activate"):
            doc = json.loads(self.args["authority"])
            phases = doc["migration_candidate"]["phases"]
            tail = phases["after_target_table"]
            if change == "omit":
                tail.pop()
            elif change == "duplicate":
                tail.append(tail[-1])
            elif change == "reorder":
                tail.reverse()
            elif change == "substitute":
                tail[-1] = tail[-1].replace("fixture_copy", "other_copy")
            else:
                tail[-1] = tail[-1].replace("AUTO OFF", "AUTO ON")
            rows = [{"phase": k, "statements": phases[k]}
                    for k in ("schema", "external_schema", "target_table", "after_target_table")]
            sql = [s for item in rows for s in item["statements"]]
            doc["jobs"][1]["input"].update(statements=sql, checksum=data_operations.migration_checksum(sql))
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "renderer"):
                self.job_config(doc, self.target | {"migration_statement_sha256": digest(canonical(rows))})

    def snapshot(self, ledger, observed, attempt="NONE", **changes):
        tx = self.split["transaction"]
        return {"schema": "migration-observation-v1", "scope": self.scope, "generation": 7,
                "plan_sha256": self.target["migration_plan_sha256"], "ledger": ledger, "copy_readback": observed,
                "attempt": attempt, **{k: tx[k] for k in ("database", "workgroup", "version")}, **changes}

    def reconcile(self, snapshot):
        raw = canonical(snapshot)
        result = v2.review_migration_state(self.split, self.target["migration_plan_sha256"], raw, digest(raw))
        self.assertEqual(result["status"], "HOLD")
        self.assertIs(result["authorization"], False)
        return result["state"]

    def test_copy_recovery_never_repeats_ddl_or_resends(self):
        observed = self.target["migration_design"]["observed"]
        claimed = [self.split["transaction"]["checksum"]]
        self.assertEqual(self.reconcile(self.snapshot([], observed)), "DDL_PENDING")
        self.assertEqual(self.reconcile(self.snapshot(claimed, observed)), "DDL_OBSERVED_COPY_PENDING")
        job = self.split["copy_intent"]["job"]
        for attempt in ("FAILED", "UNKNOWN", "REPORTED_SUCCESS"):
            self.assertEqual(self.reconcile(self.snapshot(claimed, observed, attempt)), "RECONCILE_NO_RETRY")
            restored = observed | {"jobs": [job]}
            self.assertEqual(self.reconcile(self.snapshot(claimed, restored, attempt)), "BOTH_OBSERVED")
        self.assertEqual(self.reconcile(self.snapshot(claimed, observed | {"associated": False})), "RECONCILE_NO_RETRY")

    def test_refuse_ambiguous_or_foreign_copy_evidence(self):
        seen = self.target["migration_design"]["observed"]
        claimed = [self.split["transaction"]["checksum"]]
        job = self.split["copy_intent"]["job"]
        for snapshot in (self.snapshot([], seen | {"jobs": [job]}), self.snapshot([], seen, "UNKNOWN"),
                         self.snapshot(claimed * 2, seen), self.snapshot([self.split["full_checksum"]], seen),
                         self.snapshot(["unknown-legacy"], seen), self.snapshot(claimed, seen, generation=6),
                         self.snapshot(claimed, seen, database="other"), self.snapshot(claimed, seen, version="other"),
                         self.snapshot(claimed, seen, plan_sha256="0" * 64),
                         self.snapshot(claimed, seen | {"jobs": [job, job]}),
                         self.snapshot(claimed, seen | {"jobs": [job | {"spec_sha256": "0" * 64}]})):
            with self.subTest(snapshot=snapshot), self.assertRaises(ValueError):
                self.reconcile(snapshot)
        raw = canonical(self.snapshot(claimed, seen))
        with self.assertRaisesRegex(ValueError, "digest"):
            v2.review_migration_state(self.split, self.target["migration_plan_sha256"], raw, "0" * 64)

    def test_spark_handoff_matches_the_staged_contract(self):
        from verify_staged_handoff import verify_staged_handoff

        doc = json.loads(self.args["authority"])
        handoff = v2._spark_targets(doc["spark_manifest"], self.rows[2]["input"], self.scope, self.target)
        self.assertEqual(handoff, {
            "entry_point": self.rows[2]["input"]["contract"]["entry_point"],
            "entry_point_version_id": "synthetic-entry", "entry_point_sha256": digest(ENTRY),
            "contract_object": {"bucket_arn": "arn:aws:s3:::" + ARTIFACTS,
                                "key": f"spark/contracts/{digest(CONTRACT)}/contract.json",
                                "version_id": "synthetic-contract", "sha256": digest(CONTRACT),
                                "staged_filename": "contract.json"},
            "execution_role_arn": SPARK_ROLE,
            "entry_point_arguments": ["--contract", "contract.json", "--reviewed-sha256", digest(CONTRACT)],
        })
        with tempfile.TemporaryDirectory() as folder:
            entry = Path(folder, "validate_parquet.py")
            contract = Path(folder, "contract.json")
            entry.write_bytes(ENTRY)
            contract.write_bytes(CONTRACT)
            args = (self.target["manifest_json"].encode(), self.target["manifest_sha256"], entry, contract)
            verify_staged_handoff(*args)
            for path, original in ((entry, ENTRY), (contract, CONTRACT)):
                path.write_bytes(original + b"\n")
                with self.assertRaises(ValueError):
                    verify_staged_handoff(*args)
                path.write_bytes(original)
        with self.assertRaisesRegex(RuntimeError, "HOLD"):
            data_jobs.run(self.rows[2] | {"blocked": False}, "r", client=object())

    def test_publication_requires_both_independently_pinned_spark_files(self):
        for name in ("validate_parquet.py", "contract.json"):
            path = self.args["staged_spark"] / name
            raw = path.read_bytes()
            path.write_bytes(raw + b"\n")
            with self.subTest(replaced=name), self.assertRaises(ValueError):
                v2.publication_plan(**self.candidate)
            path.unlink()
            with self.subTest(missing=name), self.assertRaises(ValueError):
                v2.publication_plan(**self.candidate)
            path.write_bytes(raw)
        wrong = canonical(self.target | {"data_artifacts_bucket_arn": "arn:aws:s3:::another"})
        with self.assertRaisesRegex(ValueError, "reviewed digest"):
            v2.publication_plan(**(self.candidate | {"warehouse": wrong}))

    def test_spark_coordinated_replacements_cannot_approve_themselves(self):
        for change in ("entry-bucket", "contract-bucket", "same-other", "role", "app", "entry-key", "contract-key",
                       "entry-version", "contract-version", "entry-hash", "contract-hash", "both"):
            doc = json.loads(self.args["authority"])
            manifest, spark = doc["spark_manifest"], doc["jobs"][2]["input"]
            if change in ("entry-bucket", "same-other", "both"):
                manifest["bucket_arn"] = "arn:aws:s3:::other-artifacts"
            if change in ("contract-bucket", "same-other", "both"):
                manifest["contract_bucket_arn"] = "arn:aws:s3:::other-artifacts"
            if change in ("role", "both"):
                manifest["execution_role_arn"] = spark["execution_role_arn"] = ROLE + "other-execution"
            if change in ("app", "both"):
                spark["application_id"] = "abcdef0123456789"
            if change in ("entry-version", "both"):
                manifest["version_id"] = "other-entry"
            if change in ("contract-version", "both"):
                manifest["contract_version_id"] = "other-contract"
            if change in ("entry-hash", "both"):
                manifest["sha256"] = digest(b"replaced entry")
                manifest["key"] = "spark/jobs/" + manifest["sha256"] + "/validate_parquet.py"
            if change in ("contract-hash", "both"):
                manifest["contract_sha256"] = digest(b"replaced contract")
                manifest["contract_key"] = "spark/contracts/" + manifest["contract_sha256"] + "/contract.json"
            if change == "entry-key":
                manifest["key"] = "other/" + manifest["key"]
            if change == "contract-key":
                manifest["contract_key"] = "other/" + manifest["contract_key"]
            # Re-pin the submitted job and manifest together. The separate warehouse observation is unchanged.
            spark["contract"].update(
                entry_point="s3://" + manifest["bucket_arn"].split(":::")[1] + "/" + manifest["key"],
                entry_point_version_id=manifest["version_id"], entry_point_sha256=manifest["sha256"],
                contract_version_id=manifest["contract_version_id"], contract_sha256=manifest["contract_sha256"])
            spark["manifest_uri"] = "s3://" + manifest["contract_bucket_arn"].split(":::")[1] + "/" + manifest["contract_key"]
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "Spark"):
                self.job_config(doc)
            if change in ("same-other", "role", "both"):
                raw = canonical(manifest)
                altered = self.target | {"manifest_json": raw.decode(), "manifest_sha256": digest(raw)}
                with self.subTest(independent=change), self.assertRaisesRegex(ValueError, "Spark"):
                    self.job_config(doc, altered)

    def test_spark_keys_must_obey_the_prod_path_grammar(self):
        for prefix in ("", "contract_"):
            for invalid in ("../", "a//", "./", ".hidden/", "invalid prefix/", "a/" * 513):
                doc = json.loads(self.args["authority"])
                manifest = doc["spark_manifest"]
                manifest[prefix + "key"] = invalid + manifest[prefix + "key"]
                spark = doc["jobs"][2]["input"]
                uri = "s3://" + ARTIFACTS + "/" + manifest[prefix + "key"]
                if prefix:
                    spark["manifest_uri"] = uri
                else:
                    spark["contract"]["entry_point"] = uri
                raw = canonical(manifest)
                target = self.target | {"manifest_json": raw.decode(), "manifest_sha256": digest(raw)}
                with self.subTest(key=prefix, invalid=invalid), self.assertRaises(ValueError):
                    self.job_config(doc, target)

    def test_expiry_replacement_and_no_synthetic_registration_receipt(self):
        fleet = self.fleet()
        self.assertEqual(v2.stopped_fleet(self.candidate, **self.fleet(elapsed=1)), "HOLD")
        with self.assertRaisesRegex(ValueError, "inventory"):
            v2.stopped_fleet(self.candidate, **(fleet | {"checked_at": self.now + timedelta(seconds=1)}))
        for who in fleet["observations"]:
            inventory = json.loads(fleet["inventory_raw"])
            inventory["confirmed_instances"][who] = "replacement-after-sync"
            raw = canonical(inventory)
            with self.subTest(restarted=who), self.assertRaisesRegex(ValueError, "inventory"):
                v2.stopped_fleet(self.candidate, **(fleet | {"inventory_raw": raw, "inventory_sha256": digest(raw)}))
        for seconds in (-1, 45, 46):
            with self.subTest(seconds=seconds), self.assertRaises(ValueError):
                v2.stopped_fleet(self.candidate, **(fleet | {"checked_at": self.now + timedelta(seconds=seconds)}))
        for name in fleet["observations"]:
            for change in ({"boot_id": "new-incarnation"}, {"synchronized_at": _stamp(self.now - timedelta(seconds=1))},
                           {"synchronized_at": self.until}, {"registered_data_dags": ["data_orders_quality"]},
                           {"basis": "REGISTERED"}):
                mixed = deepcopy(fleet)
                mixed["observations"][name].update(change)
                with self.subTest(name=name, change=change), self.assertRaises(ValueError):
                    v2.stopped_fleet(self.candidate, **mixed)
        replaced = deepcopy(fleet)
        replaced["workers"][1] = "worker-c"
        replaced["observations"]["worker-c"] = replaced["observations"].pop("worker-b")
        with self.assertRaises(ValueError):
            v2.stopped_fleet(self.candidate, **replaced)

    def test_inventory_needs_kubernetes_and_matching_constraints_and_lock(self):
        runtime, materials = example_runtime()
        v2.runtime_identity(runtime, materials)
        for change in ("operator", "missing", "lock", "python", "airflow", "build", "amazon", "kubernetes"):
            inventory = json.loads(materials["providers"])
            if change == "operator":
                inventory["operator"] = "missing"
            elif change == "missing":
                for name in ("locked", "installed"):
                    del inventory[name]["apache-airflow-providers-cncf-kubernetes"]
            elif change == "lock":
                inventory["lock_sha256"] = digest(b"other")
            elif change in ("amazon", "kubernetes"):
                pkg = "apache-airflow-providers-" + ("amazon" if change == "amazon" else "cncf-kubernetes")
                inventory["installed"][pkg] = inventory["locked"][pkg] = "9.38.0" if change == "amazon" else "12.0.0"
            else:
                inventory[change] = "other"
            raw = canonical(inventory)
            with self.subTest(change=change), self.assertRaises(ValueError):
                v2.runtime_identity(runtime | {"providers_sha256": digest(raw)}, materials | {"providers": raw})

    def test_repinned_materials_cannot_contradict_managed_inventory(self):
        runtime, materials = example_runtime()
        for field, changed in (
            ("constraints", b"apache-airflow-providers-amazon==9.34.0\n"),
            ("constraints", materials["constraints"] + b"apache_airflow_providers_amazon==9.38.0\n"),
            ("requirements", b"apache-airflow-providers-cncf-kubernetes>=10.21.0\n"),
            ("requirements", b"apache-airflow-providers-amazon==9.38.0\n"),
            ("requirements", b"apache-airflow-core==3.4.1\n"),
        ):
            inventory = json.loads(materials["providers"])
            inventory[field + "_sha256"] = digest(changed)
            raw = canonical(inventory)
            identity = runtime | {field + "_sha256": digest(changed), "providers_sha256": digest(raw)}
            with self.subTest(field=field, value=changed), self.assertRaises(ValueError):
                v2.runtime_identity(identity, materials | {field: changed, "providers": raw})
        inventory = json.loads(materials["providers"])
        inventory["installed"]["apache-airflow-providers-amazon"] = "9.38.0"
        raw = canonical(inventory)
        with self.assertRaises(ValueError):
            v2.runtime_identity(runtime | {"providers_sha256": digest(raw)}, materials | {"providers": raw})

    def test_every_job_endpoint_and_private_route_is_required(self):
        network = self.target["network"]
        self.assertEqual(v2.publication_plan(**self.candidate)["network_status"], "AIRFLOW_CONSTRAINTS_NOT_CONFIRMED")
        for interface in network["interfaces"]:
            missing = [name for name in network["interfaces"] if name != interface]
            with self.subTest(missing=interface), self.assertRaisesRegex(ValueError, "ENDPOINT_MISSING"):
                v2._network_status(network | {"interfaces": missing})
        for change in ({"s3_gateway": False}, {"private_cluster_port": 80}):
            with self.assertRaises(ValueError):
                v2._network_status(network | change)

    def test_changed_glue_job_cannot_silently_reuse_package_quality(self):
        for change in ({"required_rules": ["a"]}, {"ruleset_sha256": digest(b"substitute")}):
            authority = json.loads(self.args["authority"])
            authority["jobs"][0]["input"].update(change)
            rows, raw = canonical(authority["jobs"]), canonical(authority)
            trust = canonical(self.trust | {"authority_sha256": digest(raw), "job_config_sha256": digest(rows)})
            doc = deepcopy(self.doc)
            doc["job_config_sha256"] = doc["reviewed_objects"][CONFIG]["sha256"] = digest(rows)
            request = self.request(doc) | {
                "payloads": self.args["payloads"] | {CONFIG: rows}, "authority": raw,
                "authority_sha256": digest(raw), "trust": trust, "trust_sha256": digest(trust),
            }
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "quality evidence differs"):
                v2.publication_plan(**request)

    def test_quality_projection_is_not_reissued_by_the_job(self):
        evidence = self.candidate["quality_evidence"]
        for change in ({"required_rules": ["other"]}, {"ruleset_sha256": digest(b"other")},
                       {"rule_results": [{"name": "a", "result": "PASS"}]}):
            with self.assertRaisesRegex(ValueError, "quality-not-reviewed"):
                v2.publication_plan(**(self.candidate | {"quality_evidence": evidence | change}))
