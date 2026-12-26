# VPC firewall and its logs for the protected private egress path. The fixture-only
# network_firewall module stays unchanged: it admits one synthetic DEV value and can
# never create a firewall. This module is the PROD implementation behind the root gate.
#
# Two-phase order: network (protected subnets, no default route) -> this firewall ->
# network again with the endpoint of the same AZ. The endpoint map is only configured
# state. The network root accepts it through a separate, dated firewall readiness record.
#
# Evidence (provider documentation hashicorp/aws 6.72.0): networkfirewall_firewall
# (delete_protection, subnet_change_protection, firewall_policy_change_protection,
# enabled_analysis_types, firewall_status.sync_states) and
# networkfirewall_logging_configuration (one block per log type).

locals {
  name = "${var.scope.project}-${var.scope.environment}-nfw"
  logs = toset(["alert", "flow"])
}

module "logs" {
  source   = "../cloudwatch_logs"
  for_each = local.logs

  name              = "/${var.scope.project}/${var.scope.environment}/nfw/${each.key}"
  service           = "nfw"
  retention_in_days = var.logs.retention_in_days
  kms_key_arn       = var.logs.kms_key_arn
}

resource "aws_networkfirewall_firewall" "this" {
  name        = local.name
  description = "Inspected egress of the protected private subnets"
  vpc_id      = var.vpc_id

  firewall_policy_arn = var.firewall_policy_arn

  # Removing the firewall or a subnet cuts the only default route of the protected
  # subnets. The policy itself stays changeable, so that rules can be tightened.
  delete_protection                 = true
  subnet_change_protection          = true
  firewall_policy_change_protection = false
  enabled_analysis_types            = ["TLS_SNI"]

  dynamic "subnet_mapping" {
    for_each = var.firewall_subnet_ids_by_az
    content {
      subnet_id       = subnet_mapping.value
      ip_address_type = "IPV4"
    }
  }

  dynamic "encryption_configuration" {
    for_each = var.kms_key_arn == null ? [] : [var.kms_key_arn]
    content {
      type   = "CUSTOMER_KMS"
      key_id = encryption_configuration.value
    }
  }

  tags = { Name = local.name, service = "nfw" }
}

resource "aws_networkfirewall_logging_configuration" "this" {
  firewall_arn = aws_networkfirewall_firewall.this.arn

  logging_configuration {
    dynamic "log_destination_config" {
      for_each = local.logs
      content {
        log_type             = upper(log_destination_config.key)
        log_destination_type = "CloudWatchLogs"
        log_destination = {
          logGroup = module.logs[log_destination_config.key].log_group_name
        }
      }
    }
  }
}
