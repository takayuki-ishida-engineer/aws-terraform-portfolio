# Separate platform phase after the database boundary. The base cluster is independent.
locals {
  database_egress_scope = {
    project     = var.project
    environment = local.environment
    partition   = "aws"
    account_id  = var.aws_account_id
    region      = local.region
  }
}

variable "database_egress_reference" {
  description = "Narrow projection of database_boundary_reference_candidate."
  type = object({
    schema_version                     = number
    status                             = string
    scope                              = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    vpc_id                             = string
    engine                             = string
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
    condition     = var.database_egress_reference == null
    error_message = "M2a draft only. database_egress_reference must remain null pending authorization."
  }

  validation {
    condition = var.database_egress_reference == null ? true : try(
      var.database_egress_reference.schema_version == 1 &&
      var.database_egress_reference.status == "BLOCKED" &&
      var.database_egress_reference.scope == local.database_egress_scope &&
      var.database_egress_reference.vpc_id == var.network_reference.vpc_id &&
      contains(["rds_postgresql", "aurora_postgresql"], var.database_egress_reference.engine) &&
      can(regex("^sg-([0-9a-f]{8}|[0-9a-f]{17})$", var.database_egress_reference.security_group_id)) &&
      length(var.database_egress_reference.approved_source_security_group_ids) == 1 &&
      can(regex("^sg-([0-9a-f]{8}|[0-9a-f]{17})$", var.database_egress_reference.approved_source_security_group_ids["eks-node"])) &&
      var.database_egress_reference.security_group_id != var.database_egress_reference.approved_source_security_group_ids["eks-node"] &&
      var.database_egress_reference.client_tls_contract == {
        port                = 5432
        server_tls_required = true
        client_sslmode      = "verify-full"
        ca_source           = "AWS RDS regional CA bundle"
      }, false)
    error_message = "Require the scoped database boundary, distinct node and database SGs and the PostgreSQL verify-full contract."
  }
  validation {
    condition = var.database_egress_reference == null ? true : try(local.selection_bound && (var.database_egress_reference.engine == local.selection_v1.or["relational_database"]), false)
    error_message = "Require compatible scoped settings for database_egress_reference."
  }
}

resource "aws_vpc_security_group_egress_rule" "database" {
  for_each = var.database_egress_reference == null ? {} : { candidate = var.database_egress_reference }

  security_group_id            = module.eks_platform.security_group_ids.nodes
  referenced_security_group_id = each.value.security_group_id
  ip_protocol                  = "tcp"
  from_port                    = 5432
  to_port                      = 5432
  description                  = "PostgreSQL TLS only to approved database SG"
  tags                         = merge(var.tags, { Name = "${local.name_prefix}-sg-nodes-out-rds", service = "sg" })

  lifecycle {
    precondition {
      condition = try(
        each.value.approved_source_security_group_ids == tomap({ "eks-node" = module.eks_platform.security_group_ids.nodes }) &&
        each.value.security_group_id != module.eks_platform.security_group_ids.nodes, false)
      error_message = "The boundary must approve only this platform's custom node SG and target a different SG."
    }
  }
}

output "database_egress_candidate" {
  value = {
    schema_version                = 1
    status                        = "BLOCKED"
    scope                         = local.database_egress_scope
    rule_id                       = try(aws_vpc_security_group_egress_rule.database["candidate"].id, null)
    source_security_group_id      = module.eks_platform.security_group_ids.nodes
    destination_security_group_id = try(var.database_egress_reference.security_group_id, null)
    activation_permitted          = false
  }
}
