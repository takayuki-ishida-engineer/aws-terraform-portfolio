# W6 read-only validation of W2's *offline* design. Never an admission receipt.
variable "o2_notification_design_offline" {
  type = object({
    environment          = string
    region               = string
    account_id           = string
    key_domain           = string
    mode                 = string
    key_spec             = string
    key_usage            = string
    rotation_days        = number
    topic_roles          = list(string)
    key_arn              = string
    activation_permitted = bool
    status               = string
  })
  default = null
  validation {
    condition = var.o2_notification_design_offline == null ? true : try(
      var.scope.environment == "prod" && var.scope.region == "ca-central-1" &&
      var.o2_notification_design_offline.environment == "prod" &&
      var.o2_notification_design_offline.region == "ca-central-1" &&
      var.o2_notification_design_offline.account_id == "000000000000" &&
      var.o2_notification_design_offline.key_domain == "ops" &&
      var.o2_notification_design_offline.mode == "customer_managed" &&
      var.o2_notification_design_offline.key_spec == "SYMMETRIC_DEFAULT" &&
      var.o2_notification_design_offline.key_usage == "ENCRYPT_DECRYPT" &&
      var.o2_notification_design_offline.rotation_days == 365 &&
      length(var.o2_notification_design_offline.topic_roles) == 2 &&
      toset(var.o2_notification_design_offline.topic_roles) == toset(["primary", "failure"]) &&
      var.o2_notification_design_offline.key_arn == null &&
      var.o2_notification_design_offline.activation_permitted == false &&
    var.o2_notification_design_offline.status == "OFFLINE_ONLY", false)
    error_message = "Only an inert B2 notification-design projection may be compared."
  }
}
output "o2_notification_contract_candidate" {
  value = {
    status                = var.o2_notification_design_offline == null ? "INPUT_REQUIRED" : "OFFLINE_ONLY"
    scope                 = { environment = var.scope.environment, region = var.scope.region }
    primary_owner         = "O1"
    failure_owner         = "O2"
    service_key_received  = false
    receipt_verified      = false
    dispatch_permitted    = false
    execution_permitted   = false
    delivery_max_seconds  = 86400
    delivery_max_attempts = 185
    approval_max_seconds  = 900
  }
}
