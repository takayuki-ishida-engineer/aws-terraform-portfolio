"""Every role of the reusable modules has a permissions boundary argument, and every PROD root passes it.

The threat response can only contain a role with a project boundary, so a role without one is listed here with its reason
and with the way a person contains it. The check reads the Source text. It is no proof of an attached boundary.
"""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[2]
MODULES = ROOT / "infra/modules"
PROD = ROOT / "infra/services/prod/ca-central-1"
EXCEPTIONS = {
    "karpenter_controller/controller": "Manages instance profiles, which every boundary denies. Its own policy is limited by cluster tags. People stop it by scaling the controller to zero.",
    "eks_platform/cluster": "Used by the EKS control plane only. Its policy has two read and tag statements.",
    "backup_protection/backup": "AWS Backup copies the ownership tags and expires recovery points, which the boundary denies.",
    "backup_protection/search_snapshot": "Assumed by OpenSearch Service only, with one repository bucket.",
    "newrelic_metric_stream/metric_stream": "Assumed by CloudWatch metric streams only, with one delivery stream.",
}
ROLE = re.compile(r'^resource "aws_iam_role" "([^"]+)" \{\n(.*?)^\}', re.S | re.M)
CALL = re.compile(r'^module "([^"]+)" \{\n(.*?)^\}', re.S | re.M)
WITHOUT_CEILING = {"external-services"}  # vendor roles: trust with external ID, read only, decided with the selected vendor


def roles():
    for path in sorted(MODULES.glob("*/*.tf")):
        for name, body in ROLE.findall(path.read_text(encoding="utf-8")):
            yield path.parent.name + "/" + name, body


def bounded_modules():
    return {path.parent.name for path in MODULES.glob("*/variables.tf") if re.search(r'^variable "\w*permissions_boundary_arn"', path.read_text(encoding="utf-8"), re.M)}


class RoleBoundaryTests(unittest.TestCase):
    def test_every_role_is_bounded_or_listed(self):
        found = {name: re.search(r"^  permissions_boundary\s+= ", body, re.M) is not None for name, body in roles()}
        self.assertEqual({name for name, bounded in found.items() if not bounded}, set(EXCEPTIONS))
        self.assertGreater(len(found), 30)

    def test_every_prod_call_passes_the_boundary(self):
        bounded, missing = bounded_modules(), []
        for path in sorted(PROD.glob("*/*.tf")):
            for name, body in CALL.findall(path.read_text(encoding="utf-8")):
                source = re.search(r'^  source\s+= "[./]+/modules/([a-z0-9_]+)"', body, re.M)
                if source and source[1] in bounded and path.parent.name not in WITHOUT_CEILING and "permissions_boundary_arn" not in body:
                    missing.append(f"{path.parent.name}:{name}")
        self.assertEqual(missing, [])

    def test_a_missing_boundary_is_found(self):
        self.assertIsNone(re.search(r"^  permissions_boundary\s+= ", ROLE.findall('resource "aws_iam_role" "x" {\n  name = "x"\n}\n')[0][1], re.M))


if __name__ == "__main__":
    unittest.main()
