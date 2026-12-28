"""The committed profiles, their forbidden combinations and values that must stay placeholders."""
import copy
import json
import unittest

import cluster_profile as profile

# Files that name a Region on purpose: a recorded AWS source or an example, never a value that is applied.


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.data = profile.load()

    def refused(self, reason, environment="prod", **change):
        data = copy.deepcopy(self.data)
        for key, value in change.items():
            data["environments"][environment][key] = value
        with self.assertRaisesRegex(profile.ProfileError, reason):
            profile.check(data)

    def test_committed_profiles(self):
        row = profile.settings("project", "prod", "000000000000")
        self.assertEqual((row["security_profile"], row["cluster_kms_key_required"], row["install_policy_controller"], row["network_policy"]), ("strict", True, True, "none"))
        self.assertEqual(row["open_goals"], ["network_policy"])
        self.assertEqual(profile.settings("project", "dev", "000000000000")["open_goals"], [])

    def test_forbidden_combinations(self):
        self.refused("strict", signature_verification=False)
        self.refused("strict", secrets_key="aws_owned")
        self.refused("strict", network_policy={"desired": "none", "effective": "none", "contract": "np1-v5"})
        self.refused("contract_not_effective", network_policy={"desired": "standard", "effective": "standard", "contract": "np2b-v6"})
        self.refused("effective_differs", network_policy={"desired": "standard", "effective": "standard", "contract": "np1-v5"})
        self.refused("fields", environment="dev", extra=True)

    def test_scope_is_typed(self):
        for project, environment, account in (("Project", "prod", "000000000000"), ("project", "test", "000000000000"), ("project", "prod", "1")):
            with self.subTest(project=project, environment=environment, account=account), self.assertRaises(profile.ProfileError):
                profile.settings(project, environment, account)

    def test_no_account_id_in_shared_manifests(self):
        self.assertEqual([row for row in profile.scan() if ": account " in row], [])
        self.assertEqual(profile.hardcoded("x.yaml", "image: 123456789012.dkr.ecr.ca-central-1.amazonaws.com/x"), ["x.yaml: account 123456789012", "x.yaml: region"])
        self.assertEqual(profile.hardcoded("x.yaml", "# read in ca-central-1\nimage: ${registry}/x"), [])

    def test_contracts_are_separate(self):
        contracts = self.data["runtime_contracts"]
        self.assertEqual([name for name, row in contracts.items() if row["status"] == "EFFECTIVE"], ["np1-v5"])
        self.assertEqual(len({row["files"] for row in contracts.values()}), len(contracts))
        for row in contracts.values():
            json.loads((profile.ROOT / row["files"]).read_text(encoding="utf-8"))

    def test_unsigned_namespaces_have_a_reason_and_are_no_workload_namespace(self):
        access = json.loads((profile.ROOT / "infra/catalog/cluster-access.json").read_text(encoding="utf-8"))
        self.assertTrue(all(len(reason) > 10 for reason in self.data["unsigned_namespaces"].values()))
        self.assertEqual(set(self.data["unsigned_namespaces"]) & set(access["workload_namespaces"]), set())


if __name__ == "__main__":
    unittest.main()
