# PROD bootstrap: protected tiers only. No endpoint or policy receipt is authoritative here.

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
  nullable = false
  validation {
    condition = try(
      length(var.inspection.firewall_endpoint_ids_by_az) == 0 &&
      var.inspection.protected_private_azs == toset([for s in var.private_subnets : s.availability_zone]),
    false)
    error_message = "Bootstrap requires every private AZ protected and no attached endpoints."
  }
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
    scope             = module.context.scope
  })
}

variable "inspection_binding" {
  type = object({
    scope                     = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    selection_sha256          = string
    policy_arn                = string
    attached_policy_arn       = string
    vpc_id                    = string
    endpoint_ids_by_az        = map(string)
    firewall_subnet_ids_by_az = map(string)
    policy_receipt_sha256     = string
  })
  default = null
}
locals {
  required_azs = toset([for s in var.private_subnets : s.availability_zone])
  ib           = var.inspection_binding
  ir           = module.network.inspection_routing_candidate
}
output "prod_inspection_binding_candidate" {
  value = {
    scope                = module.context.scope
    routing              = local.ir
    binding              = local.ib
    status               = "BLOCKED"
    activation_permitted = false
  }
  precondition {
    condition = try(
      var.inspection.protected_private_azs == local.required_azs &&
      toset(keys(var.nat.nat_az_by_private_az)) == local.required_azs &&
      length(local.ir.direct_nat_azs) == 0 &&
      local.ib == null &&
    length(var.inspection.firewall_endpoint_ids_by_az) == 0, false)
    error_message = "Non-null receipts are not accepted by the bootstrap issuer. Independent C3 binding is required before route release."
  }
}

output "w2_network_base_for_protection" {
  description = "Non-secret B1 producer: topology only, never a policy receipt or permission to open a route."
  value = {
    interface_version         = 1
    scope                     = module.context.scope
    vpc_id                    = module.network.vpc_id
    protected_private_azs     = local.ir.protected_private_azs
    protected_private_subnets = local.ir.protected_private_subnets
    firewall_subnet_ids_by_az = local.ir.firewall_subnet_ids_by_az
    direct_nat_azs            = local.ir.direct_nat_azs
  }
}

# Unverified business observation, separate from the E099 selection receipt.
# Local checks do not bind its generation or producer commit/tree to an independently
# adopted B2 record. This projection neither programs routes nor establishes readiness.
variable "w2_firewall_observation" {
  type = object({
    scope                   = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    generation              = number
    selection_sha256        = string
    vpc_id                  = string
    approved_policy_arn     = string
    attached_policy_arn     = string
    rule_group_arn          = string
    attached_rule_group_arn = string
    dns_log_receipt_sha256  = string
    flow_log_receipt_sha256 = string
    producer_commit         = string
    producer_tree           = string
    observed_at             = string
    expires_at              = string
    by_az = map(object({
      endpoint_id     = string
      az_id           = string
      firewall_subnet = string
      private_rtb     = string
      public_rtb      = string
    }))
  })
  default = null
}

locals {
  w2_obs = var.w2_firewall_observation
  w2_obs_locally_consistent = local.w2_obs == null ? false : try(
    local.w2_obs.scope == module.context.scope &&
    local.w2_obs.generation >= 1 && floor(local.w2_obs.generation) == local.w2_obs.generation &&
    local.prod_receipt_matches && local.w2_obs.selection_sha256 == var.technology_selection_reference.selection.sha256 &&
    local.w2_obs.vpc_id == module.network.vpc_id &&
    can(regex(format("^arn:aws:network-firewall:%s:%s:firewall-policy/[A-Za-z0-9-]+$", local.region, var.aws_account_id), local.w2_obs.approved_policy_arn)) &&
    local.w2_obs.approved_policy_arn == local.w2_obs.attached_policy_arn &&
    can(regex(format("^arn:aws:network-firewall:%s:%s:stateful-rulegroup/[A-Za-z0-9-]+$", local.region, var.aws_account_id), local.w2_obs.rule_group_arn)) &&
    local.w2_obs.rule_group_arn == local.w2_obs.attached_rule_group_arn &&
    alltrue([for h in [local.w2_obs.dns_log_receipt_sha256, local.w2_obs.flow_log_receipt_sha256] : can(regex("^[a-f0-9]{64}$", h))]) &&
    local.w2_obs.dns_log_receipt_sha256 != local.w2_obs.flow_log_receipt_sha256 &&
    can(regex("^[a-f0-9]{40}$", local.w2_obs.producer_commit)) &&
    can(regex("^[a-f0-9]{40}$", local.w2_obs.producer_tree)) &&
    can(regex("^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$", local.w2_obs.observed_at)) &&
    can(regex("^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$", local.w2_obs.expires_at)) &&
    timecmp(local.w2_obs.observed_at, plantimestamp()) <= 0 &&
    timecmp(plantimestamp(), local.w2_obs.expires_at) < 0 &&
    timecmp(local.w2_obs.expires_at, var.selection_receipt_candidate.expires_at) <= 0 &&
    toset(keys(local.w2_obs.by_az)) == local.required_azs &&
    toset([for z in local.w2_obs.by_az : z.az_id]) == toset(["cac1-az1", "cac1-az2"]) &&
    length(distinct([for z in local.w2_obs.by_az : z.endpoint_id])) == 2 &&
    alltrue([for az, z in local.w2_obs.by_az :
      can(regex("^vpce-([0-9a-f]{8}|[0-9a-f]{17})$", z.endpoint_id)) &&
      z.firewall_subnet == module.network.firewall_subnet_ids_by_az[az] &&
      z.private_rtb == module.network.private_route_table_ids_by_az[az] &&
      z.public_rtb == module.network.public_route_table_id &&
      alltrue([for key, s in var.private_subnets : module.network.subnet_az_ids.private[key] == z.az_id if s.availability_zone == az])
  ]), false)
}

output "w2_protected_routes_review_projection" {
  description = "Local topology/shape comparison only. generation is a reported value; adoption coordinates and generation are not independently verified. Never a route release."
  value = {
    scope      = module.context.scope
    generation = try(local.w2_obs.generation, null)
    paths = local.w2_obs_locally_consistent ? { for az, z in local.w2_obs.by_az : az => {
      forward_private_rtb = z.private_rtb
      forward_endpoint    = z.endpoint_id
      return_public_rtb   = z.public_rtb
      return_endpoint     = z.endpoint_id
    } } : {}
    formal_receipt       = false
    activation_permitted = false
  }
  precondition {
    condition     = local.w2_obs == null ? true : local.w2_obs_locally_consistent
    error_message = "The two-AZ route review requires matching scope, policy, validity, physical AZs, VPC, subnets and both route-table identities."
  }
}
