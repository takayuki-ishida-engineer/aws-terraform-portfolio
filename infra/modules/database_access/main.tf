# Pre-implementation (local branch asset). Database network and TLS boundary that
# infra/modules/rds_postgres consumes through its subnet_group and
# security_group_ids inputs. Architecture 01: "DB SG: approved app sources",
# "DB subnet group across AZs", "TLS / TCP 5432", "TLS: verify CA + hostname".
#
# Creates: DB subnet group, database security group (ingress 5432 only from
# approved source security groups, no egress rule), and the parameter group for
# the selected engine with rds.force_ssl = 1. Creates no DB, secret or credential.

locals {
  is_aurora = var.engine == "aurora_postgresql"
  # Names follow <project>-<env>-<type>[-<purpose>] with the rds and sg tokens.
  names = {
    subnet_group   = "${var.name_prefix}-rds-subnets"
    security_group = "${var.name_prefix}-sg-rds"
    parameters     = local.is_aurora ? "${var.name_prefix}-rds-cluster-params" : "${var.name_prefix}-rds-params"
  }
  source_rule_name = { for purpose, _ in var.approved_source_security_group_ids : purpose => "${local.names.security_group}-in-${purpose}-postgres" }
  tls_parameters   = merge(var.additional_static_parameters, { "rds.force_ssl" = "1" })
}

resource "aws_db_subnet_group" "this" {
  name        = local.names.subnet_group
  description = "Dedicated database subnets across AZs (no internet route)"
  subnet_ids  = [for key in sort(keys(var.database_subnet_ids)) : var.database_subnet_ids[key]]
  tags        = merge(var.tags, { Name = local.names.subnet_group, service = "rds" })
}

resource "aws_security_group" "database" {
  name        = local.names.security_group
  description = "PostgreSQL from approved application security groups only; no egress"
  vpc_id      = var.vpc_id
  tags        = merge(var.tags, { Name = local.names.security_group, service = "sg" })
}

# One rule per approved source; no CIDR, prefix list or self rule. The group has no
# egress rules: PostgreSQL replies are stateful and the DB initiates nothing.
resource "aws_vpc_security_group_ingress_rule" "postgres" {
  for_each = var.approved_source_security_group_ids

  security_group_id            = aws_security_group.database.id
  referenced_security_group_id = each.value
  ip_protocol                  = "tcp"
  from_port                    = 5432
  to_port                      = 5432
  description                  = "PostgreSQL TLS from ${each.key}"
  tags                         = merge(var.tags, { Name = local.source_rule_name[each.key], service = "sg" })
}

resource "aws_db_parameter_group" "rds" {
  count = local.is_aurora ? 0 : 1

  name        = local.names.parameters
  family      = var.parameter_group_family
  description = "RDS PostgreSQL: TLS required (rds.force_ssl=1)"
  dynamic "parameter" {
    for_each = local.tls_parameters
    content {
      name         = parameter.key
      value        = parameter.value
      apply_method = "pending-reboot"
    }
  }
  tags = merge(var.tags, { Name = local.names.parameters, service = "rds" })
}

resource "aws_rds_cluster_parameter_group" "aurora" {
  count = local.is_aurora ? 1 : 0

  name        = local.names.parameters
  family      = var.parameter_group_family
  description = "Aurora PostgreSQL: TLS required (rds.force_ssl=1)"
  dynamic "parameter" {
    for_each = local.tls_parameters
    content {
      name         = parameter.key
      value        = parameter.value
      apply_method = "pending-reboot"
    }
  }
  tags = merge(var.tags, { Name = local.names.parameters, service = "rds" })
}
