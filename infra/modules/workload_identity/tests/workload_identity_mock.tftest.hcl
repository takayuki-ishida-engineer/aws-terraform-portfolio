# Pre-implementation native test candidate (not run). Mock provider only; synthetic
# account 000000000000.
mock_provider "aws" {
  override_data {
    target = data.aws_partition.current
    values = { partition = "aws" }
  }
}

variables {
  expected_scope      = { environment = "dev", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
  name_prefix         = "test-dev"
  application         = "sample-api"
  cluster_name        = "test-dev-eks"
  namespace           = "test-app"
  service_account     = "test-application"
  secret_arns         = ["arn:aws:secretsmanager:ca-central-1:000000000000:secret:/test/dev/app/config-AbCdEf"]
  secret_kms_key_arns = ["arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000003"]
  database_iam_auth   = { resource_id = "db-ABCDEFGHIJKLMNOPQRSTUV0123", db_users = ["sample_api"] }
}

run "binding_is_least_privilege" {
  command = plan

  assert {
    condition     = aws_iam_role.workload.name == "test-dev-role-sample-api" && aws_iam_role_policy.workload.name == "test-dev-policy-sample-api"
    error_message = "Role and policy names must follow <prefix>-<type>-<application>."
  }
  assert {
    condition     = jsondecode(aws_iam_role.workload.assume_role_policy).Statement[0].Principal.Service == "pods.eks.amazonaws.com"
    error_message = "Trust must be the EKS Pod Identity service principal."
  }
  assert {
    condition     = jsondecode(aws_iam_role.workload.assume_role_policy).Statement[0].Condition.StringEquals["aws:RequestTag/kubernetes-service-account"] == "test-application" && jsondecode(aws_iam_role.workload.assume_role_policy).Statement[0].Condition.StringEquals["aws:RequestTag/kubernetes-namespace"] == "test-app"
    error_message = "Trust must be bound to the namespace and ServiceAccount session tags."
  }
  assert {
    condition     = length(jsondecode(aws_iam_role_policy.workload.policy).Statement) == 3
    error_message = "Secret read, KMS decrypt and DB connect statements are expected."
  }
  assert {
    condition     = jsondecode(aws_iam_role_policy.workload.policy).Statement[1].Condition.StringEquals["kms:ViaService"] == "secretsmanager.ca-central-1.amazonaws.com"
    error_message = "KMS decrypt must be limited to Secrets Manager."
  }
  assert {
    condition     = jsondecode(aws_iam_role_policy.workload.policy).Statement[2].Resource[0] == "arn:aws:rds-db:ca-central-1:000000000000:dbuser:db-ABCDEFGHIJKLMNOPQRSTUV0123/sample_api"
    error_message = "rds-db:connect must target the exact database user ARN."
  }
  assert {
    condition     = aws_eks_pod_identity_association.workload.namespace == "test-app" && aws_eks_pod_identity_association.workload.service_account == "test-application"
    error_message = "Pod Identity must bind the application ServiceAccount."
  }
}

run "secrets_only" {
  command = plan
  variables {
    secret_kms_key_arns = []
    database_iam_auth   = null
  }
  assert {
    condition     = length(jsondecode(aws_iam_role_policy.workload.policy).Statement) == 1 && jsondecode(aws_iam_role_policy.workload.policy).Statement[0].Sid == "ReadApplicationSecrets"
    error_message = "Only the secret read statement is expected."
  }
}

run "rejects_empty_binding" {
  command = plan
  variables {
    secret_arns         = []
    secret_kms_key_arns = []
    database_iam_auth   = null
  }
  expect_failures = [aws_iam_role.workload]
}

run "rejects_wildcard_secret" {
  command = plan
  variables {
    secret_arns = ["arn:aws:secretsmanager:ca-central-1:000000000000:secret:*"]
  }
  expect_failures = [var.secret_arns]
}

run "rejects_rds_master_secret" {
  command = plan
  variables {
    secret_arns = ["arn:aws:secretsmanager:ca-central-1:000000000000:secret:rds!db-0123-AbCdEf"]
  }
  expect_failures = [var.secret_arns]
}

run "rejects_foreign_account_secret" {
  command = plan
  variables {
    secret_arns = ["arn:aws:secretsmanager:ca-central-1:111111111111:secret:other-AbCdEf"]
  }
  expect_failures = [var.secret_arns]
}

run "rejects_admin_db_user" {
  command = plan
  variables {
    database_iam_auth = { resource_id = "db-ABCDEFGHIJKLMNOPQRSTUV0123", db_users = ["postgres"] }
  }
  expect_failures = [var.database_iam_auth]
}

run "rejects_system_namespace" {
  command = plan
  variables {
    namespace = "kube-system"
  }
  expect_failures = [var.namespace]
}
