# Offline plan of the domain keys with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  scope = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  administrator_role_arns = [
    "arn:aws:iam::000000000000:role/project-prod-role-deploy",
    "arn:aws:iam::000000000000:role/project-prod-role-sec-recovery",
  ]
}

run "six_rotated_keys_with_aliases" {
  command = plan
  assert {
    condition     = join(",", keys(aws_kms_key.this)) == "backup,data,eks-secrets,logs,ops,security" && alltrue([for k in aws_kms_key.this : k.enable_key_rotation && k.deletion_window_in_days == 30])
    error_message = "Every domain needs a rotated key with the longest deletion window."
  }
  assert {
    condition     = aws_kms_alias.this["logs"].name == "alias/project-prod-kms-logs"
    error_message = "Consumers check the canonical alias."
  }
}

run "nobody_deletes_and_administrators_do_not_use" {
  command = plan
  assert {
    condition = length(flatten([for k in aws_kms_key.this : [for s in jsondecode(k.policy).Statement :
      [for a in s.Action : a if contains(["*", "kms:*", "kms:DisableKey", "kms:ScheduleKeyDeletion"], a)]
    ]])) == 0
    error_message = "No statement may allow deletion, disabling or every action."
  }
  assert {
    condition = length(flatten([for k in aws_kms_key.this : [for a in jsondecode(k.policy).Statement[0].Action : a
    if contains(["kms:Decrypt", "kms:Encrypt", "kms:GenerateDataKey*", "kms:CreateGrant"], a)]])) == 0
    error_message = "Administration and use are separate."
  }
}

run "use_only_through_the_services_of_the_domain" {
  command = plan
  assert {
    condition     = join(",", jsondecode(aws_kms_key.this["security"].policy).Statement[3].Condition.StringEquals["kms:ViaService"]) == "secretsmanager.ca-central-1.amazonaws.com,s3.ca-central-1.amazonaws.com,securitylake.ca-central-1.amazonaws.com,ssm.ca-central-1.amazonaws.com"
    error_message = "A role reaches the security key only through its services."
  }
  assert {
    condition     = length(jsondecode(aws_kms_key.this["backup"].policy).Statement) == 4 && length(jsondecode(aws_kms_key.this["logs"].policy).Statement) == 8 && length(jsondecode(aws_kms_key.this["eks-secrets"].policy).Statement) == 3
    error_message = "Service principals belong to the logs, data and ops keys only."
  }
}

run "named_roles_only_where_needed" {
  command = plan
  variables {
    direct_use_role_arns     = { ops = ["arn:aws:iam::000000000000:role/project-prod-role-scheduler"] }
    volume_service_role_arns = ["arn:aws:iam::000000000000:role/aws-service-role/autoscaling.amazonaws.com/AWSServiceRoleForAutoScaling"]
  }
  assert {
    condition     = jsondecode(aws_kms_key.this["ops"].policy).Statement[4].Sid == "NamedRoles" && length(jsondecode(aws_kms_key.this["ops"].policy).Statement) == 7
    error_message = "The schedule role must be named exactly on the ops key."
  }
  assert {
    condition     = join(",", [for s in jsondecode(aws_kms_key.this["data"].policy).Statement : s.Sid]) == "Administration,ReadableForAudit,GrantsForServices,UseThroughServices,VolumesOfScalingGroups,GrantsOfScalingGroups"
    error_message = "Scaling groups need the data key for encrypted volumes."
  }
}

run "workflow_service_uses_the_data_key" {
  command = plan
  variables {
    workflow_environment_names = ["project-prod-mwaa"]
  }
  assert {
    condition     = join(",", [for s in jsondecode(aws_kms_key.this["data"].policy).Statement : s.Sid]) == "Administration,ReadableForAudit,GrantsForServices,UseThroughServices,WorkflowLogGroups"
    error_message = "MWAA encrypts its log groups with the key of the environment."
  }
  assert {
    condition     = strcontains(aws_kms_key.this["data"].policy, "log-group:airflow-project-prod-mwaa-*") && strcontains(aws_kms_key.this["data"].policy, "sqs.ca-central-1.amazonaws.com")
    error_message = "Only the log groups of the named environment and its queue use the key."
  }
}

run "other_service_role_is_refused" {
  command = plan
  variables {
    volume_service_role_arns = ["arn:aws:iam::000000000000:role/project-prod-role-app"]
  }
  expect_failures = [var.volume_service_role_arns]
}

run "single_administrator_is_refused" {
  command = plan
  variables {
    administrator_role_arns = ["arn:aws:iam::000000000000:role/project-prod-role-deploy"]
  }
  expect_failures = [var.administrator_role_arns]
}

run "root_user_is_refused" {
  command = plan
  variables {
    administrator_role_arns = ["arn:aws:iam::000000000000:root", "arn:aws:iam::000000000000:role/project-prod-role-deploy"]
  }
  expect_failures = [var.administrator_role_arns]
}

run "administrator_as_user_is_refused" {
  command = plan
  variables {
    direct_use_role_arns = { ops = ["arn:aws:iam::000000000000:role/project-prod-role-deploy"] }
  }
  expect_failures = [var.direct_use_role_arns]
}
