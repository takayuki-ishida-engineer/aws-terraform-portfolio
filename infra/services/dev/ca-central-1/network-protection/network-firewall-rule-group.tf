# Pre-implementation (local branch asset): reviewed FQDN allowlist rule group
# (infra/modules/network_firewall_rule_group) and the strict-order firewall policy
# candidate (infra/modules/network_firewall_policy) for this root. Both follow the
# root's M2a rule: the inputs stay null, so nothing is created and the existing
# activation state is unchanged.
#
# Connection candidates once authorized:
# - Rule group only (today's Closed Draft contract):
#   network_firewall_rule_group_candidate.rule_group_arn feeds
#   configuration.network_firewall.rule_group_arn; the main-owned network_firewall
#   module then builds its own DEFAULT_ACTION_ORDER policy.
# - Rule group + policy (deny-by-default egress): set network_firewall_policy too.
#   The rule group is built with STRICT_ORDER and referenced by the policy, and
#   network_firewall_policy_candidate.firewall_policy_arn is the value the firewall
#   would take after patch candidate
#   docs/preimplementation/ci-patches/0004-network-firewall-policy-arn.patch.
# Candidates per environment: the modules' examples/ directories.

variable "network_firewall_rule_group" {
  description = "Egress allowlist candidate: reviewed domains, HOME_NET CIDRs and optional customer managed key."
  type = object({
    allowed_domains = set(string)
    home_net_cidrs  = set(string)
    target_types    = optional(set(string), ["TLS_SNI", "HTTP_HOST"])
    capacity        = optional(number, 1000)
    kms_key_arn     = optional(string)
  })
  default = null
  validation {
    condition     = var.network_firewall_rule_group == null
    error_message = "M2a draft only. network_firewall_rule_group must remain null pending authorization."
  }
}

variable "network_firewall_policy" {
  description = "Strict-order firewall policy candidate that references the egress allowlist rule group. Requires network_firewall_rule_group."
  type = object({
    managed_threat_rule_groups = optional(list(string), [])
    stateful_default_actions   = optional(list(string), ["aws:drop_established", "aws:alert_established"])
    stream_exception_policy    = optional(string, "REJECT")
    tcp_idle_timeout_seconds   = optional(number, 350)
    kms_key_arn                = optional(string)
  })
  default = null
  validation {
    condition     = var.network_firewall_policy == null
    error_message = "M2a draft only. network_firewall_policy must remain null pending authorization."
  }
}

locals {
  network_firewall_rule_order = var.network_firewall_policy == null ? "DEFAULT_ACTION_ORDER" : "STRICT_ORDER"
}

module "network_firewall_rule_group" {
  source   = "../../../../modules/network_firewall_rule_group"
  for_each = var.network_firewall_rule_group == null ? {} : { candidate = var.network_firewall_rule_group }

  name_prefix     = "${var.scope.project}-${var.scope.environment}"
  allowed_domains = each.value.allowed_domains
  home_net_cidrs  = each.value.home_net_cidrs
  target_types    = each.value.target_types
  capacity        = each.value.capacity
  rule_order      = local.network_firewall_rule_order
  kms_key_arn     = each.value.kms_key_arn
}

module "network_firewall_policy" {
  source   = "../../../../modules/network_firewall_policy"
  for_each = var.network_firewall_policy == null || var.network_firewall_rule_group == null ? {} : { candidate = var.network_firewall_policy }

  name_prefix = "${var.scope.project}-${var.scope.environment}"
  stateful_rule_groups = [
    { arn = module.network_firewall_rule_group["candidate"].rule_group_arn, priority = 10 },
  ]
  managed_threat_rule_groups = each.value.managed_threat_rule_groups
  stateful_default_actions   = each.value.stateful_default_actions
  stream_exception_policy    = each.value.stream_exception_policy
  tcp_idle_timeout_seconds   = each.value.tcp_idle_timeout_seconds
  kms_key_arn                = each.value.kms_key_arn
}

output "network_firewall_rule_group_candidate" {
  value = { for k, m in module.network_firewall_rule_group : k => { rule_group_arn = m.rule_group_arn, rule_order = m.rule_order } }
}

output "network_firewall_policy_candidate" {
  value = { for k, m in module.network_firewall_policy : k => { firewall_policy_arn = m.firewall_policy_arn, rule_group_references = m.rule_group_references } }
}
