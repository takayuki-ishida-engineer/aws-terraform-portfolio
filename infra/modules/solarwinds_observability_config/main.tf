# =============================================================================
# SolarWinds Observability (pass 11): OPTIONAL solarwinds_observability, adopted only
# for hybrid, network or data-center scope.
#
# The in-cluster collector is kubernetes/gitops/alternatives/apm/
# swo-k8s-collector-values.template.yaml. This module manages the alert definitions
# with their notification routing. API tokens are not created here (swo_apitoken
# would store the token in Terraform state); the provider reads its token from the
# operator environment and the collector token stays in its Kubernetes Secret.
# =============================================================================

resource "swo_alert" "this" {
  for_each = var.alerts

  name                  = "[${var.environment}] ${var.project} ${each.key}"
  description           = "Managed by Terraform (${var.project}-${var.environment})."
  severity              = each.value.severity
  enabled               = true
  trigger_reset_actions = true
  trigger_delay_seconds = each.value.trigger_delay_s

  conditions = [
    {
      metric_name         = each.value.metric_name
      target_entity_types = each.value.target_entity_types
      aggregation_type    = each.value.aggregation_type
      threshold           = each.value.threshold
      duration            = each.value.duration
      not_reporting       = false
    },
  ]

  notification_actions = length(var.notification_configuration_ids) == 0 ? null : [
    {
      configuration_ids       = var.notification_configuration_ids
      resend_interval_seconds = 3600
    },
  ]
}
