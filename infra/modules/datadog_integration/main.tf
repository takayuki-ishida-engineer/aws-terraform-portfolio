# =============================================================================
# Datadog integration (pass 11): apm = datadog, siem = datadog_cloud_siem.
#
# Standard IAM permissions serve APM/CSPM. Lake reads use scoped s3_read.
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
  count = local.standard_permissions_enabled ? 1 : 0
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
  read_actions = local.standard_permissions_enabled ? toset(data.datadog_integration_aws_iam_permissions_standard.this[0].iam_permissions) : toset(["s3:GetBucketLocation"])
  s3_read = var.security_lake == null ? null : {
    bucket_arns  = toset([var.security_lake.bucket_arn])
    kms_key_arns = toset([var.security_lake.kms_key_arn])
    region       = var.security_lake.region
    prefixes = toset([
      for source in var.security_lake.source_names :
      "aws/${source}/2.0/region=${var.security_lake.region}/accountId=${var.aws.account_id}/*"
    ])
  }
  tags         = var.tags
}

resource "aws_iam_role_policy_attachment" "security_audit" {
  count      = var.cspm ? 1 : 0
  role       = module.role[0].role_name
  policy_arn = "arn:aws:iam::aws:policy/SecurityAudit"
}

locals {
  standard_permissions_enabled = var.apm_enabled || var.cspm
  aws_integration_enabled      = var.apm_enabled || var.cspm || var.security_lake != null

  name_prefix = "${var.project}-${var.environment}"
  env_tag     = "env:${var.environment}"
  notify      = join(" ", var.notify)
}

resource "datadog_integration_aws_account" "this" {
  count = local.aws_integration_enabled ? 1 : 0

  depends_on = [module.role, aws_iam_role_policy_attachment.security_audit]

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

# LEGACY_RAW_CANDIDATE only. Block Lake activation pending native field mapping.
locals {
  siem_rules = var.cloud_siem && var.security_lake == null ? {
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
