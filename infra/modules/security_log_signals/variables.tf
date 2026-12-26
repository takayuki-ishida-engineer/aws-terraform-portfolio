variable "scope" {
  description = "Owning scope from the context module. Not authentication: the root restricts its provider."
  type        = object({ project = string, environment = string, partition = string, account_id = string, region = string })
  nullable    = false
  validation {
    condition     = var.scope.partition == "aws" && contains(["dev", "stg", "prod"], var.scope.environment) && can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)) && can(regex("^[0-9]{12}$", var.scope.account_id)) && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.scope.region))
    error_message = "scope needs partition aws, environment dev, stg or prod, a project token, a 12-digit account ID and a Region name."
  }
}

variable "trail_log_group_name" {
  description = "Log group that receives the management events of the account trail (audit_log_delivery module)."
  type        = string
  nullable    = false
  validation {
    condition     = var.trail_log_group_name == "/${var.scope.project}/${var.scope.environment}/trail/management"
    error_message = "trail_log_group_name must be the management event log group of the same project and environment."
  }
}

variable "query_log_group_name" {
  description = "Resolver query log group (vpc_traffic_logs module)."
  type        = string
  nullable    = false
  validation {
    condition     = var.query_log_group_name == "/${var.scope.project}/${var.scope.environment}/r53/queries"
    error_message = "query_log_group_name must be the resolver query log group of the same project and environment."
  }
}

variable "firewall_alert_log_group_name" {
  description = "Alert log group of the Network Firewall (network_firewall_deployment module)."
  type        = string
  nullable    = false
  validation {
    condition     = var.firewall_alert_log_group_name == "/${var.scope.project}/${var.scope.environment}/nfw/alert"
    error_message = "firewall_alert_log_group_name must be the firewall alert log group of the same project and environment."
  }
}

variable "web_acls" {
  description = "Regional web ACLs by entrance (waf_protection module). The viewer ACL reports in us-east-1 and needs its alarm there."
  type        = map(object({ name = string }))
  default     = {}
  nullable    = false
  validation {
    condition     = alltrue([for k, a in var.web_acls : contains(["api", "login"], k) && a.name == "${var.scope.project}-${var.scope.environment}-waf-${k}"])
    error_message = "web_acls accepts the api and login web ACLs of the same project and environment."
  }
}

variable "thresholds" {
  description = "Events in five minutes that are still usual. Starting values without a measurement; false alarms and volume are reviewed with synthetic input first and with real traffic after activation."
  type = object({
    denied_calls    = optional(number, 50)
    dns_blocked     = optional(number, 20)
    firewall_alerts = optional(number, 20)
  })
  default  = {}
  nullable = false
  validation {
    condition     = alltrue([for v in values(var.thresholds) : v >= 0 && v <= 10000 && floor(v) == v])
    error_message = "Thresholds are whole numbers from 0 to 10000."
  }
}
