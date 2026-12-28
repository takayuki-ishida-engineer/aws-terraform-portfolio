"""Offline tests of the Packer boundary. No Packer binary is started."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

import packer_offline as subject

TEMPLATE = "packer/ec2-service.pkr.hcl"
CLEAN = {"PATH": "/usr/bin:/bin"}


class PackerOfflineTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.values, self.calls = Path(folder.name) / "values.json", []
        self.write(region="ca-central-1", project="sample", account_id="000000000000", source_ami="ami-00000000000000001")

    def write(self, **values):
        self.values.write_text(json.dumps(values), encoding="utf-8")

    def run_check(self, template=TEMPLATE, environment=None):
        def start(arguments, **options):
            self.calls.append((arguments, options["env"]))
            return SimpleNamespace(returncode=0)
        return subject.run("packer", template, self.values, environment or CLEAN, start)

    def test_only_the_syntax_check_starts(self):
        self.assertEqual(self.run_check(), 0)
        (arguments, environment), = self.calls
        self.assertEqual(arguments[1:3], ["validate", "-syntax-only"])
        self.assertEqual(environment["HOME"], "/nonexistent")
        self.assertFalse([name for name in environment if name.startswith("AWS_") and name != "AWS_EC2_METADATA_DISABLED"])

    def test_credentials_real_values_and_other_files_are_refused(self):
        for name in ("AWS_ACCESS_KEY_ID", "AWS_PROFILE", "PKR_VAR_source_ami", "PACKER_CONFIG_DIR", "HTTPS_PROXY", "HCP_CLIENT_ID"):
            with self.subTest(name), self.assertRaisesRegex(subject.PackerRefused, "environment"):
                self.run_check(environment=CLEAN | {name: "x"})
        for template in ("/tmp/other.pkr.hcl", "packer/../packer/ec2-service.pkr.hcl", "packer/none.pkr.hcl"):
            with self.subTest(template), self.assertRaisesRegex(subject.PackerRefused, "template"):
                self.run_check(template=template)
        for values in ({"account_id": "123456789012"}, {"source_ami": "ami-0abcdef1234567890"}, {"subnet_id": "subnet-0a1b2c3d"}):
            self.write(**values)
            with self.subTest(str(values)), self.assertRaisesRegex(subject.PackerRefused, "real_value"):
                self.run_check()
        self.assertEqual(self.calls, [])

    def test_build_and_full_validation_are_never_the_offline_check(self):
        end = str(subject.ROOT / TEMPLATE)
        for arguments in (["packer", "build", end], ["packer", "validate", "-var-file=x", end], ["packer", "init", end],
                          ["packer", "validate", "-syntax-only", "-var-file=x", "-var", "region=x", end]):
            with self.subTest(str(arguments)), self.assertRaisesRegex(subject.PackerRefused, "only_syntax_check"):
                subject.refuse_other(arguments)


if __name__ == "__main__":
    unittest.main()
