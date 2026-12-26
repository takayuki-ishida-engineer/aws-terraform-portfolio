# Static address budget of the subnets that this root uses. The network root owns the plan (output
# network_subnet_capacity_candidate), infra/catalog/address-budget.json the share of every root. Nothing is created here.

variable "address_plan" {
  description = "Scope and subnets of the network root output network_subnet_capacity_candidate. Null checks nothing. node_ipv4 is the MINIMUM_IP_TARGET of the VPC CNI (platform pod_addressing) and one."
  type = object({
    node_ipv4 = number
    scope     = object({ project = string, environment = string, partition = string, account_id = string, region = string })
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
}

module "address_plan" {
  source   = "../../../../modules/address_plan"
  for_each = var.address_plan == null || var.zonal_node_groups == null ? {} : { this = var.address_plan }

  consumer   = "platform-addons"
  tier       = "private"
  scope      = module.context.scope
  plan       = { scope = each.value.scope, subnets = each.value.subnets }
  subnet_ids = toset(flatten([for pool in values(var.zonal_node_groups) : flatten(values(pool.subnet_ids_by_az))]))
  node_ipv4  = each.value.node_ipv4
  demand = {
    nodes       = sum([for pool in values(var.zonal_node_groups) : pool.node_pool.max_size])
    node_groups = length(var.zonal_node_groups)
  }
}
