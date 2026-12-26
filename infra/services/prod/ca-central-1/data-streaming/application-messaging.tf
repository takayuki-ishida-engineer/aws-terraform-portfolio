# Queues, topic and scheduled jobs of the applications. The stream (MSK) carries events for
# analysis; these queues carry work for one consumer each.
#
# Order of use: publisher and consumer roles, operations key, then this file with
# enabled = false. After a synthetic message per queue: enabled = true. The output redrive is
# the target list of the runbook RB-07.

variable "application_messaging" {
  description = "Reviewed inputs of the application messages."
  type = object({
    purpose             = string
    operations_key_arn  = string
    boundary_arn        = string
    publisher_role_arns = set(string)
    queues = map(object({
      visibility_seconds     = number
      retention_seconds      = optional(number, 345600)
      tries                  = optional(number, 5)
      oldest_message_seconds = optional(number, 900)
      filter                 = optional(string)
    }))
    schedules       = optional(map(object({ expression = string, timezone = optional(string, "UTC"), queue = string })), {})
    alarm_topic_arn = optional(string)
    enabled         = optional(bool, false)
  })
  default = null

  validation {
    condition     = var.application_messaging == null
    error_message = "M2a draft only. application_messaging must remain null pending authorization."
  }
  validation {
    condition     = var.application_messaging == null ? true : !var.application_messaging.enabled
    error_message = "Schedules start switched off. Switching them on is a separate authorized change."
  }
}

module "application_messaging" {
  source   = "../../../../modules/application_messaging"
  for_each = var.application_messaging == null ? {} : { this = var.application_messaging }

  scope                    = module.context.scope
  purpose                  = each.value.purpose
  enabled                  = each.value.enabled
  operations_key_arn       = each.value.operations_key_arn
  permissions_boundary_arn = each.value.boundary_arn
  publisher_role_arns      = each.value.publisher_role_arns
  queues                   = each.value.queues
  schedules                = each.value.schedules
  alarm_topic_arn          = each.value.alarm_topic_arn
}

output "application_messaging_candidate" {
  description = "Configured queues and jobs. No message was sent."
  value = var.application_messaging == null ? null : {
    status               = "BLOCKED"
    activation_permitted = false
    messaging            = module.application_messaging["this"].messaging
    access               = module.application_messaging["this"].access
    blockers             = ["CONSUMER_ROLE_BINDING_PENDING", "DELIVERY_READBACK_PENDING"]
  }
}
