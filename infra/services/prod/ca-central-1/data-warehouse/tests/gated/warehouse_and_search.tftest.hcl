# gate preimpl-redshift-warehouse.tf var.redshift_warehouse == null
# gate search-boundary.tf var.data_search_domain == null
# gate preimpl-ai-search.tf var.ai_search_collection == null
# gate infra/stacks/data-warehouse/main.tf.json var.prepared_search_configuration == null
# gate infra/modules/opensearch/main.tf.json var.prepared_search_configuration == null
# Offline plan behind the gates: the warehouse in three zones, the search domain and the vector collection. The repository keeps every gate closed. All identifiers are dummies.
mock_provider "aws" {
  mock_data "aws_iam_policy_document" {
    defaults = { json = "{\"Version\":\"2012-10-17\",\"Statement\":[]}" }
  }
}

variables {
  scope                          = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
  w1_consumer_scope              = { project = "project", account_id = "111111111111" }
  technology_selection_reference = { cloud_provider = "aws", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, selection = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "amazon_opensearch_service", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "20177e91cddb65e24714d06a5d4a11ae074137007d58e5f6813e7c69ad98e51f" } }
  selection_receipt_candidate    = { edge = "E095", producer_commit = "0000000000000000000000000000000000000000", producer_tree = "0000000000000000000000000000000000000000", selection_sha256 = "20177e91cddb65e24714d06a5d4a11ae074137007d58e5f6813e7c69ad98e51f", payload_sha256 = "412411aa2a2379a01a6066c1487164bf93e038a82e75642e959c06caf0c898c0", expires_at = "2099-12-31T23:59:59Z" }

  warehouse_network_reference = {
    interface_version = 1, scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, vpc_id = "vpc-00000000000000001", vpc_cidr = "10.40.0.0/16"
    subnets = {
      "private/private1" = { tier = "private", subnet_key = "private1", subnet_id = "subnet-00000000000000001", vpc_id = "vpc-00000000000000001", cidr_block = "10.40.16.0/24", availability_zone = "ca-central-1a", availability_zone_id = "cac1-az1", route_table_id = "rtb-00000000000000001", planning_status = "within_static_ceiling", planned_remaining_ipv4 = 200, required_free_ipv4 = 21 }
      "private/private2" = { tier = "private", subnet_key = "private2", subnet_id = "subnet-00000000000000002", vpc_id = "vpc-00000000000000001", cidr_block = "10.40.17.0/24", availability_zone = "ca-central-1b", availability_zone_id = "cac1-az2", route_table_id = "rtb-00000000000000001", planning_status = "within_static_ceiling", planned_remaining_ipv4 = 200, required_free_ipv4 = 21 }
      "warehouse/wh1"    = { tier = "warehouse", subnet_key = "wh1", subnet_id = "subnet-00000000000000003", vpc_id = "vpc-00000000000000001", cidr_block = "10.40.30.0/24", availability_zone = "ca-central-1a", availability_zone_id = "cac1-az1", route_table_id = "rtb-00000000000000009", planning_status = "within_static_ceiling", planned_remaining_ipv4 = 200, required_free_ipv4 = 21 }
      "warehouse/wh2"    = { tier = "warehouse", subnet_key = "wh2", subnet_id = "subnet-00000000000000004", vpc_id = "vpc-00000000000000001", cidr_block = "10.40.31.0/24", availability_zone = "ca-central-1b", availability_zone_id = "cac1-az2", route_table_id = "rtb-00000000000000009", planning_status = "within_static_ceiling", planned_remaining_ipv4 = 200, required_free_ipv4 = 21 }
      "warehouse/wh3"    = { tier = "warehouse", subnet_key = "wh3", subnet_id = "subnet-00000000000000005", vpc_id = "vpc-00000000000000001", cidr_block = "10.40.32.0/24", availability_zone = "ca-central-1d", availability_zone_id = "cac1-az4", route_table_id = "rtb-00000000000000009", planning_status = "within_static_ceiling", planned_remaining_ipv4 = 200, required_free_ipv4 = 21 }
    }
  }
  warehouse_endpoint_reference = {
    scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, activation_permitted = false
    connection = {
      interface_version = 1, vpc_id = "vpc-00000000000000001"
      gateway = {
        s3 = {
          endpoint_id                         = "vpce-00000000000000010", service_name = "com.amazonaws.ca-central-1.s3", endpoint_type = "Gateway", prefix_list_id = "pl-00000000000000001"
          configured_warehouse_route_table_id = "rtb-00000000000000009", configured_route_table_ids = ["rtb-00000000000000001", "rtb-00000000000000009"]
          observed_route_table_ids            = [], policy_mode = "structured", configured_policy_sha256 = "0000000000000000000000000000000000000000000000000000000000000000"
        }
      }
      interface = {
        secretsmanager = { endpoint_id = "vpce-00000000000000011", service_name = "com.amazonaws.ca-central-1.secretsmanager", endpoint_type = "Interface", private_dns_enabled = true, security_group_ids = ["sg-00000000000000021"], configured_source_private_subnet_keys = ["private1", "private2"], policy_mode = "service_default", configured_policy_sha256 = null }
      }
    }
  }
  warehouse_compute_reference = {
    schema_version = 1, status = "BLOCKED", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, vpc_id = "vpc-00000000000000001", cluster_name = "project-prod-eks"
    cluster_arn    = "arn:aws:eks:ca-central-1:111111111111:cluster/project-prod-eks", node_security_group_id = "sg-00000000000000002"
  }
  warehouse_storage_reference = {
    schema_version        = 1, status = "BLOCKED", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
    buckets               = { data-raw = { bucket_name = "project-prod-s3-data-raw", bucket_arn = "arn:aws:s3:::project-prod-s3-data-raw" }, data-processed = { bucket_name = "project-prod-s3-data-processed", bucket_arn = "arn:aws:s3:::project-prod-s3-data-processed" } }
    kms_domain_by_purpose = { data-raw = "data", data-processed = "data" }
  }
  warehouse_key_ref = { keys = { logs = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001", alias_name = "alias/project-prod-kms-logs" }, data = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000002", alias_name = "alias/project-prod-kms-data" }, ops = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003", alias_name = "alias/project-prod-kms-ops" }, security = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000004", alias_name = "alias/project-prod-kms-security" }, backup = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000005", alias_name = "alias/project-prod-kms-backup" }, eks-secrets = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000006", alias_name = "alias/project-prod-kms-eks-secrets" } } }
  warehouse_identity_ref = {
    roles                   = { search-master = "arn:aws:iam::111111111111:role/project-prod-role-search-master", search-application = "arn:aws:iam::111111111111:role/project-prod-role-search-application", vector-writer = "arn:aws:iam::111111111111:role/project-prod-role-vector-writer", vector-reader = "arn:aws:iam::111111111111:role/project-prod-role-vector-reader" }
    permission_boundary_arn = "arn:aws:iam::111111111111:policy/project-prod-policy-boundary-service"
  }

  redshift_warehouse = {
    vpc_id = "vpc-00000000000000001"
    subnets = {
      wh1 = { id = "subnet-00000000000000003", cidr_block = "10.40.30.0/24", az_id = "cac1-az1" }
      wh2 = { id = "subnet-00000000000000004", cidr_block = "10.40.31.0/24", az_id = "cac1-az2" }
      wh3 = { id = "subnet-00000000000000005", cidr_block = "10.40.32.0/24", az_id = "cac1-az4" }
    }
    supported_az_ids                  = ["cac1-az1", "cac1-az2", "cac1-az4"]
    allowed_source_security_group_ids = { eks-node = "sg-00000000000000002" }
    s3_prefix_list_id                 = "pl-00000000000000001"
    endpoint_security_group_id        = "sg-00000000000000021"
    namespace_kms_key_arn             = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000002"
    admin_secret_kms_key_arn          = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000004"
    read_prefixes                     = { "arn:aws:s3:::project-prod-s3-data-raw" = ["streaming/orders/"] }
    sink                              = { purpose = "data-raw", prefix = "streaming/orders/" }
    read_bucket_arns                  = ["arn:aws:s3:::project-prod-s3-data-raw"]
    write_bucket_arns                 = ["arn:aws:s3:::project-prod-s3-data-processed"]
    bucket_kms_key_arns               = ["arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000002"]
  }
  data_search_domain = {
    engine_version          = "OpenSearch_2.19"
    instance_type           = "r7g.large.search"
    instance_count          = 2
    volume_size             = 100
    subnet_keys             = ["private1", "private2"]
    master_role_key         = "search-master"
    application_role_key    = "search-application"
    application_index_names = ["orders"]
  }
  ai_search_collection = {
    kms_key_arn           = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000002"
    network               = { vpc_id = "vpc-00000000000000001", subnet_ids = ["subnet-00000000000000001", "subnet-00000000000000002"], approved_source_security_group_ids = { eks-node = "sg-00000000000000002" } }
    writer_role_keys      = ["vector-writer"]
    reader_role_keys      = ["vector-reader"]
    index_names           = ["ai-docs-v1"]
    writer_principal_arns = ["arn:aws:iam::111111111111:role/project-prod-role-vector-writer"]
    reader_principal_arns = ["arn:aws:iam::111111111111:role/project-prod-role-vector-reader"]
  }
}

run "warehouse_and_both_searches_stay_apart" {
  command = plan
  assert {
    condition     = output.redshift_warehouse_candidate["candidate"].topology.enhanced_vpc_routing && length(output.redshift_warehouse_candidate["candidate"].topology.az_ids) == 3 && output.redshift_warehouse_candidate["candidate"].security_exception == null
    error_message = "The warehouse uses three zones and needs no exception."
  }
  assert {
    condition     = output.data_search_reference_candidate.resources.master_role_arn == "arn:aws:iam::111111111111:role/project-prod-role-search-master" && join(",", output.ai_search_reference_candidate.data_access_boundary_candidate.writer_principal_arns) == "arn:aws:iam::111111111111:role/project-prod-role-vector-writer"
    error_message = "The search domain and the vector collection have roles of their own."
  }
  assert {
    condition     = join(",", sort(keys(output.search_boundary_reference_candidate.boundaries))) == "a4-data,ai-vector" && !output.search_boundary_reference_candidate.activation_permitted
    error_message = "The platform root receives one boundary per domain."
  }
}

run "one_role_for_master_and_application_is_refused" {
  command = plan
  variables {
    data_search_domain = {
      engine_version          = "OpenSearch_2.19"
      instance_type           = "r7g.large.search"
      instance_count          = 2
      volume_size             = 100
      subnet_keys             = ["private1", "private2"]
      master_role_key         = "search-master"
      application_role_key    = "search-master"
      application_index_names = ["orders"]
    }
  }
  expect_failures = [var.data_search_domain]
}
