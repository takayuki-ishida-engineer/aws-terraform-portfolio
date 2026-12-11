# Pre-implementation (local branch asset): reviewed FQDN allowlist rule group
# (infra/modules/network_firewall_rule_group) for this root. It follows the root's M2a
# rule: the input stays null, so nothing is created and the existing activation state
# is unchanged. Once authorized, output network_firewall_rule_group_candidate.rule_group_arn
# feeds configuration.network_firewall.rule_group_arn. Candidates per environment:
# infra/modules/network_firewall_rule_group/examples/.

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

module "network_firewall_rule_group" {
  source   = "../../../../modules/network_firewall_rule_group"
  for_each = var.network_firewall_rule_group == null ? {} : { candidate = var.network_firewall_rule_group }

  name_prefix     = "${var.scope.project}-${var.scope.environment}"
  allowed_domains = each.value.allowed_domains
  home_net_cidrs  = each.value.home_net_cidrs
  target_types    = each.value.target_types
  capacity        = each.value.capacity
  kms_key_arn     = each.value.kms_key_arn
}

output "network_firewall_rule_group_candidate" {
  value = { for k, m in module.network_firewall_rule_group : k => { rule_group_arn = m.rule_group_arn } }
}
