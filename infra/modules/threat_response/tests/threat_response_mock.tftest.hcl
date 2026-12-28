# Offline plan of the threat response with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  scope                = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  artifact             = { s3_bucket = "project-prod-s3-artifacts", s3_key = "lambda/threat-response.zip", s3_object_version = "synthetic-v1" }
  evidence_bucket_name = "project-prod-s3-evidence"
  keys = {
    operations = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000003"
    evidence   = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000004"
    logs       = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
  }
  targets = {
    vpc_id               = "vpc-0123456789abcdef0"
    boundary_arns        = ["arn:aws:iam::000000000000:policy/project-prod-policy-boundary-workload"]
    firewall_arn         = "arn:aws:network-firewall:ca-central-1:000000000000:firewall/project-prod-nfw"
    protected_role_names = ["project-prod-role-deploy", "project-prod-role-recovery"]
  }
  approver_role_ids = ["AROAEXAMPLERESPONDER"]
  limits            = { version = "2026-12-25.1" }
}

run "nothing_runs_before_activation" {
  command = plan
  assert {
    condition     = alltrue([for m in aws_lambda_event_source_mapping.this : !m.enabled]) && aws_cloudwatch_event_rule.watch.state == "DISABLED" && alltrue([for a in aws_cloudwatch_metric_alarm.this : !a.actions_enabled])
    error_message = "Queues, schedule and alarms stay off until the activation step."
  }
  assert {
    condition     = output.configured.roles == { contain = "project-prod-role-sec-contain", decide = "project-prod-role-sec-decide", watch = "project-prod-role-sec-watch" } && output.configured.evidence_writer_role_arn == "arn:aws:iam::000000000000:role/project-prod-role-sec-contain"
    error_message = "Three separate roles with the protected name prefix."
  }
}

run "issuing_and_executing_are_separate" {
  command = plan
  assert {
    condition = length([for s in jsondecode(output.role_policies["decide"].policy).Statement : s.Sid
    if length(setintersection(s.Action, ["iam:AttachRolePolicy", "iam:UpdateAccessKey", "ec2:ModifyInstanceAttribute", "autoscaling:EnterStandby"])) > 0]) == 0
    error_message = "The decision side must not be able to change a target."
  }
  assert {
    condition     = !contains(flatten([for s in jsondecode(output.role_policies["contain"].policy).Statement : s.Action]), "iam:CreatePolicy") && !contains(flatten([for s in jsondecode(output.role_policies["contain"].policy).Statement : s.Action]), "iam:PutRolePolicy")
    error_message = "The executing side must not be able to write a policy."
  }
  assert {
    condition     = alltrue([for f in ["decide", "contain", "watch"] : length(jsondecode(output.role_policies[f].boundary).Statement) == length(jsondecode(output.role_policies[f].policy).Statement) + 1])
    error_message = "The boundary of a role is its own list plus its own log group."
  }
}

run "deny_reaches_bounded_roles_only" {
  command = plan
  assert {
    condition = one([for s in jsondecode(output.role_policies["contain"].policy).Statement : s.Condition.StringEquals["iam:PermissionsBoundary"]
    if s.Sid == "AttachPreparedDeny"]) == ["arn:aws:iam::000000000000:policy/project-prod-policy-boundary-workload"]
    error_message = "Only roles with a project boundary can receive the prepared deny."
  }
  assert {
    condition     = contains(one([for s in jsondecode(output.role_policies["contain"].policy).Statement : s.Resource if s.Sid == "NeverTheseRoles"]), "arn:aws:iam::000000000000:role/project-prod-role-sec-*")
    error_message = "The response roles themselves and the recovery path are never a target."
  }
}

run "an_operation_does_not_outlive_its_approval" {
  command = plan
  assert {
    condition     = aws_sqs_queue.this["actions"].message_retention_seconds == 900 && aws_sqs_queue.this["intake-dlq"].message_retention_seconds == 1209600
    error_message = "Operations expire with the longest approval, while failed events stay for 14 days."
  }
  assert {
    condition     = aws_dynamodb_table.this.deletion_protection_enabled && one(aws_dynamodb_table.this.point_in_time_recovery).enabled
    error_message = "Approvals and results must survive a mistake."
  }
}

run "the_response_reports_its_own_failures" {
  command = plan
  variables {
    forwarded_rules = ["identity-change", "guardduty"]
  }
  assert {
    condition     = join(",", [for k in keys(aws_cloudwatch_metric_alarm.this) : k if startswith(k, "event-")]) == "event-eventnotprocessed,event-forwardingfailed,event-intakesilent,event-notificationfailed,event-operationfailed,event-operationunfinished"
    error_message = "Every failure that the functions report has an alarm."
  }
  assert {
    condition     = join(",", [for k in keys(aws_cloudwatch_metric_alarm.this) : k if startswith(k, "messages-") || startswith(k, "age-")]) == "age-actions,age-intake,messages-actions-dlq,messages-intake-dlq,messages-rules-dlq"
    error_message = "A queue that is not read and a message that nobody could process both raise an alarm."
  }
  assert {
    condition     = contains(one([for s in jsondecode(output.role_policies["watch"].policy).Statement : s.Action if s.Sid == "ReadForwarding"]), "cloudwatch:GetMetricData")
    error_message = "The watch function reads the failures of the rules in us-east-1."
  }
}

run "wrong_rule_name_is_refused" {
  command = plan
  variables {
    forwarded_rules = ["project-prod-rule-sec-guardduty*"]
  }
  expect_failures = [var.forwarded_rules]
}

run "isolation_group_has_no_rule" {
  command = plan
  assert {
    condition     = aws_security_group.isolation.name == "project-prod-sg-response-isolation" && aws_security_group.isolation.revoke_rules_on_delete
    error_message = "The isolation group is fixed and empty."
  }
}

run "unbounded_boundary_name_is_refused" {
  command = plan
  variables {
    targets = {
      vpc_id               = "vpc-0123456789abcdef0"
      boundary_arns        = ["arn:aws:iam::aws:policy/AdministratorAccess"]
      protected_role_names = ["project-prod-role-deploy", "project-prod-role-recovery"]
    }
  }
  expect_failures = [var.targets]
}

run "long_approval_is_refused" {
  command = plan
  variables {
    limits = { version = "x", approval_seconds = 901 }
  }
  expect_failures = [var.limits]
}

run "revoking_a_shared_role_is_never_automatic" {
  command = plan
  variables {
    limits = { version = "x", automatic_actions = ["revoke_role_sessions"] }
  }
  expect_failures = [var.limits]
}

run "foreign_evidence_bucket_is_refused" {
  command = plan
  variables {
    evidence_bucket_name = "other-s3-evidence"
  }
  expect_failures = [var.evidence_bucket_name]
}
