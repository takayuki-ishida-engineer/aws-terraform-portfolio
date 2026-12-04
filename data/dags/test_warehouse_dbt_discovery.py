from dataclasses import asdict
import hashlib
import json
import subprocess
from types import SimpleNamespace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import test_warehouse_dbt
from warehouse_dbt_deployment import _stamp
from warehouse_dbt_discovery import MWAA_DAG_DIRECTORY, discover, discover_startup
from warehouse_dbt import _register_startup_candidate
from render_mwaa_startup import render
from mwaa_delivery_policy import RUNTIME_FILES, publication_plan


class Discovery(unittest.TestCase):
    def setUp(self):
        fixture = test_warehouse_dbt.WarehouseDbtDeployment()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        temp = self.enterContext(TemporaryDirectory())
        self.delivery = Path(temp, "delivery")
        self.trust = Path(temp, "trust")
        self.delivery.mkdir(mode=0o700)
        self.trust.mkdir(mode=0o700)
        raw = fixture.package()
        self.package = self.delivery / "warehouse-dbt.package.json"
        self.package.write_bytes(raw)
        pin = asdict(fixture.pin(raw))
        pin["expires_at"] = _stamp(pin["expires_at"])
        self.pin = self.trust / "warehouse-dbt.active.json"
        self.pin_document = dict(pin, schema="warehouse-dbt-active-pin-v1")
        self.pin.write_text(json.dumps(self.pin_document))
        self.pin.chmod(0o600)
        self.now = fixture.now

    def discover(self):
        return discover(delivery_root=self.delivery, trust_root=self.trust, now=self.now)

    def test_discovery_never_activates_or_imports_airflow(self):
        with patch.dict("sys.modules", {"airflow": None, "airflow.sdk": None}):
            result = self.discover()
        self.assertEqual(result["activation"], "BLOCKED")
        self.assertEqual(result["dag_id"], "a3_warehouse_dbt")
        self.assertEqual(result["generation"], 7)

        pin = hashlib.sha256(self.pin.read_bytes()).hexdigest()
        source_dir = Path(__file__).resolve().parent
        scope = self.pin_document["scope"]
        account = scope["account_id"]
        manifest = {
            "schema": "warehouse-dbt-delivery-v1",
            "bucket_arn": "arn:aws:s3:::fixture-e072-objects",
            "dag_prefix": "release/dags",
            "startup_key": "trust/warehouse-startup.sh",
            "runtime_directory": MWAA_DAG_DIRECTORY,
            "writers": {name: f"arn:aws:iam::{account}:role/{name}" for name in ("Package", "Code", "Trust")},
            "code_sha256": {name: hashlib.sha256((source_dir / name).read_bytes()).hexdigest()
                            for name in RUNTIME_FILES},
        }
        raw = json.dumps(manifest).encode()
        digest = hashlib.sha256(raw).hexdigest()
        delivery = publication_plan(raw, digest, scope=scope, source_dir=source_dir)
        self.assertEqual(delivery["package_s3_key"], "release/dags/warehouse-dbt.package.json")
        self.assertEqual(delivery["package_local_path"], f"{MWAA_DAG_DIRECTORY}/warehouse-dbt.package.json")
        denies = {row["Sid"]: row for row in delivery["bucket_policy"]["Statement"]}
        self.assertEqual(denies["RejectPackageWritesOutsideExactObjects"]["NotResource"],
                         ["arn:aws:s3:::fixture-e072-objects/release/dags/warehouse-dbt.package.json"])
        package_role = manifest["writers"]["Package"]
        allowed, outside, other_actions = delivery["writer_identity_policies"][package_role]["Statement"]
        self.assertEqual(allowed["Resource"], delivery["destinations"]["Package"])
        self.assertEqual(outside["NotResource"], allowed["Resource"])
        self.assertEqual(other_actions["NotAction"], "s3:PutObject")
        self.assertEqual(other_actions["Resource"], "*")
        self.assertEqual(len(delivery["destinations"]["Code"]), 3)
        self.assertNotEqual(delivery["destinations"]["Trust"], delivery["destinations"]["Package"])
        for changed, error in (
            (manifest | {"writers": manifest["writers"] | {"Package": manifest["writers"]["Code"]}}, "independent"),
            (manifest | {"startup_key": "release/dags/candidate.sh"}, "separated"),
            (manifest | {"runtime_directory": str(self.delivery)}, "separated"),
            (manifest | {"code_sha256": manifest["code_sha256"] | {"warehouse_dbt_discovery.py": "0" * 64}},
             "unreviewed executable source"),
        ):
            other = json.dumps(changed).encode()
            with self.assertRaisesRegex(ValueError, error):
                publication_plan(other, hashlib.sha256(other).hexdigest(), scope=scope, source_dir=source_dir)
        script = render(self.pin.read_bytes(), pin, raw, digest)
        subprocess.run(["bash", "-n"], input=script, text=True, check=True)
        self.assertIn(f"V17_WAREHOUSE_PIN_SHA256='{pin}'", script)
        self.assertIn(f"V17_WAREHOUSE_DELIVERY_ROOT='{MWAA_DAG_DIRECTORY}'", script)
        with self.assertRaisesRegex(ValueError, "approval"):
            render(self.pin.read_bytes(), "0" * 64, raw, digest)

        environment = {
            "V17_WAREHOUSE_PIN_SHA256": pin,
            "V17_WAREHOUSE_TRUST_ROOT": str(self.trust),
            "V17_WAREHOUSE_DELIVERY_ROOT": str(self.delivery),
        }
        self.assertIsNone(_register_startup_candidate({}, self.now))
        with self.assertRaisesRegex(ValueError, "requires-mwaa-dag-directory"):
            discover_startup(environment, self.now)
        operators = []
        class StubPod:
            def __init__(self, **options):
                operators.append(self)
        class StubDag:
            def __init__(self, **options):
                self.options = options
            def __enter__(self):
                return self
            def __exit__(self, *_):
                return False
        with patch("warehouse_dbt_discovery.MWAA_DAG_DIRECTORY", str(self.delivery)), patch.dict("sys.modules", {
            "airflow.sdk": SimpleNamespace(DAG=StubDag),
            "airflow.providers.cncf.kubernetes.operators.pod": SimpleNamespace(KubernetesPodOperator=StubPod),
        }):
            dag = _register_startup_candidate(environment, self.now)
        self.assertIsNone(dag.options["schedule"])
        for method in (operators[0].execute, operators[0].execute_complete, operators[0].resume_execution):
            with self.assertRaisesRegex(RuntimeError, "Stage 4"):
                method({})

    def test_reject_partial_self_supplied_and_replaced_inputs(self):
        with self.assertRaisesRegex(ValueError, "independent"):
            discover(delivery_root=self.delivery, trust_root=self.delivery, now=self.now)
        self.package.write_bytes(self.package.read_bytes()[:-1])
        with self.assertRaisesRegex(ValueError, "digest-mismatch"):
            self.discover()
        self.pin.chmod(0o622)
        with self.assertRaisesRegex(ValueError, "pin-permissions"):
            self.discover()
