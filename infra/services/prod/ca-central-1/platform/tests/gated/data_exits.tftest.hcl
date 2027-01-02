# gate variables.tf var.network_policy_enforcement == null
# gate database-egress.tf var.database_egress_reference == null
# gate search-egress.tf var.search_egress_reference == null
# gate streaming-egress.tf var.streaming_egress_reference == null
# gate warehouse-egress.tf var.warehouse_egress_reference == null
# Offline plan behind the gates: the only exits from the nodes to the database, search, stream and warehouse. The repository keeps every gate closed. All identifiers are dummies.
mock_provider "aws" {
  override_during = plan
  mock_resource "aws_eks_cluster" {
    defaults = { "arn" : "arn:aws:eks:ca-central-1:111111111111:cluster/test-prod-eks", "id" : "test-prod-eks", "endpoint" : "https://TEST.gr7.ca-central-1.eks.amazonaws.com", "certificate_authority" : [{ "data" : "VEVTVC1QVUJMSUMtQ0E=" }], "identity" : [{ "oidc" : [{ "issuer" : "https://oidc.eks.ca-central-1.amazonaws.com/id/TESTISSUER" }] }], "vpc_config" : { "vpc_id" : "vpc-0123456789abcdef0", "cluster_security_group_id" : "sg-00000000000000003" } }
  }
}
override_resource {
  target          = module.eks_platform.aws_security_group.cluster
  override_during = plan
  values          = { "id" : "sg-00000000000000001" }
}
override_resource {
  target          = module.eks_platform.aws_security_group.nodes
  override_during = plan
  values          = { "id" : "sg-00000000000000002" }
}
override_resource {
  target          = module.eks_platform.aws_launch_template.nodes
  override_during = plan
  values          = { "id" : "lt-00000000000000001", "latest_version" : 1 }
}
override_resource {
  target          = module.eks_platform.aws_iam_openid_connect_provider.cluster
  override_during = plan
  values          = { "arn" : "arn:aws:iam::111111111111:oidc-provider/oidc.eks.ca-central-1.amazonaws.com/id/TESTISSUER" }
}
override_resource {
  target          = module.eks_platform.aws_eks_node_group.this
  override_during = plan
  values          = { "arn" : "arn:aws:eks:ca-central-1:111111111111:nodegroup/test-prod-eks/test-prod-ng/00000000-0000-0000-0000-000000000001" }
}
override_resource {
  target          = module.eks_platform.aws_cloudwatch_log_group.cluster
  override_during = plan
  values          = { "arn" : "arn:aws:logs:ca-central-1:111111111111:log-group:/aws/eks/test-prod-eks/cluster" }
}
override_resource {
  target          = module.eks_platform.aws_eks_access_entry.bootstrap
  override_during = plan
  values          = { "access_entry_arn" : "arn:aws:eks:ca-central-1:111111111111:access-entry/test-prod-eks/role/test-platform-bootstrap/00000000" }
}
override_resource {
  target          = module.eks_platform.aws_iam_role.cluster
  override_during = plan
  values          = { "arn" : "arn:aws:iam::111111111111:role/test-prod-role-eks-cluster" }
}
override_resource {
  target          = module.eks_platform.aws_iam_role.nodes
  override_during = plan
  values          = { "arn" : "arn:aws:iam::111111111111:role/test-prod-role-eks-node" }
}
override_resource {
  target          = module.eks_platform.aws_iam_role.cni
  override_during = plan
  values          = { "arn" : "arn:aws:iam::111111111111:role/test-prod-role-cni" }
}
override_resource {
  target          = module.eks_platform.aws_eks_addon.vpc_cni
  override_during = plan
  values          = { "arn" : "arn:aws:eks:ca-central-1:111111111111:addon/test-prod-eks/vpc-cni/00000000-0000-0000-0000-000000000001" }
}
override_resource {
  target          = module.eks_platform.aws_eks_addon.kube_proxy
  override_during = plan
  values          = { "arn" : "arn:aws:eks:ca-central-1:111111111111:addon/test-prod-eks/kube-proxy/00000000-0000-0000-0000-000000000001" }
}
override_resource {
  target          = module.eks_platform.aws_eks_addon.coredns
  override_during = plan
  values          = { "arn" : "arn:aws:eks:ca-central-1:111111111111:addon/test-prod-eks/coredns/00000000-0000-0000-0000-000000000001" }
}

override_resource {
  target          = module.private_ingress.aws_lb.this
  override_during = plan
  values          = { "arn" : "arn:aws:elasticloadbalancing:ca-central-1:111111111111:loadbalancer/net/test-prod-nlb/0123456789abcdef", "dns_name" : "test-prod-nlb.example.elb.amazonaws.com", "zone_id" : "ZTESTZONE", "vpc_id" : "vpc-0123456789abcdef0" }
}

override_resource {
  target          = module.private_ingress.aws_lb_target_group.gateway
  override_during = plan
  values          = { "arn" : "arn:aws:elasticloadbalancing:ca-central-1:111111111111:targetgroup/test-prod-tg-gw/0123456789abcdef" }
}

override_resource {
  target          = module.private_ingress.aws_lb_listener.https_passthrough
  override_during = plan
  values          = { "arn" : "arn:aws:elasticloadbalancing:ca-central-1:111111111111:listener/net/test-prod-nlb/0123456789abcdef/0123456789abcdef" }
}

override_resource {
  target          = module.private_ingress.aws_security_group.nlb
  override_during = plan
  values          = { "id" : "sg-00000000000000101" }
}

override_resource {
  target          = module.private_ingress.aws_security_group.vpc_link_client
  override_during = plan
  values          = { "id" : "sg-00000000000000102" }
}
override_resource {
  target          = module.private_ingress.aws_iam_role.controller
  override_during = plan
  values          = { arn = "arn:aws:iam::111111111111:role/test-prod-role-lbc" }
}

variables {
  ingress_subnet_key                = "private-a"
  gateway_target_port               = 8443
  node_https_egress_prefix_list_ids = []
  network_reference                 = { "interface_version" : 1, "scope" : { "environment" : "prod", "partition" : "aws", "region" : "ca-central-1", "account_id" : "111111111111" }, "routing_mode" : "per_az", "vpc_id" : "vpc-0123456789abcdef0", "vpc_cidr" : "10.70.0.0/16", "private_subnet_ids" : { "private-a" : "subnet-00000000000000001", "private-b" : "subnet-00000000000000002" }, "public_subnet_ids" : { "public-a" : "subnet-00000000000000003" }, "subnet_azs" : { "private" : { "private-a" : "ca-central-1a", "private-b" : "ca-central-1b" } }, "private_route_table_ids_by_subnet" : { "private-a" : "rtb-00000000000000001", "private-b" : "rtb-00000000000000002" }, "public_route_table_id" : "rtb-00000000000000003", "nat_gateway_ids_by_az" : { "ca-central-1a" : "nat-00000000000000001", "ca-central-1b" : "nat-00000000000000002" } }
  project                           = "test"
  kubernetes_version                = "1.34"
  service_ipv4_cidr                 = "172.20.0.0/16"
  cluster_subnet_keys               = ["private-a", "private-b"]
  node_group                        = { "subnet_keys" : ["private-a", "private-b"], "instance_type" : "m6i.large", "ami_type" : "AL2023_x86_64_STANDARD", "release_version" : "1.34.0-20260101", "disk_size_gib" : 30, "min_size" : 2, "desired_size" : 2, "max_size" : 4 }
  bootstrap_admin_role_arn          = "arn:aws:iam::111111111111:role/test-platform-bootstrap"
  api_client_cidrs                  = ["10.70.20.0/24"]
  node_https_egress_cidrs           = ["203.0.113.0/24"]
  addon_versions                    = { "vpc_cni" : "v1.20.0-eksbuild.1", "coredns" : "v1.12.0-eksbuild.1", "kube_proxy" : "v1.34.0-eksbuild.1" }
  aws_account_id                    = "111111111111"
  cluster_kms_key_arn               = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001"
  cluster_log_kms_key_arn           = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000002"
  active_workload_az                = "ca-central-1a"

  w1_consumer_scope              = { project = "test", account_id = "111111111111" }
  technology_selection_reference = { cloud_provider = "aws", scope = { project = "test", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, selection = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "amazon_opensearch_service", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "20177e91cddb65e24714d06a5d4a11ae074137007d58e5f6813e7c69ad98e51f" } }
  selection_receipt_candidate    = { edge = "E103", producer_commit = "0000000000000000000000000000000000000000", producer_tree = "0000000000000000000000000000000000000000", selection_sha256 = "20177e91cddb65e24714d06a5d4a11ae074137007d58e5f6813e7c69ad98e51f", payload_sha256 = "a5124561afc59e3204050f4007094af5dd3c9d85b4ba5868d24b19648807cd65", expires_at = "2099-12-31T23:59:59Z" }
  network_policy_enforcement     = { mode = "standard", runtime_contract = "np2b-v6", approval_id = "OD-SYNTHETIC-01" }
  database_egress_reference = {
    schema_version                     = 1, status = "BLOCKED", scope = { project = "test", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, vpc_id = "vpc-0123456789abcdef0", engine = "aurora_postgresql", security_group_id = "sg-00000000000000011"
    approved_source_security_group_ids = { eks-node = "sg-00000000000000002" }
    client_tls_contract                = { port = 5432, server_tls_required = true, client_sslmode = "verify-full", ca_source = "AWS RDS regional CA bundle" }
  }
  search_egress_reference = {
    schema_version = 1, status = "BLOCKED", scope = { project = "test", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, vpc_id = "vpc-0123456789abcdef0", activation_permitted = false
    boundaries = {
      a4-data   = { security_group_id = "sg-00000000000000012", approved_source_security_group_ids = { eks-node = "sg-00000000000000002", emr = "sg-00000000000000013" }, port = 443, protocol = "tcp", tls_required = true }
      ai-vector = { security_group_id = "sg-00000000000000014", approved_source_security_group_ids = { eks-node = "sg-00000000000000002" }, port = 443, protocol = "tcp", tls_required = true }
    }
  }
  streaming_egress_reference = {
    schema_version                     = 1, scope = { project = "test", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, vpc_id = "vpc-0123456789abcdef0", broker_security_group_id = "sg-00000000000000015", application_client = true
    application_node_security_group_id = "sg-00000000000000002"
  }
  warehouse_egress_reference = {
    schema_version                     = 1, status = "BLOCKED", scope = { project = "test", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, vpc_id = "vpc-0123456789abcdef0", security_group_id = "sg-00000000000000016"
    approved_source_security_group_ids = { eks-node = "sg-00000000000000002" }
    client_tls_contract                = { port = 5439, server_tls_required = true, client_sslmode = "verify-full", ca_source = "AWS Redshift CA bundle" }
  }
}

run "each_data_service_has_one_exit" {
  command = plan
  assert {
    condition     = output.database_egress_candidate.destination_security_group_id == "sg-00000000000000011" && output.warehouse_egress_candidate.destination_security_group_id == "sg-00000000000000016" && aws_vpc_security_group_egress_rule.streaming_msk["candidate"].from_port == 9098
    error_message = "PostgreSQL, Redshift and Kafka are reached on their own port and group."
  }
  assert {
    condition     = jsonencode(sort(keys(output.search_egress_candidate.rules))) == jsonencode(["a4-data", "ai-vector"]) && output.search_egress_candidate.rules["a4-data"].source_security_group_id == "sg-00000000000000002"
    error_message = "The two search domains have separate rules from the nodes of this cluster."
  }
}

run "a_boundary_for_other_nodes_is_refused" {
  command = plan
  variables {
    database_egress_reference = {
      schema_version                     = 1, status = "BLOCKED", scope = { project = "test", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, vpc_id = "vpc-0123456789abcdef0", engine = "aurora_postgresql", security_group_id = "sg-00000000000000011"
      approved_source_security_group_ids = { eks-node = "sg-00000000000000099" }
      client_tls_contract                = { port = 5432, server_tls_required = true, client_sslmode = "verify-full", ca_source = "AWS RDS regional CA bundle" }
    }
  }
  expect_failures = [aws_vpc_security_group_egress_rule.database]
}

run "a_vector_search_that_is_not_selected_is_refused" {
  command = plan
  variables {
    w1_consumer_scope              = { project = "test", account_id = "111111111111" }
    technology_selection_reference = { cloud_provider = "aws", scope = { project = "test", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, selection = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "b8ca0286b2a1ddd7ab7387c66a257c412729b6c12c631f07143a094edfedb76a" } }
    selection_receipt_candidate    = { edge = "E103", producer_commit = "0000000000000000000000000000000000000000", producer_tree = "0000000000000000000000000000000000000000", selection_sha256 = "b8ca0286b2a1ddd7ab7387c66a257c412729b6c12c631f07143a094edfedb76a", payload_sha256 = "275be38e218f5e42f39c65cad6352a2138b4fcff6b67858d01a4c1e8166ba55e", expires_at = "2099-12-31T23:59:59Z" }
  }
  expect_failures = [var.search_egress_reference]
}
