from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import unittest

from identity_center_prerequisite import INSTANCE_FIELDS, POLICY, verify_access_prerequisite


class IdentityCenterPrerequisite(unittest.TestCase):
    def setUp(self):
        self.scope = {"project": "fixture", "environment": "dev", "partition": "aws",
                      "account_id": "000000000000", "region": "ca-central-1"}
        self.targets = frozenset({"000000000000", "000000000001"})
        instance = dict(instance_type="ORGANIZATION", instance_arn="arn:aws:sso:::instance/ssoins-1234567890abcdef",
                        instance_region="us-east-1", instance_owner_account_id="000000000099",
                        identity_store_id="d-1234567890")
        refs = [dict(account_id=account, name=POLICY[0], path=POLICY[1], policy_sha256="a"*64)
                for account in sorted(self.targets)]
        self.candidate = dict(instance, scope=self.scope, instance_mode="existing", argo_enabled=False,
                              permission_set_required=True, multi_account_permissions_enabled=True,
                              identity_mapping_refs=[], support_evidence_ref="EV-FIXTURE",
                              permission_set_policy_refs=refs)
        self.evidence = dict(scope=self.scope, instance=instance, capabilities={"permission_sets": True,
                             "multi_account": True, "argo": False}, support_evidence_ref="EV-FIXTURE", support_status="VERIFIED",
                             policy_refs=[dict(row, present=True) for row in refs])

    def verify(self, *, candidate=None, evidence=None, pin=None):
        raw = json.dumps(self.evidence if evidence is None else evidence).encode()
        return verify_access_prerequisite(self.candidate if candidate is None else candidate, raw,
                                          approved_scope=self.scope, approved_targets=self.targets,
                                          readback_sha256=pin or sha256(raw).hexdigest())

    def test_IX_01_SC_02_SC_03_AUD45_organization_and_account_readback(self):
        self.assertEqual(self.verify(), {"status": "VERIFIED_OFFLINE", "instance_type": "ORGANIZATION",
                                        "policy_accounts": 2, "execution_authorized": False})
        account = self.candidate | {"instance_type": "ACCOUNT", "instance_owner_account_id": self.scope["account_id"],
                                    "permission_set_required": False,
                                    "multi_account_permissions_enabled": False, "permission_set_policy_refs": []}
        account_readback = self.evidence | {"instance": {key: account[key] for key in INSTANCE_FIELDS}, "policy_refs": [],
                                            "capabilities": {"permission_sets": False, "multi_account": False, "argo": False}}
        self.assertEqual(self.verify(candidate=account, evidence=account_readback)["instance_type"], "ACCOUNT")
        root = Path(__file__).resolve().parents[4]
        source = root / "infra/modules"
        for relative in ("iam_access/attachments.tf", "iam_account_policies/policies.tf"):
            with self.subTest(relative=relative):
                text = (source / relative).read_text()
                self.assertIn(json.dumps(POLICY[0]), text)
                self.assertIn(json.dumps(POLICY[1]), text)

    def test_IX_01_SC_02_SC_03_AUD45_unsupported_instance_and_policy_mismatch(self):
        unsupported = self.candidate | {"instance_type": "ACCOUNT", "instance_owner_account_id": self.scope["account_id"]}
        unsupported_readback = self.evidence | {"instance": {key: unsupported[key] for key in INSTANCE_FIELDS}}
        for candidate, evidence, pin, reason in (
            (unsupported, unsupported_readback, None, "unsupported-instance"),
            (self.candidate, self.evidence | {"capabilities": dict(self.evidence["capabilities"], permission_sets=False)},
             None, "unsupported-instance"),
            (self.candidate | {"instance_region": "ca-central-1"}, self.evidence, None, "instance-identity"),
            (self.candidate, self.evidence, "b"*64, "digest"),
            (self.candidate, self.evidence | {"support_status": "PENDING"}, None, "support-evidence"),
            (unsupported | {"instance_owner_account_id": "000000000002"},
             unsupported_readback | {"instance": unsupported_readback["instance"] | {"instance_owner_account_id": "000000000002"}},
             None, "account-instance-owner"),
        ):
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                self.verify(candidate=candidate, evidence=evidence, pin=pin)
        for key, value in (("name", "other"), ("path", "/wrong/"), ("policy_sha256", "b"*64), ("present", False)):
            changed = deepcopy(self.evidence)
            changed["policy_refs"][0][key] = value
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "policy-"):
                self.verify(evidence=changed)
        with self.assertRaisesRegex(ValueError, "policy-readback"):
            self.verify(evidence=self.evidence | {"policy_refs": self.evidence["policy_refs"][:1]})
