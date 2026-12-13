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

module "config" {
  source = "../datadog_config"

  project            = var.project
  environment        = var.environment
  apm_enabled        = var.apm_enabled
  logs_index_enabled = var.logs_index_enabled
  logs               = var.logs
  service            = var.service
  notify             = var.notify
  security_rules = {
    for key, rule in local.siem_rules : key => {
      name            = "[${var.environment}] ${rule.name}"
      query           = "${rule.query} @account:${var.aws.account_id}"
      message         = "${rule.name} in ${var.aws.account_id}. Investigate with the incident runbook. ${local.notify}"
      status          = rule.status
      group_by_fields = ["@userIdentity.arn"]
      tags            = [local.env_tag, "source:cloudtrail", "managed:terraform"]
    }
  }
}

moved {
  from = datadog_logs_index.this
  to   = module.config.datadog_logs_index.this
}
moved {
  from = datadog_monitor.error_ratio
  to   = module.config.datadog_monitor.error_ratio
}
moved {
  from = datadog_monitor.p95_latency
  to   = module.config.datadog_monitor.p95_latency
}
moved {
  from = datadog_monitor.dbt_job_failed
  to   = module.config.datadog_monitor.dbt_job_failed
}
moved {
  from = datadog_monitor.crash_loop
  to   = module.config.datadog_monitor.crash_loop
}
moved {
  from = datadog_security_monitoring_rule.this
  to   = module.config.datadog_security_monitoring_rule.this
}
