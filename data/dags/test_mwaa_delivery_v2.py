"""Synthetic PROD review fixtures only. No MWAA environment, signer, real Lock or upload."""

from copy import deepcopy
from dataclasses import asdict
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import data_jobs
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


def example_jobs():
    sql = "CREATE TABLE synthetic_example (id integer)"
    migration = {
        "kind": "migration", "name": "schema_step", "minutes": 10, "blocked": True,
        "input": {"workgroup": "fixture-prod-redshift-wg", "database": "example", "version": "first",
                  "statements": [sql], "checksum": digest(sql.encode())},
    }
    spark = {
        "kind": "spark", "name": "prepare_partition", "minutes": 120, "blocked": True,
        "input": {"application_id": "0123456789abcdef", "execution_role_arn": ROLE + "fixture-spark",
                  "contract": {"release_label": "emr-spark-8.2.0", "execution_timeout_minutes": 120,
                               "entry_point": f"s3://fixture-prod-jobs/spark/{digest(b'entry fixture')}/validate_parquet.py"},
                  "manifest_uri": f"s3://fixture-prod-input/contracts/{digest(b'manifest fixture')}/contract.json"},
    }
    quality = deepcopy(offline.QUALITY)
    quality["input"]["role_arn"] = ROLE + "fixture-quality"
    quality["input"]["ruleset_sha256"] = digest(b"fixture quality rules")
    return [quality, migration, spark]


class Delivery(unittest.TestCase):
    def setUp(self):
        # Reuse the PROD dbt fixture without altering the permanent FU cases.
        fixture = prod.ProdProjectionTests()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        f = fixture.fixture
        package = f.package(projection=fixture.approved, reviewed_projection_sha256=fixture.expected,
                            quality=fixture.quality, reviewed_quality_sha256=fixture.reviewed_quality_sha)
        pin = asdict(f.pin(package))
        pin["expires_at"] = _stamp(pin["expires_at"])
        pin_bytes = canonical(dict(pin, schema="warehouse-dbt-active-pin-v1"))
        self.scope, self.now, self.until = f.scope, f.now, fixture.quality["valid_until"]
        self.rows = example_jobs()
        materials = {name: ("synthetic bytes for " + name).encode()
                     for name in ("providers", "requirements", "constraints", "b01_receipt", "lock")}
        runtime = {"airflow": "3.3.1", "python": "3.12", "environment_name": "fixture", "build": "fixture-only",
                   **{key + "_sha256": digest(value) for key, value in materials.items()}}
        handoff = {
            "schema": "emr-spark-versioned-job-v1", "scope": self.scope, "execution_role_arn": ROLE + "fixture-spark",
            "bucket_arn": "arn:aws:s3:::fixture-prod-jobs", "version_id": "synthetic-entry",
            "key": f"spark/{digest(b'entry fixture')}/validate_parquet.py", "sha256": digest(b"entry fixture"),
            "contract_bucket_arn": "arn:aws:s3:::fixture-prod-input", "contract_version_id": "synthetic-contract",
            "contract_key": f"contracts/{digest(b'manifest fixture')}/contract.json",
            "contract_sha256": digest(b"manifest fixture"), "contract_filename": "contract.json",
        }
        authority = canonical({"schema": "mwaa-job-authority-v2", "generation": 7, "scope": self.scope,
                               "execution_role_arn": EXECUTION, "audit_role_arn": AUDIT, "jobs": self.rows,
                               "spark_manifest": handoff})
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
        self.args = dict(scope=self.scope, generation=7, runtime=runtime, source_dir=SOURCE, payloads=payloads,
                         materials=materials, authority=authority, authority_sha256=digest(authority),
                         trust=trust, trust_sha256=digest(trust), pin=pin_bytes, now=self.now)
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

    def evidence(self, plan, mutate=None):
        owner = {
            "schema": "mwaa-owner-observation-v2", "generation": 7, "owner_account_id": ACCOUNT,
            "plan_sha256": digest(canonical(plan)), "objects": deepcopy(self.doc["reviewed_objects"]),
            "protections": dict(v2.PROTECTIONS), "applied_policy": deepcopy(v2.applied_policy(plan)),
            "writer_policies": deepcopy(plan["writer_identity_policies"]), "read_policy": deepcopy(plan["execution_read_policy"]),
            "checked_at": _stamp(self.now), "valid_until": self.until, "sealed": True,
        }
        if mutate:
            mutate(owner)
        release = canonical({"schema": "mwaa-release-review-v2", "scope": self.scope, "generation": 7,
                             "runtime": plan["runtime"], "plan_sha256": digest(canonical(plan)),
                             "owner_sha256": digest(canonical(owner)), "expires_at": self.until})
        return dict(release_raw=release, release_sha256=digest(release), owner_raw=canonical(owner))

    def fleet(self):
        plan = v2.publication_plan(**self.candidate)
        review = self.evidence(plan)
        state = {"paused": True, "blocked": True, "schedule": None, "catchup": False, "max_active_runs": 1,
                 "retries": 0, "active_runs": 0, "queued_runs": 0}
        row = {"release_sha256": review["release_sha256"], "generation": 7, "objects": plan["reviewed_objects"],
               "imports_ok": True, "runtime": plan["runtime"], "job_config_sha256": plan["job_config_sha256"],
               "dags": {name: dict(state) for name in ("a3_warehouse_dbt", "data_orders_quality",
                                                       "data_schema_step", "data_prepare_partition")}}
        return dict(review, workers=["worker-a", "worker-b"], previous_drained=True, rollback=False,
                    observations={name: deepcopy(row) for name in ("scheduler", "worker-a", "worker-b")})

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
                EXECUTION, AUDIT, ROLE + "fixture-quality", ROLE + "fixture-spark", ROLE + "fixture-warehouse-dbt",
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
        for index in range(15):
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
                          (1, {"statements": [sql], "checksum": digest(sql.encode())}),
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
            raw = canonical(doc)
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "Spark"):
                v2.job_config(raw, digest(raw), scope=self.scope, generation=7, execution_role=EXECUTION,
                              audit_role=AUDIT, writer_roles=self.doc["writer_roles"])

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
