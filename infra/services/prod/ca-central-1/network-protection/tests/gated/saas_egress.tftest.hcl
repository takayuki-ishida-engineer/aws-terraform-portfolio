# gate network-firewall-rule-group.tf var.network_firewall_rule_group == null
# gate network-firewall-rule-group.tf var.network_firewall_policy == null
# gate network-firewall-rule-group.tf var.saas_egress_contract == null
# Offline plan behind the gates: only the reviewed names of the selected services leave the private subnets. The repository keeps every gate closed. All identifiers are dummies.
mock_provider "aws" {
  mock_data "aws_region" {
    defaults = { region = "ca-central-1" }
  }
}

override_resource {
  target          = module.network_firewall_rule_group["candidate"].aws_networkfirewall_rule_group.egress_allowlist
  override_during = plan
  values          = { arn = "arn:aws:network-firewall:ca-central-1:111111111111:stateful-rulegroup/project-prod-nfw-egress-allowlist" }
}

variables {
  scope                          = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
  w1_consumer_scope              = { project = "project", account_id = "111111111111" }
  technology_selection_reference = { cloud_provider = "aws", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, selection = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = true }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "41d9a7a1fbe4e8393c5e948236a7344f6adcf553c40a4c53f358174b23947ee8" } }
  selection_receipt_candidate    = { edge = "E098", producer_commit = "0000000000000000000000000000000000000000", producer_tree = "0000000000000000000000000000000000000000", selection_sha256 = "41d9a7a1fbe4e8393c5e948236a7344f6adcf553c40a4c53f358174b23947ee8", payload_sha256 = "594b7f2bd63ffdedd9e797a2d3edf307dba210e29fe22f0fe04836318e7d2729", expires_at = "2099-12-31T23:59:59Z" }
  network_firewall_rule_group = {
    allowed_domains = [".datadoghq.com", "events.pagerduty.com"]
    home_net_cidrs  = ["10.40.16.0/24", "10.40.17.0/24"]
    target_types    = ["TLS_SNI"]
  }
  network_firewall_policy = {}
  saas_egress_contract = {
    scope               = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
    selection_reference = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = true }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "41d9a7a1fbe4e8393c5e948236a7344f6adcf553c40a4c53f358174b23947ee8" }
    network_base = {
      interface_version     = 1, scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, vpc_id = "vpc-00000000000000001"
      protected_private_azs = ["ca-central-1a", "ca-central-1b"]
      protected_private_subnets = {
        private1 = { subnet_id = "subnet-00000000000000001", cidr_block = "10.40.16.0/24", availability_zone = "ca-central-1a" }
        private2 = { subnet_id = "subnet-00000000000000002", cidr_block = "10.40.17.0/24", availability_zone = "ca-central-1b" }
      }
      firewall_subnet_ids_by_az = { ca-central-1a = "subnet-00000000000000007", ca-central-1b = "subnet-00000000000000008" }
      direct_nat_azs            = []
    }
    routes = {
      telemetry = { selection_id = "or.apm=datadog", domains = { ".datadoghq.com" = { evidence_ref = "review/telemetry", suffix_approved = true } } }
      paging    = { selection_id = "and.pagerduty=true", domains = { "events.pagerduty.com" = { evidence_ref = "review/paging", suffix_approved = false } } }
    }
  }
}

run "only_the_reviewed_names_leave" {
  command = plan
  assert {
    condition     = join(",", output.saas_egress_candidate.allowed_domains) == ".datadoghq.com,events.pagerduty.com" && join(",", output.saas_egress_candidate.route_ids) == "paging,telemetry"
    error_message = "The list is the sum of the reviewed routes."
  }
  assert {
    condition     = one([for g in output.network_firewall_policy_candidate["candidate"].rule_group_references : g.arn if endswith(g.arn, "stateful-rulegroup/project-prod-nfw-egress-allowlist")]) == "arn:aws:network-firewall:ca-central-1:111111111111:stateful-rulegroup/project-prod-nfw-egress-allowlist" && output.egress_allowlist_reference_candidate.rule_order == "STRICT_ORDER"
    error_message = "The strict-order policy uses this list."
  }
  assert {
    condition     = output.egress_allowlist_reference_candidate.status == "BLOCKED" && !output.egress_allowlist_reference_candidate.activation_permitted
    error_message = "A complete contract is no permission to activate anything."
  }
}

run "a_name_without_a_route_is_refused" {
  command = plan
  variables {
    network_firewall_rule_group = {
      allowed_domains = [".datadoghq.com", "events.pagerduty.com", "files.example.invalid"]
      home_net_cidrs  = ["10.40.16.0/24", "10.40.17.0/24"]
      target_types    = ["TLS_SNI"]
    }
  }
  expect_failures = [var.saas_egress_contract]
}

run "a_service_that_is_not_selected_is_refused" {
  command = plan
  variables {
    network_firewall_rule_group = { allowed_domains = [".sumologic.example.invalid"], home_net_cidrs = ["10.40.16.0/24", "10.40.17.0/24"], target_types = ["TLS_SNI"] }
    saas_egress_contract = {
      scope               = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
      selection_reference = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = true }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "41d9a7a1fbe4e8393c5e948236a7344f6adcf553c40a4c53f358174b23947ee8" }
      network_base = {
        interface_version     = 1, scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, vpc_id = "vpc-00000000000000001"
        protected_private_azs = ["ca-central-1a", "ca-central-1b"]
        protected_private_subnets = {
          private1 = { subnet_id = "subnet-00000000000000001", cidr_block = "10.40.16.0/24", availability_zone = "ca-central-1a" }
          private2 = { subnet_id = "subnet-00000000000000002", cidr_block = "10.40.17.0/24", availability_zone = "ca-central-1b" }
        }
        firewall_subnet_ids_by_az = { ca-central-1a = "subnet-00000000000000007", ca-central-1b = "subnet-00000000000000008" }
        direct_nat_azs            = []
      }
      routes = {
        siem = { selection_id = "or.siem=sumo_logic_cloud_siem", domains = { ".sumologic.example.invalid" = { evidence_ref = "review/siem", suffix_approved = true } } }
      }
    }
  }
  expect_failures = [var.saas_egress_contract]
}
