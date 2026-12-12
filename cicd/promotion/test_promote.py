"""Offline tests for promote.py (pre-implementation pass 7 and 8: written, not run)."""
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import promote  # noqa: E402

DIGEST = "sha256:" + "a" * 64
DEV = "000000000000.dkr.ecr.ca-central-1.amazonaws.com/demo-dev-ecr-synthetic-app@" + DIGEST
STG = "111111111111.dkr.ecr.ca-central-1.amazonaws.com/demo-stg-ecr-synthetic-app@" + DIGEST
IDENTITY = "https://github.com/owner/repo/.github/workflows/image-supply-chain.yml@refs/heads/main"


class Promote(unittest.TestCase):
    def test_dev_to_stg_keeps_digest(self):
        result = promote.plan(DEV, "stg", "111111111111", "demo", IDENTITY)
        self.assertEqual(result["target"], STG)
        self.assertEqual(result["digest"], DIGEST)
        self.assertEqual([s[1] for s in result["steps"]],
                         ["verify", "verify-attestation", "copy", "verify", "verify-attestation"])

    def test_stg_to_prod(self):
        result = promote.plan(STG, "prod", "222222222222", "demo", IDENTITY)
        self.assertTrue(result["target"].startswith("222222222222.dkr.ecr.ca-central-1.amazonaws.com/demo-prod-ecr-synthetic-app@"))

    def test_refusals(self):
        cases = [
            (DEV, "prod", "222222222222", "demo", IDENTITY),            # skips STG
            (STG, "stg", "111111111111", "demo", IDENTITY),             # same environment
            (DEV.replace("@" + DIGEST, ":latest"), "stg", "111111111111", "demo", IDENTITY),  # tag
            (DEV, "stg", "111111111111", "other", IDENTITY),            # other project
            (DEV, "stg", "11111111111", "demo", IDENTITY),              # bad account
            (DEV, "stg", "111111111111", "demo", IDENTITY.replace("refs/heads/main", "*")),  # wildcard identity
            (DEV, "dev", "000000000000", "demo", IDENTITY),             # not a promotion target
        ]
        for case in cases:
            with self.subTest(case=case):
                with self.assertRaises(promote.PromotionError):
                    promote.plan(*case)

    def test_execute_stops_on_failed_verification(self):
        result = promote.plan(DEV, "stg", "111111111111", "demo", IDENTITY)
        calls = []

        class Done:
            def __init__(self, code):
                self.returncode = code

        def run(step, check):
            calls.append(step[1])
            return Done(1 if step[1] == "verify" else 0)

        with self.assertRaises(promote.PromotionError):
            promote.execute(result, run)
        self.assertEqual(calls, ["verify"])  # nothing copied after a failed source verification


ART_DEV = "artifacts.example.invalid/demo-dev-docker-local/synthetic-app@" + DIGEST


class PromoteArtifactory(unittest.TestCase):
    """Pass 8: Artifactory references (written, not run)."""

    def test_dev_to_stg_same_host(self):
        result = promote.plan(ART_DEV, "stg", "", "demo", IDENTITY)
        self.assertEqual(result["registry"], "artifactory")
        self.assertEqual(result["target"], "artifacts.example.invalid/demo-stg-docker-local/synthetic-app@" + DIGEST)
        self.assertEqual([s[1] for s in result["steps"]],
                         ["verify", "verify-attestation", "copy", "verify", "verify-attestation"])

    def test_ecr_result_names_registry(self):
        self.assertEqual(promote.plan(DEV, "stg", "111111111111", "demo", IDENTITY)["registry"], "ecr")

    def test_refusals(self):
        stg = ART_DEV.replace("-dev-", "-stg-")
        cases = [
            (ART_DEV, "prod", "", "demo", IDENTITY),                      # skips STG
            (stg, "stg", "", "demo", IDENTITY),                           # same environment
            (ART_DEV.replace("@" + DIGEST, ":1.0.0"), "stg", "", "demo", IDENTITY),  # tag
            (ART_DEV, "stg", "", "other", IDENTITY),                      # other project
            (ART_DEV.replace("docker-local", "docker-remote"), "stg", "", "demo", IDENTITY),  # not the local repository
        ]
        for case in cases:
            with self.subTest(case=case):
                with self.assertRaises(promote.PromotionError):
                    promote.plan(*case)


if __name__ == "__main__":
    unittest.main()
