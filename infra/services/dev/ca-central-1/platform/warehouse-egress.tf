# Separate platform phase after the warehouse boundary. The base cluster is independent.
locals {
  warehouse_egress_scope = {
    project     = var.project
    environment = local.environment
    partition   = "aws"
    account_id  = var.aws_account_id
    region      = local.region
  }
}

variable "warehouse_egress_reference" {
  description = "Narrow projection of warehouse_boundary_reference_candidate."
  type = object({
    schema_version                     = number
    status                             = string
    scope                              = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    vpc_id                             = string
    security_group_id                  = string
    approved_source_security_group_ids = map(string)
    client_tls_contract = object({
      port                = number
      server_tls_required = bool
      client_sslmode      = string
      ca_source           = string
    })
  })
  default = null

  validation {
    condition     = var.warehouse_egress_reference == null
    error_message = "M2a draft only. warehouse_egress_reference must remain null pending authorization."
  }

  validation {
    condition = var.warehouse_egress_reference == null ? true : try(
      var.warehouse_egress_reference.schema_version == 1 &&
      var.warehouse_egress_reference.status == "BLOCKED" &&
      var.warehouse_egress_reference.scope == local.warehouse_egress_scope &&
      var.warehouse_egress_reference.vpc_id == var.network_reference.vpc_id &&
      can(regex("^sg-([0-9a-f]{8}|[0-9a-f]{17})$", var.warehouse_egress_reference.security_group_id)) &&
      length(var.warehouse_egress_reference.approved_source_security_group_ids) == 1 &&
      can(regex("^sg-([0-9a-f]{8}|[0-9a-f]{17})$", var.warehouse_egress_reference.approved_source_security_group_ids["eks-node"])) &&
      var.warehouse_egress_reference.security_group_id != var.warehouse_egress_reference.approved_source_security_group_ids["eks-node"] &&
      var.warehouse_egress_reference.client_tls_contract == {
        port                = 5439
        server_tls_required = true
        client_sslmode      = "verify-full"
        ca_source           = "AWS Redshift regional CA bundle"
      }, false)
    error_message = "Require the scoped warehouse boundary, distinct node and warehouse SGs and the Redshift verify-full contract."
  }
}

resource "aws_vpc_security_group_egress_rule" "warehouse" {
  for_each = var.warehouse_egress_reference == null ? {} : { candidate = var.warehouse_egress_reference }

  security_group_id            = module.eks_platform.security_group_ids.nodes
  referenced_security_group_id = each.value.security_group_id
  ip_protocol                  = "tcp"
  from_port                    = 5439
  to_port                      = 5439
  description                  = "Redshift TLS only to approved warehouse SG"
  tags                         = merge(var.tags, { Name = "${local.name_prefix}-sg-nodes-out-redshift", service = "sg" })

  lifecycle {
    precondition {
      condition = try(
        each.value.approved_source_security_group_ids == tomap({ "eks-node" = module.eks_platform.security_group_ids.nodes }) &&
        each.value.security_group_id != module.eks_platform.security_group_ids.nodes, false)
      error_message = "The boundary must approve only this platform's custom node SG and target a different SG."
    }
  }
}

output "warehouse_egress_candidate" {
  value = {
    schema_version                = 1
    status                        = "BLOCKED"
    scope                         = local.warehouse_egress_scope
    rule_id                       = try(aws_vpc_security_group_egress_rule.warehouse["candidate"].id, null)
    source_security_group_id      = module.eks_platform.security_group_ids.nodes
    destination_security_group_id = try(var.warehouse_egress_reference.security_group_id, null)
    activation_permitted          = false
  }
}
