# Security group rules for Pods on different nodes. Every node carries only the custom node group, so each port of a
# reviewed flow needs a pair of rules. The technology selection decides which rows are open; a caller names no port.
variable "workload_flow_reference" {
  type = object({
    schema_version = number
    scope          = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    vpc_id         = string
  })
  default = null

  validation {
    condition     = var.workload_flow_reference == null
    error_message = "M2a draft only. workload_flow_reference must remain null pending authorization."
  }

  validation {
    condition = var.workload_flow_reference == null ? true : try(
      var.workload_flow_reference.schema_version == 1 &&
      var.workload_flow_reference.scope == {
        project     = var.project
        environment = local.environment
        partition   = "aws"
        region      = local.region
        account_id  = var.aws_account_id
      } &&
    var.workload_flow_reference.vpc_id == var.network_reference.vpc_id, false)
    error_message = "Require the scope and the VPC of this platform."
  }

  validation {
    condition     = var.workload_flow_reference == null ? true : local.selection_bound
    error_message = "Require a bound selection."
  }
}

locals {
  workload_flows_open = var.workload_flow_reference != null
  # Application Signals and Dynatrace need no row: their agents answer on the same node or outside the VPC, and their
  # admission webhooks use ports that the API server already reaches (8443 below, 9443 of the private ingress).
  workload_use = {
    datadog    = local.workload_flows_open && try(local.selection_functions["apm_datadog"], false)
    elastic    = local.workload_flows_open && try(anytrue([for name in ["ai_elastic", "logs_elastic", "siem_elastic"] : local.selection_functions[name]]), false)
    fleet      = local.workload_flows_open && try(local.selection_functions["siem_elastic"], false)
    flux       = local.workload_flows_open && try(local.selection_functions["gitops_flux"], false)
    grafana    = local.workload_flows_open && try(local.selection_functions["grafana_self_managed"], false)
    kafka      = local.workload_flows_open && try(local.selection_functions["stream_strimzi"], false)
    prometheus = local.workload_flows_open && try(local.selection_functions["prometheus_collector"], false)
    solarwinds = local.workload_flows_open && try(local.selection_functions["solarwinds"], false)
    sumo       = local.workload_flows_open && try(local.selection_functions["siem_sumo"], false)
    telemetry  = local.workload_flows_open && try(anytrue([for name in ["apm_appdynamics", "apm_datadog", "apm_newrelic", "apm_splunk_observability"] : local.selection_functions[name]]), false)
    vault      = local.workload_flows_open && try(local.selection_functions["app_secrets_vault"], false)
  }

  # From the API server to a Pod. cicd/contracts/network_flows.py reads both tables, one row per line.
  workload_cluster_table = {
    admission   = { port = 8443, use = local.workload_flows_open }
    metrics_api = { port = 10251, use = local.workload_flows_open }
  }
  # From a Pod on one node to a Pod, or to the kubelet, on another node. One row per port: equal rules cannot exist twice.
  workload_node_table = {
    alertmanager      = { port = 9093, use = local.workload_use.prometheus || local.workload_use.kafka }
    app_metrics       = { port = 15020, use = local.workload_use.prometheus }
    application       = { port = 8080, use = local.workload_flows_open }
    cluster_agent     = { port = 5005, use = local.workload_use.datadog }
    dns_metrics       = { port = 9153, use = local.workload_use.prometheus || local.workload_use.solarwinds }
    elastic_http      = { port = 9200, use = local.workload_use.elastic }
    elastic_transport = { port = 9300, use = local.workload_use.elastic }
    fleet             = { port = 8220, use = local.workload_use.fleet }
    grafana           = { port = 3000, use = local.workload_use.grafana }
    kafka_agent       = { port = 8443, use = local.workload_use.kafka }
    kafka_connect     = { port = 8083, use = local.workload_use.kafka }
    kafka_replication = { port = 9091, use = local.workload_use.kafka }
    kibana            = { port = 5601, use = local.workload_use.elastic }
    kubelet           = { port = 10250, use = local.workload_flows_open }
    prometheus        = { port = 9090, use = local.workload_use.prometheus || local.workload_use.grafana || local.workload_use.kafka || local.workload_use.flux }
    telemetry         = { port = 4318, use = local.workload_use.telemetry || local.workload_use.sumo }
    vault_api         = { port = 8200, use = local.workload_use.vault }
    vault_raft        = { port = 8201, use = local.workload_use.vault }
  }
  workload_cluster_rules = { for name, row in local.workload_cluster_table : name => row.port if row.use }
  workload_node_rules    = { for name, row in local.workload_node_table : name => row.port if row.use }
}

resource "aws_vpc_security_group_egress_rule" "workload_cluster" {
  for_each                     = local.workload_cluster_rules
  security_group_id            = module.eks_platform.security_group_ids.cluster
  referenced_security_group_id = module.eks_platform.security_group_ids.nodes
  ip_protocol                  = "tcp"
  from_port                    = each.value
  to_port                      = each.value
  tags                         = merge(var.tags, { Name = "${local.name_prefix}-sg-eks-cluster-out-node-${replace(each.key, "_", "-")}", service = "sg" })
}

resource "aws_vpc_security_group_ingress_rule" "workload_cluster" {
  for_each                     = local.workload_cluster_rules
  security_group_id            = module.eks_platform.security_group_ids.nodes
  referenced_security_group_id = module.eks_platform.security_group_ids.cluster
  ip_protocol                  = "tcp"
  from_port                    = each.value
  to_port                      = each.value
  tags                         = merge(var.tags, { Name = "${local.name_prefix}-sg-eks-node-in-cluster-${replace(each.key, "_", "-")}", service = "sg" })
}

resource "aws_vpc_security_group_egress_rule" "workload_node" {
  for_each                     = local.workload_node_rules
  security_group_id            = module.eks_platform.security_group_ids.nodes
  referenced_security_group_id = module.eks_platform.security_group_ids.nodes
  ip_protocol                  = "tcp"
  from_port                    = each.value
  to_port                      = each.value
  tags                         = merge(var.tags, { Name = "${local.name_prefix}-sg-eks-node-out-node-${replace(each.key, "_", "-")}", service = "sg" })
}

resource "aws_vpc_security_group_ingress_rule" "workload_node" {
  for_each                     = local.workload_node_rules
  security_group_id            = module.eks_platform.security_group_ids.nodes
  referenced_security_group_id = module.eks_platform.security_group_ids.nodes
  ip_protocol                  = "tcp"
  from_port                    = each.value
  to_port                      = each.value
  tags                         = merge(var.tags, { Name = "${local.name_prefix}-sg-eks-node-in-node-${replace(each.key, "_", "-")}", service = "sg" })
}
