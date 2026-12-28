# Inspected egress of the PROD VPC: firewall with logs, DNS firewall and traffic records.
#
# Order of use (each step is a separate authorized action, none of them is taken here):
#   1. network base: protected subnets without a default route
#   2. rule group and strict-order policy of this root (network-firewall-rule-group.tf)
#   3. this file: firewall attachment, DNS firewall association, flow and query logs
#   4. network: private default route to the firewall endpoint of the same AZ, after an
#      independent readiness record (w2_firewall_observation)
# Teardown runs in the opposite order. Step 3 cannot be removed first: the firewall has
# delete protection and the private route tables would point to a missing endpoint.

variable "egress_protection" {
  description = "Reviewed inputs of the attached egress protection. The AWS service names are the Regional names that the interface endpoints and the S3 gateway serve."
  type = object({
    vpc_id                    = string
    firewall_subnet_ids_by_az = map(string)
    firewall_policy_arn       = string
    logs_key_arn              = string
    flow_log_bucket_arn       = string
    aws_service_domains       = set(string)
    managed_domain_lists      = map(object({ list_id = string, action = optional(string, "BLOCK") }))
    log_retention_in_days     = optional(number, 400)
  })
  default = null

  validation {
    condition     = var.egress_protection == null
    error_message = "M2a draft only. egress_protection must remain null pending authorization."
  }
  validation {
    condition = var.egress_protection == null ? true : alltrue([
      for d in var.egress_protection.aws_service_domains : endswith(d, ".amazonaws.com") || endswith(d, ".aws.dev") || endswith(d, ".api.aws")
    ])
    error_message = "aws_service_domains holds AWS service names only. Vendor names come from the reviewed egress contract."
  }
}

locals {
  egress_protection = var.egress_protection == null ? {} : { this = var.egress_protection }
}

module "network_firewall_deployment" {
  source   = "../../../../modules/network_firewall_deployment"
  for_each = local.egress_protection

  scope                     = module.context.scope
  vpc_id                    = each.value.vpc_id
  firewall_subnet_ids_by_az = each.value.firewall_subnet_ids_by_az
  firewall_policy_arn       = each.value.firewall_policy_arn
  logs                      = { retention_in_days = each.value.log_retention_in_days, kms_key_arn = each.value.logs_key_arn }
}

module "dns_firewall_policy" {
  source   = "../../../../modules/dns_firewall_policy"
  for_each = local.egress_protection

  scope                = module.context.scope
  vpc_id               = each.value.vpc_id
  allowed_domains      = setunion(each.value.aws_service_domains, local.saas_egress_domains)
  managed_domain_lists = each.value.managed_domain_lists
}

module "vpc_traffic_logs" {
  source   = "../../../../modules/vpc_traffic_logs"
  for_each = local.egress_protection

  scope               = module.context.scope
  vpc_id              = each.value.vpc_id
  flow_log_bucket_arn = each.value.flow_log_bucket_arn
  query_logs          = { kms_key_arn = each.value.logs_key_arn }
}

output "egress_protection_candidate" {
  description = "Configured facts for the readiness record. Endpoint IDs and log settings are configuration, not observed traffic."
  value = var.egress_protection == null ? null : {
    interface_version    = 1
    status               = "BLOCKED"
    activation_permitted = false
    scope                = module.context.scope
    firewall             = module.network_firewall_deployment["this"].configured
    endpoint_ids_by_az   = module.network_firewall_deployment["this"].endpoint_ids_by_az
    dns_rules            = module.dns_firewall_policy["this"].rules
    query_log_group_name = module.vpc_traffic_logs["this"].query_log_group_name
    blockers             = ["FIREWALL_AND_DNS_READBACK_PENDING", "LOG_DELIVERY_OBSERVATION_PENDING"]
  }

  precondition {
    condition = var.egress_protection == null || length(module.network_firewall_policy) == 0 ? true : (
      var.egress_protection.firewall_policy_arn == module.network_firewall_policy["candidate"].firewall_policy_arn
    )
    error_message = "The firewall must use the strict-order policy that this root manages."
  }
}
