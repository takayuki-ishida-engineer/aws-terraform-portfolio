"""Batch 12A N07: trusted handoff host boundary and state guard (SA03; written, not run).

Fixtures are test-local temporary roots. Production code runs unmodified: no module
global is injected, no Guard or validator is replaced by a success mock, and no
authority, approval or claim is issued here. The only stand-in is the Terraform CLI
boundary of current_state (a fake child process that never runs a binary); every other
subprocess, socket and URL opener is a forbidden boundary.

Implemented: HOF-08 (negative part: host capabilities, host location, public refusal
with host=None before any read or consume), HOF-17 (negative part only: non-null legacy
selection or dependency, duplicate lower-precedence assignment, disallowed environment;
null legacy inputs pass), HOF-18 (legacy and inventory-only root table, CI marker rc 1),
ST-01 (negative and positive readback through current_state; no serial upper bound is
asserted), ST-02 (_initialized workspace and backend metadata; the verified_backend
identity string is not constructed), ST-03 (P._safe_bytes private readback).

Held, not constructed in 12A (SA03 section 4 prerequisites unconfirmed: isolated Linux
ledger ownership, authenticated real reader, independently supplied raw upstream records
for a bound bundle): HOF-01..07, HOF-08 positive, HOF-09..16; HOF-17 positive is a
SOURCE_GAP (handoff_network references unbound names trusted_host, read_observation and
consume_authorization; its refusal is not fixed as correct here); ST-04 (sealed plan and
apply_authorized_plan), ST-05 (two-worker advisory lock), ST-06 (separate approval
stores); R.read_owner_approval (approval_unreadable) is not constructed.
Tests: NOT EXECUTED / Runtime: NOT VERIFIED / Activation: BLOCKED.
"""
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import handoff as H  # noqa: E402
import preflight as P  # noqa: E402
import run as R  # noqa: E402

LEGACY = ("api", "developer-access", "network", "platform", "registry", "serverless-api", "tfstate")
INVENTORY_ONLY = ("artifactory", "cost-guardrails", "external-services", "storage", "technology-selection",
                  "vault-config")
LINEAGE = "8d2f1c3e-5a6b-4c7d-9e8f-0a1b2c3d4e5f"
BACKEND = {"bucket": "orion-dev-s3-tfstate", "key": "orion/dev/ca-central-1/network/terraform.tfstate",
           "region": "ca-central-1", "use_lockfile": True, "encrypt": True}


class Offline(unittest.TestCase):
    def setUp(self):
        self.violations = []
        for target in ("subprocess.run", "subprocess.Popen", "subprocess.check_output",
                       "socket.create_connection", "urllib.request.urlopen"):
            patcher = mock.patch(target, side_effect=lambda *a, _t=target, **k: self.violations.append(_t))
            patcher.start()
            self.addCleanup(patcher.stop)
        self.addCleanup(lambda: self.assertEqual(self.violations, []))

    def assertRejected(self, reason, call, *args, **kwargs):
        with self.assertRaises(P.PreflightError) as caught:
            call(*args, **kwargs)
        self.assertEqual(str(caught.exception), reason)

    def temporary(self, parent=None):
        handle = tempfile.TemporaryDirectory(dir=parent)
        self.addCleanup(handle.cleanup)
        return Path(handle.name).resolve()

    def private_base(self):
        """A test directory whose ancestors are owner/root only and not group/world writable."""
        base = self.temporary(Path.home().resolve())
        base.chmod(0o700)
        return base

    @staticmethod
    def write(path, text, mode=0o600):
        path.write_text(text, encoding="utf-8")
        path.chmod(mode)
        return path


class TrustedHandoff(Offline):
    def test_hof_08(self):
        """Negative part: the host refuses shared or unsafe capabilities; the public entry refuses host=None."""
        def reader(*args, **kwargs):
            calls.append("read")

        def consumer(*args, **kwargs):
            calls.append("consume")

        calls = []
        base = self.private_base()
        fd = os.open(base, os.O_RDONLY | os.O_DIRECTORY)
        self.addCleanup(os.close, fd)
        with self.subTest(case_id="HOF-08.same_callback"):
            self.assertRejected("host_capabilities", H.TrustedHandoffHost, read_observation=reader,
                                read_approval=reader, directory_fd=fd, directory_path=str(base))
        with self.subTest(case_id="HOF-08.not_callable"):
            self.assertRejected("host_capabilities", H.TrustedHandoffHost, read_observation=reader,
                                read_approval=None, directory_fd=fd, directory_path=str(base))
        with self.subTest(case_id="HOF-08.tmp_location"):
            self.assertRejected("host_location", H.TrustedHandoffHost, read_observation=reader,
                                read_approval=consumer, directory_fd=fd, directory_path="/tmp/orion-ledger")
        with self.subTest(case_id="HOF-08.repository_location"):
            self.assertRejected("host_location", H.TrustedHandoffHost, read_observation=reader,
                                read_approval=consumer, directory_fd=fd,
                                directory_path=str(P.REPOSITORY / "scripts"))
        with self.subTest(case_id="HOF-08.public_host_none"):
            self.assertRejected("selection_materialization_blocked", H.materialize_selection_handoff,
                                root_ids=["network", "registry"],
                                expected_scope={"project": "orion", "environment": "dev", "partition": "aws",
                                                "account_id": "204860975312", "region": "ca-central-1"},
                                read_observation=reader, consume_authorization=consumer,
                                operation_id="op-hof-08", trusted_host=None)
            self.assertEqual(calls, [])

    def test_hof_17(self):
        """Negative part only. The legacy network public positive is a SOURCE_GAP and is not asserted."""
        cases = {
            "selection_null": ("network", {"terraform.tfvars": "technology_selection_reference = null\n"}, None),
            "selection_object": ("network", {"terraform.tfvars":
                                             'technology_selection_reference = {"interface_version": 1}\n'},
                                 "legacy_selection_not_authorized"),
            "selection_json": ("platform", {"terraform.tfvars.json":
                                            '{"technology_selection_reference": {"interface_version": 1}}'},
                               "legacy_selection_not_authorized"),
            "selection_duplicate": ("registry", {"terraform.tfvars": "technology_selection_reference = null\n",
                                                 "z.auto.tfvars": "technology_selection_reference = null\n"},
                                    "legacy_selection_not_authorized"),
        }
        for case, (root_name, files, expected) in cases.items():
            with self.subTest(case_id="HOF-17." + case):
                root = self.temporary()
                for name, text in files.items():
                    self.write(root / name, text, 0o644)
                before = {name: (root / name).read_bytes() for name in files}
                if expected is None:
                    self.assertIsNone(P.require_legacy_selection_absent(root_name, root, {}))
                else:
                    self.assertRejected(expected, P.require_legacy_selection_absent, root_name, root, {})
                self.assertEqual({name: (root / name).read_bytes() for name in files}, before)
        dependent = {
            "dependency_null": ('registry_key_ref = null\n', None),
            "dependency_value": ('registry_key_ref = "orion-dev-kms-registry"\n', "legacy_dependency_not_authorized"),
        }
        for case, (text, expected) in dependent.items():
            with self.subTest(case_id="HOF-17." + case):
                root = self.temporary()
                self.write(root / "terraform.tfvars", text, 0o644)
                if expected is None:
                    self.assertIsNone(P.require_legacy_dependent_absent("registry", root, {}))
                else:
                    self.assertRejected(expected, P.require_legacy_dependent_absent, "registry", root, {})
        with self.subTest(case_id="HOF-17.environment_override"):
            root = self.temporary()
            self.write(root / "terraform.tfvars", "technology_selection_reference = null\n", 0o644)
            self.assertRejected("terraform_environment_override:AWS_PROFILE", P.require_legacy_selection_absent,
                                "network", root, {"AWS_PROFILE": "operator"})

    def test_hof_18(self):
        services = self.temporary()
        for name in LEGACY:
            with self.subTest(case_id="HOF-18.legacy", root=name):
                self.assertEqual(P.root_directory(name, services), Path(services) / name)
        for name in INVENTORY_ONLY + ("kms", "data-warehouse"):
            with self.subTest(case_id="HOF-18.not_legacy", root=name):
                self.assertRejected("unknown_root:" + name, P.root_directory, name, services)
        self.assertEqual((P.LEGACY_IDS, P.INVENTORY_ONLY), (frozenset(LEGACY), frozenset(INVENTORY_ONLY)))
        with self.subTest(case_id="HOF-18.ci_marker"):
            lines = []
            confirm = mock.Mock(side_effect=AssertionError("confirm must not be called"))
            self.assertEqual(R.run("network", "plan", terraform="/nonexistent/terraform", aws="/nonexistent/aws",
                                   services=services, env={"GITHUB_ACTIONS": "true"}, confirm=confirm,
                                   out=lines.append), 1)
            self.assertEqual(lines, ["Refused (live_refused_in_ci): real AWS operations run only from the "
                                     "operator's workstation."])
            confirm.assert_not_called()
            self.assertEqual(list(services.iterdir()), [])


class FakeStateCli:
    """Terraform CLI boundary only: records argv and returns fixed stdout and exit code."""

    def __init__(self, stdout, code=0):
        self.stdout_bytes, self.code, self.calls = stdout, code, []

    def __call__(self, argv, **kwargs):
        self.calls.append((list(argv), kwargs["cwd"]))
        owner = self

        class Child:
            def __init__(self):
                self.stdout = owner.stream()

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def wait(self):
                return owner.code

            def kill(self):
                pass
        return Child()

    def stream(self):
        if isinstance(self.stdout_bytes, int):
            size = self.stdout_bytes

            class Large:
                def read(self, limit):
                    return b" " * min(limit, size)
            return Large()
        return io.BytesIO(self.stdout_bytes)


class StateGuard(Offline):
    def root(self, backend=None, workspace=None, state=None, metadata=True):
        root = self.private_base() / "network"
        root.mkdir(mode=0o700)
        if backend is not None or workspace is not None:
            data = root / ".terraform"
            data.mkdir(mode=0o700)
            if workspace is not None:
                self.write(data / "environment", workspace)
            if metadata:
                config = dict(backend) if backend else {"path": None, "workspace_dir": None}
                self.write(data / "terraform.tfstate", json.dumps(
                    {"version": 3, "backend": {"type": "s3" if backend else "local", "config": config}}))
        if state is not None:
            self.write(root / "terraform.tfstate", state)
        return root

    def pull(self, root, backend, stdout, code=0):
        cli = FakeStateCli(stdout, code)
        with mock.patch("subprocess.Popen", cli):
            result = P.current_state(root, "/opt/fake/terraform", {}, backend)
        self.assertEqual(cli.calls, [(["/opt/fake/terraform", "state", "pull"], root)])
        return result

    def state(self, **fields):
        return json.dumps(dict({"version": 4, "lineage": LINEAGE, "serial": 7}, **fields)).encode()

    def test_st_01(self):
        with self.subTest(case_id="ST-01.local_present"):
            root = self.root(state=self.state().decode())
            self.assertEqual(self.pull(root, None, self.state()), ("PRESENT", LINEAGE, 7))
        with self.subTest(case_id="ST-01.s3_present"):
            root = self.root(backend=BACKEND)
            self.assertEqual(self.pull(root, BACKEND, self.state()), ("PRESENT", LINEAGE, 7))
        with self.subTest(case_id="ST-01.local_absent"):
            self.assertEqual(self.pull(self.root(), None, b""), ("ABSENT", None, None))
        failures = {
            "s3_empty": (lambda: self.root(backend=BACKEND), BACKEND, b"", 0),
            "local_existing_empty": (lambda: self.root(state=self.state().decode()), None, b"", 0),
            "nonzero_exit": (self.root, None, self.state(), 1),
            "duplicate_field": (self.root, None, b'{"lineage":"' + LINEAGE.encode() + b'","serial":7,"serial":8}', 0),
            "bool_serial": (self.root, None, self.state(serial=True), 0),
            "negative_serial": (self.root, None, self.state(serial=-1), 0),
            "float_serial": (self.root, None, b'{"lineage":"' + LINEAGE.encode() + b'","serial":7.5}', 0),
            "zero_lineage": (self.root, None, self.state(lineage="00000000-0000-0000-0000-000000000000"), 0),
            "noncanonical_lineage": (self.root, None, self.state(lineage=LINEAGE.upper()), 0),
            "oversized": (self.root, None, (64 << 20) + 1, 0),
        }
        for case, (make, backend, stdout, code) in failures.items():
            with self.subTest(case_id="ST-01." + case):
                root = make()
                self.assertRejected("state_readback_failed", self.pull, root, backend, stdout, code)

    def test_st_02(self):
        with self.subTest(case_id="ST-02.local_default"):
            root = self.root(workspace="default\n", backend={})
            result = P._initialized(root, None)
            self.assertEqual(len(result), 5)
            self.assertIsNotNone(result[1])
            self.assertIsNotNone(result[2])
            self.assertIsNone(result[4])
        with self.subTest(case_id="ST-02.s3_metadata"):
            root = self.root(backend=BACKEND, workspace="default")
            self.assertIsNotNone(P._initialized(root, BACKEND)[2])
        with self.subTest(case_id="ST-02.s3_key_changed"):
            root = self.root(backend=dict(BACKEND, key="orion/dev/ca-central-1/platform/terraform.tfstate"))
            self.assertRejected("backend_metadata_mismatch", P._initialized, root, BACKEND)
        with self.subTest(case_id="ST-02.s3_type_changed"):
            root = self.root(backend=dict(BACKEND, encrypt="true"))
            self.assertRejected("backend_metadata_mismatch", P._initialized, root, BACKEND)
        with self.subTest(case_id="ST-02.nondefault_workspace"):
            root = self.root(backend=BACKEND, workspace="staging")
            self.assertRejected("nondefault_workspace", P._initialized, root, BACKEND)
        with self.subTest(case_id="ST-02.metadata_missing"):
            root = self.root(workspace="default", metadata=False)
            self.assertRejected("backend_metadata_missing", P._initialized, root, BACKEND)
        with self.subTest(case_id="ST-02.unreviewed_override"):
            root = self.root(backend=dict(BACKEND, profile="operator"))
            self.assertRejected("backend_override", P._initialized, root, BACKEND)

    def test_st_03(self):
        base = self.private_base()
        approval = self.write(base / "approval.json", '{"approval_id":"AP-ST-03"}')
        with self.subTest(case_id="ST-03.private_positive"):
            raw, identity = P._safe_bytes(approval, 4096, private=True)
            self.assertEqual(raw, b'{"approval_id":"AP-ST-03"}')
            self.assertEqual(identity[2], len(raw))
        with self.subTest(case_id="ST-03.mode_0644"):
            other = self.write(base / "wide.json", "{}", 0o644)
            self.assertRejected("unsafe_readback", P._safe_bytes, other, 4096, private=True)
            self.assertEqual(P._safe_bytes(other, 4096)[0], b"{}")
        with self.subTest(case_id="ST-03.symlink"):
            link = base / "link.json"
            link.symlink_to(approval)
            self.assertRejected("unsafe_readback", P._safe_bytes, link, 4096, private=True)
        with self.subTest(case_id="ST-03.hardlink"):
            linked = self.write(base / "hard.json", "{}")
            os.link(linked, base / "hard-2.json")
            self.assertRejected("unsafe_readback", P._safe_bytes, linked, 4096, private=True)
        with self.subTest(case_id="ST-03.oversized"):
            self.assertRejected("unsafe_readback", P._safe_bytes, approval, 8, private=True)
        with self.subTest(case_id="ST-03.duplicate_key"):
            duplicate = self.write(base / "duplicate.json", '{"a":1,"a":2}')
            raw, _ = P._safe_bytes(duplicate, 4096, private=True)
            self.assertRejected("private_json", P._private_json, raw)
        with self.subTest(case_id="ST-03.missing"):
            self.assertRejected("missing_private_file", P._safe_bytes, base / "absent.json", 4096, private=True)
            self.assertEqual(P._safe_bytes(base / "absent.json", 4096), (None, None))
        with self.subTest(case_id="ST-03.unsafe_parent"):
            parent = base / "shared"
            parent.mkdir()
            self.write(parent / "approval.json", "{}")
            parent.chmod(0o777)
            self.addCleanup(parent.chmod, 0o700)
            self.assertRejected("unsafe_directory", P._safe_bytes, parent / "approval.json", 4096, private=True)


if __name__ == "__main__":
    unittest.main()
