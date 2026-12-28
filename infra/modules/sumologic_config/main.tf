locals {
  name_prefix = "${var.project}-${var.environment}"
}

resource "sumologic_collector" "this" {
  name        = "${local.name_prefix}-collector"
  description = "Hosted collector for ${local.name_prefix} (Terraform managed)"
  category    = "${var.project}/${var.environment}"
  timezone    = "Etc/UTC"
  fields = {
    project     = var.project
    environment = var.environment
  }
}

resource "sumologic_partition" "security" {
  name                          = replace("${local.name_prefix}_security", "-", "_")
  routing_expression            = "_sourceCategory=${var.security_category}"
  retention_period              = var.retention_days
  is_compliant                  = false
  is_included_in_default_search = true
}

resource "sumologic_monitor" "this" {
  for_each = var.log_monitors

  name             = each.value.name
  description      = "Security log detection (Terraform managed)"
  type             = "MonitorsLibraryMonitor"
  content_type     = "Monitor"
  monitor_type     = "Logs"
  is_disabled      = false
  evaluation_delay = "5m"
  query_time_type  = "searchableTime"
  tags = {
    project     = var.project
    environment = var.environment
  }

  queries {
    row_id = "A"
    query  = each.value.query
  }

  trigger_conditions {
    logs_static_condition {
      critical {
        time_range = "15m"
        frequency  = "5m"
        alert {
          threshold      = 0
          threshold_type = "GreaterThan"
        }
        resolution {
          threshold      = 0
          threshold_type = "LessThanOrEqual"
        }
      }
    }
  }

  dynamic "notifications" {
    for_each = length(var.notify_emails) == 0 ? [] : [1]
    content {
      notification {
        connection_type = "Email"
        recipients      = var.notify_emails
        subject         = "Monitor Alert: {{TriggerType}} on {{Name}}"
        time_zone       = "UTC"
        message_body    = "Triggered {{TriggerType}} Alert on {{Name}}: {{QueryURL}}"
      }
      run_for_trigger_types = ["Critical", "ResolvedCritical"]
    }
  }
}

resource "sumologic_cse_match_rule" "this" {
  for_each                = var.cse_match_rules
  name                    = "${local.name_prefix} ${each.value.name}"
  expression              = each.value.expression
  name_expression         = each.value.name_expression
  description_expression  = each.value.description_expression
  summary_expression      = each.value.summary_expression
  enabled                 = false
  is_prototype            = false
  tags                    = distinct(concat([var.project, var.environment, "managed:terraform"], each.value.tags))
  suppression_window_size = each.value.suppression_window_ms
  dynamic "entity_selectors" {
    for_each = each.value.entity_selectors
    content {
      entity_type = entity_selectors.value.entity_type
      expression  = entity_selectors.value.expression
    }
  }
  severity_mapping {
    type    = "constant"
    default = each.value.severity
  }
}
