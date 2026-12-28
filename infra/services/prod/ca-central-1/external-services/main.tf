# PROD vendor candidate. Scoped selection does not authorize resource creation.
# M2a keeps all vendor resources unselected. Provider initialization and
# configuration behavior is NOT_VERIFIED.
#
# Credentials: every SaaS credential comes only from the operator environment variable
# that the provider documents (named per provider below). None is a variable, a tfvars
# value or an output. Resources that would store an ingest token, integration key or API
# key in State are not managed here (README, "Secrets"). TLS verification stays on for
# every provider; no insecure option is set to true.

locals {
  environment = "prod"
  region      = "ca-central-1"
}

variable "project" {
  type     = string
  nullable = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,14}[a-z0-9]$", var.project))
    error_message = "project must be lowercase letters, digits or hyphens."
  }
}

variable "aws_account_id" {
  description = "Reviewed dedicated PROD workload account identifier; no real value in source."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[0-9]{12}$", var.aws_account_id)) && var.aws_account_id != "000000000000"
    error_message = "Supply the reviewed twelve-digit non-placeholder workload account identifier."
  }
}

variable "endpoints" {
  description = "Non-secret vendor endpoints (local values). Each is the documented API base of the tenant's site or region; https only where the provider takes a URL."
  type = object({
    datadog_api_url      = optional(string)
    newrelic_region      = optional(string)
    signalfx_api_url     = optional(string)
    dynatrace_env_url    = optional(string)
    sumologic_deployment = optional(string)
    splunk_management    = optional(string)
    elasticsearch_url    = optional(string)
    elastic_ca_file      = optional(string)
    kibana_url           = optional(string)
    grafana_url          = optional(string)
    solarwinds_base_url  = optional(string)
  })
  default  = {}
  nullable = false
  validation {
    condition = alltrue([
      for u in [var.endpoints.datadog_api_url, var.endpoints.signalfx_api_url, var.endpoints.dynatrace_env_url, var.endpoints.splunk_management, var.endpoints.elasticsearch_url, var.endpoints.kibana_url, var.endpoints.grafana_url] :
      u == null || can(regex("^https://[A-Za-z0-9.-]+(:[0-9]+)?(/[A-Za-z0-9._/-]*)?$", u))
    ]) && (var.endpoints.newrelic_region == null ? true : contains(["US", "EU"], var.endpoints.newrelic_region))
    error_message = "Vendor endpoints must be https URLs without credentials; newrelic_region is US or EU."
  }
  validation {
    condition = var.endpoints.solarwinds_base_url == null ? true : contains([
      "https://api.na-01.cloud.solarwinds.com/v1/tfproxy",
      "https://api.na-02.cloud.solarwinds.com/v1/tfproxy",
      "https://api.eu-01.cloud.solarwinds.com/v1/tfproxy"
    ], var.endpoints.solarwinds_base_url)
    error_message = "solarwinds_base_url must be an explicit documented SWO SaaS datacenter tfproxy URL."
  }
}

variable "security_route_evidence" {
  type = map(object({
    account_id   = string
    region       = string
    source       = string
    event_family = string
    site         = string
    vendor       = string
    via          = string
    receipt_id   = string
    mapping_id   = string
    detection_id = string
  }))
  default  = {}
  nullable = false
  validation {
    condition = try(alltrue([
      for id, r in var.security_route_evidence :
      can(regex("^[a-z][a-z0-9-]{0,62}$", id)) &&
      r.account_id == var.aws_account_id && r.region == local.region &&
      local.selection_bound && lookup({
        sumo    = local.selection_functions.siem_sumo
        datadog = local.selection_functions.siem_datadog
        splunk  = local.selection_functions.siem_splunk
        elastic = local.selection_functions.siem_elastic
      }, r.vendor, false) &&
      contains(["security_lake", "cwl_supplement"], r.via) &&
      alltrue([for x in [r.site, r.receipt_id, r.mapping_id, r.detection_id] :
      can(regex("^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$", x))]) &&
      alltrue([for x in [r.source, r.event_family] :
      can(regex("^[a-z][a-z0-9_.-]{0,63}$", x))])
      ]) && length(distinct([
        for r in values(var.security_route_evidence) :
        jsonencode([r.account_id, r.region, r.source, r.event_family])
    ])) == length(var.security_route_evidence), false)
    error_message = "Require selected SIEM, local scope and one route per canonical event family."
  }
}

# --- Optional vendor blocks (M2a: null until separately authorized) -----------------

variable "datadog" {
  description = "Datadog AWS integration, logs index, monitors and optional Cloud SIEM rules (infra/modules/datadog_integration)."
  type = object({
    security_lake = optional(object({
      bucket_arn   = string
      source_names = set(string)
      region       = string
      kms_key_arn  = string
    }))
    datadog_principal_arns = optional(set(string), [])
    service_name           = optional(string)
    notify                 = optional(list(string), [])
    cspm                   = optional(bool, false)
    cloud_siem             = optional(bool, false)
    apm_enabled            = optional(bool, false)
    logs_index_enabled     = optional(bool, true)
  })
  default = null
  validation {
    condition     = var.datadog == null
    error_message = "M2a draft only. datadog must remain null pending authorization."
  }
  validation {
    condition     = var.datadog == null ? true : var.endpoints.datadog_api_url != null
    error_message = "datadog requires an explicit endpoints.datadog_api_url."
  }
  validation {
    condition = var.datadog == null ? true : (
      var.datadog.apm_enabled || var.datadog.logs_index_enabled ||
      var.datadog.cspm || var.datadog.cloud_siem
    )
    error_message = "datadog requires at least one requested capability."
  }
  validation {
    condition = var.datadog == null ? true : (
      !var.datadog.apm_enabled || try(
        can(regex("^[a-z][a-z0-9-]{1,62}$", var.datadog.service_name)), false
      )
    )
    error_message = "Datadog APM requires service_name."
  }
  validation {
    condition     = var.datadog == null ? true : !var.datadog.apm_enabled
    error_message = "The Datadog Operator is the one owner of monitors and objectives (infra/catalog/signal-owners.json). Terraform keeps only the logs index and the security rules."
  }
  validation {
    condition = var.datadog == null ? true : (
      !(var.datadog.apm_enabled || var.datadog.cspm || var.datadog.security_lake != null) || try(
        length(var.datadog.datadog_principal_arns) > 0 && alltrue([
          for a in var.datadog.datadog_principal_arns :
          can(regex("^arn:aws:iam::[0-9]{12}:(root|role/[A-Za-z0-9+=,.@_/-]{1,512})$", a))
        ]), false
      )
    )
    error_message = "Datadog AWS integration requires documented principal ARNs."
  }
  validation {
    condition = var.datadog == null ? true : try(
      var.datadog.cloud_siem ? (var.datadog.security_lake.region == local.region) : var.datadog.security_lake == null, false
    )
    error_message = "datadog requires scoped Security Lake metadata exactly when cloud_siem is enabled."
  }
  validation {
    condition = var.datadog == null ? true : try(
      local.selection_bound && (local.selection_functions.apm_datadog || local.selection_functions.siem_datadog) &&
      !var.datadog.cspm &&
      var.datadog.apm_enabled == local.selection_functions.apm_datadog &&
      var.datadog.cloud_siem == local.selection_functions.siem_datadog &&
      (var.datadog.security_lake != null) == local.selection_functions.siem_datadog &&
      var.datadog.logs_index_enabled == (local.selection_functions.apm_datadog && var.datadog_support_logs_context != null), false
    )
    error_message = "Require a matching scoped selection and consistent datadog settings."
  }
}

variable "newrelic" {
  description = "New Relic Metric Streams, complementary VPC inventory and NRQL alert conditions (infra/modules/newrelic_integration)."
  type = object({
    principal_arns = set(string)
    account_id     = string
    app_name       = string
    runbook_url    = optional(string)
    metric_stream = object({
      include_filters            = map(set(string))
      backup_bucket_arn          = string
      kms_key_arn                = string
      license_secret_arn         = string
      license_secret_kms_key_arn = optional(string)
    })
  })
  default = null
  validation {
    condition     = var.newrelic == null
    error_message = "M2a draft only. newrelic must remain null pending authorization."
  }
  validation {
    condition     = var.newrelic == null ? true : contains(["US", "EU"], coalesce(var.endpoints.newrelic_region, "UNSET"))
    error_message = "newrelic requires an explicit endpoints.newrelic_region (US or EU)."
  }
  validation {
    condition = var.newrelic == null ? true : try(
      length(var.newrelic.principal_arns) > 0 && alltrue([
        for arn in var.newrelic.principal_arns :
        can(regex("^arn:aws:iam::[0-9]{12}:(root|role/[A-Za-z0-9+=,.@_/-]{1,512})$", arn))
      ]), false
    )
    error_message = "Supply at least one reviewed New Relic AWS account root or role ARN."
  }
  validation {
    condition = var.newrelic == null ? true : try(
      local.selection_bound && (local.selection_functions.apm_newrelic), false
    )
    error_message = "Require a matching scoped selection and consistent newrelic settings."
  }
  validation {
    condition = var.newrelic == null ? true : try(
      length(var.newrelic.metric_stream.include_filters) > 0 &&
      sum(concat([0], [for metrics in values(var.newrelic.metric_stream.include_filters) : 1 + length(metrics)])) <= 1000 &&
      alltrue([for ns, metrics in var.newrelic.metric_stream.include_filters :
        contains(["AWS/ApplicationELB", "AWS/NetworkELB", "AWS/ApiGateway",
        "AWS/DynamoDB", "AWS/Lambda", "AWS/RDS", "AWS/Kafka", "AWS/NATGateway"], ns) &&
        length(metrics) > 0 && alltrue([for metric in metrics :
          trimspace(metric) == metric && metric != "" && !strcontains(metric, "*")
        ])
    ]), false)
    error_message = "PROD requires explicit metric names per approved namespace."
  }
}

variable "splunk_observability" {
  description = "Splunk Observability Cloud AWS integration and detectors (infra/modules/splunk_observability_integration)."
  type = object({
    service_name  = string
    notifications = optional(list(string), [])
  })
  default = null
  validation {
    condition     = var.splunk_observability == null
    error_message = "M2a draft only. splunk_observability must remain null pending authorization."
  }
  validation {
    condition     = var.splunk_observability == null ? true : var.endpoints.signalfx_api_url != null
    error_message = "splunk_observability requires an explicit endpoints.signalfx_api_url."
  }
  validation {
    condition = var.splunk_observability == null ? true : try(
      local.selection_bound && (local.selection_functions.apm_splunk_observability), false
    )
    error_message = "Require a matching scoped selection and consistent splunk_observability settings."
  }
}

variable "dynatrace" {
  description = "Dynatrace AWS credentials, management zone and alerting profile (infra/modules/dynatrace_integration)."
  type = object({
    dynatrace_principal_arns = set(string)
  })
  default = null
  validation {
    condition     = var.dynatrace == null
    error_message = "M2a draft only. dynatrace must remain null pending authorization."
  }
  validation {
    condition     = var.dynatrace == null ? true : var.endpoints.dynatrace_env_url != null
    error_message = "dynatrace requires an explicit endpoints.dynatrace_env_url."
  }
  validation {
    condition = var.dynatrace == null ? true : try(
      local.selection_bound && (local.selection_functions.apm_dynatrace), false
    )
    error_message = "Require a matching scoped selection and consistent dynatrace settings."
  }
}

variable "sumologic" {
  description = "Sumo Logic external CloudTrail source candidate, partition and monitors (infra/modules/sumologic_integration)."
  type = object({
    account_id     = string
    principal_arns = optional(set(string), [])
    cloudtrail = optional(object({
      bucket_arn  = string
      prefix      = string
      kms_key_arn = string
    }))
    notify_emails = optional(list(string), [])
  })
  default = null
  validation {
    condition     = var.sumologic == null
    error_message = "M2a draft only. sumologic must remain null pending authorization."
  }
  validation {
    condition = var.sumologic == null ? true : try(
      contains(["au", "ca", "ch", "de", "esc", "eu", "fed", "jp", "kr", "us1", "us2"], var.endpoints.sumologic_deployment),
      false
    )
    error_message = "sumologic requires an explicit endpoints.sumologic_deployment matching the sumologic_integration module contract."
  }
  validation {
    condition = var.sumologic == null ? true : try(
      var.sumologic.cloudtrail == null ? length(var.sumologic.principal_arns) == 0 : length(var.sumologic.principal_arns) > 0 && alltrue([
        for arn in var.sumologic.principal_arns :
        can(regex("^arn:aws:iam::[0-9]{12}:(root|role/[A-Za-z0-9+=,.@_/-]{1,512})$", arn))
      ]), false
    )
    error_message = "Provide the documented Sumo Logic IAM account root or role ARNs for the deployment."
  }
  validation {
    condition = var.sumologic == null ? true : try(
      local.selection_bound && (local.selection_functions.siem_sumo) &&
      can(regex("^[A-Fa-f0-9]{6,32}$", var.sumologic.account_id)) &&
      var.sumologic.cloudtrail == null && length(var.sumologic.principal_arns) == 0, false
    )
    error_message = "Require selected native Sumo and no polling principals. SUMO_COMPLEMENTARY_SOURCE_DISJOINT_EVIDENCE_PENDING."
  }
}

variable "splunk_platform" {
  description = "Splunk Enterprise / Cloud Platform indexes, analyst role and optional saved-search detections (infra/modules/splunk_platform_config)."
  type = object({
    logs_enabled           = optional(bool, true)
    security_index_enabled = optional(bool, true)
    security_detections    = optional(bool, false)
    alert_emails           = optional(list(string), [])
  })
  default = null
  validation {
    condition     = var.splunk_platform == null
    error_message = "M2a draft only. splunk_platform must remain null pending authorization."
  }
  validation {
    condition     = var.splunk_platform == null ? true : var.endpoints.splunk_management != null
    error_message = "splunk_platform requires an explicit endpoints.splunk_management."
  }
  validation {
    condition = var.splunk_platform == null ? true : try(
      local.selection_bound && (local.selection_functions.logs_splunk || local.selection_functions.siem_splunk) &&
      var.splunk_platform.logs_enabled == local.selection_functions.logs_splunk &&
      var.splunk_platform.security_index_enabled == local.selection_functions.siem_splunk &&
      !var.splunk_platform.security_detections, false
    )
    error_message = "Require a matching scoped selection and consistent splunk_platform settings."
  }
}

variable "elastic" {
  description = "Independent Elastic logs, security and vector search candidates (infra/modules/elastic_stack_config)."
  type = object({
    security_lake = optional(object({
      subscriber_id        = string
      subscriber_arn       = string
      role_arn             = string
      external_id          = string
      sqs_arn              = string
      sqs_url              = string
      source_names         = set(string)
      fleet_server_host_id = string
      data_output_id       = string
    }))
    logs_enabled                   = optional(bool, true)
    external_log_data_stream_names = optional(set(string), [])
    security_retention_days        = optional(number, 365)
    ai_search = optional(object({
      embedding_model      = string
      embedding_dimensions = number
    }))
    security_detections           = optional(bool, false)
    ilm_attachment_template_names = optional(set(string), [])
  })
  default = null
  validation {
    condition     = var.elastic == null
    error_message = "M2a draft only. elastic must remain null pending authorization."
  }
  validation {
    condition = var.elastic == null ? true : (
      var.endpoints.elasticsearch_url != null &&
      (var.elastic.security_detections ? var.endpoints.kibana_url != null : true)
    )
    error_message = "elastic requires endpoints.elasticsearch_url; security_detections additionally requires endpoints.kibana_url."
  }
  validation {
    condition = var.elastic == null ? true : try(
      var.elastic.security_detections ? (contains(var.elastic.security_lake.source_names, "CLOUD_TRAIL_MGMT")) : var.elastic.security_lake == null, false
    )
    error_message = "elastic requires scoped Security Lake metadata exactly when security_detections is enabled and must include CLOUD_TRAIL_MGMT."
  }
  validation {
    condition = var.elastic == null ? true : try(
      local.selection_bound && (local.selection_functions.logs_elastic || local.selection_functions.siem_elastic || local.selection_functions.ai_elastic) &&
      var.elastic.logs_enabled == local.selection_functions.logs_elastic &&
      var.elastic.security_detections == local.selection_functions.siem_elastic &&
      (var.elastic.security_lake != null) == local.selection_functions.siem_elastic &&
      (var.elastic.ai_search != null) == local.selection_functions.ai_elastic &&
      (local.selection_functions.logs_elastic || (length(var.elastic.external_log_data_stream_names) == 0 && length(var.elastic.ilm_attachment_template_names) == 0)), false
    )
    error_message = "Require a matching scoped selection and consistent elastic settings."
  }
}

variable "pagerduty" {
  description = "PagerDuty escalation policy and service (infra/modules/pagerduty_service). The Events API integration key is created outside Terraform."
  type = object({
    escalation = list(object({
      delay_minutes = number
      targets = list(object({
        type = string
        id   = string
      }))
    }))
    team_id = optional(string)
  })
  default = null
  validation {
    condition     = var.pagerduty == null
    error_message = "M2a draft only. pagerduty must remain null pending authorization."
  }
  validation {
    condition = var.pagerduty == null ? true : try(
      local.selection_bound && (local.selection_functions.pagerduty), false
    )
    error_message = "Require a matching scoped selection and consistent pagerduty settings."
  }
}

variable "grafana" {
  description = "Grafana data source, folder and alert rules (infra/modules/grafana_alerting)."
  type = object({
    selection_reference = object({
      interface_version = number
      environment       = string
      or                = map(string)
      and               = map(bool)
      optional          = map(bool)
      sha256            = string
    })
    target = object({
      url           = string
      workspace_id  = optional(string)
      workspace_arn = optional(string)
      role_arn      = optional(string)
    })
    metrics_source = object({
      kind          = string
      url           = string
      region        = optional(string)
      workspace_arn = optional(string)
    })
    sns_topic_arn   = optional(string)
    redshift_source = optional(object({ workgroup_name = string, database = string }))
  })
  default = null
  validation {
    condition     = var.grafana == null
    error_message = "M2a draft only. grafana must remain null pending authorization."
  }
  validation {
    condition     = var.grafana == null ? true : var.endpoints.grafana_url != null
    error_message = "grafana requires an explicit endpoints.grafana_url."
  }
  # V1 checks integrity only. Scope and authority require the trusted V2 handoff.
  validation {
    condition = var.grafana == null ? true : try(
      var.grafana.selection_reference.interface_version == 1 &&
      var.grafana.selection_reference.environment == local.environment &&
      var.grafana.selection_reference.or != null &&
      var.grafana.selection_reference.and != null &&
      var.grafana.selection_reference.optional != null &&
      var.grafana.selection_reference.and["prometheus_collector"] == true &&
      var.grafana.selection_reference.and["opentelemetry_adot"] != null &&
      contains(["amazon_managed_grafana", "self_managed_grafana"], var.grafana.selection_reference.or["visualization"]) &&
      var.aws_account_id != "000000000000" &&
      can(regex("^[0-9a-f]{64}$", var.grafana.selection_reference.sha256)) &&
      var.grafana.selection_reference.sha256 == sha256(jsonencode({
        interface_version = var.grafana.selection_reference.interface_version
        environment       = var.grafana.selection_reference.environment
        or                = var.grafana.selection_reference.or
        and               = var.grafana.selection_reference.and
        optional          = var.grafana.selection_reference.optional
      })), false
    )
    error_message = "Require a consistent v1 selection with Prometheus and explicit ADOT status in the root environment."
  }
  validation {
    condition = var.grafana == null ? true : try(
      var.grafana.selection_reference.or["metrics_storage"] == "amazon_managed_prometheus" ? (
        var.grafana.metrics_source.kind == "amp" &&
        var.grafana.metrics_source.region == local.region &&
        can(regex("^arn:aws:aps:${local.region}:${var.aws_account_id}:workspace/ws-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.grafana.metrics_source.workspace_arn)) &&
        trimsuffix(var.grafana.metrics_source.url, "/") == "https://aps-workspaces.${local.region}.amazonaws.com/workspaces/${split("/", var.grafana.metrics_source.workspace_arn)[1]}"
        ) : (
        var.grafana.selection_reference.or["metrics_storage"] == "self_managed_prometheus" &&
        var.grafana.selection_reference.or["visualization"] == "self_managed_grafana" &&
        var.grafana.metrics_source.kind == "in_cluster" && var.grafana.metrics_source.region == null && var.grafana.metrics_source.workspace_arn == null &&
        can(regex("^https?://[a-z0-9]([-a-z0-9]{0,61}[a-z0-9])?[.][a-z0-9]([-a-z0-9]{0,61}[a-z0-9])?[.]svc([.]cluster[.]local)?:[0-9]{1,5}$", var.grafana.metrics_source.url)) &&
        tonumber(split(":", var.grafana.metrics_source.url)[2]) >= 1 && tonumber(split(":", var.grafana.metrics_source.url)[2]) <= 65535
      ), false
    )
    error_message = "Require the selected AMP query binding or a local Service with self-managed Grafana only (BLOCKED_PRIVATE_PROMETHEUS_ROUTE)."
  }
  validation {
    condition = var.grafana == null ? true : try(
      var.grafana.target.url == var.endpoints.grafana_url &&
      (var.grafana.selection_reference.or["visualization"] == "amazon_managed_grafana" ? (
        can(regex("^g-[0-9a-f]{10}$", var.grafana.target.workspace_id)) &&
        var.grafana.target.workspace_arn == "arn:aws:grafana:${local.region}:${var.aws_account_id}:/workspaces/${var.grafana.target.workspace_id}" &&
        var.grafana.target.role_arn == "arn:aws:iam::${var.aws_account_id}:role/${var.project}-${local.environment}-role-grafana" &&
        trimsuffix(var.grafana.target.url, "/") == "https://${var.grafana.target.workspace_id}.grafana-workspace.${local.region}.amazonaws.com"
        ) : (
        var.grafana.target.workspace_id == null && var.grafana.target.workspace_arn == null &&
        var.grafana.target.role_arn == null &&
        can(regex("^https://[a-z0-9]([-a-z0-9]{0,61}[a-z0-9])?([.][a-z0-9]([-a-z0-9]{0,61}[a-z0-9])?)*(:[0-9]{1,5})?/?$", var.grafana.target.url)) &&
        !can(regex("[.]grafana-workspace[.]", var.grafana.target.url)) &&
        !can(regex("^https://(localhost|[0-9.]+)(:|/|$)", var.grafana.target.url)) &&
        (length(split(":", var.grafana.target.url)) == 2 ? true : (
          tonumber(split(":", trimsuffix(var.grafana.target.url, "/"))[2]) >= 1 &&
          tonumber(split(":", trimsuffix(var.grafana.target.url, "/"))[2]) <= 65535
        ))
      )), false
    )
    error_message = "Grafana requires the exact producer HTTPS base URL and only the identifiers of the selected visualization."
  }
  validation {
    condition     = var.grafana == null ? true : var.grafana.sns_topic_arn == null
    error_message = "SNS_NOTIFICATION_BINDING_PENDING: keep the notification topic null."
  }
  validation {
    condition = var.grafana == null ? true : try(
      local.selection_bound && (local.selection_functions.grafana_self_managed || local.selection_functions.grafana_managed) &&
      jsonencode(var.grafana.selection_reference) == jsonencode(local.selection_v1) &&
      !(local.selection_functions.grafana_managed && local.selection_functions.metrics_prometheus) &&
      (!local.selection_functions.metrics_amp || local.selection_functions.prometheus_collector), false
    )
    error_message = "Require a matching scoped selection and consistent grafana settings."
  }
}

variable "solarwinds" {
  description = "SolarWinds Observability alerts (infra/modules/solarwinds_observability_config)."
  type = object({
    notification_configuration_ids = optional(list(string), [])
    alerts = optional(map(object({
      severity            = string
      metric_name         = string
      target_entity_types = list(string)
      aggregation_type    = string
      threshold           = string
      duration            = string
      trigger_delay_s     = optional(number, 300)
    })), {})
  })
  default = null
  validation {
    condition     = var.solarwinds == null
    error_message = "M2a draft only. solarwinds must remain null pending authorization."
  }
  validation {
    condition     = var.solarwinds == null ? true : var.endpoints.solarwinds_base_url != null
    error_message = "solarwinds requires an explicit endpoints.solarwinds_base_url."
  }
  validation {
    condition = var.solarwinds == null ? true : try(
      local.selection_bound && (local.selection_functions.solarwinds), false
    )
    error_message = "Require a matching scoped selection and consistent solarwinds settings."
  }
}

# --- Providers ----------------------------------------------------------------------

provider "aws" {
  region              = local.region
  allowed_account_ids = [var.aws_account_id]
  default_tags {
    tags = {
      project = var.project
      env     = local.environment
      managed = "terraform"
    }
  }
}

# DD_API_KEY and DD_APP_KEY from the operator environment. api_url selects the
# organization's Datadog site (for example https://api.datadoghq.com/ for US1).
provider "datadog" {
  api_url = var.endpoints.datadog_api_url
}

# NEW_RELIC_API_KEY (a User key) from the operator environment.
provider "newrelic" {
  account_id = var.newrelic == null ? null : var.newrelic.account_id
  region     = var.endpoints.newrelic_region
}

# SFX_AUTH_TOKEN: the integration-management operation requires an administrator session token.
# Ingestion and organization tokens do not establish this operation-specific authority.
provider "signalfx" {
  api_url = var.endpoints.signalfx_api_url
}

# DYNATRACE_API_TOKEN from the operator environment.
provider "dynatrace" {
  dt_env_url = var.endpoints.dynatrace_env_url
}

# SUMOLOGIC_ACCESSID and SUMOLOGIC_ACCESSKEY from the operator environment.
provider "sumologic" {
  environment = var.endpoints.sumologic_deployment
}

# SPLUNK_AUTH_TOKEN (or SPLUNK_USERNAME / SPLUNK_PASSWORD) from the operator
# environment. The provider's insecure_skip_verify defaults to true, so it is set to
# false here: the management port certificate is always verified.
provider "splunk" {
  url                  = var.endpoints.splunk_management
  insecure_skip_verify = false
}

# ELASTICSEARCH_API_KEY from the operator environment; certificates are verified
# (insecure = false) against the deployment's CA file when it is a private CA.
provider "elasticstack" {
  elasticsearch {
    endpoints = var.endpoints.elasticsearch_url == null ? null : [var.endpoints.elasticsearch_url]
    ca_file   = var.endpoints.elastic_ca_file
    insecure  = false
  }
  kibana {
    endpoints = var.endpoints.kibana_url == null ? null : [var.endpoints.kibana_url]
    insecure  = false
  }
}

# PAGERDUTY_TOKEN (a REST API key) from the operator environment.
provider "pagerduty" {}

# GRAFANA_AUTH (a service account token) from the operator environment.
provider "grafana" {
  url = var.endpoints.grafana_url
}

# SWO_API_TOKEN is supplied only in the operator environment (Full Access token).
# SWO_BASE_URL is supported by the provider, but an authorized non-null candidate
# requires an explicit non-secret root endpoint. Unselected-provider behavior is NOT_VERIFIED.
provider "swo" {
  base_url   = var.endpoints.solarwinds_base_url
  debug_mode = false
}

# --- Vendor modules -------------------------------------------------------------------

module "datadog" {
  source   = "../../../../modules/datadog_integration"
  for_each = local.vendor_offline_bound.datadog ? { candidate = var.datadog } : {}

  project     = var.project
  environment = local.environment
  aws = {
    account_id             = var.aws_account_id
    regions                = [local.region]
    datadog_principal_arns = each.value.datadog_principal_arns
  }
  service            = each.value.service_name == null ? null : { name = each.value.service_name }
  notify             = each.value.notify
  cspm               = each.value.cspm
  cloud_siem         = local.selection_functions.siem_datadog
  security_lake      = each.value.security_lake
  apm_enabled        = local.selection_functions.apm_datadog
  logs_index_enabled = local.selection_functions.apm_datadog && var.datadog_support_logs_context != null
}

module "newrelic" {
  source   = "../../../../modules/newrelic_integration"
  for_each = local.vendor_offline_bound.newrelic ? { candidate = var.newrelic } : {}

  project                 = var.project
  environment             = local.environment
  newrelic_account_id     = each.value.account_id
  newrelic_principal_arns = each.value.principal_arns
  metric_stream = {
    account_id                 = var.aws_account_id
    region                     = local.region
    newrelic_region            = var.endpoints.newrelic_region
    include_filters            = each.value.metric_stream.include_filters
    backup_bucket_arn          = each.value.metric_stream.backup_bucket_arn
    kms_key_arn                = each.value.metric_stream.kms_key_arn
    license_secret_arn         = each.value.metric_stream.license_secret_arn
    license_secret_kms_key_arn = each.value.metric_stream.license_secret_kms_key_arn
  }
  aws_regions = [local.region]
  service     = { app_name = each.value.app_name }
  runbook_url = each.value.runbook_url
}

module "splunk_observability" {
  source   = "../../../../modules/splunk_observability_integration"
  for_each = local.vendor_offline_bound.splunk_observability ? { candidate = var.splunk_observability } : {}

  project       = var.project
  environment   = local.environment
  aws_regions   = [local.region]
  service       = { name = each.value.service_name }
  notifications = each.value.notifications
}

module "dynatrace" {
  source   = "../../../../modules/dynatrace_integration"
  for_each = local.vendor_offline_bound.dynatrace ? { candidate = var.dynatrace } : {}

  project                  = var.project
  environment              = local.environment
  aws_account_id           = var.aws_account_id
  dynatrace_principal_arns = each.value.dynatrace_principal_arns
}

module "sumologic" {
  source   = "../../../../modules/sumologic_integration"
  for_each = try(var.sumologic.cloudtrail, null) == null ? {} : { candidate = var.sumologic }

  project     = var.project
  environment = local.environment
  sumo = {
    principal_arns = each.value.principal_arns
    deployment     = var.endpoints.sumologic_deployment
    account_id     = each.value.account_id
  }
  cloudtrail = {
    bucket_arn  = each.value.cloudtrail.bucket_arn
    prefix      = each.value.cloudtrail.prefix
    kms_key_arn = each.value.cloudtrail.kms_key_arn
    region      = local.region
  }
  notify_emails = each.value.notify_emails
}

# Mutually exclusive with the legacy collector. No address transition is approved.
module "sumologic_native" {
  source   = "../../../../modules/sumologic_config"
  for_each = local.vendor_offline_bound.sumologic && try(var.sumologic.cloudtrail == null, false) ? { candidate = var.sumologic } : {}

  project           = var.project
  environment       = local.environment
  notify_emails     = each.value.notify_emails
  security_category = "${var.project}/${local.environment}/aws/security-lake"
  log_monitors      = {}
  cse_match_rules   = {}
}

module "splunk_platform" {
  source   = "../../../../modules/splunk_platform_config"
  for_each = (local.vendor_offline_bound.splunk_platform || try(local.selection_bound && local.selection_functions.logs_splunk && var.splunk_platform != null, false)) ? { candidate = var.splunk_platform } : {}

  project                = var.project
  environment            = local.environment
  logs_enabled           = local.selection_functions.logs_splunk
  security_index_enabled = local.selection_functions.siem_splunk
  security_detections    = false
  alert_emails           = each.value.alert_emails
}

module "elastic_security_lake_fleet" {
  source   = "../../../../modules/elastic_security_lake_fleet"
  for_each = local.vendor_offline_bound.elastic && try(local.selection_functions.siem_elastic && var.elastic.security_lake != null, false) ? { candidate = var.elastic.security_lake } : {}
  scope = {
    project     = var.project
    environment = local.environment
    partition   = "aws"
    account_id  = var.aws_account_id
    region      = local.region
  }
  configuration = each.value
}

locals {
  security_lake_namespace = replace("${var.project}-${local.environment}", "-", "_")
  security_lake_kql = join(" and ", [
    "data_stream.dataset:\"amazon_security_lake.event\"",
    "data_stream.namespace:\"${local.security_lake_namespace}\"",
    "ocsf.metadata.product.name:\"CloudTrail\"",
    "ocsf.metadata.product.vendor_name:\"AWS\"",
    "ocsf.metadata.product.feature.name:\"Management\"",
    "not event.kind:\"pipeline_error\"",
    "cloud.region:\"${local.region}\"",
    "(cloud.account.id:\"${var.aws_account_id}\" or (not cloud.account.id:* and ocsf.unmapped.recipientAccountId:\"${var.aws_account_id}\"))",
  ])
}

module "elastic" {
  source   = "../../../../modules/elastic_stack_config"
  for_each = local.vendor_offline_bound.elastic ? { candidate = var.elastic } : {}

  project                        = var.project
  environment                    = local.environment
  security_detections            = local.selection_functions.siem_elastic
  ilm_attachment_template_names  = each.value.ilm_attachment_template_names
  logs_enabled                   = local.selection_functions.logs_elastic
  external_log_data_stream_names = each.value.external_log_data_stream_names
  security_retention_days        = each.value.security_retention_days
  ai_search                      = each.value.ai_search

  security_external_stream = local.selection_functions.siem_elastic ? {
    data_stream_name    = module.elastic_security_lake_fleet[each.key].data_stream_name
    index_template_name = module.elastic_security_lake_fleet[each.key].index_template_name
  } : null

  # Require installed pipeline mapping and account/region evidence before activation.
  security_rules = local.selection_functions.siem_elastic ? {
    root_usage = {
      name        = "AWS root user activity (${var.project}-${local.environment})"
      description = "Security Lake OCSF CloudTrail detection for ${var.project}-${local.environment} (Terraform managed)."
      tags        = toset(["cloudtrail", "security-lake", "ocsf"])
      query       = "${local.security_lake_kql} and ocsf.class_uid:(\"6003\" or \"3001\" or \"3002\") and ocsf.actor.user.type:\"Root\" and ocsf.api.operation:* and not ocsf.api.operation:\"ConsoleLogin\""
      severity    = "high"
      risk        = 73
    }
    trail_tamper = {
      name        = "CloudTrail logging stopped or deleted (${var.project}-${local.environment})"
      description = "Security Lake OCSF CloudTrail detection for ${var.project}-${local.environment} (Terraform managed)."
      tags        = toset(["cloudtrail", "security-lake", "ocsf"])
      query       = "${local.security_lake_kql} and ocsf.class_uid:\"6003\" and ocsf.api.service.name:\"cloudtrail.amazonaws.com\" and ocsf.api.operation:(\"StopLogging\" or \"DeleteTrail\" or \"UpdateTrail\")"
      severity    = "critical"
      risk        = 99
    }
    kms_deletion = {
      name        = "KMS key scheduled for deletion (${var.project}-${local.environment})"
      description = "Security Lake OCSF CloudTrail detection for ${var.project}-${local.environment} (Terraform managed)."
      tags        = toset(["cloudtrail", "security-lake", "ocsf"])
      query       = "${local.security_lake_kql} and ocsf.class_uid:\"6003\" and ocsf.api.service.name:\"kms.amazonaws.com\" and ocsf.api.operation:\"ScheduleKeyDeletion\""
      severity    = "high"
      risk        = 73
    }
  } : {}
}

module "pagerduty" {
  source   = "../../../../modules/pagerduty_service"
  for_each = local.vendor_offline_bound.pagerduty ? { candidate = var.pagerduty } : {}

  project     = var.project
  environment = local.environment
  escalation  = each.value.escalation
  team_id     = each.value.team_id
}

module "grafana" {
  source   = "../../../../modules/grafana_alerting"
  for_each = local.vendor_offline_bound.grafana ? { candidate = var.grafana } : {}

  project         = var.project
  environment     = local.environment
  visualization   = local.selection_v1.or["visualization"]
  metrics_storage = local.selection_v1.or["metrics_storage"]
  expected_scope = {
    environment = local.environment
    partition   = "aws"
    region      = local.region
    account_id  = var.aws_account_id
  }
  metrics_source  = each.value.metrics_source
  sns_topic_arn   = each.value.sns_topic_arn
  redshift_source = each.value.redshift_source
}

module "solarwinds" {
  source   = "../../../../modules/solarwinds_observability_config"
  for_each = local.vendor_offline_bound.solarwinds ? { candidate = var.solarwinds } : {}

  project                        = var.project
  environment                    = local.environment
  notification_configuration_ids = each.value.notification_configuration_ids
  alerts                         = each.value.alerts
}

# --- Outputs (identifiers only; no credential is ever an output) ---------------------

output "external_services_candidate" {
  description = "Created vendor objects per selected vendor (empty while every block is null)."
  value = merge(
    { for k, m in module.datadog : "datadog" => { role_arn = m.role_arn, logs_index = m.logs_index_name, monitors = m.monitor_ids, siem_rule_ids = m.siem_rule_ids, aws_external_id = m.aws_external_id, security_lake_ingestion_candidate = m.security_lake_ingestion_candidate } },
    { for k, m in module.newrelic : "newrelic" => {
      role_arn                        = m.role_arn
      linked_account_id               = m.linked_account_id
      alert_policy_id                 = m.alert_policy_id
      metric_stream_linked_account_id = m.metric_stream_linked_account_id
      metric_stream_candidate         = m.metric_stream_candidate
    } },
    { for k, m in module.splunk_observability : "splunk_observability" => { role_arn = m.role_arn, integration_id = m.integration_id, detectors = m.detector_ids } },
    { for k, m in module.dynatrace : "dynatrace" => { role_arn = m.role_arn, management_zone_id = m.management_zone_id, alerting_profile_id = m.alerting_profile_id } },
    { for k, m in module.sumologic_native : "sumologic" => { role_arn = null, collector_id = m.collector_id, partition = m.partition_name, cse_rule_ids = m.cse_rule_ids } },
    { for k, m in module.sumologic : "sumologic" => { role_arn = m.role_arn, collector_id = m.collector_id, partition = m.partition_name } },
    { for k, m in module.splunk_platform : "splunk_platform" => { indexes = m.index_names, analyst_role = m.analyst_role } },
    { for k, m in module.elastic : "elastic" => {
      security_lake_ingestion_candidate = try(module.elastic_security_lake_fleet[k].security_lake_ingestion_candidate, null)
      ilm_policy                        = m.ilm_policy_name
      analyst_role                      = m.analyst_role
      ilm_attachment_template_names     = m.ilm_attachment_template_names
      log_data_stream_names             = m.log_data_stream_names
      security_data_stream_name         = m.security_data_stream_name
      security_ilm_policy_name          = m.security_ilm_policy_name
      security_analyst_role             = m.security_analyst_role
      security_rule_ids                 = m.security_rule_ids
      security_rule_candidates          = m.security_rule_candidates
      ai_index_name                     = m.ai_index_name
      ai_reader_role                    = m.ai_reader_role
      ai_writer_role                    = m.ai_writer_role
      ai_embedding_model                = m.ai_embedding_model
      ai_embedding_dimensions           = m.ai_embedding_dimensions
    } },
    { for k, m in module.pagerduty : "pagerduty" => { service_id = m.service_id, escalation_policy_id = m.escalation_policy_id } },
    { for k, m in module.grafana : "grafana" => { data_source_uid = m.data_source_uid, folder_uid = m.folder_uid, application_slo_dashboard_uid = m.application_slo_dashboard_uid } },
    { for k, m in module.solarwinds : "solarwinds" => { alerts = m.alert_ids } },
  )
}

output "sumologic_cloudtrail_source_candidate" {
  description = "External provisioning inputs only. Empty while M2a keeps Sumo Logic unselected."
  value       = { for k, m in module.sumologic : k => m.cloudtrail_source_candidate }
}

locals {
  vendor_destination_common = {
    schema_version       = 1
    status               = "BLOCKED"
    activation_permitted = false
    scope = {
      project     = var.project
      environment = local.environment
      partition   = "aws"
      account_id  = var.aws_account_id
      region      = local.region
    }
  }
  vendor_logs_instance = local.selection_bound && local.selection_functions.logs_splunk && contains(keys(module.splunk_platform), "candidate") ? module.splunk_platform["candidate"].index_names : null
  vendor_events_instance = local.selection_bound && local.selection_functions.pagerduty && contains(keys(module.pagerduty), "candidate") ? {
    service_id           = module.pagerduty["candidate"].service_id
    escalation_policy_id = module.pagerduty["candidate"].escalation_policy_id
  } : null
}

output "vendor_destination_reference_candidate" {
  value = {
    splunk_logs = local.vendor_logs_instance == null ? null : (
      contains(keys(local.vendor_logs_instance), "logs") ? merge(local.vendor_destination_common, {
        vendor           = "splunk"
        function         = "logs"
        destination_kind = "splunk_hec"
        data_contract    = "splunk-hec-logs/v1"
        destination_id   = local.vendor_logs_instance["logs"]
      }) : null
    )
    pagerduty_events = local.vendor_events_instance == null ? null : (
      local.vendor_events_instance.service_id != null && local.vendor_events_instance.escalation_policy_id != null ? merge(local.vendor_destination_common, {
        vendor               = "pagerduty"
        function             = "events"
        destination_kind     = "pagerduty_events_v2"
        data_contract        = "pagerduty-events/v2"
        destination_id       = local.vendor_events_instance.service_id
        escalation_policy_id = local.vendor_events_instance.escalation_policy_id
      }) : null
    )
  }
}
