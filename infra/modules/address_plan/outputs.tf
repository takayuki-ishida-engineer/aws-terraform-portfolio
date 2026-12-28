output "result" {
  description = "Share and need of the root per subnet. Planning only, no permission to create anything."
  value = {
    consumer    = var.consumer
    tier        = var.tier
    share_ipv4  = local.share
    needed_ipv4 = local.needed
    subnet_ids  = sort(tolist(var.subnet_ids))
  }

  precondition {
    condition     = var.plan.scope == var.scope && length(local.own) > 0
    error_message = "The plan needs the scope of this root, and the root needs a share in infra/catalog/address-budget.json."
  }
  precondition {
    condition = length(local.used) == length(var.subnet_ids) && alltrue([for subnet in local.used :
      subnet.tier == var.tier && subnet.planning_status == "within_static_ceiling" &&
      coalesce(subnet.planned_remaining_ipv4, -1) >= coalesce(subnet.required_free_ipv4, 0)
    ])
    error_message = "Every subnet of this root needs a record of its tier that stays within the static ceiling."
  }
  precondition {
    condition     = alltrue([for subnet in local.used : coalesce(subnet.planned_non_network_peak_ipv4, -1) >= local.peak])
    error_message = "The shares of all roots are higher than the planned peak of a subnet."
  }
  precondition {
    condition     = local.nodes == 0 ? true : coalesce(var.node_ipv4, -1) == local.table.rules.node_ipv4
    error_message = "The budget counts ${local.table.rules.node_ipv4} addresses per node. Set the address targets of the VPC CNI to match it."
  }
  precondition {
    condition     = local.needed <= local.share
    error_message = "The reviewed sizes of this root can take ${local.needed} addresses per subnet. Its share is ${local.share}."
  }
}
