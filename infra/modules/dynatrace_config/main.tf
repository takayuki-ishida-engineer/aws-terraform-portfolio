locals {
  name_prefix = "${var.project}-${var.environment}"
  app_ns      = "${var.project}-app"
  data_ns     = "${var.project}-data"
}

resource "dynatrace_management_zone_v2" "this" {
  name        = local.name_prefix
  description = "Entities of ${local.name_prefix}: Kubernetes namespaces ${local.app_ns} and ${local.data_ns}."

  rules {
    rule {
      type            = "SELECTOR"
      enabled         = true
      entity_selector = "type(\"CLOUD_APPLICATION_NAMESPACE\"),entityName.in(\"${local.app_ns}\",\"${local.data_ns}\")"
    }
    rule {
      type            = "SELECTOR"
      enabled         = true
      entity_selector = "type(\"SERVICE\"),toRelationships.runsOn(type(\"CLOUD_APPLICATION_NAMESPACE\"),entityName.in(\"${local.app_ns}\",\"${local.data_ns}\"))"
    }
  }
}

resource "dynatrace_alerting" "this" {
  name            = local.name_prefix
  management_zone = dynatrace_management_zone_v2.this.legacy_id

  rules {
    rule {
      severity_level   = "AVAILABILITY"
      delay_in_minutes = var.alerting.availability_delay
      include_mode     = "NONE"
    }
    rule {
      severity_level   = "ERRORS"
      delay_in_minutes = var.alerting.error_delay
      include_mode     = "NONE"
    }
    rule {
      severity_level   = "PERFORMANCE"
      delay_in_minutes = var.alerting.performance_delay
      include_mode     = "NONE"
    }
    rule {
      severity_level   = "RESOURCE_CONTENTION"
      delay_in_minutes = var.alerting.resource_delay
      include_mode     = "NONE"
    }
  }
}
