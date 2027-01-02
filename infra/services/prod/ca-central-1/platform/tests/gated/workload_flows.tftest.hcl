# gate workload-flows.tf var.workload_flow_reference == null
# Offline plan behind the gate: the rules between nodes for the selected technologies. The repository keeps the gate closed. All identifiers are dummies.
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
  technology_selection_reference = { cloud_provider = "aws", scope = { project = "test", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, selection = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "b8ca0286b2a1ddd7ab7387c66a257c412729b6c12c631f07143a094edfedb76a" } }
  selection_receipt_candidate    = { edge = "E103", producer_commit = "0000000000000000000000000000000000000000", producer_tree = "0000000000000000000000000000000000000000", selection_sha256 = "b8ca0286b2a1ddd7ab7387c66a257c412729b6c12c631f07143a094edfedb76a", payload_sha256 = "275be38e218f5e42f39c65cad6352a2138b4fcff6b67858d01a4c1e8166ba55e", expires_at = "2099-12-31T23:59:59Z" }
  workload_flow_reference        = { schema_version = 1, scope = { project = "test", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, vpc_id = "vpc-0123456789abcdef0" }
}

run "the_default_selection_opens_exact_pairs" {
  command = plan
  assert {
    condition     = jsonencode({ for name, rule in aws_vpc_security_group_egress_rule.workload_node : name => rule.from_port }) == jsonencode({ alertmanager = 9093, app_metrics = 15020, application = 8080, cluster_agent = 5005, dns_metrics = 9153, grafana = 3000, kubelet = 10250, prometheus = 9090, telemetry = 4318 })
    error_message = "Only the ports of the selected technologies are open between nodes."
  }
  assert {
    condition     = jsonencode({ for name, rule in aws_vpc_security_group_egress_rule.workload_cluster : name => rule.from_port }) == jsonencode({ admission = 8443, metrics_api = 10251 })
    error_message = "The API server reaches the metrics API and the image admission."
  }
  assert {
    condition = alltrue([for name, rule in aws_vpc_security_group_egress_rule.workload_node :
      rule.to_port == rule.from_port && rule.ip_protocol == "tcp" &&
      rule.security_group_id == "sg-00000000000000002" && rule.referenced_security_group_id == "sg-00000000000000002" &&
      aws_vpc_security_group_ingress_rule.workload_node[name].security_group_id == "sg-00000000000000002" &&
      aws_vpc_security_group_ingress_rule.workload_node[name].referenced_security_group_id == "sg-00000000000000002" &&
      aws_vpc_security_group_ingress_rule.workload_node[name].from_port == rule.from_port &&
      aws_vpc_security_group_ingress_rule.workload_node[name].to_port == rule.from_port
    ])
    error_message = "Each rule between nodes names one port and the node group only, and has its counterpart."
  }
  assert {
    condition = alltrue([for name, rule in aws_vpc_security_group_egress_rule.workload_cluster :
      rule.to_port == rule.from_port && rule.ip_protocol == "tcp" &&
      rule.security_group_id == "sg-00000000000000001" && rule.referenced_security_group_id == "sg-00000000000000002" &&
      aws_vpc_security_group_ingress_rule.workload_cluster[name].security_group_id == "sg-00000000000000002" &&
      aws_vpc_security_group_ingress_rule.workload_cluster[name].referenced_security_group_id == "sg-00000000000000001" &&
      aws_vpc_security_group_ingress_rule.workload_cluster[name].from_port == rule.from_port &&
      aws_vpc_security_group_ingress_rule.workload_cluster[name].to_port == rule.from_port
    ])
    error_message = "Each rule from the API server names one port and both groups, and has its counterpart."
  }
}

run "vault_and_kafka_open_only_when_selected" {
  command = plan
  variables {
    technology_selection_reference = { cloud_provider = "aws", scope = { project = "test", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, selection = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "self_managed_kafka", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "hashicorp_vault", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "d2b7cd2aa343714a092b39f98cd3f89d562f8a788987e9794a6ab3f9058f8cc8" } }
    selection_receipt_candidate    = { edge = "E103", producer_commit = "0000000000000000000000000000000000000000", producer_tree = "0000000000000000000000000000000000000000", selection_sha256 = "d2b7cd2aa343714a092b39f98cd3f89d562f8a788987e9794a6ab3f9058f8cc8", payload_sha256 = "357ca44acf9af05d7ea39ab14b32130c9204aa348f1dd77626c4264523a5a568", expires_at = "2099-12-31T23:59:59Z" }
  }
  assert {
    condition     = jsonencode({ for name, rule in aws_vpc_security_group_ingress_rule.workload_node : name => rule.from_port }) == jsonencode({ alertmanager = 9093, app_metrics = 15020, application = 8080, cluster_agent = 5005, dns_metrics = 9153, grafana = 3000, kafka_agent = 8443, kafka_connect = 8083, kafka_replication = 9091, kubelet = 10250, prometheus = 9090, telemetry = 4318, vault_api = 8200, vault_raft = 8201 })
    error_message = "Vault and Kafka add their own ports, and a shared port stays one rule."
  }
}

run "application_signals_needs_no_path_between_nodes" {
  command = plan
  variables {
    technology_selection_reference = { cloud_provider = "aws", scope = { project = "test", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, selection = { interface_version = 1, environment = "prod", or = { apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "amazon_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = false, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "ddba56d4f8c521eacb9d8c3ae4864026ceca679836fbc75fcde5cec85ced1786" } }
    selection_receipt_candidate    = { edge = "E103", producer_commit = "0000000000000000000000000000000000000000", producer_tree = "0000000000000000000000000000000000000000", selection_sha256 = "ddba56d4f8c521eacb9d8c3ae4864026ceca679836fbc75fcde5cec85ced1786", payload_sha256 = "05c203742c54de75b95c1c736aac3393f20cb872df1eb81f0eb8e427920a3246", expires_at = "2099-12-31T23:59:59Z" }
  }
  assert {
    condition     = jsonencode({ for name, rule in aws_vpc_security_group_ingress_rule.workload_node : name => rule.from_port }) == jsonencode({ application = 8080, kubelet = 10250 })
    error_message = "Only the reviewed ports of this technology join the two common rows."
  }
  assert {
    condition     = jsonencode(keys(aws_vpc_security_group_egress_rule.workload_node)) == jsonencode(keys(aws_vpc_security_group_ingress_rule.workload_node)) && jsonencode(keys(aws_vpc_security_group_egress_rule.workload_cluster)) == jsonencode(["admission", "metrics_api"])
    error_message = "Both directions hold the same rows, and the API server gains no port."
  }
}

run "dynatrace_needs_no_path_between_nodes" {
  command = plan
  variables {
    technology_selection_reference = { cloud_provider = "aws", scope = { project = "test", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, selection = { interface_version = 1, environment = "prod", or = { apm = "dynatrace", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "amazon_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = false, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "5275aa163c1a8217399e661c5e85878fceb31d32a2a9858ecbd70b110d504cc9" } }
    selection_receipt_candidate    = { edge = "E103", producer_commit = "0000000000000000000000000000000000000000", producer_tree = "0000000000000000000000000000000000000000", selection_sha256 = "5275aa163c1a8217399e661c5e85878fceb31d32a2a9858ecbd70b110d504cc9", payload_sha256 = "f6e283896b62dacec0ec3a324030b38689f060007630b9ce2404ac08292aac12", expires_at = "2099-12-31T23:59:59Z" }
  }
  assert {
    condition     = jsonencode({ for name, rule in aws_vpc_security_group_ingress_rule.workload_node : name => rule.from_port }) == jsonencode({ application = 8080, kubelet = 10250 })
    error_message = "Only the reviewed ports of this technology join the two common rows."
  }
  assert {
    condition     = jsonencode(keys(aws_vpc_security_group_egress_rule.workload_node)) == jsonencode(keys(aws_vpc_security_group_ingress_rule.workload_node)) && jsonencode(keys(aws_vpc_security_group_egress_rule.workload_cluster)) == jsonencode(["admission", "metrics_api"])
    error_message = "Both directions hold the same rows, and the API server gains no port."
  }
}

run "flux_opens_its_controllers" {
  command = plan
  variables {
    technology_selection_reference = { cloud_provider = "aws", scope = { project = "test", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, selection = { interface_version = 1, environment = "prod", or = { apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "flux_cd", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "amazon_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = false, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "2ee4bdd43e3424dd491a7b6dfad6323583da092108cb79e8b458cee88918ff21" } }
    selection_receipt_candidate    = { edge = "E103", producer_commit = "0000000000000000000000000000000000000000", producer_tree = "0000000000000000000000000000000000000000", selection_sha256 = "2ee4bdd43e3424dd491a7b6dfad6323583da092108cb79e8b458cee88918ff21", payload_sha256 = "0cb0235ebae35fd7629182a5c5a37fbfad5b6c0d6ea5ec6543ce71ed8253e1ef", expires_at = "2099-12-31T23:59:59Z" }
  }
  assert {
    condition     = jsonencode({ for name, rule in aws_vpc_security_group_ingress_rule.workload_node : name => rule.from_port }) == jsonencode({ application = 8080, kubelet = 10250, prometheus = 9090 })
    error_message = "Only the reviewed ports of this technology join the two common rows."
  }
  assert {
    condition     = jsonencode(keys(aws_vpc_security_group_egress_rule.workload_node)) == jsonencode(keys(aws_vpc_security_group_ingress_rule.workload_node)) && jsonencode(keys(aws_vpc_security_group_egress_rule.workload_cluster)) == jsonencode(["admission", "metrics_api"])
    error_message = "Both directions hold the same rows, and the API server gains no port."
  }
}

run "elastic_logs_open_the_stack" {
  command = plan
  variables {
    technology_selection_reference = { cloud_provider = "aws", scope = { project = "test", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, selection = { interface_version = 1, environment = "prod", or = { apm = "cloudwatch_application_signals", log_analytics = "elastic_stack", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "amazon_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = false, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "d0e8c3a808d04a66b66172350d4cd698fe134bccded108d49c6a4f1797cd8e88" } }
    selection_receipt_candidate    = { edge = "E103", producer_commit = "0000000000000000000000000000000000000000", producer_tree = "0000000000000000000000000000000000000000", selection_sha256 = "d0e8c3a808d04a66b66172350d4cd698fe134bccded108d49c6a4f1797cd8e88", payload_sha256 = "e14cb45d924c4bacabb16a2fee2315e2303186d5f2f70bda183708ed5d81e21b", expires_at = "2099-12-31T23:59:59Z" }
  }
  assert {
    condition     = jsonencode({ for name, rule in aws_vpc_security_group_ingress_rule.workload_node : name => rule.from_port }) == jsonencode({ application = 8080, elastic_http = 9200, elastic_transport = 9300, kibana = 5601, kubelet = 10250 })
    error_message = "Only the reviewed ports of this technology join the two common rows."
  }
  assert {
    condition     = jsonencode(keys(aws_vpc_security_group_egress_rule.workload_node)) == jsonencode(keys(aws_vpc_security_group_ingress_rule.workload_node)) && jsonencode(keys(aws_vpc_security_group_egress_rule.workload_cluster)) == jsonencode(["admission", "metrics_api"])
    error_message = "Both directions hold the same rows, and the API server gains no port."
  }
}

run "elastic_search_opens_the_stack" {
  command = plan
  variables {
    technology_selection_reference = { cloud_provider = "aws", scope = { project = "test", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, selection = { interface_version = 1, environment = "prod", or = { apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "amazon_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "elasticsearch", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = false, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "600082de20aecde8a766812fc3764dc5bb49476f359537d43a905a23d2d17123" } }
    selection_receipt_candidate    = { edge = "E103", producer_commit = "0000000000000000000000000000000000000000", producer_tree = "0000000000000000000000000000000000000000", selection_sha256 = "600082de20aecde8a766812fc3764dc5bb49476f359537d43a905a23d2d17123", payload_sha256 = "30df5e079c2b9e48dcd4a9fb8820919d815ea2a9222aced128a5202b7571cf79", expires_at = "2099-12-31T23:59:59Z" }
  }
  assert {
    condition     = jsonencode({ for name, rule in aws_vpc_security_group_ingress_rule.workload_node : name => rule.from_port }) == jsonencode({ application = 8080, elastic_http = 9200, elastic_transport = 9300, kibana = 5601, kubelet = 10250 })
    error_message = "Only the reviewed ports of this technology join the two common rows."
  }
  assert {
    condition     = jsonencode(keys(aws_vpc_security_group_egress_rule.workload_node)) == jsonencode(keys(aws_vpc_security_group_ingress_rule.workload_node)) && jsonencode(keys(aws_vpc_security_group_egress_rule.workload_cluster)) == jsonencode(["admission", "metrics_api"])
    error_message = "Both directions hold the same rows, and the API server gains no port."
  }
}

run "elastic_security_adds_the_fleet_server" {
  command = plan
  variables {
    technology_selection_reference = { cloud_provider = "aws", scope = { project = "test", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, selection = { interface_version = 1, environment = "prod", or = { apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "amazon_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "elastic_security" }, and = { opentelemetry_adot = true, prometheus_collector = false, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "db468836fdb2c994f65994990c6168376fce75183790858d42627cff907d13d9" } }
    selection_receipt_candidate    = { edge = "E103", producer_commit = "0000000000000000000000000000000000000000", producer_tree = "0000000000000000000000000000000000000000", selection_sha256 = "db468836fdb2c994f65994990c6168376fce75183790858d42627cff907d13d9", payload_sha256 = "254168506fafdc782438f6767d606f2d75359a410d6332c0bccfa067370ba43e", expires_at = "2099-12-31T23:59:59Z" }
  }
  assert {
    condition     = jsonencode({ for name, rule in aws_vpc_security_group_ingress_rule.workload_node : name => rule.from_port }) == jsonencode({ application = 8080, elastic_http = 9200, elastic_transport = 9300, fleet = 8220, kibana = 5601, kubelet = 10250 })
    error_message = "Only the reviewed ports of this technology join the two common rows."
  }
  assert {
    condition     = jsonencode(keys(aws_vpc_security_group_egress_rule.workload_node)) == jsonencode(keys(aws_vpc_security_group_ingress_rule.workload_node)) && jsonencode(keys(aws_vpc_security_group_egress_rule.workload_cluster)) == jsonencode(["admission", "metrics_api"])
    error_message = "Both directions hold the same rows, and the API server gains no port."
  }
}

run "sumo_logic_opens_its_log_path_only" {
  command = plan
  variables {
    technology_selection_reference = { cloud_provider = "aws", scope = { project = "test", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, selection = { interface_version = 1, environment = "prod", or = { apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "amazon_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "sumo_logic_cloud_siem" }, and = { opentelemetry_adot = true, prometheus_collector = false, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "26e1a893eb0873de8c7eb3dac0c085272aba2000f073137692765b4694d7ec86" } }
    selection_receipt_candidate    = { edge = "E103", producer_commit = "0000000000000000000000000000000000000000", producer_tree = "0000000000000000000000000000000000000000", selection_sha256 = "26e1a893eb0873de8c7eb3dac0c085272aba2000f073137692765b4694d7ec86", payload_sha256 = "5c23b79c092564d8d8baf92f86cb055722787c0034d06ff44878c1f8644b4cf4", expires_at = "2099-12-31T23:59:59Z" }
  }
  assert {
    condition     = jsonencode({ for name, rule in aws_vpc_security_group_ingress_rule.workload_node : name => rule.from_port }) == jsonencode({ application = 8080, kubelet = 10250, telemetry = 4318 })
    error_message = "Only the reviewed ports of this technology join the two common rows."
  }
  assert {
    condition     = jsonencode(keys(aws_vpc_security_group_egress_rule.workload_node)) == jsonencode(keys(aws_vpc_security_group_ingress_rule.workload_node)) && jsonencode(keys(aws_vpc_security_group_egress_rule.workload_cluster)) == jsonencode(["admission", "metrics_api"])
    error_message = "Both directions hold the same rows, and the API server gains no port."
  }
}

run "solarwinds_opens_the_dns_metrics" {
  command = plan
  variables {
    technology_selection_reference = { cloud_provider = "aws", scope = { project = "test", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, selection = { interface_version = 1, environment = "prod", or = { apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "amazon_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = false, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = true, bmc_helix = false }, sha256 = "7a773fb45e97e4135acfbb00ac86afee362276c3547e84c0b14b8c57758e4595" } }
    selection_receipt_candidate    = { edge = "E103", producer_commit = "0000000000000000000000000000000000000000", producer_tree = "0000000000000000000000000000000000000000", selection_sha256 = "7a773fb45e97e4135acfbb00ac86afee362276c3547e84c0b14b8c57758e4595", payload_sha256 = "a9adba214f3c232e76d1202b6247df77c2c02c0a84b09e53b16523aed04b0951", expires_at = "2099-12-31T23:59:59Z" }
  }
  assert {
    condition     = jsonencode({ for name, rule in aws_vpc_security_group_ingress_rule.workload_node : name => rule.from_port }) == jsonencode({ application = 8080, dns_metrics = 9153, kubelet = 10250 })
    error_message = "Only the reviewed ports of this technology join the two common rows."
  }
  assert {
    condition     = jsonencode(keys(aws_vpc_security_group_egress_rule.workload_node)) == jsonencode(keys(aws_vpc_security_group_ingress_rule.workload_node)) && jsonencode(keys(aws_vpc_security_group_egress_rule.workload_cluster)) == jsonencode(["admission", "metrics_api"])
    error_message = "Both directions hold the same rows, and the API server gains no port."
  }
}

run "an_unbound_selection_is_refused" {
  command = plan
  variables {
    technology_selection_reference = null
    selection_receipt_candidate    = null
  }
  expect_failures = [var.workload_flow_reference]
}

run "the_scope_of_another_account_is_refused" {
  command = plan
  variables {
    workload_flow_reference = { schema_version = 1, scope = { project = "test", environment = "prod", partition = "aws", account_id = "222222222222", region = "ca-central-1" }, vpc_id = "vpc-0123456789abcdef0" }
  }
  expect_failures = [var.workload_flow_reference]
}
