# Sign-in of the operators to the dashboards (Grafana in the cluster).
#
# Order of use: this file, the domain in the list of the Network Firewall
# (network-protection/egress-protection.tf), the Grafana values, then accounts and groups by
# an administrator. The local administrator of Grafana stays for an outage of the pool.

variable "operator_sign_in" {
  description = "Private host name of Grafana and the prefix of the sign-in domain."
  type        = object({ grafana_host = string, domain_prefix = string })
  default     = null

  validation {
    condition     = var.operator_sign_in == null
    error_message = "M2a draft only. operator_sign_in must remain null pending authorization."
  }
}

module "dashboard_sign_in" {
  source   = "../../../../modules/dashboard_sign_in"
  for_each = var.operator_sign_in == null ? {} : { this = var.operator_sign_in }

  scope         = module.context.scope
  grafana_host  = each.value.grafana_host
  domain_prefix = each.value.domain_prefix
}

output "operator_sign_in_candidate" {
  description = "Configured sign-in. No account exists and nobody signed in."
  value = var.operator_sign_in == null ? null : {
    status               = "BLOCKED"
    activation_permitted = false
    sign_in              = module.dashboard_sign_in["this"].sign_in
    blockers             = ["FIREWALL_DOMAIN_PENDING", "ACCOUNTS_AND_GROUPS_PENDING"]
  }
}
