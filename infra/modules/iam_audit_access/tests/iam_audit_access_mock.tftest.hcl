# Offline plan of the read-only profiles with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  name_prefix          = "project-prod-access"
  project_tag          = "project"
  instance_arn         = "arn:aws:sso:::instance/ssoins-0123456789abcdef"
  target_region        = "ca-central-1"
  evidence_bucket_arns = ["arn:aws:s3:::project-prod-s3-evidence", "arn:aws:s3:::project-prod-s3-audit"]
  evidence_key_arns    = ["arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000"]
}

run "read_only_without_secrets" {
  command = plan
  assert {
    condition = alltrue([
      for p in [aws_ssoadmin_permission_set_inline_policy.auditor, aws_ssoadmin_permission_set_inline_policy.investigator] :
      contains(jsondecode(p.inline_policy).Statement[0].Action, "secretsmanager:GetSecretValue") && jsondecode(p.inline_policy).Statement[0].Effect == "Deny"
    ])
    error_message = "Secret values must be denied in both profiles."
  }
  assert {
    condition     = length([for s in jsondecode(aws_ssoadmin_permission_set_inline_policy.auditor.inline_policy).Statement : s if s.Effect == "Allow"]) == 0 && aws_ssoadmin_managed_policy_attachment.auditor.managed_policy_arn == "arn:aws:iam::aws:policy/SecurityAudit"
    error_message = "The auditor reads configuration only through the AWS audit policy."
  }
  assert {
    condition = !anytrue(flatten([
      for s in jsondecode(aws_ssoadmin_permission_set_inline_policy.investigator.inline_policy).Statement : [
        for a in s.Action : can(regex(":(Put|Delete|Update|Create|Modify|Attach|Stop[^Q]|Terminate|Run)", a))
      ] if s.Effect == "Allow"
    ]))
    error_message = "The investigator must not hold any changing action."
  }
}

run "port_forwarding_without_a_shell" {
  command = plan
  variables {
    host_access = { account_id = "000000000000", host_name = "project-prod-ec2-bastion" }
  }
  assert {
    condition     = join(",", flatten([for s in jsondecode(aws_ssoadmin_permission_set_inline_policy.host_access["this"].inline_policy).Statement : s.Resource if contains(s.Action, "ssm:StartSession")])) == "arn:aws:ec2:ca-central-1:000000000000:instance/*,arn:aws:ssm:ca-central-1::document/AWS-StartPortForwardingSessionToRemoteHost"
    error_message = "A session needs the forwarding document. The shell document is not named."
  }
  assert {
    condition     = jsondecode(aws_ssoadmin_permission_set_inline_policy.host_access["this"].inline_policy).Statement[0].Condition.StringEquals["ssm:resourceTag/Name"] == "project-prod-ec2-bastion" && jsondecode(aws_ssoadmin_permission_set_inline_policy.host_access["this"].inline_policy).Statement[0].Condition.BoolIfExists["ssm:SessionDocumentAccessCheck"] == "true"
    error_message = "One tagged host, and the right to the document is always checked."
  }
}

run "another_host_is_refused" {
  command = plan
  variables {
    host_access = { account_id = "000000000000", host_name = "other-prod-ec2-bastion" }
  }
  expect_failures = [var.host_access]
}

run "data_bucket_is_refused" {
  command = plan
  variables {
    evidence_bucket_arns = ["arn:aws:s3:::project-prod-s3-app-data"]
  }
  expect_failures = [var.evidence_bucket_arns]
}
