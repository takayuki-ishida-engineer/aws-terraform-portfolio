"""Offline tests of the profile rules: the eight reviewed profiles, one refusal per rule, and strict never below baseline."""
import copy
from pathlib import Path
import unittest

import profile_rules as subject

DATA = subject.load(Path(__file__).resolve().parents[2])
PROFILES = {row["profile_id"]: row for row in DATA["profiles"]["profiles"]}
PENDING = {"R1": ["PV-13"], "R2": ["PV-06", "PV-13"], "R3": ["PV-06", "PV-13"], "R4": ["PV-13"], "R5": ["PV-06"], "R6": ["PV-06"],
           "minimal": [], "serverless-only": []}


def changed(name, flags=None, capabilities=None, **fields):
    profile = copy.deepcopy(PROFILES[name])
    profile["flags"].update(flags or {})
    profile["capabilities"].update(capabilities or {})
    profile.update(fields)
    return profile


class ProfileRuleTests(unittest.TestCase):
    def failed(self, profile):
        return {name for name, state in subject.findings(profile, DATA).items() if state == "FAILED"}

    def test_reviewed_profiles_fail_no_rule_and_name_what_is_open(self):
        for name, waiting in PENDING.items():
            with self.subTest(name):
                found = subject.findings(PROFILES[name], DATA)
                self.assertEqual(sorted(found), waiting)
                self.assertEqual(set(found.values()), {"OPEN"} if waiting else set())

    def test_each_rule_refuses_its_own_violation(self):
        no_platform = [root for root in PROFILES["R3"]["roots_selected"] if root != "platform"]
        cases = {
            "PV-01": changed("R3", {"security.macie": False}),
            "PV-02": changed("R3", {"security.exposure_findings_automation": True}),
            "PV-03": changed("R3", {"edge.cloudfront": False}),
            "PV-04": changed("R3", {"edge.origin_mtls": False}),
            "PV-05": changed("R3", capabilities={"pki": False}),
            "PV-06": changed("R1", {"observability.profile": "datadog"}),
            "PV-07": changed("R3", {"k8s.vpc_cni_network_policy": True}),
            "PV-08": changed("R3", {"database.engine": "rds"}),
            "PV-09": changed("R3", roots_selected=no_platform),
            "PV-10": changed("minimal", {"api.v7_backend": "lambda"}),
            "PV-11": changed("R3", {"backup.vault_lock_mode": "compliance"}),
            "PV-12": changed("R1", {"backup.air_gapped_vault": True}),
            "PV-13": changed("R3", {"observability.investigations": True}),
            "PV-14": changed("R3", {"data.opensearch": True}),
            "PV-15": changed("R3", capabilities={"edge": False}),
            "PV-16": changed("minimal", roots_selected=["platform"]),
            "PV-17": changed("R3", {"ebs_csi_persistence": True}),
        }
        self.assertEqual(len(cases), len(DATA["profiles"]["validity_rules"]))
        for rule, profile in cases.items():
            with self.subTest(rule):
                self.assertIn(rule, self.failed(profile))

    def test_only_account_features_may_exist_before(self):
        for name, profile in PROFILES.items():
            with self.subTest(name):
                self.assertEqual(subject.mode_findings(profile, DATA["ownership"]), {})
        modes = dict(PROFILES["R3"]["root_modes"])
        for root, mode, refused in (("kms", "existing", False), ("security-baseline", "existing", False), ("platform", "existing", True), ("backup", "existing", True),
                                    ("network", "disabled", True)):
            with self.subTest(root + mode):
                self.assertEqual(root in subject.mode_findings(changed("R3", root_modes=modes | {root: mode}), DATA["ownership"]), refused)

    def test_an_approval_opens_only_its_own_rule(self):
        profile = changed("R3", {"backup.vault_lock_mode": "compliance", "ebs_csi_persistence": True}, owner_approvals={"D-13": "AP-SAMPLE"})
        self.assertEqual(self.failed(profile), {"PV-17"})

    def test_effective_flags_keep_the_wish_and_turn_the_rest_off(self):
        flags = subject.effective(PROFILES["R1"], DATA)
        self.assertEqual(flags["observability.investigations"], {"desired": True, "effective": False, "state": "BLOCKED"})
        self.assertEqual(flags["security.macie"], {"desired": False, "effective": False, "state": "DISABLED"})
        self.assertEqual(flags["security.securityhub_unified"]["state"], "SELECTED")
        refused = subject.effective(changed("R3", {"ebs_csi_persistence": True}), DATA)["ebs_csi_persistence"]
        self.assertEqual(refused, {"desired": True, "effective": False, "state": "BLOCKED"})
        self.assertEqual(flags["observability.profile"], {"desired": "aws_native", "effective": "aws_native", "state": "SELECTED"})
        self.assertEqual(flags["backup.vault_lock_mode"], {"desired": "governance", "effective": "governance", "state": "SELECTED"})
        self.assertEqual(subject.effective(PROFILES["R3"], DATA)["observability.profile"], {"desired": "datadog", "effective": False, "state": "BLOCKED"})
        lock = {"backup.vault_lock_mode": "compliance"}
        self.assertEqual(subject.effective(changed("R3", lock), DATA)["backup.vault_lock_mode"], {"desired": "compliance", "effective": False, "state": "BLOCKED"})
        approved = subject.effective(changed("R3", lock, owner_approvals={"D-13": "AP-SAMPLE"}), DATA)["backup.vault_lock_mode"]
        self.assertEqual(approved, {"desired": "compliance", "effective": "compliance", "state": "SELECTED"})

    def test_strict_is_never_weaker_than_baseline(self):
        for name in ("R2", "R3", "R5", "R6"):
            self.assertEqual(subject.weaker(PROFILES["R1"], PROFILES[name]), [])
        weak = changed("R3", {"security.securityhub_unified": False, "kms_mode": "aws_managed"})
        self.assertEqual(subject.weaker(changed("R1", {"kms_mode": "customer_managed"}), weak), ["kms_mode", "security.securityhub_unified"])

    def test_a_populated_database_keeps_its_engine(self):
        self.assertTrue(subject.engine_change(PROFILES["R1"], PROFILES["R3"], populated=False))
        self.assertFalse(subject.engine_change(PROFILES["R1"], PROFILES["R3"], populated=True))

    def test_account_form_and_quotas_block_until_confirmed(self):
        limits = copy.deepcopy(DATA["limits"])
        self.assertEqual(set(subject.account_findings(PROFILES["R3"], limits).values()), {"OPEN"})
        limits["account_form"] = "organization"
        for quota in limits["quotas"]:
            quota["confirmed"] = quota["needed"]
        self.assertEqual(subject.account_findings(PROFILES["R3"], limits), {})
        limits["quotas"][0]["confirmed"] -= 1
        self.assertEqual(set(subject.account_findings(PROFILES["R3"], limits).values()), {"FAILED"})
        limits["account_form"] = "standalone"
        self.assertEqual(len(subject.account_findings(PROFILES["R3"], limits)), 1 + len(limits["organization_only"]))


if __name__ == "__main__":
    unittest.main()
