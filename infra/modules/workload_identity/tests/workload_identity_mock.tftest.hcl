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
  # TF-W08 (MR): Sid-to-document comparison on top of the array-position checks above.
  assert {
    condition     = jsonencode(jsondecode(aws_iam_role_policy.workload.policy)) == jsonencode({ Version = "2012-10-17", Statement = [{ Sid = "ReadApplicationSecrets", Effect = "Allow", Action = ["secretsmanager:GetSecretValue", "secretsmanager:DescribeSecret"], Resource = ["arn:aws:secretsmanager:ca-central-1:000000000000:secret:/test/dev/app/config-AbCdEf"] }, { Sid = "DecryptSecretsViaSecretsManager1", Effect = "Allow", Action = ["kms:Decrypt"], Resource = ["arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000003"], Condition = { StringEquals = { "kms:ViaService" = "secretsmanager.ca-central-1.amazonaws.com", "kms:EncryptionContext:SecretARN" = ["arn:aws:secretsmanager:ca-central-1:000000000000:secret:/test/dev/app/config-AbCdEf"] } } }, { Sid = "ConnectAsApplicationDatabaseUsers", Effect = "Allow", Action = ["rds-db:connect"], Resource = ["arn:aws:rds-db:ca-central-1:000000000000:dbuser:db-ABCDEFGHIJKLMNOPQRSTUV0123/sample_api"] }] })
    error_message = "The legacy-only fixture grants exactly its one secret, its one key for that secret and its one database user."
  }
  assert {
    condition     = output.binding.kms_binding_mode == "legacy_application" && jsonencode(output.binding.db_user_arns) == jsonencode(["arn:aws:rds-db:ca-central-1:000000000000:dbuser:db-ABCDEFGHIJKLMNOPQRSTUV0123/sample_api"]) && !contains(output.binding.db_user_arns, "arn:aws:rds-db:ca-central-1:000000000000:dbuser:db-ABCDEFGHIJKLMNOPQRSTUV0123/postgres")
    error_message = "Legacy keys are reported as legacy_application; no administrative database user is granted."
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
  # TF-W08 (MR)
  assert {
    condition     = jsonencode(jsondecode(aws_iam_role_policy.workload.policy)) == jsonencode({ Version = "2012-10-17", Statement = [{ Sid = "ReadApplicationSecrets", Effect = "Allow", Action = ["secretsmanager:GetSecretValue", "secretsmanager:DescribeSecret"], Resource = ["arn:aws:secretsmanager:ca-central-1:000000000000:secret:/test/dev/app/config-AbCdEf"] }] })
    error_message = "Secrets only: exactly the one read statement for the one listed secret."
  }
  assert {
    condition     = output.binding.kms_binding_mode == "none" && length(output.binding.db_user_arns) == 0
    error_message = "No key and no database user are bound."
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

# =============================================================================
# Batch 12A (A09, SA04 section 5; TF-W01..W08). Two independent strict fixtures in
# synthetic account 999999999999: V (one dedicated vendor sync identity) and A (one
# application identity). Each run changes one input. Only data.aws_partition is read
# (mocked) and the role ARN gets a plan-time mock value where the association needs it.
# A different but valid cluster or namespace is followed by the module: it has no owner
# receipt, real key pair or permissions-boundary input, so no such refusal is claimed.
# Tests: NOT EXECUTED; a pass shows generated documents only, never effective access.
# =============================================================================

# TF-W01 | V
run "vendor_cmk_exact_pair" {
  command = plan
  override_resource {
    target          = aws_iam_role.workload
    override_during = plan
    values          = { arn = "arn:aws:iam::999999999999:role/demo-dev-role-vendor-datadog" }
  }
  variables {
    expected_scope      = {
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "999999999999"
    }
    name_prefix         = "demo-dev"
    application         = "vendor-datadog"
    cluster_name        = "demo-dev-eks"
    namespace           = "fixture-vendor"
    service_account     = "demo-datadog-secret-sync"
    identity_kind       = "vendor_secret_sync"
    secret_arns         = ["arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/vendor/datadog-Ab12Cd"]
    secret_kms_key_arns = []
    secret_kms_bindings = {
      "arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/vendor/datadog-Ab12Cd" = "arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003"
    }
    database_iam_auth   = null
  }

  assert {
    condition     = jsonencode(jsondecode(aws_iam_role.workload.assume_role_policy)) == jsonencode({ Version = "2012-10-17", Statement = [{ Sid = "EksPodIdentityForOneServiceAccount", Effect = "Allow", Principal = { Service = "pods.eks.amazonaws.com" }, Action = ["sts:AssumeRole", "sts:TagSession"], Condition = { StringEquals = { "aws:RequestTag/eks-cluster-arn" = "arn:aws:eks:ca-central-1:999999999999:cluster/demo-dev-eks", "aws:RequestTag/eks-cluster-name" = "demo-dev-eks", "aws:RequestTag/kubernetes-namespace" = "fixture-vendor", "aws:RequestTag/kubernetes-service-account" = "demo-datadog-secret-sync" } } }] })
    error_message = "One Pod Identity statement with exactly the four session-tag conditions of this fixture."
  }

  assert {
    condition     = aws_eks_pod_identity_association.workload.cluster_name == "demo-dev-eks" && aws_eks_pod_identity_association.workload.namespace == "fixture-vendor" && aws_eks_pod_identity_association.workload.service_account == "demo-datadog-secret-sync" && aws_eks_pod_identity_association.workload.disable_session_tags == false
    error_message = "The association binds the dedicated ServiceAccount with session tags enabled."
  }

  assert {
    condition     = aws_eks_pod_identity_association.workload.role_arn == "arn:aws:iam::999999999999:role/demo-dev-role-vendor-datadog" && aws_iam_role.workload.name == "demo-dev-role-vendor-datadog"
    error_message = "The association uses the mock role ARN and the role keeps its dedicated name."
  }
}

# TF-W02, RT-08 (mapped) | V
run "vendor_policy_no_db_or_peer_secret" {
  command = plan
  variables {
    expected_scope      = {
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "999999999999"
    }
    name_prefix         = "demo-dev"
    application         = "vendor-datadog"
    cluster_name        = "demo-dev-eks"
    namespace           = "fixture-vendor"
    service_account     = "demo-datadog-secret-sync"
    identity_kind       = "vendor_secret_sync"
    secret_arns         = ["arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/vendor/datadog-Ab12Cd"]
    secret_kms_key_arns = []
    secret_kms_bindings = {
      "arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/vendor/datadog-Ab12Cd" = "arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003"
    }
    database_iam_auth   = null
  }

  assert {
    condition     = jsonencode(jsondecode(aws_iam_role_policy.workload.policy)) == jsonencode({ Version = "2012-10-17", Statement = [{ Sid = "ReadApplicationSecrets", Effect = "Allow", Action = ["secretsmanager:GetSecretValue", "secretsmanager:DescribeSecret"], Resource = ["arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/vendor/datadog-Ab12Cd"] }, { Sid = "DecryptSecretsViaSecretsManager1", Effect = "Allow", Action = ["kms:Decrypt"], Resource = ["arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003"], Condition = { StringEquals = { "kms:ViaService" = "secretsmanager.ca-central-1.amazonaws.com", "kms:EncryptionContext:SecretARN" = ["arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/vendor/datadog-Ab12Cd"] } } }] })
    error_message = "Read for the one secret and Decrypt for its one key through Secrets Manager (context is an array [S1]); no database statement."
  }

  assert {
    condition     = jsonencode(output.binding) == jsonencode({ identity_kind = "vendor_secret_sync", cluster_arn = "arn:aws:eks:ca-central-1:999999999999:cluster/demo-dev-eks", secret_kms_bindings = { "arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/vendor/datadog-Ab12Cd" = "arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003" }, kms_binding_mode = "explicit", namespace = "fixture-vendor", service_account = "demo-datadog-secret-sync", secret_arns = ["arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/vendor/datadog-Ab12Cd"], db_user_arns = [] })
    error_message = "The binding output has exactly the eight keys and the explicit mode."
  }
}

# TF-W03 | V with secret_kms_bindings = {}; managed encryption is not inferred
run "vendor_without_cmk_no_decrypt" {
  command = plan
  variables {
    expected_scope      = {
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "999999999999"
    }
    name_prefix         = "demo-dev"
    application         = "vendor-datadog"
    cluster_name        = "demo-dev-eks"
    namespace           = "fixture-vendor"
    service_account     = "demo-datadog-secret-sync"
    identity_kind       = "vendor_secret_sync"
    secret_arns         = ["arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/vendor/datadog-Ab12Cd"]
    secret_kms_key_arns = []
    secret_kms_bindings = {}
    database_iam_auth   = null
  }

  assert {
    condition     = jsonencode(jsondecode(aws_iam_role_policy.workload.policy)) == jsonencode({ Version = "2012-10-17", Statement = [{ Sid = "ReadApplicationSecrets", Effect = "Allow", Action = ["secretsmanager:GetSecretValue", "secretsmanager:DescribeSecret"], Resource = ["arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/vendor/datadog-Ab12Cd"] }] })
    error_message = "Without a bound key only the read statement remains."
  }

  assert {
    condition     = output.binding.kms_binding_mode == "none"
    error_message = "The binding mode is none."
  }
}

# TF-W04 | A
run "app_per_key_encryption_context" {
  command = plan
  variables {
    expected_scope      = {
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "999999999999"
    }
    name_prefix         = "demo-dev"
    application         = "sample-api"
    cluster_name        = "demo-dev-eks"
    namespace           = "demo-app"
    service_account     = "demo-application"
    identity_kind       = "application"
    secret_arns         = ["arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/app/one-Ab12Cd", "arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/app/two-Ef34Gh"]
    secret_kms_key_arns = []
    secret_kms_bindings = {
      "arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/app/one-Ab12Cd" = "arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003"
      "arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/app/two-Ef34Gh" = "arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000004"
    }
    database_iam_auth   = {
      resource_id = "db-ABCDEFGHIJKLMNOPQRSTUV0123"
      db_users    = ["sample_api"]
    }
  }

  assert {
    condition     = jsonencode(jsondecode(aws_iam_role_policy.workload.policy)) == jsonencode({ Version = "2012-10-17", Statement = [{ Sid = "ReadApplicationSecrets", Effect = "Allow", Action = ["secretsmanager:GetSecretValue", "secretsmanager:DescribeSecret"], Resource = ["arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/app/one-Ab12Cd", "arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/app/two-Ef34Gh"] }, { Sid = "DecryptSecretsViaSecretsManager1", Effect = "Allow", Action = ["kms:Decrypt"], Resource = ["arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003"], Condition = { StringEquals = { "kms:ViaService" = "secretsmanager.ca-central-1.amazonaws.com", "kms:EncryptionContext:SecretARN" = ["arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/app/one-Ab12Cd"] } } }, { Sid = "DecryptSecretsViaSecretsManager2", Effect = "Allow", Action = ["kms:Decrypt"], Resource = ["arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000004"], Condition = { StringEquals = { "kms:ViaService" = "secretsmanager.ca-central-1.amazonaws.com", "kms:EncryptionContext:SecretARN" = ["arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/app/two-Ef34Gh"] } } }, { Sid = "ConnectAsApplicationDatabaseUsers", Effect = "Allow", Action = ["rds-db:connect"], Resource = ["arn:aws:rds-db:ca-central-1:999999999999:dbuser:db-ABCDEFGHIJKLMNOPQRSTUV0123/sample_api"] }] })
    error_message = "Each key decrypts only its own secret, in key ARN order; read covers both secrets; one database user."
  }
}

# TF-W04 | A with only S2's key changed to K1
run "app_shared_key_exact_two_secrets" {
  command = plan
  variables {
    expected_scope      = {
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "999999999999"
    }
    name_prefix         = "demo-dev"
    application         = "sample-api"
    cluster_name        = "demo-dev-eks"
    namespace           = "demo-app"
    service_account     = "demo-application"
    identity_kind       = "application"
    secret_arns         = ["arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/app/one-Ab12Cd", "arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/app/two-Ef34Gh"]
    secret_kms_key_arns = []
    secret_kms_bindings = {
      "arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/app/one-Ab12Cd" = "arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003"
      "arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/app/two-Ef34Gh" = "arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003"
    }
    database_iam_auth   = {
      resource_id = "db-ABCDEFGHIJKLMNOPQRSTUV0123"
      db_users    = ["sample_api"]
    }
  }

  assert {
    condition     = jsonencode(jsondecode(aws_iam_role_policy.workload.policy)) == jsonencode({ Version = "2012-10-17", Statement = [{ Sid = "ReadApplicationSecrets", Effect = "Allow", Action = ["secretsmanager:GetSecretValue", "secretsmanager:DescribeSecret"], Resource = ["arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/app/one-Ab12Cd", "arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/app/two-Ef34Gh"] }, { Sid = "DecryptSecretsViaSecretsManager1", Effect = "Allow", Action = ["kms:Decrypt"], Resource = ["arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003"], Condition = { StringEquals = { "kms:ViaService" = "secretsmanager.ca-central-1.amazonaws.com", "kms:EncryptionContext:SecretARN" = ["arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/app/one-Ab12Cd", "arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/app/two-Ef34Gh"] } } }, { Sid = "ConnectAsApplicationDatabaseUsers", Effect = "Allow", Action = ["rds-db:connect"], Resource = ["arn:aws:rds-db:ca-central-1:999999999999:dbuser:db-ABCDEFGHIJKLMNOPQRSTUV0123/sample_api"] }] })
    error_message = "One shared key, its context exactly the two distinct secrets; no other key appears."
  }
}

# TF-W05 | V with a second complete secret ARN
run "vendor_extra_secret_refused" {
  command = plan
  variables {
    expected_scope      = {
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "999999999999"
    }
    name_prefix         = "demo-dev"
    application         = "vendor-datadog"
    cluster_name        = "demo-dev-eks"
    namespace           = "fixture-vendor"
    service_account     = "demo-datadog-secret-sync"
    identity_kind       = "vendor_secret_sync"
    secret_arns         = ["arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/vendor/datadog-Ab12Cd", "arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/vendor/splunk-Ef34Gh"]
    secret_kms_key_arns = []
    secret_kms_bindings = {
      "arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/vendor/datadog-Ab12Cd" = "arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003"
    }
    database_iam_auth   = null
  }
  expect_failures = [aws_iam_role.workload]
}

# TF-W05 | V with A's database access
run "vendor_database_refused" {
  command = plan
  variables {
    expected_scope      = {
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "999999999999"
    }
    name_prefix         = "demo-dev"
    application         = "vendor-datadog"
    cluster_name        = "demo-dev-eks"
    namespace           = "fixture-vendor"
    service_account     = "demo-datadog-secret-sync"
    identity_kind       = "vendor_secret_sync"
    secret_arns         = ["arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/vendor/datadog-Ab12Cd"]
    secret_kms_key_arns = []
    secret_kms_bindings = {
      "arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/vendor/datadog-Ab12Cd" = "arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003"
    }
    database_iam_auth   = {
      resource_id = "db-ABCDEFGHIJKLMNOPQRSTUV0123"
      db_users    = ["sample_api"]
    }
  }
  expect_failures = [aws_iam_role.workload]
}

# TF-W05 | V with another ServiceAccount
run "vendor_wrong_dedicated_sa" {
  command = plan
  variables {
    expected_scope      = {
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "999999999999"
    }
    name_prefix         = "demo-dev"
    application         = "vendor-datadog"
    cluster_name        = "demo-dev-eks"
    namespace           = "fixture-vendor"
    service_account     = "demo-other-secret-sync"
    identity_kind       = "vendor_secret_sync"
    secret_arns         = ["arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/vendor/datadog-Ab12Cd"]
    secret_kms_key_arns = []
    secret_kms_bindings = {
      "arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/vendor/datadog-Ab12Cd" = "arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003"
    }
    database_iam_auth   = null
  }
  expect_failures = [aws_iam_role.workload]
}

# TF-W05 | V with legacy keys
run "vendor_legacy_keys_refused" {
  command = plan
  variables {
    expected_scope      = {
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "999999999999"
    }
    name_prefix         = "demo-dev"
    application         = "vendor-datadog"
    cluster_name        = "demo-dev-eks"
    namespace           = "fixture-vendor"
    service_account     = "demo-datadog-secret-sync"
    identity_kind       = "vendor_secret_sync"
    secret_arns         = ["arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/vendor/datadog-Ab12Cd"]
    secret_kms_key_arns = ["arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003"]
    secret_kms_bindings = {
      "arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/vendor/datadog-Ab12Cd" = "arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003"
    }
    database_iam_auth   = null
  }
  expect_failures = [aws_iam_role.workload]
}

# TF-W06 | W03 baseline with S1 lacking its generated suffix
run "vendor_secret_suffix_refused" {
  command = plan
  variables {
    expected_scope      = {
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "999999999999"
    }
    name_prefix         = "demo-dev"
    application         = "vendor-datadog"
    cluster_name        = "demo-dev-eks"
    namespace           = "fixture-vendor"
    service_account     = "demo-datadog-secret-sync"
    identity_kind       = "vendor_secret_sync"
    secret_arns         = ["arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/vendor/datadog"]
    secret_kms_key_arns = []
    secret_kms_bindings = {}
    database_iam_auth   = null
  }
  expect_failures = [var.secret_arns]
}

# TF-W06 | application baseline A (avoids a second vendor precondition failure) with an unlisted map key
run "vendor_unlisted_map_key_refused" {
  command = plan
  variables {
    expected_scope      = {
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "999999999999"
    }
    name_prefix         = "demo-dev"
    application         = "sample-api"
    cluster_name        = "demo-dev-eks"
    namespace           = "demo-app"
    service_account     = "demo-application"
    identity_kind       = "application"
    secret_arns         = ["arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/app/one-Ab12Cd", "arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/app/two-Ef34Gh"]
    secret_kms_key_arns = []
    secret_kms_bindings = {
      "arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/app/one-Ab12Cd"   = "arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003"
      "arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/app/two-Ef34Gh"   = "arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000004"
      "arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/app/three-Gh56Ij" = "arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003"
    }
    database_iam_auth   = {
      resource_id = "db-ABCDEFGHIJKLMNOPQRSTUV0123"
      db_users    = ["sample_api"]
    }
  }
  expect_failures = [var.secret_kms_bindings]
}

# TF-W06 | V with the key in another account
run "vendor_foreign_cmk_refused" {
  command = plan
  variables {
    expected_scope      = {
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "999999999999"
    }
    name_prefix         = "demo-dev"
    application         = "vendor-datadog"
    cluster_name        = "demo-dev-eks"
    namespace           = "fixture-vendor"
    service_account     = "demo-datadog-secret-sync"
    identity_kind       = "vendor_secret_sync"
    secret_arns         = ["arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/vendor/datadog-Ab12Cd"]
    secret_kms_key_arns = []
    secret_kms_bindings = {
      "arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/vendor/datadog-Ab12Cd" = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-4000-8000-000000000003"
    }
    database_iam_auth   = null
  }
  expect_failures = [var.secret_kms_bindings]
}

# TF-W07 | A with legacy keys that do not match the explicit set
run "app_legacy_explicit_conflict" {
  command = plan
  variables {
    expected_scope      = {
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "999999999999"
    }
    name_prefix         = "demo-dev"
    application         = "sample-api"
    cluster_name        = "demo-dev-eks"
    namespace           = "demo-app"
    service_account     = "demo-application"
    identity_kind       = "application"
    secret_arns         = ["arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/app/one-Ab12Cd", "arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/app/two-Ef34Gh"]
    secret_kms_key_arns = ["arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003"]
    secret_kms_bindings = {
      "arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/app/one-Ab12Cd" = "arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003"
      "arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/app/two-Ef34Gh" = "arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000004"
    }
    database_iam_auth   = {
      resource_id = "db-ABCDEFGHIJKLMNOPQRSTUV0123"
      db_users    = ["sample_api"]
    }
  }
  expect_failures = [aws_iam_role.workload]
}

# TF-W07 | an application with database access only
run "application_db_only_no_secret" {
  command = plan
  variables {
    expected_scope      = {
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "999999999999"
    }
    name_prefix         = "demo-dev"
    application         = "sample-api"
    cluster_name        = "demo-dev-eks"
    namespace           = "demo-app"
    service_account     = "demo-application"
    identity_kind       = "application"
    secret_arns         = []
    secret_kms_key_arns = []
    secret_kms_bindings = {}
    database_iam_auth   = {
      resource_id = "db-ABCDEFGHIJKLMNOPQRSTUV0123"
      db_users    = ["sample_api"]
    }
  }

  assert {
    condition     = jsonencode(jsondecode(aws_iam_role_policy.workload.policy)) == jsonencode({ Version = "2012-10-17", Statement = [{ Sid = "ConnectAsApplicationDatabaseUsers", Effect = "Allow", Action = ["rds-db:connect"], Resource = ["arn:aws:rds-db:ca-central-1:999999999999:dbuser:db-ABCDEFGHIJKLMNOPQRSTUV0123/sample_api"] }] })
    error_message = "Only the database statement."
  }

  assert {
    condition     = output.binding.kms_binding_mode == "none" && length(output.binding.secret_arns) == 0
    error_message = "No secret and no key are bound."
  }
}

# TF-W07 | a separate V-shaped purpose; reuse of one role by two rendered modules is a B12B / SEC-04 check
run "vendor_single_role_isolation" {
  command = plan
  override_resource {
    target          = aws_iam_role.workload
    override_during = plan
    values          = { arn = "arn:aws:iam::999999999999:role/demo-dev-role-vendor-splunk" }
  }
  variables {
    expected_scope      = {
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "999999999999"
    }
    name_prefix         = "demo-dev"
    application         = "vendor-splunk"
    cluster_name        = "demo-dev-eks"
    namespace           = "fixture-vendor"
    service_account     = "demo-splunk-secret-sync"
    identity_kind       = "vendor_secret_sync"
    secret_arns         = ["arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/vendor/splunk-Ef34Gh"]
    secret_kms_key_arns = []
    secret_kms_bindings = {
      "arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/vendor/splunk-Ef34Gh" = "arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000004"
    }
    database_iam_auth   = null
  }

  assert {
    condition     = aws_iam_role.workload.name == "demo-dev-role-vendor-splunk" && aws_eks_pod_identity_association.workload.role_arn == "arn:aws:iam::999999999999:role/demo-dev-role-vendor-splunk"
    error_message = "The second purpose has its own role name and mock ARN."
  }

  assert {
    condition     = jsonencode(jsondecode(aws_iam_role_policy.workload.policy)) == jsonencode({ Version = "2012-10-17", Statement = [{ Sid = "ReadApplicationSecrets", Effect = "Allow", Action = ["secretsmanager:GetSecretValue", "secretsmanager:DescribeSecret"], Resource = ["arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/vendor/splunk-Ef34Gh"] }, { Sid = "DecryptSecretsViaSecretsManager1", Effect = "Allow", Action = ["kms:Decrypt"], Resource = ["arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000004"], Condition = { StringEquals = { "kms:ViaService" = "secretsmanager.ca-central-1.amazonaws.com", "kms:EncryptionContext:SecretARN" = ["arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/vendor/splunk-Ef34Gh"] } } }] })
    error_message = "The second purpose reads only its own secret and key."
  }

  assert {
    condition     = jsonencode(jsondecode(aws_iam_role.workload.assume_role_policy)) == jsonencode({ Version = "2012-10-17", Statement = [{ Sid = "EksPodIdentityForOneServiceAccount", Effect = "Allow", Principal = { Service = "pods.eks.amazonaws.com" }, Action = ["sts:AssumeRole", "sts:TagSession"], Condition = { StringEquals = { "aws:RequestTag/eks-cluster-arn" = "arn:aws:eks:ca-central-1:999999999999:cluster/demo-dev-eks", "aws:RequestTag/eks-cluster-name" = "demo-dev-eks", "aws:RequestTag/kubernetes-namespace" = "fixture-vendor", "aws:RequestTag/kubernetes-service-account" = "demo-splunk-secret-sync" } } }] })
    error_message = "The trust is bound to the second purpose's dedicated ServiceAccount."
  }
}

# TF-W08 (ADD) | A with legacy keys equal to the explicit key set: explicit pairs are never widened to every key x every secret
run "app_explicit_pairs_override_legacy" {
  command = plan
  variables {
    expected_scope      = {
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "999999999999"
    }
    name_prefix         = "demo-dev"
    application         = "sample-api"
    cluster_name        = "demo-dev-eks"
    namespace           = "demo-app"
    service_account     = "demo-application"
    identity_kind       = "application"
    secret_arns         = ["arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/app/one-Ab12Cd", "arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/app/two-Ef34Gh"]
    secret_kms_key_arns = ["arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003", "arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000004"]
    secret_kms_bindings = {
      "arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/app/one-Ab12Cd" = "arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003"
      "arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/app/two-Ef34Gh" = "arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000004"
    }
    database_iam_auth   = {
      resource_id = "db-ABCDEFGHIJKLMNOPQRSTUV0123"
      db_users    = ["sample_api"]
    }
  }

  assert {
    condition     = jsonencode(jsondecode(aws_iam_role_policy.workload.policy)) == jsonencode({ Version = "2012-10-17", Statement = [{ Sid = "ReadApplicationSecrets", Effect = "Allow", Action = ["secretsmanager:GetSecretValue", "secretsmanager:DescribeSecret"], Resource = ["arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/app/one-Ab12Cd", "arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/app/two-Ef34Gh"] }, { Sid = "DecryptSecretsViaSecretsManager1", Effect = "Allow", Action = ["kms:Decrypt"], Resource = ["arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003"], Condition = { StringEquals = { "kms:ViaService" = "secretsmanager.ca-central-1.amazonaws.com", "kms:EncryptionContext:SecretARN" = ["arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/app/one-Ab12Cd"] } } }, { Sid = "DecryptSecretsViaSecretsManager2", Effect = "Allow", Action = ["kms:Decrypt"], Resource = ["arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000004"], Condition = { StringEquals = { "kms:ViaService" = "secretsmanager.ca-central-1.amazonaws.com", "kms:EncryptionContext:SecretARN" = ["arn:aws:secretsmanager:ca-central-1:999999999999:secret:demo/dev/app/two-Ef34Gh"] } } }, { Sid = "ConnectAsApplicationDatabaseUsers", Effect = "Allow", Action = ["rds-db:connect"], Resource = ["arn:aws:rds-db:ca-central-1:999999999999:dbuser:db-ABCDEFGHIJKLMNOPQRSTUV0123/sample_api"] }] })
    error_message = "Explicit pairs win; no key is extended to the other secret."
  }

  assert {
    condition     = output.binding.kms_binding_mode == "explicit"
    error_message = "Explicit mode is reported."
  }
}
