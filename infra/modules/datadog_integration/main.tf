# =============================================================================
# Datadog integration (pass 11): apm = datadog, siem = datadog_cloud_siem.
#
# AWS side: a role-delegation read role (saas_integration_role). The permission list
# comes from the provider's own data source (datadog_integration_aws_iam_permissions_
# standard: "the minimum list of IAM actions"), so the module invents no action list.
# Datadog side: the AWS account integration, the environment logs index (retention,
# daily cap), APM and Kubernetes monitors and, optionally, Cloud SIEM rules.
#
# Not here, by design:
# - API, application and client keys (provider credentials come from the operator
#   environment: DD_API_KEY / DD_APP_KEY, or keyless AWS authentication).
# - The agent (kubernetes/gitops/alternatives/apm/datadog-agent.template.yaml) and the
#   log transport (infra/modules/log_stream_forwarder).
# - A PagerDuty service key (the Datadog PagerDuty integration is configured in Datadog
#   with the key from the PagerDuty service; the key never reaches Terraform state).
# =============================================================================

data "datadog_integration_aws_iam_permissions_standard" "this" {
  count = local.aws_integration_enabled ? 1 : 0
}

resource "datadog_integration_aws_external_id" "this" {
  count = local.aws_integration_enabled ? 1 : 0
}

module "role" {
  count = local.aws_integration_enabled ? 1 : 0

  source = "../saas_integration_role"

  name_prefix = local.name_prefix
  purpose     = "datadog"
  vendor = {
    principal_arns = var.aws.datadog_principal_arns
    external_id    = datadog_integration_aws_external_id.this[0].id
  }
  read_actions = toset(data.datadog_integration_aws_iam_permissions_standard.this[0].iam_permissions)
  tags         = var.tags
}

resource "aws_iam_role_policy_attachment" "security_audit" {
  count      = var.cspm ? 1 : 0
  role       = module.role[0].role_name
  policy_arn = "arn:aws:iam::aws:policy/SecurityAudit"
}

locals {
  aws_integration_enabled = var.apm_enabled || var.cspm

  name_prefix = "${var.project}-${var.environment}"
  env_tag     = "env:${var.environment}"
  notify      = join(" ", var.notify)
  svc         = var.service == null ? "" : var.service.name
  span        = var.service == null ? "" : var.service.span
  app_ns      = "${var.project}-app"
  data_ns     = "${var.project}-data"
  mon_tags    = [local.env_tag, "service:${local.svc}", "managed:terraform"]
}

resource "datadog_integration_aws_account" "this" {
  count = local.aws_integration_enabled ? 1 : 0

  aws_account_id = var.aws.account_id
  aws_partition  = "aws"
  account_tags   = [local.env_tag, "project:${var.project}"]

  aws_regions {
    include_only = sort(tolist(var.aws.regions))
  }

  auth_config {
    aws_auth_config_role {
      role_name   = module.role[0].role_name
      external_id = datadog_integration_aws_external_id.this[0].id
    }
  }

  # Logs come through Firehose (log_stream_forwarder); the Lambda forwarder is unused.
  logs_config {
    lambda_forwarder {}
  }

  metrics_config {
    automute_enabled          = var.apm_enabled
    collect_cloudwatch_alarms = var.apm_enabled
    collect_custom_metrics    = false
    enabled                   = var.apm_enabled
    namespace_filters {
      include_only = sort(tolist(var.metric_namespaces))
    }
  }

  resources_config {
    cloud_security_posture_management_collection = var.cspm
    extended_collection                          = var.cspm
  }

  traces_config {
    xray_services {}
  }
}

resource "datadog_logs_index" "this" {
  count = var.logs_index_enabled ? 1 : 0

  name                                     = "${local.name_prefix}-main"
  retention_days                           = var.logs.retention_days
  daily_limit                              = var.logs.daily_limit
  daily_limit_warning_threshold_percentage = var.logs.warning_threshold

  filter {
    query = local.env_tag
  }

  # Debug logs are sampled out (they are rarely needed once a release is stable and
  # dominate volume); error and warning logs are always kept.
  exclusion_filter {
    name       = "sample-debug"
    is_enabled = true
    filter {
      query       = "status:debug"
      sample_rate = var.logs.exclusion_debug_hit
    }
  }

  tags = [local.env_tag]
}

resource "datadog_monitor" "error_ratio" {
  count = var.apm_enabled ? 1 : 0

  name    = "[${var.environment}] ${local.svc} error ratio"
  type    = "query alert"
  query   = "sum(last_10m):sum:trace.${local.span}.errors{service:${local.svc},${local.env_tag}}.as_count() / sum:trace.${local.span}.hits{service:${local.svc},${local.env_tag}}.as_count() > ${var.service.error_ratio_crit}"
  message = "Error ratio of ${local.svc} in ${var.environment} is above its threshold. Runbook: docs/operations (R11 rollback). ${local.notify}"

  monitor_thresholds {
    warning  = var.service.error_ratio_warn
    critical = var.service.error_ratio_crit
  }

  require_full_window = false
  on_missing_data     = "default"
  renotify_interval   = 60
  priority            = "2"
  tags                = local.mon_tags
}

resource "datadog_monitor" "p95_latency" {
  count = var.apm_enabled ? 1 : 0

  name    = "[${var.environment}] ${local.svc} p95 latency"
  type    = "query alert"
  query   = "percentile(last_10m):p95:trace.${local.span}{service:${local.svc},${local.env_tag}} > ${var.service.p95_latency_crit_s}"
  message = "p95 latency of ${local.svc} in ${var.environment} is above its threshold. ${local.notify}"

  monitor_thresholds {
    warning  = var.service.p95_latency_warn_s
    critical = var.service.p95_latency_crit_s
  }

  require_full_window = false
  renotify_interval   = 60
  priority            = "3"
  tags                = local.mon_tags
}

resource "datadog_monitor" "dbt_job_failed" {
  count = var.apm_enabled ? 1 : 0

  name    = "[${var.environment}] dbt job failed"
  type    = "query alert"
  query   = "max(last_15m):sum:kubernetes_state.job.failed{kube_namespace:${local.data_ns},${local.env_tag}} > 0"
  message = "A dbt Job failed in ${local.data_ns}. Check the CronJob logs and the release lock. ${local.notify}"

  monitor_thresholds {
    critical = 0
  }

  require_full_window = false
  priority            = "3"
  tags                = [local.env_tag, "service:dbt", "managed:terraform"]
}

resource "datadog_monitor" "crash_loop" {
  count = var.apm_enabled ? 1 : 0

  name    = "[${var.environment}] ${local.svc} container restarts"
  type    = "query alert"
  query   = "change(sum(last_10m),last_10m):sum:kubernetes.containers.restarts{kube_namespace:${local.app_ns},${local.env_tag}} > 3"
  message = "Containers in ${local.app_ns} are restarting repeatedly. ${local.notify}"

  monitor_thresholds {
    critical = 3
  }

  require_full_window = false
  priority            = "2"
  tags                = local.mon_tags
}

# Cloud SIEM: CloudTrail detections complementing (not replacing) GuardDuty and
# Security Hub. CloudTrail reaches Datadog through the log forwarder.
locals {
  siem_rules = var.cloud_siem ? {
    root_usage = {
      name   = "AWS root user activity"
      query  = "source:cloudtrail @userIdentity.type:Root -@evt.name:ConsoleLogin"
      status = "high"
    }
    trail_tamper = {
      name   = "CloudTrail logging stopped or deleted"
      query  = "source:cloudtrail @evt.name:(StopLogging OR DeleteTrail OR UpdateTrail)"
      status = "critical"
    }
    kms_deletion = {
      name   = "KMS key scheduled for deletion"
      query  = "source:cloudtrail @evt.name:ScheduleKeyDeletion"
      status = "high"
    }
  } : {}
}

resource "datadog_security_monitoring_rule" "this" {
  for_each = local.siem_rules

  name    = "[${var.environment}] ${each.value.name}"
  message = "${each.value.name} in ${var.aws.account_id}. Investigate with the incident runbook. ${local.notify}"
  enabled = true
  type    = "log_detection"

  query {
    name            = "events"
    query           = "${each.value.query} @account:${var.aws.account_id}"
    aggregation     = "count"
    data_source     = "logs"
    group_by_fields = ["@userIdentity.arn"]
  }

  case {
    status        = each.value.status
    condition     = "events > 0"
    notifications = var.notify
  }

  options {
    evaluation_window   = 300
    keep_alive          = 3600
    max_signal_duration = 86400
  }

  tags = [local.env_tag, "source:cloudtrail", "managed:terraform"]
}
