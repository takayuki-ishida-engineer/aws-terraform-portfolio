locals {
  name_prefix = "${var.project}-${var.environment}"
  app_ns      = "${var.project}-app"
  data_ns     = "${var.project}-data"
  svc         = var.service.name
  env         = var.environment
}

locals {
  detectors = {
    error_pct = {
      name    = "[${local.env}] ${local.svc} error percentage"
      program = <<-EOT
        errors = data('service.request.count', filter=filter('sf_service', '${local.svc}') and filter('sf_environment', '${local.env}') and filter('sf_error', 'true'), rollup='sum').sum(over='5m')
        total = data('service.request.count', filter=filter('sf_service', '${local.svc}') and filter('sf_environment', '${local.env}'), rollup='sum').sum(over='5m')
        pct = (errors / total * 100).publish('error_pct')
        detect(when(pct > ${var.service.error_pct_warn}, '10m')).publish('warn')
        detect(when(pct > ${var.service.error_pct_crit}, '10m')).publish('crit')
      EOT
    }
    p90_latency = {
      name    = "[${local.env}] ${local.svc} p90 latency"
      program = <<-EOT
        p90 = data('service.request.duration.ns.p90', filter=filter('sf_service', '${local.svc}') and filter('sf_environment', '${local.env}')).max().publish('p90')
        detect(when(p90 > ${var.service.p90_latency_warn_s * 1000000000}, '10m')).publish('warn')
        detect(when(p90 > ${var.service.p90_latency_crit_s * 1000000000}, '10m')).publish('crit')
      EOT
    }
    restarts = {
      name    = "[${local.env}] ${local.app_ns} container restarts"
      program = <<-EOT
        r = data('k8s.container.restarts', filter=filter('k8s.namespace.name', '${local.app_ns}')).sum().delta().sum(over='10m').publish('restarts')
        detect(when(r > 1)).publish('warn')
        detect(when(r > 3)).publish('crit')
      EOT
    }
    dbt_failed = {
      name    = "[${local.env}] dbt job failed pods"
      program = <<-EOT
        f = data('k8s.job.failed_pods', filter=filter('k8s.namespace.name', '${local.data_ns}')).max().publish('failed')
        detect(when(f > 0)).publish('warn')
        detect(when(f > 0, '15m')).publish('crit')
      EOT
    }
  }
}

resource "signalfx_detector" "this" {
  for_each = local.detectors

  name         = each.value.name
  description  = "Managed by Terraform (${local.name_prefix})."
  program_text = each.value.program
  max_delay    = 60
  tags         = [local.env, "managed-terraform"]

  rule {
    description   = "warning threshold"
    severity      = "Warning"
    detect_label  = "warn"
    notifications = var.notifications
  }

  rule {
    description   = "critical threshold"
    severity      = "Critical"
    detect_label  = "crit"
    notifications = var.notifications
  }
}
