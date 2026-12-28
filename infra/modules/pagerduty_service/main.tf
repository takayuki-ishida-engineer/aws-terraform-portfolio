# =============================================================================
# PagerDuty service (pass 11): AND pagerduty (Alertmanager escalation).
#
# Manages the escalation policy and the service. The Events API v2 integration key
# that Alertmanager uses (kubernetes/gitops/alternatives/pagerduty/
# alertmanagerconfig.template.yaml) is NOT created here: pagerduty_service_integration
# exposes the key as an attribute, which would store a secret in Terraform state
# (Secrets Manager approach A forbids it). The operator adds the Events API v2
# integration to the service in PagerDuty and registers the key in Secrets Manager,
# from where the Kubernetes Secret is synced. The provider token comes from
# PAGERDUTY_TOKEN (or scoped OAuth) in the operator environment.
# =============================================================================

locals {
  name = "${var.project}-${var.environment}"
}

resource "pagerduty_escalation_policy" "this" {
  name        = "${local.name}-escalation"
  description = "Escalation for ${local.name} (Terraform managed)"
  num_loops   = 2
  teams       = var.team_id == null ? null : [var.team_id]

  dynamic "rule" {
    for_each = var.escalation
    content {
      escalation_delay_in_minutes = rule.value.delay_minutes
      dynamic "target" {
        for_each = rule.value.targets
        content {
          type = target.value.type
          id   = target.value.id
        }
      }
    }
  }
}

resource "pagerduty_service" "this" {
  name                    = local.name
  description             = "Platform and application alerts of ${local.name} (Terraform managed)"
  escalation_policy       = pagerduty_escalation_policy.this.id
  auto_resolve_timeout    = 14400
  acknowledgement_timeout = 1800

  incident_urgency_rule {
    type    = "constant"
    urgency = var.urgency
  }

  auto_pause_notifications_parameters {
    enabled = true
    timeout = 300
  }
}
