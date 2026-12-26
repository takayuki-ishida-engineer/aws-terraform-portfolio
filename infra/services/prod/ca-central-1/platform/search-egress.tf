# Platform base precedes warehouse search boundaries and the later node egress phase.
locals {
  search_egress_scope = {
    project     = var.project
    environment = local.environment
    partition   = "aws"
    account_id  = var.aws_account_id
    region      = local.region
  }
}

variable "search_egress_reference" {
  type = object({
    schema_version       = number
    status               = string
    scope                = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    vpc_id               = string
    activation_permitted = bool
    boundaries = map(object({
      security_group_id                  = string
      approved_source_security_group_ids = map(string)
      port                               = number
      protocol                           = string
      tls_required                       = bool
    }))
  })
  default = null

  validation {
    condition     = var.search_egress_reference == null
    error_message = "M2a draft only. search_egress_reference must remain null pending authorization."
  }

  validation {
    condition = var.search_egress_reference == null ? true : try(
      var.search_egress_reference.schema_version == 1 &&
      var.search_egress_reference.status == "BLOCKED" &&
      var.search_egress_reference.activation_permitted == false &&
      var.search_egress_reference.scope == local.search_egress_scope &&
      var.search_egress_reference.vpc_id == var.network_reference.vpc_id &&
      can(regex("^vpc-([0-9a-f]{8}|[0-9a-f]{17})$", var.search_egress_reference.vpc_id)) &&
      length(var.search_egress_reference.boundaries) > 0 &&
      length(distinct([for b in var.search_egress_reference.boundaries : b.security_group_id])) == length(var.search_egress_reference.boundaries) &&
      alltrue([for purpose, b in var.search_egress_reference.boundaries :
        contains(["a4-data", "ai-vector"], purpose) &&
        b.protocol == "tcp" && b.port == 443 && b.tls_required == true &&
        can(regex("^sg-([0-9a-f]{8}|[0-9a-f]{17})$", b.security_group_id)) &&
        contains(keys(b.approved_source_security_group_ids), "eks-node") &&
        length(distinct(values(b.approved_source_security_group_ids))) == length(b.approved_source_security_group_ids) &&
        alltrue([for source, id in b.approved_source_security_group_ids :
          (source == "eks-node" || (purpose == "a4-data" && source == "emr")) &&
          can(regex("^sg-([0-9a-f]{8}|[0-9a-f]{17})$", id)) && id != b.security_group_id
        ])
    ]), false)
    error_message = "Require distinct scoped HTTPS search destinations, the EKS node source and optional A4-only EMR metadata."
  }
  validation {
    condition     = var.search_egress_reference == null ? true : try(!contains(keys(var.search_egress_reference.boundaries), "ai-vector") || (local.selection_bound ? local.selection_functions.ai_aoss : false), false)
    error_message = "Require compatible scoped settings for search_egress_reference."
  }
}

resource "aws_vpc_security_group_egress_rule" "search" {
  for_each                     = var.search_egress_reference == null ? {} : var.search_egress_reference.boundaries
  security_group_id            = module.eks_platform.security_group_ids.nodes
  referenced_security_group_id = each.value.security_group_id
  ip_protocol                  = "tcp"
  from_port                    = 443
  to_port                      = 443
  tags                         = merge(var.tags, { Name = "${local.name_prefix}-sg-nodes-out-${each.key}", service = "sg" })

  lifecycle {
    precondition {
      condition = try(
        each.value.approved_source_security_group_ids["eks-node"] == module.eks_platform.security_group_ids.nodes &&
      each.value.security_group_id != module.eks_platform.security_group_ids.nodes, false)
      error_message = "Require this platform's actual node SG and a separate search destination."
    }
  }
}

output "search_egress_candidate" {
  value = {
    schema_version       = 1
    status               = "BLOCKED"
    scope                = local.search_egress_scope
    activation_permitted = false
    rules = { for purpose, rule in aws_vpc_security_group_egress_rule.search : purpose => {
      rule_id                       = rule.id
      source_security_group_id      = rule.security_group_id
      destination_security_group_id = rule.referenced_security_group_id
    } }
  }
}
