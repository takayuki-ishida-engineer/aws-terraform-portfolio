# Pre-implementation (local branch asset): Architecture 01 "Network Firewall —
# firewall + reviewed FQDN allowlist". A strict-order, deny-by-default firewall policy
# that connects the reviewed egress allowlist rule group
# (infra/modules/network_firewall_rule_group with rule_order = "STRICT_ORDER") and,
# optionally, AWS managed strict-order threat rule groups.
#
# Relationship to the Closed Draft network_firewall module (main-owned, unchanged):
# The optional external policy ARN field exists. Only the synthetic fixture is
# admitted and the firewall resource has no instances. Attachment remains blocked.
#
# Evidence (read 2026-12-12): Terraform aws_networkfirewall_firewall_policy 6.72.0
# (stateful_engine_options rule_order / stream_exception_policy / flow_timeouts,
# stateful_default_actions only with STRICT_ORDER, priority required for STRICT_ORDER,
# policy_variables, encryption_configuration CUSTOMER_KMS); AWS Network Firewall
# Developer Guide "Strict evaluation order", "AWS managed domain list rule groups"
# and "AWS managed threat signature rule groups" (StrictOrder names; Classic
# policies reference the stateful-rulegroup ARN in the aws-managed account).

data "aws_region" "current" {}

locals {
  name = "${var.name_prefix}-nfw-policy-egress"

  customer_groups = [for g in var.stateful_rule_groups : { arn = g.arn, priority = g.priority }]
  managed_base    = length(var.stateful_rule_groups) == 0 ? 0 : max([for g in var.stateful_rule_groups : g.priority]...)
  managed_groups = [
    for i, n in var.managed_threat_rule_groups : {
      arn      = "arn:aws:network-firewall:${data.aws_region.current.region}:aws-managed:stateful-rulegroup/${n}"
      priority = local.managed_base + 100 * (i + 1)
    }
  ]
  # Known hostile infrastructure (malware, command and control, agentic offensive
  # frameworks) is dropped before a reviewed destination can pass.
  threat_defense = var.active_threat_defense ? [
    { arn = "arn:aws:network-firewall:${data.aws_region.current.region}:aws-managed:stateful-rulegroup/AttackInfrastructureStrictOrder", priority = 1 }
  ] : []
  rule_group_references = concat(local.threat_defense, local.customer_groups, local.managed_groups)
}

resource "aws_networkfirewall_firewall_policy" "this" {
  name        = local.name
  description = "Strict-order deny-by-default egress policy for the protected private path"

  firewall_policy {
    stateless_default_actions          = ["aws:forward_to_sfe"]
    stateless_fragment_default_actions = ["aws:forward_to_sfe"]
    stateful_default_actions           = var.stateful_default_actions

    stateful_engine_options {
      rule_order              = "STRICT_ORDER"
      stream_exception_policy = var.stream_exception_policy
      flow_timeouts {
        tcp_idle_timeout_seconds = var.tcp_idle_timeout_seconds
      }
    }

    dynamic "stateful_rule_group_reference" {
      for_each = local.rule_group_references
      content {
        resource_arn = stateful_rule_group_reference.value.arn
        priority     = stateful_rule_group_reference.value.priority
      }
    }

    dynamic "policy_variables" {
      for_each = length(var.home_net_cidrs) == 0 ? [] : [sort(tolist(var.home_net_cidrs))]
      content {
        rule_variables {
          key = "HOME_NET"
          ip_set {
            definition = policy_variables.value
          }
        }
      }
    }
  }

  dynamic "encryption_configuration" {
    for_each = var.kms_key_arn == null ? [] : [var.kms_key_arn]
    content {
      type   = "CUSTOMER_KMS"
      key_id = encryption_configuration.value
    }
  }

  tags = merge(var.tags, { Name = local.name, service = "nfw" })

  lifecycle {
    precondition {
      condition     = var.o23_scope == null ? true : try(data.aws_region.current.region == var.o23_scope.region, false)
      error_message = "O-23 requires the provider region to match the declared policy scope."
    }
    precondition {
      condition     = !var.active_threat_defense || min([for g in var.stateful_rule_groups : g.priority]...) > 1
      error_message = "Active threat defense uses priority 1; customer groups start later."
    }
    precondition {
      condition     = local.managed_base + 100 * length(var.managed_threat_rule_groups) <= 65535
      error_message = "Managed rule group priorities would exceed 65535; lower the customer priorities."
    }
  }
}
