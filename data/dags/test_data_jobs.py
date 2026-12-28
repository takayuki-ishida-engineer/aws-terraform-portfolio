"""Workflow construction, the blocked state and the Pod of dbt. No Airflow, Kubernetes or AWS runtime is loaded."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from types import ModuleType
import unittest
from unittest.mock import patch

import data_jobs
import warehouse_dbt

ROLE = "arn:aws:iam::000000000000:role/project-prod-role-glue-data-quality"
QUALITY = {"kind": "quality", "name": "orders_quality", "minutes": 30, "blocked": True,
           "input": {"database": "project_prod_raw", "table": "orders", "partition": "dt='2026-01-01'", "ruleset": "orders", "ruleset_sha256": "0" * 64, "role_arn": ROLE, "dbt_tables": ["project_prod_mart.facts"], "required_rules": ["a", "b"]}}


class Dag:
    seen = []

    def __init__(self, **options):
        self.options = options
        Dag.seen.append(options)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


def airflow(tasks):
    sdk = ModuleType("airflow.sdk")
    sdk.DAG = Dag
    sdk.task = lambda **options: lambda function: tasks.append((options, function)) or (lambda: None)
    return patch.dict(sys.modules, {"airflow": ModuleType("airflow"), "airflow.sdk": sdk})


class JobTests(unittest.TestCase):
    def test_nothing_is_registered_without_a_reviewed_file(self):
        self.assertEqual(data_jobs.load("/nonexistent", {}), [])
        self.assertEqual([name for name in vars(data_jobs) if name.startswith("data_") and name != "data_operations"], [])

    def test_file_and_digest_belong_together(self):
        with tempfile.TemporaryDirectory() as folder:
            raw = json.dumps([QUALITY]).encode()
            Path(folder, "data_jobs.json").write_bytes(raw)
            self.assertEqual(data_jobs.load(folder, {"DATA_JOBS_SHA256": hashlib.sha256(raw).hexdigest()}), [QUALITY])
            with self.assertRaisesRegex(ValueError, "digest"):
                data_jobs.load(folder, {"DATA_JOBS_SHA256": "0" * 64})

    def test_workflow_is_paused_single_and_without_retry(self):
        tasks = []
        with airflow(tasks):
            data_jobs.build(QUALITY)
        options = Dag.seen[-1]
        self.assertEqual((options["schedule"], options["catchup"], options["is_paused_upon_creation"], options["max_active_runs"]), (None, False, True, 1))
        self.assertEqual(tasks[0][0]["retries"], 0)
        with self.assertRaisesRegex(RuntimeError, "not activated"):
            tasks[0][1](run_id="manual")

    def test_wrong_rows_are_refused_before_airflow_is_loaded(self):
        for change in ({"kind": "shell"}, {"name": "x"}, {"minutes": 0}, {"input": {**QUALITY["input"], "partition": "1=1 OR true"}}, {"input": {**QUALITY["input"], "role_arn": "other"}}, {"extra": 1}):
            with self.subTest(change=change), patch.dict(sys.modules, {"airflow": None, "airflow.sdk": None}), self.assertRaises(ValueError):
                data_jobs.build({**QUALITY, **change})

    def test_quality_inventory_and_migration_array_boundaries(self):
        for names in ([], ["dup", "dup"], [""]):
            with self.assertRaises(ValueError):
                data_jobs.check({**QUALITY, "input": {**QUALITY["input"], "required_rules": names}})
        statements = ["SELECT 1\n", "SELECT 2"]
        job = {"kind": "migration", "name": "migration_step", "minutes": 1, "blocked": True,
               "input": {"database": "db", "workgroup": "fixture", "version": "one", "statements": statements,
                         "checksum": data_jobs.data_operations.migration_checksum(statements)}}
        self.assertEqual(data_jobs.check(job), job)
        job["input"]["statements"] = ["SELECT 1", "\nSELECT 2"]
        with self.assertRaisesRegex(ValueError, "statements"):
            data_jobs.check(job)

    def test_released_job_reaches_its_function(self):
        with patch.object(data_jobs.data_operations, "data_quality", return_value={"rules": 1}) as function:
            self.assertEqual(data_jobs.run({**QUALITY, "blocked": False}, "run-1", client=object()), {"rules": 1})
        self.assertEqual((function.call_args.kwargs["run_key"], function.call_args.kwargs["timeout_seconds"], function.call_args.kwargs["dbt_tables"]), ("run-1", 1800, {"project_prod_mart.facts"}))


class DbtPodTests(unittest.TestCase):
    def test_pod_fits_the_restricted_namespace_and_its_network_policy(self):
        seen = {}
        pod = ModuleType("airflow.providers.cncf.kubernetes.operators.pod")
        pod.KubernetesPodOperator = lambda **options: seen.update(options)
        reference = {"namespace": "project-data", "service_account": "project-dbt", "image_digest": "sha256:" + "0" * 64, "role_arn": "arn:aws:iam::000000000000:role/project-prod-role-dbt"}
        with airflow([]), patch.dict(sys.modules, {pod.__name__: pod}):
            warehouse_dbt.build_warehouse_dbt_dag(reference, image_repository="000000000000.dkr.ecr.ca-central-1.amazonaws.com/project/dbt", kubernetes_conn_id="cluster", account_id="000000000000",
                                                  region="ca-central-1", timeout_seconds=300)
        self.assertEqual(seen["labels"], {"app.kubernetes.io/name": "dbt"})
        self.assertTrue(seen["security_context"]["runAsNonRoot"] and seen["security_context"]["seccompProfile"]["type"] == "RuntimeDefault")
        container = seen["container_security_context"]
        self.assertEqual((container["allowPrivilegeEscalation"], container["readOnlyRootFilesystem"], container["capabilities"]), (False, True, {"drop": ["ALL"]}))
        self.assertIs(seen["automount_service_account_token"], False)
        self.assertEqual(seen["env_vars"]["DBT_TARGET_PATH"], "/tmp/target")


if __name__ == "__main__":
    unittest.main()
