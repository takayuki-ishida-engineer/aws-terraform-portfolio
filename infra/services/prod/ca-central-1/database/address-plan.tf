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
}

module "address_plan" {
  source   = "../../../../modules/address_plan"
  for_each = var.address_plan == null || var.postgres_design == null ? {} : { this = var.address_plan }

  consumer   = "database"
  tier       = "database"
  scope      = module.context.scope
  plan       = { scope = each.value.scope, subnets = each.value.subnets }
  subnet_ids = toset([for subnet in values(var.address_plan.subnets) : subnet.subnet_id if subnet.tier == "database"])
  # One address per instance of the fullest zone, and one that maintenance and failover need.
  demand = {
    fixed = 1 + max([for zone in distinct([for instance in values(var.postgres_design.instances) : instance.availability_zone]) :
      length([for instance in values(var.postgres_design.instances) : instance if instance.availability_zone == zone])
    ]...)
  }
}
