# Checks one root against the static address budget. No resource, no address read from AWS: the free addresses of a subnet
# are a readback of their own before every change that adds an address.

locals {
  table = jsondecode(file("${path.module}/../../catalog/address-budget.json"))
  rows  = [for row in local.table.rows : row if row.tier == var.tier]
  own   = [for row in local.rows : row if row.root == var.consumer]

  # The highest phase counts, because an update, a lost zone and a peak do not wait for each other.
  share = max([for phase in keys(local.table.phases) : sum(concat([0], [for row in local.own : row.addresses[phase]]))]...)
  peak  = max([for phase in keys(local.table.phases) : sum(concat([0], [for row in local.rows : row.addresses[phase]]))]...) + local.table.tiers[var.tier].external_ipv4

  used   = [for subnet in values(var.plan.subnets) : subnet if contains(var.subnet_ids, subnet.subnet_id)]
  nodes  = var.demand.nodes + var.demand.node_groups * local.table.rules.node_group_update_nodes
  needed = var.demand.fixed + (var.demand.cluster ? local.table.rules.cluster_update_ipv4 : 0) + local.nodes * local.table.rules.node_ipv4
}
