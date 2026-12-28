# Pre-implementation (local branch asset): Technology Selection observability units
# for this root. Every input follows the root's M2a rule: it stays null, so nothing is
# created and the existing activation state is unchanged.
#
# - cloudwatch_observability_addon: DEV APM default cloudwatch_application_signals and
#   the Container Insights / Fluent Bit log path (Architecture 02 "Fluent Bit").
# - amp_ingest_identity: Pod Identity remote_write for the Prometheus collector into
#   the AMP workspace of monitoring.tf. The composition accepts only the synthetic fixture.
# - managed_grafana: dashboards = amazon_managed_grafana.
# - log_stream_forwarder: general logs to selected AOSS or Splunk HEC only. the destination credential stays in Secrets Manager.
# Pod Identity units need the eks-pod-identity-agent add-on (platform-addons root
# input eks_cluster_addons, infra/modules/eks_cluster_addons).

locals {
  preimpl_name_prefix  = "${var.scope.project}-${var.scope.environment}"
  preimpl_cluster_name = "${var.scope.project}-${var.scope.environment}-eks"
  preimpl_amp_arn      = try(var.monitoring_design.metrics, null) == null ? try(module.composition.candidate_resources.amp_workspace.workspace_arn, null) : module.metrics_workspace["this"].metrics.workspace_arn
  preimpl_amp_known    = try(var.monitoring_design.metrics, null) != null || try(module.composition.candidate_resources.amp_workspace.workspace_arn, null) != null
}

variable "cloudwatch_observability_addon" {
  description = "amazon-cloudwatch-observability add-on candidate (version requires separately approved compatibility evidence)."
  type = object({
    addon_version = string
    selection_reference = object({
      interface_version = number
      environment       = string
      or                = map(string)
      and               = map(bool)
      optional          = map(bool)
      sha256            = string
    })
    # Compatibility assertion only. External APM must explicitly assert false.
    application_signals         = optional(bool, true)
    enhanced_container_insights = optional(bool, true)
  })
  default = null
  validation {
    condition     = var.cloudwatch_observability_addon == null
    error_message = "M2a draft only. cloudwatch_observability_addon must remain null pending authorization."
  }
  # The network path of the agent was reviewed with this version. cicd/dependency-versions.json owns the value.
  validation {
    condition     = var.cloudwatch_observability_addon == null ? true : var.cloudwatch_observability_addon.addon_version == "v7.0.1-eksbuild.1"
    error_message = "cloudwatch_observability_addon must use the adopted add-on version."
  }
  # V1 integrity only. Independent scope and authority require the V2 handoff.
  validation {
    condition = var.cloudwatch_observability_addon == null ? true : try(
      var.cloudwatch_observability_addon.selection_reference.interface_version == 1 &&
      var.cloudwatch_observability_addon.selection_reference.environment == var.scope.environment &&
      var.cloudwatch_observability_addon.selection_reference.and != null &&
      var.cloudwatch_observability_addon.selection_reference.optional != null &&
      contains([
        "cloudwatch_application_signals", "datadog", "dynatrace",
        "new_relic", "splunk_observability_cloud", "splunk_appdynamics",
      ], var.cloudwatch_observability_addon.selection_reference.or["apm"]) &&
      can(regex("^[0-9a-f]{64}$", var.cloudwatch_observability_addon.selection_reference.sha256)) &&
      var.cloudwatch_observability_addon.application_signals == (
        var.cloudwatch_observability_addon.selection_reference.or["apm"] == "cloudwatch_application_signals"
      ) &&
      var.cloudwatch_observability_addon.selection_reference.sha256 == sha256(jsonencode({
        interface_version = var.cloudwatch_observability_addon.selection_reference.interface_version
        environment       = var.cloudwatch_observability_addon.selection_reference.environment
        or                = var.cloudwatch_observability_addon.selection_reference.or
        and               = var.cloudwatch_observability_addon.selection_reference.and
        optional          = var.cloudwatch_observability_addon.selection_reference.optional
      })), false
    )
    error_message = "CloudWatch candidate requires a consistent v1 selection_reference, environment, APM, SHA-256 and application_signals assertion."
  }
  validation {
    condition = var.cloudwatch_observability_addon == null ? true : try(
      local.selection_bound &&
      jsonencode(var.cloudwatch_observability_addon.selection_reference) == jsonencode(local.selection_v1) &&
      var.cloudwatch_observability_addon.application_signals == local.selection_functions.apm_cloudwatch, false
    )
    error_message = "Require matching scoped cloudwatch_observability_addon selection and a supported purpose."
  }
}

variable "amp_ingest_identity" {
  description = "Prometheus remote_write identity for the selected AMP workspace."
  type = object({
    service_accounts = map(object({ namespace = string, name = string }))
    selection_reference = object({
      interface_version = number
      environment       = string
      or                = map(string)
      and               = map(bool)
      optional          = map(bool)
      sha256            = string
    })
  })
  default = null
  validation {
    condition     = var.amp_ingest_identity == null
    error_message = "M2a draft only. amp_ingest_identity must remain null pending authorization."
  }
  # V1 checks integrity only. Scope and authority require the trusted V2 handoff.
  validation {
    condition = var.amp_ingest_identity == null ? true : try(
      var.amp_ingest_identity.selection_reference.interface_version == 1 &&
      var.amp_ingest_identity.selection_reference.environment == var.scope.environment &&
      var.amp_ingest_identity.selection_reference.or != null &&
      var.amp_ingest_identity.selection_reference.and != null &&
      var.amp_ingest_identity.selection_reference.optional != null &&
      local.o1_scraper != null &&
      var.amp_ingest_identity.selection_reference.and["opentelemetry_adot"] != null &&
      var.amp_ingest_identity.selection_reference.or["metrics_storage"] == "amazon_managed_prometheus" &&
      can(regex("^[0-9a-f]{64}$", var.amp_ingest_identity.selection_reference.sha256)) &&
      var.amp_ingest_identity.selection_reference.sha256 == sha256(jsonencode({
        interface_version = var.amp_ingest_identity.selection_reference.interface_version
        environment       = var.amp_ingest_identity.selection_reference.environment
        or                = var.amp_ingest_identity.selection_reference.or
        and               = var.amp_ingest_identity.selection_reference.and
        optional          = var.amp_ingest_identity.selection_reference.optional
      })), false
    )
    error_message = "AMP ingest requires an intact v1 selection for AMP with Prometheus and an explicit ADOT choice in this environment."
  }
  validation {
    condition = var.amp_ingest_identity == null ? true : try(
      length(var.amp_ingest_identity.service_accounts) == 1 &&
      alltrue([for account in var.amp_ingest_identity.service_accounts :
        account.namespace == "monitoring" && account.name == local.o1_scrape_sa
      ]), false
    )
    error_message = "AMP ingest requires only monitoring/<project>-prometheus."
  }
  validation {
    condition = var.amp_ingest_identity == null ? true : try(
      local.selection_bound &&
      jsonencode(var.amp_ingest_identity.selection_reference) == jsonencode(local.selection_v1) &&
      local.o1_amp && local.o1_scraper != null, false
    )
    error_message = "Require matching scoped amp_ingest_identity selection and a supported purpose."
  }
}

variable "amp_query_identity" {
  description = "Self-managed Grafana query identity for the selected AMP workspace."
  type = object({
    selection_reference = object({
      interface_version = number
      environment       = string
      or                = map(string)
      and               = map(bool)
      optional          = map(bool)
      sha256            = string
    })
    redshift_source = optional(object({ workgroup_arn = string }))
  })
  default = null
  validation {
    condition     = var.amp_query_identity == null
    error_message = "M2a draft only. amp_query_identity must remain null pending authorization."
  }
  # V1 checks integrity only. Scope and authority require the trusted V2 handoff.
  validation {
    condition = var.amp_query_identity == null ? true : try(
      var.amp_query_identity.selection_reference.interface_version == 1 &&
      var.amp_query_identity.selection_reference.environment == var.scope.environment &&
      var.amp_query_identity.selection_reference.or != null &&
      var.amp_query_identity.selection_reference.and != null &&
      var.amp_query_identity.selection_reference.optional != null &&
      var.amp_query_identity.selection_reference.or["visualization"] == "self_managed_grafana" &&
      var.amp_query_identity.selection_reference.or["metrics_storage"] == "amazon_managed_prometheus" &&
      can(regex("^[0-9a-f]{64}$", var.amp_query_identity.selection_reference.sha256)) &&
      var.amp_query_identity.selection_reference.sha256 == sha256(jsonencode({
        interface_version = var.amp_query_identity.selection_reference.interface_version
        environment       = var.amp_query_identity.selection_reference.environment
        or                = var.amp_query_identity.selection_reference.or
        and               = var.amp_query_identity.selection_reference.and
        optional          = var.amp_query_identity.selection_reference.optional
      })), false
    )
    error_message = "AMP query requires an intact v1 selection for self-managed Grafana and AMP in the root environment."
  }
  validation {
    condition = var.amp_query_identity == null ? true : try(
      local.selection_bound &&
      jsonencode(var.amp_query_identity.selection_reference) == jsonencode(local.selection_v1) &&
      local.selection_functions.metrics_amp && local.selection_functions.grafana_self_managed, false
    )
    error_message = "Require matching scoped amp_query_identity selection and a supported purpose."
  }
}

variable "managed_grafana" {
  description = "Amazon Managed Grafana candidate: version, authentication, private VPC data-source access and the network access VPC endpoint."
  type = object({
    grafana_version          = string
    logs_key_arn             = optional(string)
    authentication_providers = optional(set(string), ["AWS_SSO"])
    cloudwatch_read          = bool
    selection_reference = object({
      interface_version = number
      environment       = string
      or                = map(string)
      and               = map(bool)
      optional          = map(bool)
      sha256            = string
    })
    role_associations = optional(map(object({ user_ids = set(string), group_ids = set(string) })), {})
    network_binding = object({
      vpc_id          = string
      account_id      = string
      region          = string
      partition       = string
      subnets         = map(object({ vpc_id = string, availability_zone_id = string, private = bool, available_ipv4 = number }))
      security_groups = map(object({ vpc_id = string }))
      workspace_endpoints = map(object({
        vpc_id = string, service_name = string, endpoint_type = string, state = string, private_dns_enabled = bool
      }))
      aps_workspace_endpoint = optional(object({
        id = string, vpc_id = string, service_name = string, endpoint_type = string, state = string, private_dns_enabled = bool
      }))
    })
    vpc_configuration       = object({ subnet_ids = set(string), security_group_ids = set(string) })
    network_access_vpce_ids = set(string)
  })
  default = null
  validation {
    condition     = var.managed_grafana == null
    error_message = "M2a draft only. managed_grafana must remain null pending authorization."
  }
  # V1 checks integrity only. Scope and authority require the trusted V2 handoff.
  validation {
    condition = var.managed_grafana == null ? true : try(
      var.managed_grafana.selection_reference.interface_version == 1 &&
      var.managed_grafana.selection_reference.environment == var.scope.environment &&
      var.managed_grafana.selection_reference.or != null &&
      var.managed_grafana.selection_reference.and != null &&
      var.managed_grafana.selection_reference.optional != null &&
      local.o1_scraper != null &&
      var.managed_grafana.selection_reference.and["opentelemetry_adot"] != null &&
      var.managed_grafana.selection_reference.or["visualization"] == "amazon_managed_grafana" &&
      contains(["amazon_managed_prometheus", "self_managed_prometheus"], var.managed_grafana.selection_reference.or["metrics_storage"]) &&
      var.managed_grafana.cloudwatch_read != null &&
      var.amp_query_identity == null &&
      can(regex("^[0-9a-f]{64}$", var.managed_grafana.selection_reference.sha256)) &&
      var.managed_grafana.selection_reference.sha256 == sha256(jsonencode({
        interface_version = var.managed_grafana.selection_reference.interface_version
        environment       = var.managed_grafana.selection_reference.environment
        or                = var.managed_grafana.selection_reference.or
        and               = var.managed_grafana.selection_reference.and
        optional          = var.managed_grafana.selection_reference.optional
      })), false
    )
    error_message = "Require a consistent v1 selection with Prometheus and explicit ADOT status in the root environment."
  }
  validation {
    condition = var.managed_grafana == null ? true : try(
      local.selection_bound &&
      jsonencode(var.managed_grafana.selection_reference) == jsonencode(local.selection_v1) &&
      local.selection_functions.grafana_managed && local.o1_scraper != null && var.amp_query_identity == null, false
    )
    error_message = "Require matching scoped managed_grafana selection and a supported purpose."
  }
}

variable "log_stream_forwarder" {
  description = "Firehose log delivery candidate (key = purpose token): destination, credential secret ARN, backup bucket, KMS key and log group subscriptions."
  type = map(object({
    destination = string
    splunk = optional(object({
      hec_endpoint               = string
      hec_endpoint_type          = optional(string, "Raw")
      hec_acknowledgment_timeout = optional(number, 600)
    }))
    http_endpoint = optional(object({
      url                        = string
      name                       = string
      buffering_size_mib         = optional(number, 4)
      buffering_interval_seconds = optional(number, 60)
      common_attributes          = optional(map(string), {})
    }))
    destination_secret_arn = optional(string)
    # destination = "opensearchserverless": delivery to log_analytics_collection
    # (collection ARN and endpoint come from that module).
    opensearch_serverless = optional(object({
      index_name                 = string
      subnet_ids                 = set(string)
      security_group_ids         = set(string)
      buffering_size_mib         = optional(number, 5)
      buffering_interval_seconds = optional(number, 300)
    }))
    backup_bucket_arn = string
    kms_key_arn       = string
    log_group_subscriptions = optional(map(object({
      log_group_name = string
      filter_pattern = optional(string, "")
    })), {})
  }))
  default = null
  validation {
    condition     = var.log_stream_forwarder == null
    error_message = "M2a draft only. log_stream_forwarder must remain null pending authorization."
  }
  validation {
    condition = var.log_stream_forwarder == null ? true : alltrue([
      for entry in values(var.log_stream_forwarder) : (
        entry.destination == "opensearchserverless"
        ? (entry.opensearch_serverless != null && var.log_analytics_collection != null)
        : entry.opensearch_serverless == null
      )
    ])
    error_message = "OpenSearch Serverless delivery requires opensearch_serverless settings and log_analytics_collection; other destinations must not set opensearch_serverless."
  }
  validation {
    condition = var.log_stream_forwarder == null ? true : try(
      local.selection_bound &&
      length(var.log_stream_forwarder) > 0 &&
      alltrue([for purpose, entry in var.log_stream_forwarder :
        purpose == "logs" && entry.http_endpoint == null && (
          (entry.destination == "opensearchserverless" && local.selection_functions.logs_aoss &&
          entry.opensearch_serverless != null && entry.splunk == null && var.log_analytics_collection != null) ||
          (entry.destination == "splunk" && local.selection_functions.logs_splunk &&
          entry.splunk != null && entry.opensearch_serverless == null)
        )
      ]), false
    )
    error_message = "Require matching scoped log_stream_forwarder selection and a supported purpose."
  }
}

module "cloudwatch_observability_addon" {
  source                   = "../../../../modules/cloudwatch_observability_addon"
  for_each                 = var.cloudwatch_observability_addon == null ? {} : { candidate = var.cloudwatch_observability_addon }
  permissions_boundary_arn = try(var.role_boundaries.workload, null)

  name_prefix   = local.preimpl_name_prefix
  cluster_name  = local.preimpl_cluster_name
  addon_version = each.value.addon_version
  # False requests no application instrumentation. Verify Auto Monitor separately.
  application_signals         = local.selection_functions.apm_cloudwatch
  enhanced_container_insights = each.value.enhanced_container_insights
}

module "amp_ingest_identity" {
  source                   = "../../../../modules/amp_ingest_identity"
  for_each                 = var.amp_ingest_identity == null ? {} : { candidate = var.amp_ingest_identity }
  permissions_boundary_arn = try(var.role_boundaries.workload, null)

  expected_scope = {
    project     = var.scope.project
    environment = var.scope.environment
    partition   = var.scope.partition
    region      = var.scope.region
    account_id  = var.scope.account_id
  }
  name_prefix      = local.preimpl_name_prefix
  cluster_name     = local.preimpl_cluster_name
  workspace_arn    = local.preimpl_amp_arn
  service_accounts = each.value.service_accounts
}

module "amp_query_identity" {
  source                   = "../../../../modules/amp_query_identity"
  for_each                 = var.amp_query_identity == null ? {} : { candidate = var.amp_query_identity }
  permissions_boundary_arn = try(var.role_boundaries.workload, null)

  expected_scope = {
    project     = var.scope.project
    environment = var.scope.environment
    partition   = var.scope.partition
    region      = var.scope.region
    account_id  = var.scope.account_id
  }
  cluster_name    = local.preimpl_cluster_name
  workspace_arn   = local.preimpl_amp_arn
  namespace       = "monitoring"
  service_account = "${var.scope.project}-grafana"
  redshift_source = each.value.redshift_source
}

module "managed_grafana" {
  source                   = "../../../../modules/managed_grafana"
  for_each                 = var.managed_grafana == null ? {} : { candidate = var.managed_grafana }
  permissions_boundary_arn = try(var.role_boundaries.service, null)

  expected_scope           = { environment = var.scope.environment, partition = var.scope.partition, region = var.scope.region, account_id = var.scope.account_id }
  name_prefix              = local.preimpl_name_prefix
  grafana_version          = each.value.grafana_version
  logs_key_arn             = each.value.logs_key_arn
  authentication_providers = each.value.authentication_providers
  metrics_storage          = local.selection_v1.or["metrics_storage"]
  network_binding          = each.value.network_binding
  role_associations        = each.value.role_associations
  amp_workspace_arns       = local.o1_amp && local.preimpl_amp_known ? [local.preimpl_amp_arn] : []
  cloudwatch_read          = each.value.cloudwatch_read
  vpc_configuration        = each.value.vpc_configuration
  network_access_vpce_ids  = each.value.network_access_vpce_ids
}

module "log_stream_forwarder" {
  source                   = "../../../../modules/log_stream_forwarder"
  for_each                 = var.log_stream_forwarder == null ? {} : var.log_stream_forwarder
  permissions_boundary_arn = try(var.role_boundaries.service, null)

  name_prefix            = local.preimpl_name_prefix
  purpose                = each.key
  expected_scope         = { account_id = var.scope.account_id, region = var.scope.region }
  destination            = each.value.destination
  splunk                 = each.value.splunk
  http_endpoint          = each.value.http_endpoint
  destination_secret_arn = each.value.destination_secret_arn
  opensearch_serverless = one([for value in each.value.opensearch_serverless[*] : merge(value, {
    collection_arn      = module.log_analytics_collection["candidate"].collection_arn
    collection_endpoint = module.log_analytics_collection["candidate"].collection_endpoint
  })])
  backup_bucket_arn       = each.value.backup_bucket_arn
  kms_key_arn             = each.value.kms_key_arn
  log_group_subscriptions = each.value.log_group_subscriptions
}

output "observability_units_candidate" {
  value = {
    cloudwatch_observability_addon = { for k, m in module.cloudwatch_observability_addon : k => { addon_arn = m.addon_arn, instrumentation_annotations = m.instrumentation_annotations } }
    amp_ingest_identity            = { for k, m in module.amp_ingest_identity : k => { ingest_role_arn = m.ingest_role_arn, remote_write_url = m.remote_write_url, workspace_arn = m.workspace_arn, bindings = m.bindings } }
    amp_query_identity             = { for k, m in module.amp_query_identity : k => { query_role_arn = m.query_role_arn, association_id = m.association_id, workspace_arn = m.workspace_arn, query_url = m.query_url, binding = m.binding } }
    managed_grafana                = { for k, m in module.managed_grafana : k => { workspace_id = m.workspace_id, workspace_endpoint = m.workspace_endpoint, workspace_arn = m.workspace_arn, workspace_url = m.workspace_url, role_arn = m.role_arn, query_workspace_arn = m.query_workspace_arn, query_url = m.query_url, binding = m.binding } }
    log_stream_forwarder           = { for k, m in module.log_stream_forwarder : k => { delivery_stream_arn = m.delivery_stream_arn } }
    log_analytics_collection       = { for k, m in module.log_analytics_collection : k => { collection_arn = m.collection_arn, collection_endpoint = m.collection_endpoint, vpc_endpoint_id = m.vpc_endpoint_id } }
  }
}

# Comparison inputs remain null until a separately authorized handoff.
variable "observability_signal_design" {
  type    = object({ name = string, namespace = string, metric_name = string, dimensions = map(string), threshold = number, suppressor_arn = string })
  default = null
  validation {
    condition     = var.observability_signal_design == null
    error_message = "M2a blocks the prepared primary composite alarm."
  }
  validation {
    condition = var.observability_signal_design == null ? true : try(
      var.configuration == null && var.scope.environment == "prod" && var.scope.partition == "aws" &&
      var.scope.region == "ca-central-1" && var.scope.account_id != "000000000000" &&
      var.observability_signal_design.threshold != null &&
      can(regex("^${var.scope.project}-prod-[A-Za-z0-9_-]{1,220}$", var.observability_signal_design.name)) &&
      can(regex("^arn:aws:cloudwatch:ca-central-1:${var.scope.account_id}:alarm:[A-Za-z0-9_.-]{1,255}$", var.observability_signal_design.suppressor_arn)) &&
      !contains([var.observability_signal_design.name, "${var.observability_signal_design.name}-composite"], split(":", var.observability_signal_design.suppressor_arn)[6]) &&
      length(var.observability_signal_design.dimensions) <= 30 &&
      alltrue([for s in concat([var.observability_signal_design.namespace, var.observability_signal_design.metric_name],
        keys(var.observability_signal_design.dimensions), values(var.observability_signal_design.dimensions)) :
    can(regex("^[!-~][ -~]{0,254}$", s))]), false)
    error_message = "Require a reviewed PROD metric and distinct same-scope suppressor."
  }
}

variable "telemetry_sources" {
  type = object({
    platform            = optional(string)
    serverless          = optional(list(string))
    notification_routes = list(string)
    alarm_topic_design  = optional(object({ topic_name = string, ops_key_arn = string }))
  })
  default = null
  validation {
    condition     = var.telemetry_sources == null
    error_message = "M2a blocks telemetry handoff."
  }
  validation {
    condition = try(alltrue([
      for signal_logs in [sort(concat(try(var.telemetry_sources.platform, null) == null ? [] : [var.telemetry_sources.platform],
        try(var.telemetry_sources.serverless, null) == null ? [] : var.telemetry_sources.serverless))] : (
        var.telemetry_sources == null ? true : try(
          var.scope.environment == "prod" && var.scope.partition == "aws" && var.scope.region == "ca-central-1" &&
          var.scope.account_id != "000000000000" && var.configuration == null &&
          length(signal_logs) > 0 && length(distinct(signal_logs)) == length(signal_logs) &&
          (var.telemetry_sources.serverless == null ? true : length(var.telemetry_sources.serverless) == 2) &&
          alltrue([for a in signal_logs : can(regex("^arn:aws:logs:ca-central-1:${var.scope.account_id}:log-group:[A-Za-z0-9._/#-]{1,180}$", a))]) &&
          var.telemetry_sources.notification_routes == sort(distinct(var.telemetry_sources.notification_routes)) &&
          length(setsubtract(var.telemetry_sources.notification_routes, ["sns", "eventbridge"])) == 0 &&
          (contains(var.telemetry_sources.notification_routes, "sns") ? (
            var.observability_signal_design != null &&
            can(regex("^${var.scope.project}-prod-[A-Za-z0-9_-]{1,220}$", var.telemetry_sources.alarm_topic_design.topic_name)) &&
            var.telemetry_sources.alarm_topic_design.topic_name != "${var.scope.project}-prod-eventbus-ops" &&
            can(regex("^arn:aws:kms:ca-central-1:${var.scope.account_id}:key/[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$", var.telemetry_sources.alarm_topic_design.ops_key_arn))
        ) : var.telemetry_sources.alarm_topic_design == null), false)
      )
    ]), false)
    error_message = "Require unique owner log references and an exclusive SNS destination only for the SNS route."
  }
}

locals {
  signal_logs = sort(concat(try(var.telemetry_sources.platform, null) == null ? [] : [var.telemetry_sources.platform],
  try(var.telemetry_sources.serverless, null) == null ? [] : var.telemetry_sources.serverless))
  alarm_destination = try(aws_sns_topic.primary["candidate"].arn, null)
  prepared_signal = one([for value in var.observability_signal_design[*] : merge(value, {
    action_arns = try(contains(var.telemetry_sources.notification_routes, "sns"), false) ? [local.alarm_destination] : []
  })])
  signal_observed = module.composition.candidate_resources.observability_alarms.signal_configuration_candidate
  signal_envelope = { schema_version = 1, status = "BLOCKED", activation_permitted = false, scope = var.scope }
}

resource "aws_sns_topic" "primary" {
  for_each          = try(var.telemetry_sources.alarm_topic_design, null) == null ? {} : { candidate = var.telemetry_sources.alarm_topic_design }
  name              = each.value.topic_name
  kms_master_key_id = each.value.ops_key_arn
}

resource "aws_sns_topic_policy" "primary" {
  for_each = aws_sns_topic.primary
  arn      = each.value.arn
  policy = jsonencode({ Version = "2012-10-17", Statement = [
    { Effect = "Allow", Principal = { Service = "cloudwatch.amazonaws.com" }, Action = "sns:Publish", Resource = each.value.arn,
    Condition = { ArnEquals = { "aws:SourceArn" = local.signal_observed.composite_alarm.arn }, StringEquals = { "aws:SourceAccount" = var.scope.account_id } } },
    { Effect = "Deny", Principal = "*", Action = "sns:*", Resource = each.value.arn,
    Condition = { Bool = { "aws:SecureTransport" = "false", "aws:PrincipalIsAWSService" = "false" } } }
  ] })
}

output "telemetry_reference_candidate" {
  value = merge(local.signal_envelope, { telemetry_ref = var.telemetry_sources == null ? null : {
    log_group_arns = local.signal_logs, notification_routes = var.telemetry_sources.notification_routes, alarm_topic_arn = local.alarm_destination
  } })
}

output "signal_configuration_candidate" {
  value = local.signal_observed
}

output "signal_reference_candidate" {
  precondition {
    condition     = var.observability_signal_design == null || var.telemetry_sources != null
    error_message = "A prepared alarm requires reviewed telemetry."
  }
  value = merge(local.signal_envelope, { signal_ref = try(length(local.signal_observed.metric_alarm.arn) > 0 &&
    length(local.signal_observed.composite_alarm.arn) > 0, false) ? {
    signal_ids = ["cloudwatch.composite.primary"], composite_alarm_arns = [local.signal_observed.composite_alarm.arn]
  } : null })
}
