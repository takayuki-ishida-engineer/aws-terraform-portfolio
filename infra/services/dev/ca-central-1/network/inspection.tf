# Candidate (patch 0009, not adopted): optional Network Firewall inspection tier passed
# to the vpc module. The committed default (null) keeps the DEV network unchanged.

variable "inspection" {
  description = "Optional Network Firewall inspection tier (firewall subnets, protected AZs, phase-2 firewall endpoint IDs from the network-protection root output endpoint_ids_by_az)."
  type = object({
    firewall_subnets = map(object({
      cidr_block        = string
      availability_zone = string
    }))
    protected_private_azs       = set(string)
    firewall_endpoint_ids_by_az = optional(map(string), {})
  })
  default = null
}

output "network_inspection" {
  description = "Additive hand-off for the network-protection root (does not change network / network_v2)."
  value = {
    interface_version         = 1
    vpc_id                    = module.network.vpc_id
    firewall_subnet_ids_by_az = module.network.firewall_subnet_ids_by_az
    inspection_active_azs     = module.network.inspection_active_azs
  }
}

output "network_inspection_candidate" {
  description = "Scoped source candidate for future network-protection/egress handoff; not readiness."
  value = merge(module.network.inspection_routing_candidate, {
    interface_version = 1
    scope = module.context.scope
  })
}
