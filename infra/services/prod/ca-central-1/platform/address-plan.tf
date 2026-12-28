# Static address budget of the subnets that this root uses. The network root owns the plan (output
# network_subnet_capacity_candidate), infra/catalog/address-budget.json the share of every root. Nothing is created here.

variable "address_plan" {
  description = "Scope and subnets of the network root output network_subnet_capacity_candidate. Null checks nothing."
  type = object({
    scope = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    subnets = map(object({
      tier                          = string
      subnet_id                     = string
      planning_status               = string
      planned_non_network_peak_ipv4 = number
      planned_remaining_ipv4        = number
      required_free_ipv4            = number
    }))
  })
  default = null

  validation {
    condition     = var.address_plan == null || var.pod_addressing != null
    error_message = "The budget counts fixed addresses per node. Set pod_addressing as well."
  }
}

module "address_plan" {
  source   = "../../../../modules/address_plan"
  for_each = var.address_plan == null ? {} : { this = var.address_plan }

  consumer   = "platform"
  tier       = "private"
  scope      = module.context.scope
  plan       = { scope = each.value.scope, subnets = each.value.subnets }
  subnet_ids = toset([for key in setunion(var.cluster_subnet_keys, var.node_group.subnet_keys) : var.network_reference.private_subnet_ids[key]])
  node_ipv4  = try(var.pod_addressing.minimum_ip_target, 0) + 1
  demand = {
    cluster     = true
    nodes       = ceil(var.node_group.max_size / length(var.node_group.subnet_keys))
    node_groups = 1
  }
}
