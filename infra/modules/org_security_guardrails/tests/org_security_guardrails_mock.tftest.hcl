# Offline plan of the organization policies with synthetic IDs and a mock provider.
mock_provider "aws" {}

variables {
  scope            = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "us-east-1" }
  organization_id  = "o-exampleorgid"
  exempt_role_arns = ["arn:aws:iam::*:role/project-prod-role-deploy", "arn:aws:iam::*:role/project-breakglass"]
}

run "documents_without_attachment" {
  command = plan
  assert {
    condition     = length(aws_organizations_policy.this) == 6 && length(aws_organizations_policy_attachment.this) == 0
    error_message = "Six policies exist and none has an effect before a target is named."
  }
  assert {
    condition = alltrue([
      for k, d in output.documents : alltrue([for s in jsondecode(d.content).Statement : s.Effect == "Deny"]) if d.type != "DECLARATIVE_POLICY_EC2"
    ])
    error_message = "A guardrail only denies."
  }
}

run "detection_cannot_be_stopped" {
  command = plan
  assert {
    condition = alltrue([
      for a in ["cloudtrail:StopLogging", "guardduty:DeleteDetector", "guardduty:UpdateDetector", "securityhub:DisableSecurityHub", "config:StopConfigurationRecorder", "securitylake:DeleteDataLake"] :
      contains(jsondecode(output.documents["detection"].content).Statement[0].Action, a)
      ]) && alltrue([
      for s in jsondecode(output.documents["detection"].content).Statement : length(s.Condition.ArnNotLike["aws:PrincipalArn"]) == 2
    ])
    error_message = "Audit and detection services must keep running for everyone except the named roles."
  }
}

run "regions_and_unused_services" {
  command = plan
  assert {
    condition     = jsondecode(output.documents["regions"].content).Statement[0].Condition.StringNotEquals["aws:RequestedRegion"] == ["ca-central-1", "us-east-1"] && contains(jsondecode(output.documents["regions"].content).Statement[1].Action, "bedrock:*")
    error_message = "Only the approved Regions and services may be used."
  }
}

run "metadata_needs_a_token_everywhere" {
  command = plan
  assert {
    condition     = jsondecode(output.documents["ec2"].content).ec2_attributes.instance_metadata_defaults.http_tokens_enforced["@@assign"] == "enabled" && jsondecode(output.documents["ec2"].content).ec2_attributes.instance_metadata_defaults.http_put_response_hop_limit["@@assign"] == "1"
    error_message = "IMDSv2 must be enforced for launch and for later changes, with one hop."
  }
  assert {
    condition     = anytrue([for s in jsondecode(output.documents["exposure"].content).Statement : try(s.Condition.NumericLessThan["ec2:RoleDelivery"] == "2.0", false) && s.Action == "*"])
    error_message = "Role credentials that were delivered without a token must be useless."
  }
}

run "targets_attach_every_policy" {
  command = plan
  variables {
    target_ids = ["ou-abcd-12345678"]
  }
  assert {
    condition     = length(aws_organizations_policy_attachment.this) == 6
    error_message = "A target receives the complete baseline."
  }
}

run "root_target_is_refused" {
  command = plan
  variables {
    target_ids = ["r-abcd"]
  }
  expect_failures = [var.target_ids]
}

run "own_account_is_refused" {
  command = plan
  variables {
    target_ids = ["000000000000"]
  }
  expect_failures = [var.target_ids]
}

run "open_exemption_is_refused" {
  command = plan
  variables {
    exempt_role_arns = ["*"]
  }
  expect_failures = [var.exempt_role_arns]
}

run "enabling_ai_needs_a_design_change" {
  command = plan
  variables {
    unused_services = ["sagemaker"]
  }
  expect_failures = [var.unused_services]
}
