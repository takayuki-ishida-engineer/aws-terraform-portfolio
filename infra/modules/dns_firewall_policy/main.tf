# Resolver DNS Firewall for the workload VPC: threat lists, tunnelling and generated
# domain detection first, then the reviewed destinations, then everything else.
# The fixture-only dns_firewall module stays unchanged.
#
# The reviewed destinations come from the same flow catalog as the Network Firewall
# allowlist (infra/catalog/network-flows.json). A leading dot means the domain and all
# subdomains there, so it becomes two entries here ("example.com" and "*.example.com").
#
# Evidence: Route 53 Developer Guide "Managed Domain Lists" and "DNS Firewall Advanced";
# provider documentation hashicorp/aws 6.72.0 (firewall_rule: dns_threat_protection and
# confidence_threshold conflict with a domain list; ALLOW is not valid there).

locals {
  prefix = "${var.scope.project}-${var.scope.environment}-r53"

  allowed = sort(distinct(flatten([
    for d in var.allowed_domains : startswith(d, ".") ? [trimprefix(d, "."), "*${d}"] : [d]
  ])))

  managed = { for i, k in sort(keys(var.managed_domain_lists)) : k => merge(var.managed_domain_lists[k], { priority = 100 + i }) }
  threats = { for i, k in sort(keys(var.advanced_protection)) : k => merge(var.advanced_protection[k], { priority = 200 + i }) }
}

# The list ID is Regional input. Reading the list back proves that AWS owns it and that
# the ID really is the named list, before a rule uses it.
data "aws_route53_resolver_firewall_domain_list" "managed" {
  for_each                = local.managed
  firewall_domain_list_id = each.value.list_id

  lifecycle {
    postcondition {
      condition     = self.name == each.key && try(length(self.managed_owner_name) > 0, false)
      error_message = "The domain list ID is not the named AWS managed list of this Region."
    }
  }
}

resource "aws_route53_resolver_firewall_domain_list" "allowed" {
  name    = "${local.prefix}-allowed"
  domains = local.allowed
  tags    = { Name = "${local.prefix}-allowed", service = "r53" }
}

resource "aws_route53_resolver_firewall_domain_list" "everything" {
  name    = "${local.prefix}-everything"
  domains = ["*"]
  tags    = { Name = "${local.prefix}-everything", service = "r53" }
}

resource "aws_route53_resolver_firewall_rule_group" "this" {
  name = "${local.prefix}-egress"
  tags = { Name = "${local.prefix}-egress", service = "r53" }
}

resource "aws_route53_resolver_firewall_rule" "managed" {
  for_each                = local.managed
  name                    = "${local.prefix}-${lower(trimprefix(each.key, "AWSManagedDomains"))}"
  action                  = each.value.action
  block_response          = each.value.action == "BLOCK" ? "NXDOMAIN" : null
  priority                = each.value.priority
  firewall_domain_list_id = data.aws_route53_resolver_firewall_domain_list.managed[each.key].firewall_domain_list_id
  firewall_rule_group_id  = aws_route53_resolver_firewall_rule_group.this.id
}

resource "aws_route53_resolver_firewall_rule" "advanced" {
  for_each               = local.threats
  name                   = "${local.prefix}-${lower(replace(each.key, "_", "-"))}"
  action                 = each.value.action
  block_response         = each.value.action == "BLOCK" ? "NXDOMAIN" : null
  priority               = each.value.priority
  dns_threat_protection  = each.key
  confidence_threshold   = each.value.confidence_threshold
  firewall_rule_group_id = aws_route53_resolver_firewall_rule_group.this.id
}

# A reviewed name may answer with a CNAME of its own provider. The chain is trusted only
# for reviewed names; the threat rules above already looked at every name in the chain.
resource "aws_route53_resolver_firewall_rule" "allowed" {
  name                               = "${local.prefix}-allowed"
  action                             = "ALLOW"
  priority                           = 300
  firewall_domain_list_id            = aws_route53_resolver_firewall_domain_list.allowed.id
  firewall_domain_redirection_action = "TRUST_REDIRECTION_DOMAIN"
  firewall_rule_group_id             = aws_route53_resolver_firewall_rule_group.this.id
}

resource "aws_route53_resolver_firewall_rule" "everything_else" {
  name                    = "${local.prefix}-everything-else"
  action                  = var.unlisted_domains
  block_response          = var.unlisted_domains == "BLOCK" ? "NODATA" : null
  priority                = 900
  firewall_domain_list_id = aws_route53_resolver_firewall_domain_list.everything.id
  firewall_rule_group_id  = aws_route53_resolver_firewall_rule_group.this.id
}

resource "aws_route53_resolver_firewall_rule_group_association" "this" {
  name                   = "${local.prefix}-egress"
  firewall_rule_group_id = aws_route53_resolver_firewall_rule_group.this.id
  mutation_protection    = var.scope.environment == "dev" ? "DISABLED" : "ENABLED"
  priority               = 101
  vpc_id                 = var.vpc_id
  tags                   = { Name = "${local.prefix}-egress", service = "r53" }

  # The group must be complete before it filters live queries.
  depends_on = [
    aws_route53_resolver_firewall_rule.managed, aws_route53_resolver_firewall_rule.advanced,
    aws_route53_resolver_firewall_rule.allowed, aws_route53_resolver_firewall_rule.everything_else,
  ]
}

# Closed on failure: a query that the firewall cannot judge is not answered.
resource "aws_route53_resolver_firewall_config" "this" {
  resource_id        = var.vpc_id
  firewall_fail_open = "DISABLED"
}
