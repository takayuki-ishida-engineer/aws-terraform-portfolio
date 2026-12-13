variable "project" {
  description = "Required project token."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,14}[a-z0-9]$", var.project))
    error_message = "project must be lowercase letters, digits or hyphens."
  }
}

variable "environment" {
  description = "Required environment token (dev, stg, prod)."
  type        = string
  nullable    = false
  validation {
    condition     = contains(["dev", "stg", "prod"], var.environment)
    error_message = "environment must be dev, stg or prod."
  }
}

variable "notification_configuration_ids" {
  description = "Existing SWO notification configurations in id:type form (email, amazonsns, webhook, pagerduty ...). They hold vendor endpoints or keys and are created in SolarWinds Observability."
  type        = list(string)
  default     = []
  nullable    = false
  validation {
    condition     = alltrue([for c in var.notification_configuration_ids : can(regex("^[A-Za-z0-9-]+:[a-z]+$", c))])
    error_message = "notification_configuration_ids must be id:type."
  }
}

variable "alerts" {
  description = "Metric alerts on the hybrid / network entities this optional selection exists for. Each names an SWO metric from the tenant's metric catalog, the entity types, an aggregation, a threshold like >=90 and a duration. Empty by default: the portfolio has no hybrid or network-device scope yet, and metric names come from the tenant catalog."
  type = map(object({
    severity            = string
    metric_name         = string
    target_entity_types = list(string)
    aggregation_type    = string
    threshold           = string
    duration            = string
    trigger_delay_s     = optional(number, 300)
  }))
  default  = {}
  nullable = false
  validation {
    condition     = alltrue([for k, a in var.alerts : can(regex("^[a-z][a-z0-9-]{1,40}$", k)) && contains(["INFO", "WARNING", "CRITICAL"], a.severity) && contains(["AVG", "COUNT", "LAST", "MAX", "MIN", "SUM"], a.aggregation_type) && can(regex("^(=|!=|>|<|>=|<=)[0-9.]+$", a.threshold)) && can(regex("^[0-9]+[mh]$", a.duration)) && a.trigger_delay_s >= 60 && a.trigger_delay_s <= 86400 && a.trigger_delay_s % 60 == 0])
    error_message = "alerts entries need a severity, an aggregation, a threshold like >=90, a duration like 5m and a trigger delay of 60-86400 s in whole minutes."
  }
}
