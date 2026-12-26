"""Offline test: a setting that exists once per account or Region has exactly one PROD root that writes it (AUD-22, GAP-17)."""
from pathlib import Path
import posixpath
import re
import unittest

ROOT = Path(__file__).resolve().parents[2]
SERVICES = "infra/services/prod/ca-central-1"
OWNERS = {
    "aws_accessanalyzer_analyzer": "security-baseline", "aws_backup_region_settings": "backup", "aws_ce_anomaly_monitor": "cost-guardrails",
    "aws_cloudtrail": "security-baseline", "aws_config_configuration_recorder": "security-baseline", "aws_config_delivery_channel": "security-baseline",
    "aws_ebs_default_kms_key": "security-baseline", "aws_ebs_encryption_by_default": "security-baseline",
    "aws_ebs_snapshot_block_public_access": "security-baseline", "aws_ec2_image_block_public_access": "security-baseline",
    "aws_ec2_instance_metadata_defaults": "security-baseline", "aws_ec2_serial_console_access": "security-baseline",
    "aws_ecr_registry_scanning_configuration": "security-baseline", "aws_guardduty_detector": "security-baseline",
    "aws_iam_account_password_policy": "security-baseline", "aws_inspector2_enabler": "security-baseline",
    "aws_lakeformation_data_lake_settings": "data-warehouse", "aws_macie2_account": "security-baseline", "aws_organizations_policy": "access",
    "aws_route53_resolver_firewall_config": "network-protection", "aws_s3_account_public_access_block": "security-baseline",
    "aws_securityhub_account": "security-baseline", "aws_securitylake_data_lake": "security-baseline", "aws_ssm_service_setting": "security-baseline",
    "aws_vpc_block_public_access_options": "security-baseline",
}
# Nobody writes these. A first writer needs a row above, so that a second one is noticed.
UNUSED = ("aws_api_gateway_account", "aws_backup_global_settings", "aws_cloudwatch_log_account_policy", "aws_default_vpc", "aws_detective_graph",
          "aws_ecr_account_setting", "aws_ecr_registry_policy", "aws_glue_data_catalog_encryption_settings", "aws_iam_account_alias",
          "aws_securityhub_organization_configuration", "aws_xray_encryption_config")


def sources():
    """Folder to the joined text of its Terraform files."""
    found = {}
    for path in sorted((ROOT / "infra").rglob("*.tf*")):
        name = path.relative_to(ROOT).as_posix()
        if name.endswith((".tf", ".tf.json")) and "/tests/" not in name and "/.terraform/" not in name and "/services/dev/" not in name:
            found[posixpath.dirname(name)] = found.get(posixpath.dirname(name), "") + path.read_text(encoding="utf-8")
    return found


def reached(folder, found, seen):
    """The folder and every module that it calls, directly or through another one."""
    if folder in found and folder not in seen:
        seen.add(folder)
        for source in re.findall(r'"?source"?\s*[=:]\s*"(\.[^"]+)"', found[folder]):
            reached(posixpath.normpath(posixpath.join(folder, source)), found, seen)
    return seen


def writers(found):
    """Resource type to the PROD roots that reach it."""
    result = {}
    for root in sorted(name for name in found if posixpath.dirname(name) == SERVICES):
        for folder in reached(root, found, set()):
            for name in set(re.findall(r'(?m)^resource "(aws_[a-z0-9_]+)"|"(aws_[a-z0-9_]+)": \{', found[folder])):
                result.setdefault(name[0] or name[1], set()).add(posixpath.basename(root))
    return result


class AccountOwnerTests(unittest.TestCase):
    def test_one_root_writes_each_setting(self):
        found = writers(sources())
        for name, owner in OWNERS.items():
            with self.subTest(name):
                self.assertEqual(found.get(name), {owner})
        self.assertEqual([name for name in UNUSED if name in found], [])

    def test_a_second_writer_is_noticed(self):
        found = sources()
        found[SERVICES + "/other"] = 'module "x" {\n  source = "../../../../modules/account_security_defaults"\n}\n'
        self.assertEqual(writers(found)["aws_iam_account_password_policy"], {"other", "security-baseline"})


if __name__ == "__main__":
    unittest.main()
