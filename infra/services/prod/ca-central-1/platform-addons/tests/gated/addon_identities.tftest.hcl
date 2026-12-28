# gate preimpl-eks-addons.tf var.eks_cluster_addons == null
# gate preimpl-identities.tf var.karpenter_controller == null
# gate preimpl-identities.tf var.workload_identity == null
# gate preimpl-identities.tf var.vendor_secret_sync_identity == null
# gate preimpl-identities.tf var.eck_workload_identity == null
# gate preimpl-addon-identities.tf var.platform_addon_identities == null
# Offline plan behind the gates: one identity per component of the cluster. The repository keeps every gate closed. All identifiers are dummies.
mock_provider "aws" {
  mock_data "aws_partition" {
    defaults = { partition = "aws" }
  }
}

variables {
  scope                          = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
  w1_consumer_scope              = { project = "project", account_id = "111111111111" }
  technology_selection_reference = { cloud_provider = "aws", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, selection = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "elastic_stack", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "f9ba7fbcc76989a79ad86f085990e82fee25520e3b41ef9368b444b5c9de0a8a" } }
  selection_receipt_candidate    = { edge = "E102", producer_commit = "0000000000000000000000000000000000000000", producer_tree = "0000000000000000000000000000000000000000", selection_sha256 = "f9ba7fbcc76989a79ad86f085990e82fee25520e3b41ef9368b444b5c9de0a8a", payload_sha256 = "6bb4cf9f55961a871fbf907c6a6dfea44cdc71b94fc399304ea8a0b1eb5f866c", expires_at = "2099-12-31T23:59:59Z" }

  compute_reference = {
    schema_version      = 1, scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, cluster_name = "project-prod-eks", cluster_arn = "arn:aws:eks:ca-central-1:111111111111:cluster/project-prod-eks"
    kubernetes_version  = "1.35", node_role_arn = "arn:aws:iam::111111111111:role/project-prod-role-eks-node", node_security_group_id = "sg-00000000000000002", vpc_id = "vpc-00000000000000001"
    cluster_subnet_keys = ["private1", "private2"], core_node_subnet_keys = ["private1", "private2"], active_workload_az = "ca-central-1a"
    core_node_group_arn = "arn:aws:eks:ca-central-1:111111111111:nodegroup/project-prod-eks/project-prod-ng/00000000-0000-0000-0000-000000000001"
  }
  compute_network_reference = {
    interface_version     = 2, scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, vpc_id = "vpc-00000000000000001", routing_mode = "per_az"
    private_subnet_ids    = { private1 = "subnet-00000000000000001", private2 = "subnet-00000000000000002" }
    public_subnet_ids     = { public1 = "subnet-00000000000000005", public2 = "subnet-00000000000000006" }
    subnet_azs            = { private = { private1 = "ca-central-1a", private2 = "ca-central-1b" } }
    subnet_az_ids         = { private = { private1 = "cac1-az1", private2 = "cac1-az2" } }
    nat_gateway_ids_by_az = { ca-central-1a = "nat-00000000000000001", ca-central-1b = "nat-00000000000000002" }
  }
  compute_key_ref = { keys = { logs = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001", alias_name = "alias/project-prod-kms-logs" }, data = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000002", alias_name = "alias/project-prod-kms-data" }, ops = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003", alias_name = "alias/project-prod-kms-ops" }, security = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000004", alias_name = "alias/project-prod-kms-security" }, backup = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000005", alias_name = "alias/project-prod-kms-backup" }, eks-secrets = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000006", alias_name = "alias/project-prod-kms-eks-secrets" } } }

  eks_cluster_addons = {
    pod_identity_agent_addon_version = "v1.3.10-eksbuild.2"
    ebs_csi_driver                   = { addon_version = "v1.50.1-eksbuild.1", kms_key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000002" }
  }
  karpenter_controller = { node_role_arn = "arn:aws:iam::111111111111:role/project-prod-role-eks-node", queue_kms_key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003" }
  workload_identity = {
    sample-api = {
      namespace           = "project-app"
      service_account     = "project-application"
      secret_arns         = ["arn:aws:secretsmanager:ca-central-1:111111111111:secret:/project/prod/app/config-AbCdEf"]
      secret_kms_bindings = { "arn:aws:secretsmanager:ca-central-1:111111111111:secret:/project/prod/app/config-AbCdEf" = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000004" }
      database_iam_auth   = { resource_id = "cluster-ABCDEFGHIJKLMNOPQRSTUV0123", db_users = ["sample_api"] }
    }
  }
  vendor_secret_sync_identity = {
    datadog-agent    = { secret_arn = "arn:aws:secretsmanager:ca-central-1:111111111111:secret:/project/prod/vendor/datadog-agent-AbCdEf", encryption_mode = "customer_managed", kms_key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000004" }
    datadog-relay    = { secret_arn = "arn:aws:secretsmanager:ca-central-1:111111111111:secret:/project/prod/vendor/datadog-relay-AbCdEf", encryption_mode = "aws_managed" }
    datadog-operator = { secret_arn = "arn:aws:secretsmanager:ca-central-1:111111111111:secret:/project/prod/vendor/datadog-operator-AbCdEf", encryption_mode = "aws_managed" }
  }
  eck_workload_identity = {
    selection_reference = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "elastic_stack", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "f9ba7fbcc76989a79ad86f085990e82fee25520e3b41ef9368b444b5c9de0a8a" }
    snapshot = {
      oidc_provider_arn = "arn:aws:iam::111111111111:oidc-provider/oidc.eks.ca-central-1.amazonaws.com/id/TESTISSUER"
      bucket_arn        = "arn:aws:s3:::project-prod-s3-elastic-snapshots"
      encryption_mode   = "sse_kms"
      kms_key_arn       = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000002"
    }
  }
  workload_pki_reference = {
    schema_version = 1, status = "BLOCKED", activation_permitted = false, purpose = "workload", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
    pki_ref = {
      root_ca_arn                = "arn:aws:acm-pca:ca-central-1:111111111111:certificate-authority/00000000-0000-0000-0000-000000000001"
      subordinate_ca_arn         = "arn:aws:acm-pca:ca-central-1:111111111111:certificate-authority/00000000-0000-0000-0000-000000000002"
      certificate_parameter_name = "/project/prod/ca-central-1/pki/backend-client-certificate-arn"
    }
  }
  dbt_warehouse_reference = {
    schema_version = 1, status = "BLOCKED", activation_permitted = false, scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, vpc_id = "vpc-00000000000000001"
    warehouse_ref = {
      namespace_arn  = "arn:aws:redshift-serverless:ca-central-1:111111111111:namespace/00000000-0000-0000-0000-000000000001"
      workgroup_arn  = "arn:aws:redshift-serverless:ca-central-1:111111111111:workgroup/00000000-0000-0000-0000-000000000002"
      workgroup_name = "project-prod-warehouse"
    }
  }
  platform_addon_identities = {
    privateca_ca_arn        = "arn:aws:acm-pca:ca-central-1:111111111111:certificate-authority/00000000-0000-0000-0000-000000000002"
    signed_repository_names = ["project-prod-ecr-sample-api"]
    dbt_workgroup_arn       = "arn:aws:redshift-serverless:ca-central-1:111111111111:workgroup/00000000-0000-0000-0000-000000000002"
  }
}

run "every_component_has_its_own_identity" {
  command = plan
  assert {
    condition     = output.karpenter_controller_candidate["candidate"].interruption_queue_name == "project-prod-sqs-karpenter" && output.workload_identity_candidate["sample-api"].binding.kms_binding_mode == "explicit"
    error_message = "The node controller and the application use their own role and key binding."
  }
  assert {
    condition     = output.vendor_secret_sync_identity_candidate["datadog-agent"].binding.namespace == "datadog" && output.vendor_secret_sync_identity_candidate["datadog-relay"].binding.service_account == "project-datadog-relay-secret-sync" && output.vendor_secret_sync_identity_candidate["datadog-operator"].binding.service_account == "project-datadog-operator-secret-sync"
    error_message = "Every vendor secret has a synchronizer of its own in the namespace of the contract."
  }
  assert {
    condition     = output.eck_workload_identity_candidate["candidate"].snapshot_binding.service_account == "project-es-snapshot" && output.platform_addon_identities_candidate["candidate"].bindings["dbt"].namespace == "project-data" && length(output.platform_addon_identities_candidate["candidate"].bindings) == 3
    error_message = "Snapshots, certificates, signatures and the warehouse jobs are bound to one ServiceAccount each."
  }
}

run "a_controller_for_other_nodes_is_refused" {
  command = plan
  variables {
    karpenter_controller = { node_role_arn = "arn:aws:iam::111111111111:role/other" }
  }
  expect_failures = [var.karpenter_controller]
}

run "a_vendor_cannot_share_the_secret_of_the_application" {
  command = plan
  variables {
    vendor_secret_sync_identity = {
      datadog-agent = { secret_arn = "arn:aws:secretsmanager:ca-central-1:111111111111:secret:/project/prod/app/config-AbCdEf", encryption_mode = "aws_managed" }
    }
  }
  expect_failures = [var.vendor_secret_sync_identity]
}

run "database_users_of_another_engine_are_refused" {
  command = plan
  variables {
    workload_identity = {
      sample-api = { namespace = "project-app", service_account = "project-application", database_iam_auth = { resource_id = "db-ABCDEFGHIJKLMNOPQRSTUV0123", db_users = ["sample_api"] } }
    }
  }
  expect_failures = [var.workload_identity]
}
