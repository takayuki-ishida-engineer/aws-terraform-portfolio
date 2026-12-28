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
  for_each = var.address_plan == null || var.streaming_design == null ? {} : { this = var.address_plan }

  consumer   = "data-streaming"
  tier       = "private"
  scope      = module.context.scope
  plan       = { scope = each.value.scope, subnets = each.value.subnets }
  subnet_ids = toset([for key in setunion(var.streaming_design.broker_subnet_keys, var.streaming_design.client_subnet_keys) : local.private_records[key].subnet_id])
  # Brokers, connector workers, two processing units per zone and one delivery stream interface.
  demand = {
    fixed = (
      ceil(var.streaming_design.broker_count / length(var.streaming_design.broker_subnet_keys)) +
      (var.streaming_design.connect == null ? 0 : ceil(var.streaming_design.connect.worker_count / length(var.streaming_design.client_subnet_keys))) +
      (var.streaming_design.flink == null ? 0 : 2) + (var.streaming_design.firehose == null ? 0 : 1)
    )
  }
}
