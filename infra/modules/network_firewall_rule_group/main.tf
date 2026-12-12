# Pre-implementation (local branch asset): Architecture 01 "Network Firewall —
# firewall + reviewed FQDN allowlist" for the protected private egress path
# (infra/modules/vpc inspection tier). Produces the stateful rule group whose ARN the
# Closed Draft network_firewall module takes as configuration.rule_group_arn.
#
# Evidence (read 2026-12-11): AWS Network Firewall Developer Guide "Stateful domain
# list rule groups" (a leading "." matches the domain and all subdomains; TLS_SNI
# matches HTTPS only, HTTP_HOST matches HTTP only; HOME_NET defaults to the
# deployment VPC CIDR and must be set when protected traffic comes from elsewhere);
# Terraform aws_networkfirewall_rule_group (rules_source_list generated_rules_type
# ALLOWLIST, target_types, targets; rule_variables ip_sets HOME_NET;
# encryption_configuration).
#
# Scope note: a domain ALLOWLIST rule group filters HTTP and TLS traffic only. Other
# protocols are governed by the firewall policy defaults: with DEFAULT_ACTION_ORDER
# (Closed Draft network_firewall) they pass; with STRICT_ORDER and the
# network_firewall_policy candidate's aws:drop_established default they are dropped.

locals {
  name = "${var.name_prefix}-nfw-egress-allowlist"
}

resource "aws_networkfirewall_rule_group" "egress_allowlist" {
  name        = local.name
  description = "Reviewed FQDN allowlist for protected private egress"
  type        = "STATEFUL"
  capacity    = var.capacity

  rule_group {
    rule_variables {
      ip_sets {
        key = "HOME_NET"
        ip_set {
          definition = sort(tolist(var.home_net_cidrs))
        }
      }
    }

    stateful_rule_options {
      rule_order = var.rule_order
    }

    rules_source {
      rules_source_list {
        generated_rules_type = "ALLOWLIST"
        target_types         = sort(tolist(var.target_types))
        targets              = sort(tolist(var.allowed_domains))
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
}
