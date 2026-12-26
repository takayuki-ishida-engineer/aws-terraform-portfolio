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
    condition = alltrue([for c in var.notification_configuration_ids : can(regex(
      "^[A-Za-z0-9-]+:(email|amazonsns|msteams|newrelic|opsgenie|pagerduty|pushover|servicenow|slack|webhook|zapier|swsd)$", c
    ))])
    error_message = "notification_configuration_ids must use the documented id:type format and notification type."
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
    condition = alltrue([for k, a in var.alerts : try(
      can(regex("^[a-z][a-z0-9-]{1,40}$", k)) &&
      contains(["INFO", "WARNING", "CRITICAL"], a.severity) &&
      contains(["AVG", "COUNT", "LAST", "MAX", "MIN", "SUM"], a.aggregation_type) &&
      trimspace(a.metric_name) != "" &&
      length(a.target_entity_types) > 0 &&
      alltrue([for e in a.target_entity_types : trimspace(e) != ""]) &&
      can(regex("^(=|!=|>|<|>=|<=)[0-9]+([.][0-9]+)?$", a.threshold)) &&
      !(a.aggregation_type == "COUNT" && can(regex("^=0+([.]0+)?$", a.threshold))) &&
      can(regex("^[1-9][0-9]*[mh]$", a.duration)) &&
      a.trigger_delay_s >= 60 && a.trigger_delay_s <= 86400 && a.trigger_delay_s % 60 == 0,
      false
    )])
    error_message = "alerts need nonempty metric and entity types, documented severity/aggregation, a numeric threshold (COUNT =0 is unsupported), a positive m/h duration and a 60-86400 s whole-minute delay."
  }
}
