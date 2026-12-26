# Narrow metadata projections. B10 independently verifies scope and provenance.
variable "streaming_network_reference" {
  type = object({
    interface_version = number
    scope             = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    vpc_id            = string
    vpc_cidr          = string
    subnets = map(object({
      tier                 = string
      subnet_key           = string
      subnet_id            = string
      vpc_id               = string
      availability_zone    = string
      availability_zone_id = string
      route_table_id       = string
    }))
  })
  default = null

  validation {
    condition = var.streaming_network_reference == null ? true : try(
      var.streaming_network_reference.interface_version == 1 &&
      var.streaming_network_reference.scope == var.scope &&
      can(regex("^vpc-([0-9a-f]{8}|[0-9a-f]{17})$", var.streaming_network_reference.vpc_id)) &&
      can(cidrnetmask(var.streaming_network_reference.vpc_cidr)) &&
      cidrsubnet(var.streaming_network_reference.vpc_cidr, 0, 0) == var.streaming_network_reference.vpc_cidr &&
      can(regex("/(1[6-9]|2[0-8])$", var.streaming_network_reference.vpc_cidr)) &&
      length(distinct([for r in var.streaming_network_reference.subnets : r.subnet_id])) == length(var.streaming_network_reference.subnets) &&
      alltrue([for k, r in var.streaming_network_reference.subnets :
        k == "${r.tier}/${r.subnet_key}" && trimspace(r.subnet_key) != "" &&
        contains(["private", "public", "firewall", "database", "warehouse"], r.tier) &&
        r.vpc_id == var.streaming_network_reference.vpc_id &&
        can(regex("^subnet-([0-9a-f]{8}|[0-9a-f]{17})$", r.subnet_id)) &&
        can(regex("^rtb-([0-9a-f]{8}|[0-9a-f]{17})$", r.route_table_id)) &&
        can(regex("^${var.scope.region}[a-z]$", r.availability_zone)) &&
        can(regex("^[a-z]{3,5}[0-9]+-az[1-9][0-9]*$", r.availability_zone_id)) &&
        alltrue([for other in var.streaming_network_reference.subnets :
          (r.availability_zone == other.availability_zone) == (r.availability_zone_id == other.availability_zone_id)
        ])
    ]), false)
    error_message = "Require scoped network v1, unique subnet IDs and consistent VPC, tier, route and AZ metadata."
  }
}

variable "streaming_compute_reference" {
  type = object({
    schema_version         = number
    status                 = string
    scope                  = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    vpc_id                 = string
    cluster_name           = string
    cluster_arn            = string
    node_security_group_id = string
  })
  default = null

  validation {
    condition = var.streaming_compute_reference == null ? true : try(
      var.streaming_compute_reference.schema_version == 1 && var.streaming_compute_reference.status == "BLOCKED" &&
      var.streaming_compute_reference.scope == var.scope &&
      var.streaming_compute_reference.vpc_id == var.streaming_network_reference.vpc_id &&
      var.streaming_compute_reference.cluster_name == "${var.scope.project}-${var.scope.environment}-eks" &&
      var.streaming_compute_reference.cluster_arn == "arn:${var.scope.partition}:eks:${var.scope.region}:${var.scope.account_id}:cluster/${var.streaming_compute_reference.cluster_name}" &&
    can(regex("^sg-([0-9a-f]{8}|[0-9a-f]{17})$", var.streaming_compute_reference.node_security_group_id)), false)
    error_message = "Require the matching platform cluster and node SG in the projected VPC."
  }
}

variable "streaming_storage_reference" {
  type = object({
    schema_version        = number
    status                = string
    scope                 = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    buckets               = map(object({ bucket_name = string, bucket_arn = string }))
    kms_domain_by_purpose = map(string)
  })
  default = null

  validation {
    condition = var.streaming_storage_reference == null ? true : try(
      var.streaming_storage_reference.schema_version == 1 && var.streaming_storage_reference.status == "BLOCKED" &&
      var.streaming_storage_reference.scope == var.scope &&
      length(distinct([for b in var.streaming_storage_reference.buckets : b.bucket_arn])) == length(var.streaming_storage_reference.buckets) &&
      alltrue([for purpose, b in var.streaming_storage_reference.buckets :
        can(regex("^arn:${var.scope.partition}:s3:::[a-z0-9][a-z0-9-]{1,61}[a-z0-9]$", b.bucket_arn)) &&
        b.bucket_arn == "arn:${var.scope.partition}:s3:::${b.bucket_name}" &&
        (contains(["data-artifacts", "data-raw", "data-processed"], purpose) ? var.streaming_storage_reference.kms_domain_by_purpose[purpose] == "data" : true)
    ]), false)
    error_message = "Require scoped storage v1 with exact bucket pairs and data-domain artifact and delivery buckets."
  }
}

variable "streaming_key_ref" {
  type    = object({ keys = map(object({ key_arn = string, alias_name = string })) })
  default = null
  validation {
    condition = var.streaming_key_ref == null ? true : try(
      toset(keys(var.streaming_key_ref.keys)) == toset(["logs", "data", "ops", "security", "backup", "eks-secrets"]) &&
      length(distinct([for k in var.streaming_key_ref.keys : k.key_arn])) == 6 &&
      alltrue([for domain, k in var.streaming_key_ref.keys :
        k.alias_name == "alias/${var.scope.project}-${var.scope.environment}-kms-${domain}" &&
        can(regex("^arn:${var.scope.partition}:kms:${var.scope.region}:${var.scope.account_id}:key/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", k.key_arn))
    ]), false)
    error_message = "Supply six distinct in-scope KMS key ARNs and canonical aliases."
  }
}

variable "streaming_identity_ref" {
  type    = object({ roles = map(string), permission_boundary_arn = string })
  default = null
  validation {
    condition = var.streaming_identity_ref == null ? true : try(
      length(var.streaming_identity_ref.roles) > 0 &&
      alltrue([for k, arn in var.streaming_identity_ref.roles : trimspace(k) != "" && can(regex("^arn:${var.scope.partition}:iam::${var.scope.account_id}:role/([A-Za-z0-9+=,.@_-]+/)*[A-Za-z0-9+=,.@_-]{1,64}$", arn))]) &&
    can(regex("^arn:${var.scope.partition}:iam::${var.scope.account_id}:policy/([A-Za-z0-9+=,.@_-]+/)*[A-Za-z0-9+=,.@_-]{1,128}$", var.streaming_identity_ref.permission_boundary_arn)), false)
    error_message = "Require named roles and a permissions boundary policy in the scoped account."
  }
}

variable "streaming_sink_reference" {
  type    = object({ bucket_arn = string, prefix = string, copy_role_arn = string })
  default = null
  validation {
    condition = var.streaming_sink_reference == null ? true : try(
      can(regex("^arn:${var.scope.partition}:iam::${var.scope.account_id}:role/([A-Za-z0-9+=,.@_-]+/)*[A-Za-z0-9+=,.@_-]{1,64}$", var.streaming_sink_reference.copy_role_arn)) &&
      can(regex("^arn:${var.scope.partition}:s3:::[a-z0-9][a-z0-9-]{1,61}[a-z0-9]$", var.streaming_sink_reference.bucket_arn)) &&
      can(regex("^[a-z0-9/_=-]{1,200}/$", var.streaming_sink_reference.prefix)) &&
    !startswith(var.streaming_sink_reference.prefix, "/") && !strcontains(var.streaming_sink_reference.prefix, "//"), false)
    error_message = "E069 must match a selected warehouse delivery destination and use a separate copy role."
  }
}

locals {
  connect_plan      = try(var.streaming_design.connect, null)
  flink_plan        = try(var.streaming_design.flink, null)
  firehose_plan     = try(var.streaming_design.firehose, null)
  private_records   = try({ for r in var.streaming_network_reference.subnets : r.subnet_key => r if r.tier == "private" }, {})
  broker_subnets    = try([for k in sort(tolist(var.streaming_design.broker_subnet_keys)) : local.private_records[k]], [])
  client_subnets    = try([for k in sort(tolist(var.streaming_design.client_subnet_keys)) : local.private_records[k].subnet_id], [])
  streaming_clients = toset(concat(local.connect_plan == null ? [] : ["connect"], local.flink_plan == null ? [] : ["flink"]))
  streaming_role_keys = concat(
    local.connect_plan == null ? [] : [local.connect_plan.role_key],
    local.flink_plan == null ? [] : [local.flink_plan.role_key],
    local.firehose_plan == null ? [] : [local.firehose_plan.source_role_key, local.firehose_plan.destination_role_key]
  )
  streaming_roles    = try([for k in local.streaming_role_keys : var.streaming_identity_ref.roles[k]], [])
  streaming_data_key = try(var.streaming_key_ref.keys["data"].key_arn, null)
  streaming_log_key  = try(var.streaming_key_ref.keys["logs"].key_arn, null)
  broker_key         = try(var.streaming_design.cmk == true, false) ? local.streaming_data_key : null
  delivery_sinks = concat(
    local.connect_plan == null ? [] : [{ purpose = local.connect_plan.sink_purpose, prefix = local.connect_plan.sink_prefix }],
    local.flink_plan == null ? [] : [{ purpose = local.flink_plan.sink_purpose, prefix = local.flink_plan.sink_prefix }],
    local.firehose_plan == null ? [] : [{ purpose = local.firehose_plan.sink_purpose, prefix = local.firehose_plan.sink_prefix }]
  )
  streaming_prefixes = concat(local.delivery_sinks, local.firehose_plan == null ? [] : [{
    purpose = local.firehose_plan.sink_purpose
    prefix  = local.firehose_plan.error_prefix
  }])
}

variable "streaming_design" {
  type = object({
    route_catalog_sha256 = string
    topics               = set(string)
    route_ids            = set(string)
    broker_subnet_keys   = set(string)
    client_subnet_keys   = set(string)
    name                 = string
    kafka_version        = string
    broker_count         = number
    instance_type        = string
    cmk                  = bool
    application_client   = bool
    connect              = optional(object({ name = string, role_key = string, mcu_count = number, worker_count = number, approved_connect_version = string, connector_configuration = map(string), sink_purpose = string, sink_prefix = string, topic_names = set(string) }))
    flink                = optional(object({ name = string, role_key = string, runtime = string, sink_purpose = string, sink_prefix = string, topic_names = set(string) }))
    firehose             = optional(object({ name = string, source_role_key = string, destination_role_key = string, topic_name = string, sink_purpose = string, sink_prefix = string, error_prefix = string }))
    warehouse_sink       = optional(bool, false)
  })
  default = null

  validation {
    condition     = var.streaming_design == null
    error_message = "M2a draft only. streaming_design must remain null pending authorization."
  }

  validation {
    condition = try(alltrue([
      for broker_subnets in [try([for k in sort(tolist(var.streaming_design.broker_subnet_keys)) : local.private_records[k]], [])] : alltrue([
        for client_subnets in [try([for k in sort(tolist(var.streaming_design.client_subnet_keys)) : local.private_records[k].subnet_id], [])] : alltrue([
          for connect_plan in [try(var.streaming_design.connect, null)] : alltrue([
            for firehose_plan in [try(var.streaming_design.firehose, null)] : alltrue([
              for flink_plan in [try(var.streaming_design.flink, null)] : alltrue([
                for delivery_sinks in [concat(
                  connect_plan == null ? [] : [{ purpose = connect_plan.sink_purpose, prefix = connect_plan.sink_prefix }],
                  flink_plan == null ? [] : [{ purpose = flink_plan.sink_purpose, prefix = flink_plan.sink_prefix }],
                  firehose_plan == null ? [] : [{ purpose = firehose_plan.sink_purpose, prefix = firehose_plan.sink_prefix }]
                  )] : alltrue([
                  for streaming_clients in [toset(concat(connect_plan == null ? [] : ["connect"], flink_plan == null ? [] : ["flink"]))] : (
                    var.streaming_design == null ? var.streaming_sink_reference == null : try(
                      var.configuration == null && var.self_managed_kafka == null &&
                      can(regex("^[A-Za-z0-9][A-Za-z0-9_-]{0,127}$", var.streaming_design.name)) &&
                      can(regex("^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$", var.streaming_design.kafka_version)) &&
                      can(regex("^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$", var.streaming_design.instance_type)) &&
                      can(regex("^[0-9a-f]{64}$", var.streaming_design.route_catalog_sha256)) &&
                      length(var.streaming_design.topics) > 0 && length(var.streaming_design.route_ids) > 0 &&
                      alltrue([for t in var.streaming_design.topics : can(regex("^[a-z0-9]([-a-z0-9]{0,61}[a-z0-9])?$", t))]) &&
                      alltrue([for id in var.streaming_design.route_ids : can(regex("^[a-z0-9]([-a-z0-9]{0,22}[a-z0-9])?$", id))]) &&
                      toset(keys(var.operator_inputs.topic_catalog)) == var.streaming_design.topics &&
                      length(broker_subnets) >= 2 &&
                      length(distinct([for r in broker_subnets : r.availability_zone_id])) == length(broker_subnets) &&
                      var.streaming_design.broker_count > 0 && floor(var.streaming_design.broker_count) == var.streaming_design.broker_count &&
                      var.streaming_design.broker_count % length(broker_subnets) == 0 &&
                      length(client_subnets) == length(var.streaming_design.client_subnet_keys) &&
                      (length(streaming_clients) == 0 || length(client_subnets) > 0) &&
                      (var.streaming_design.application_client ? var.streaming_compute_reference != null : true) &&
                      (var.streaming_design.cmk || length(delivery_sinks) > 0 ? local.streaming_data_key != null : true) &&
                    var.streaming_design.cmk != null && var.streaming_design.application_client != null, false)
                  )
                ])
              ])
            ])
          ])
        ])
      ])
    ]), false)
    error_message = "Require exclusive managed design, catalog coverage, private subnets, balanced broker AZs and selected compute and key references."
  }

  validation {
    condition = try(alltrue([
      for connect_artifact_valid in [var.connect_artifact == null ? false : try((length(base64encode(var.connect_artifact.manifest_json)) * 3 / 4 - length(regexall("=", base64encode(var.connect_artifact.manifest_json)))) <= 65536 && sha256(var.connect_artifact.manifest_json) == var.connect_artifact.manifest_sha256 && toset(keys(local.connect_manifest)) == toset(["schema", "scope", "route_catalog_sha256", "sink_purpose", "sink_bucket_arn", "sink_prefix", "topics", "bucket_arn", "key", "version_id", "sha256", "provenance_sha256", "connector_configuration_sha256", "connect_version", "plugin_class"]) && local.connect_manifest.schema == "msk-connect-versioned-zip-v1" && jsonencode(local.connect_manifest.scope) == jsonencode(var.scope) && can(regex("^[0-9a-f]{64}$", local.connect_manifest.route_catalog_sha256)) && can(regex("^[0-9a-f]{64}$", local.connect_manifest.sha256)) && can(regex("^[0-9a-f]{64}$", local.connect_manifest.provenance_sha256)) && can(regex("^[0-9a-f]{64}$", local.connect_manifest.connector_configuration_sha256)) && contains(["data-raw", "data-processed"], local.connect_manifest.sink_purpose) && local.connect_manifest.sink_bucket_arn == var.streaming_storage_reference.buckets[local.connect_manifest.sink_purpose].bucket_arn && can(regex("^[a-z0-9/_=-]{1,200}/$", local.connect_manifest.sink_prefix)) && !startswith(local.connect_manifest.sink_prefix, "/") && !strcontains(local.connect_manifest.sink_prefix, "//") && startswith(jsonencode(local.connect_manifest.topics), "[") && length(local.connect_manifest.topics) > 0 && length(distinct(local.connect_manifest.topics)) == length(local.connect_manifest.topics) && alltrue([for t in local.connect_manifest.topics : t == tostring(t) && can(regex("^[a-z0-9]([-a-z0-9]{0,61}[a-z0-9])?$", t))]) && local.connect_manifest.bucket_arn == var.streaming_storage_reference.buckets["data-artifacts"].bucket_arn && can(regex("^([A-Za-z0-9_-][A-Za-z0-9._-]*/)*[A-Za-z0-9_-][A-Za-z0-9._-]*[.]zip$", local.connect_manifest.key)) && can(regex("^[A-Za-z0-9._~+/-]+$", local.connect_manifest.version_id)) && length(local.connect_manifest.version_id) <= 1024 && local.connect_manifest.version_id != "null" && can(regex("^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$", local.connect_manifest.connect_version)) && can(regex("^[A-Za-z_][A-Za-z0-9_]*([.][A-Za-z_][A-Za-z0-9_]*)+$", local.connect_manifest.plugin_class)) && (try(var.streaming_design.connect, null) == null ? true : (local.connect_manifest.route_catalog_sha256 == var.streaming_design.route_catalog_sha256 && local.connect_manifest.sink_purpose == var.streaming_design.connect.sink_purpose && local.connect_manifest.sink_prefix == var.streaming_design.connect.sink_prefix && toset(local.connect_manifest.topics) == var.streaming_design.connect.topic_names && local.connect_manifest.connect_version == var.streaming_design.connect.approved_connect_version && local.connect_manifest.plugin_class == var.streaming_design.connect.connector_configuration["connector.class"] && local.connect_manifest.connector_configuration_sha256 == sha256(jsonencode(var.streaming_design.connect.connector_configuration)))), false)] : alltrue([
        for connect_plan in [try(var.streaming_design.connect, null)] : alltrue([
          for firehose_plan in [try(var.streaming_design.firehose, null)] : alltrue([
            for flink_plan in [try(var.streaming_design.flink, null)] : alltrue([
              for delivery_sinks in [concat(
                connect_plan == null ? [] : [{ purpose = connect_plan.sink_purpose, prefix = connect_plan.sink_prefix }],
                flink_plan == null ? [] : [{ purpose = flink_plan.sink_purpose, prefix = flink_plan.sink_prefix }],
                firehose_plan == null ? [] : [{ purpose = firehose_plan.sink_purpose, prefix = firehose_plan.sink_prefix }]
                )] : alltrue([
                for flink_route_review_valid in [var.flink_route_review == null ? false : try((length(base64encode(var.flink_route_review.manifest_json)) * 3 / 4 - length(regexall("=", base64encode(var.flink_route_review.manifest_json)))) <= 65536 && sha256(var.flink_route_review.manifest_json) == var.flink_route_review.manifest_sha256 && toset(keys(local.flink_review_manifest)) == toset(["schema", "scope", "route_catalog_sha256", "sink_purpose", "sink_bucket_arn", "sink_prefix", "topics", "artifact_manifest_sha256", "sql_sha256", "connector_closure_sha256", "runtime", "authentication"]) && local.flink_review_manifest.schema == "flink-streaming-route-review-v1" && jsonencode(local.flink_review_manifest.scope) == jsonencode(var.scope) && can(regex("^[0-9a-f]{64}$", local.flink_review_manifest.route_catalog_sha256)) && can(regex("^[0-9a-f]{64}$", local.flink_review_manifest.artifact_manifest_sha256)) && can(regex("^[0-9a-f]{64}$", local.flink_review_manifest.sql_sha256)) && can(regex("^[0-9a-f]{64}$", local.flink_review_manifest.connector_closure_sha256)) && contains(["data-raw", "data-processed"], local.flink_review_manifest.sink_purpose) && local.flink_review_manifest.sink_bucket_arn == var.streaming_storage_reference.buckets[local.flink_review_manifest.sink_purpose].bucket_arn && can(regex("^[a-z0-9/_=-]{1,200}/$", local.flink_review_manifest.sink_prefix)) && !startswith(local.flink_review_manifest.sink_prefix, "/") && !strcontains(local.flink_review_manifest.sink_prefix, "//") && startswith(jsonencode(local.flink_review_manifest.topics), "[") && length(local.flink_review_manifest.topics) > 0 && length(distinct(local.flink_review_manifest.topics)) == length(local.flink_review_manifest.topics) && alltrue([for t in local.flink_review_manifest.topics : t == tostring(t) && can(regex("^[a-z0-9]([-a-z0-9]{0,61}[a-z0-9])?$", t))]) && var.flink_artifact != null && local.flink_manifest_valid && local.flink_manifest.bucket_arn == var.streaming_storage_reference.buckets["data-artifacts"].bucket_arn && local.flink_review_manifest.artifact_manifest_sha256 == var.flink_artifact.manifest_sha256 && local.flink_review_manifest.sql_sha256 == local.flink_manifest.sql_sha256 && local.flink_review_manifest.authentication == "aws_msk_iam" && can(regex("^FLINK-[0-9]+_[0-9]+$", local.flink_review_manifest.runtime)) && (try(var.streaming_design.flink, null) == null ? true : (local.flink_review_manifest.route_catalog_sha256 == var.streaming_design.route_catalog_sha256 && local.flink_review_manifest.sink_purpose == var.streaming_design.flink.sink_purpose && local.flink_review_manifest.sink_prefix == var.streaming_design.flink.sink_prefix && toset(local.flink_review_manifest.topics) == var.streaming_design.flink.topic_names && local.flink_review_manifest.runtime == var.streaming_design.flink.runtime)), false)] : alltrue([
                  for streaming_prefixes in [concat(delivery_sinks, firehose_plan == null ? [] : [{
                    purpose = firehose_plan.sink_purpose
                    prefix  = firehose_plan.error_prefix
                    }])] : alltrue([
                    for streaming_role_keys in [concat(
                      connect_plan == null ? [] : [connect_plan.role_key],
                      flink_plan == null ? [] : [flink_plan.role_key],
                      firehose_plan == null ? [] : [firehose_plan.source_role_key, firehose_plan.destination_role_key]
                      )] : alltrue([
                      for streaming_roles in [try([for k in streaming_role_keys : var.streaming_identity_ref.roles[k]], [])] : (
                        var.streaming_design == null ? true : try(
                          (connect_plan == null ? true : (
                            can(regex("^[A-Za-z0-9][A-Za-z0-9_-]{0,127}$", connect_plan.name)) &&
                            length(connect_plan.topic_names) > 0 && length(setsubtract(connect_plan.topic_names, var.streaming_design.topics)) == 0 &&
                            connect_plan.mcu_count > 0 && floor(connect_plan.mcu_count) == connect_plan.mcu_count && connect_plan.worker_count > 0 && floor(connect_plan.worker_count) == connect_plan.worker_count &&
                            can(regex("^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$", connect_plan.approved_connect_version)) &&
                            length(connect_plan.connector_configuration) > 0 && can(regex("^[A-Za-z_][A-Za-z0-9_]*([.][A-Za-z_][A-Za-z0-9_]*)+$", connect_plan.connector_configuration["connector.class"])) && alltrue([for k, v in connect_plan.connector_configuration : can(regex("^[a-zA-Z0-9._-]+$", k)) && !can(regex("(?i)(password|passwd|secret|credential|token|bearer|jaas|sasl|ssl|tls|access[._-]?key|private[._-]?key|security[.]protocol|bootstrap[.]servers|override|authentication|api[._-]?key)", k)) && !can(regex("(?i)([a-z][a-z0-9+.-]*:|password|passwd|bearer|jaas|secret|credential|access[._-]?key|AKIA|ASIA|BEGIN PRIVATE|[$][{]|[[:cntrl:]])", v))]) &&
                            connect_plan.connector_configuration["topics"] == join(",", sort(tolist(connect_plan.topic_names))) &&
                            !contains(keys(connect_plan.connector_configuration), "topics.regex") &&
                            connect_artifact_valid
                          )) &&
                          (flink_plan == null ? true : (
                            can(regex("^[A-Za-z0-9][A-Za-z0-9_-]{0,127}$", flink_plan.name)) &&
                            length(flink_plan.topic_names) > 0 && length(setsubtract(flink_plan.topic_names, var.streaming_design.topics)) == 0 &&
                            can(regex("^FLINK-[0-9]+_[0-9]+$", flink_plan.runtime)) && flink_route_review_valid
                          )) &&
                          (firehose_plan == null ? true : (
                            can(regex("^[A-Za-z0-9][A-Za-z0-9_-]{0,127}$", firehose_plan.name)) &&
                            contains(var.streaming_design.topics, firehose_plan.topic_name)
                          )) &&
                          length(streaming_roles) == length(streaming_role_keys) &&
                          length(distinct(streaming_roles)) == length(streaming_role_keys) &&
                          var.streaming_design.warehouse_sink == (var.streaming_sink_reference != null) &&
                          (var.streaming_sink_reference == null ? true : (
                            var.streaming_design.warehouse_sink &&
                            can(regex("^arn:${var.scope.partition}:iam::${var.scope.account_id}:role/([A-Za-z0-9+=,.@_-]+/)*[A-Za-z0-9+=,.@_-]{1,64}$", var.streaming_sink_reference.copy_role_arn)) &&
                            !contains(streaming_roles, var.streaming_sink_reference.copy_role_arn) &&
                            anytrue([for s in delivery_sinks :
                              var.streaming_storage_reference.buckets[s.purpose].bucket_arn == var.streaming_sink_reference.bucket_arn &&
                              s.prefix == var.streaming_sink_reference.prefix
                            ])
                          )) &&
                          alltrue([for i, s in streaming_prefixes :
                            contains(["data-raw", "data-processed"], s.purpose) &&
                            var.streaming_storage_reference.kms_domain_by_purpose[s.purpose] == "data" &&
                            var.streaming_storage_reference.buckets[s.purpose].bucket_arn != null &&
                            can(regex("^[a-z0-9/_=-]{1,200}/$", s.prefix)) && !startswith(s.prefix, "/") && !strcontains(s.prefix, "//") &&
                            alltrue([for j, other in streaming_prefixes :
                              i == j || other.purpose != s.purpose || !startswith(other.prefix, s.prefix)
                            ])
                        ]), false)
                      )
                    ])
                  ])
                ])
              ])
            ])
          ])
        ])
      ])
    ]), false)
    error_message = "Require admitted artifacts, catalog topics, separate execution roles and nonoverlapping encrypted delivery and error prefixes."
  }
  validation {
    condition     = var.streaming_design == null ? true : try(local.selection_bound && (local.selection_functions.stream_msk), false)
    error_message = "Require compatible scoped settings for streaming_design."
  }
}

locals {
  schema_manifest = try(jsondecode(var.streaming_schema_design.manifest_json), null)
  schema_topics   = try(toset(flatten([for s in local.schema_manifest.schemas : s.topics])), toset([]))
  schema_valid = var.streaming_schema_design == null ? false : try(
    (length(base64encode(var.streaming_schema_design.manifest_json)) * 3 / 4 - length(regexall("=", base64encode(var.streaming_schema_design.manifest_json)))) <= 1048576 &&
    sha256(var.streaming_schema_design.manifest_json) == var.streaming_schema_design.manifest_sha256 &&
    toset(keys(local.schema_manifest)) == toset(["schema", "scope", "registry_name", "route_catalog_sha256", "schemas"]) &&
    local.schema_manifest.schema == "glue-schema-registry-v1" &&
    jsonencode(local.schema_manifest.scope) == jsonencode(var.scope) &&
    local.schema_manifest.registry_name == var.streaming_schema_design.registry_name &&
    can(regex("^[A-Za-z0-9_-]{1,255}$", local.schema_manifest.registry_name)) &&
    can(regex("^[0-9a-f]{64}$", local.schema_manifest.route_catalog_sha256)) &&
    length(keys(local.schema_manifest.schemas)) > 0 &&
    alltrue([for name, s in local.schema_manifest.schemas :
      can(regex("^[A-Za-z0-9_-]{1,255}$", name)) &&
      toset(keys(s)) == toset(["data_format", "compatibility", "definition", "definition_sha256", "topics"]) &&
      contains(["AVRO", "JSON", "PROTOBUF"], s.data_format) &&
      contains(["BACKWARD", "BACKWARD_ALL", "FORWARD", "FORWARD_ALL", "FULL", "FULL_ALL"], s.compatibility) &&
      s.definition == tostring(s.definition) && trimspace(s.definition) != "" &&
      (length(base64encode(s.definition)) * 3 / 4 - length(regexall("=", base64encode(s.definition)))) <= 170000 &&
      sha256(s.definition) == s.definition_sha256 &&
      (s.data_format == "PROTOBUF" || can(jsondecode(s.definition))) &&
      startswith(jsonencode(s.topics), "[") && length(s.topics) > 0 &&
      length(distinct(s.topics)) == length(s.topics) &&
      alltrue([for t in s.topics : t == tostring(t) && can(regex("^[a-z0-9]([-a-z0-9]{0,61}[a-z0-9])?$", t))])
    ]) &&
    (var.streaming_design == null ? true : (
      local.schema_manifest.route_catalog_sha256 == var.streaming_design.route_catalog_sha256 &&
      local.schema_topics == var.streaming_design.topics
    )) &&
    (var.self_managed_kafka == null ? true : (
      local.schema_manifest.route_catalog_sha256 == var.self_managed_kafka.route_catalog_sha256 &&
      local.schema_topics == toset(keys(var.self_managed_kafka.topics))
  )), false)
}

variable "streaming_schema_design" {
  type    = object({ registry_name = string, manifest_json = string, manifest_sha256 = string })
  default = null

  validation {
    condition     = var.streaming_schema_design == null
    error_message = "M2a draft only. streaming_schema_design must remain null pending authorization."
  }

  validation {
    condition = try(alltrue([
      for schema_manifest in [try(jsondecode(var.streaming_schema_design.manifest_json), null)] : alltrue([
        for schema_topics in [try(toset(flatten([for s in schema_manifest.schemas : s.topics])), toset([]))] : alltrue([
          for schema_valid in [var.streaming_schema_design == null ? false : try(
            (length(base64encode(var.streaming_schema_design.manifest_json)) * 3 / 4 - length(regexall("=", base64encode(var.streaming_schema_design.manifest_json)))) <= 1048576 &&
            sha256(var.streaming_schema_design.manifest_json) == var.streaming_schema_design.manifest_sha256 &&
            toset(keys(schema_manifest)) == toset(["schema", "scope", "registry_name", "route_catalog_sha256", "schemas"]) &&
            schema_manifest.schema == "glue-schema-registry-v1" &&
            jsonencode(schema_manifest.scope) == jsonencode(var.scope) &&
            schema_manifest.registry_name == var.streaming_schema_design.registry_name &&
            can(regex("^[A-Za-z0-9_-]{1,255}$", schema_manifest.registry_name)) &&
            can(regex("^[0-9a-f]{64}$", schema_manifest.route_catalog_sha256)) &&
            length(keys(schema_manifest.schemas)) > 0 &&
            alltrue([for name, s in schema_manifest.schemas :
              can(regex("^[A-Za-z0-9_-]{1,255}$", name)) &&
              toset(keys(s)) == toset(["data_format", "compatibility", "definition", "definition_sha256", "topics"]) &&
              contains(["AVRO", "JSON", "PROTOBUF"], s.data_format) &&
              contains(["BACKWARD", "BACKWARD_ALL", "FORWARD", "FORWARD_ALL", "FULL", "FULL_ALL"], s.compatibility) &&
              s.definition == tostring(s.definition) && trimspace(s.definition) != "" &&
              (length(base64encode(s.definition)) * 3 / 4 - length(regexall("=", base64encode(s.definition)))) <= 170000 &&
              sha256(s.definition) == s.definition_sha256 &&
              (s.data_format == "PROTOBUF" || can(jsondecode(s.definition))) &&
              startswith(jsonencode(s.topics), "[") && length(s.topics) > 0 &&
              length(distinct(s.topics)) == length(s.topics) &&
              alltrue([for t in s.topics : t == tostring(t) && can(regex("^[a-z0-9]([-a-z0-9]{0,61}[a-z0-9])?$", t))])
            ]) &&
            (var.streaming_design == null ? true : (
              schema_manifest.route_catalog_sha256 == var.streaming_design.route_catalog_sha256 &&
              schema_topics == var.streaming_design.topics
            )) &&
            (var.self_managed_kafka == null ? true : (
              schema_manifest.route_catalog_sha256 == var.self_managed_kafka.route_catalog_sha256 &&
              schema_topics == toset(keys(var.self_managed_kafka.topics))
            )), false)] : (
            var.streaming_schema_design == null ? var.streaming_design == null : (
              var.scope.environment == "prod" && var.configuration == null && schema_valid
            )
          )
        ])
      ])
    ]), false)
    error_message = "Require a scoped pinned registry manifest with reviewed evolution modes, definition digests and exact route topic coverage."
  }
}

locals {
  streaming_prefix = "${var.scope.project}-${var.scope.environment}"
  streaming_vpc    = try(var.streaming_network_reference.vpc_id, null)
  broker_ids       = [for r in local.broker_subnets : r.subnet_id]
  application_sg   = try(var.streaming_design.application_client == true, false) ? try(var.streaming_compute_reference.node_security_group_id, null) : null
  broker_sources = merge(
    { for k, sg in aws_security_group.streaming_client : k => sg.id },
    try(var.streaming_design.application_client == true, false) ? { application = local.application_sg } : {}
  )
}

resource "aws_security_group" "streaming_broker" {
  for_each = var.streaming_design == null ? {} : { candidate = true }
  vpc_id   = local.streaming_vpc
  name     = "${local.streaming_prefix}-sg-msk"
  tags     = { Name = "${local.streaming_prefix}-sg-msk", service = "sg" }
}

resource "aws_security_group" "streaming_client" {
  for_each = local.streaming_clients
  vpc_id   = local.streaming_vpc
  name     = "${local.streaming_prefix}-sg-msk-${each.key}"
  tags     = { Name = "${local.streaming_prefix}-sg-msk-${each.key}", service = "sg" }
}

resource "aws_vpc_security_group_ingress_rule" "streaming_broker_iam" {
  for_each                     = local.broker_sources
  security_group_id            = aws_security_group.streaming_broker["candidate"].id
  referenced_security_group_id = each.value
  ip_protocol                  = "tcp"
  from_port                    = 9098
  to_port                      = 9098
  tags                         = { Name = "${local.streaming_prefix}-sg-msk-in-${each.key}", service = "sg" }
}

resource "aws_vpc_security_group_egress_rule" "streaming_client_iam" {
  for_each                     = aws_security_group.streaming_client
  security_group_id            = each.value.id
  referenced_security_group_id = aws_security_group.streaming_broker["candidate"].id
  ip_protocol                  = "tcp"
  from_port                    = 9098
  to_port                      = 9098
  tags                         = { Name = "${local.streaming_prefix}-sg-${each.key}-out-msk", service = "sg" }
}

output "streaming_boundary_reference_candidate" {
  value = var.streaming_design == null ? null : {
    schema_version                     = 1
    status                             = "BLOCKED"
    scope                              = var.scope
    vpc_id                             = local.streaming_vpc
    broker_security_group_id           = aws_security_group.streaming_broker["candidate"].id
    application_client                 = var.streaming_design.application_client
    application_node_security_group_id = local.application_sg
    client_security_group_ids          = { for k, sg in aws_security_group.streaming_client : k => sg.id }
    broker_subnet_ids                  = local.broker_ids
    activation_permitted               = false
  }
}

locals {
  streaming_prepared_configuration = var.streaming_design == null && var.streaming_schema_design == null ? null : {
    schema_registry = local.schema_valid ? {
      registry_name = var.streaming_schema_design.registry_name
      schemas       = local.schema_manifest.schemas
    } : null

    msk_cluster = var.streaming_design == null ? null : {
      name               = var.streaming_design.name
      kafka_version      = var.streaming_design.kafka_version
      broker_count       = var.streaming_design.broker_count
      instance_type      = var.streaming_design.instance_type
      subnet_ids         = local.broker_ids
      security_group_ids = [aws_security_group.streaming_broker["candidate"].id]
      key_arn            = local.broker_key
      firehose_private   = local.firehose_plan != null
      log_key_arn        = local.streaming_log_key
    }

    msk_connect = local.connect_plan == null || !local.connect_artifact_valid ? null : {
      name                     = local.connect_plan.name
      mcu_count                = local.connect_plan.mcu_count
      worker_count             = local.connect_plan.worker_count
      approved_connect_version = local.connect_plan.approved_connect_version
      connector_configuration  = local.connect_plan.connector_configuration
      artifact_bucket_arn      = local.connect_manifest.bucket_arn
      artifact_key             = local.connect_manifest.key
      artifact_version         = local.connect_manifest.version_id
      execution_role_arn       = try(var.streaming_identity_ref.roles[local.connect_plan.role_key], null)
      subnets                  = local.client_subnets
      security_groups          = [aws_security_group.streaming_client["connect"].id]
      log_key_arn              = local.streaming_log_key
    }

    flink_application = local.flink_plan == null || !local.flink_route_review_valid ? null : {
      name                = local.flink_plan.name
      runtime             = local.flink_plan.runtime
      role_arn            = try(var.streaming_identity_ref.roles[local.flink_plan.role_key], null)
      artifact_bucket_arn = local.flink_manifest.bucket_arn
      artifact_key        = local.flink_manifest.key
      artifact_version    = local.flink_manifest.version_id
      subnet_ids          = local.client_subnets
      security_group_ids  = [aws_security_group.streaming_client["flink"].id]
      topics              = local.flink_plan.topic_names
      sink_bucket_arn     = try(var.streaming_storage_reference.buckets[local.flink_plan.sink_purpose].bucket_arn, null)
      sink_prefix         = local.flink_plan.sink_prefix
      key_arn             = local.broker_key
      log_key_arn         = local.streaming_log_key
    }

    firehose_stream = local.firehose_plan == null ? null : {
      name            = local.firehose_plan.name
      bucket_arn      = try(var.streaming_storage_reference.buckets[local.firehose_plan.sink_purpose].bucket_arn, null)
      role_arn        = try(var.streaming_identity_ref.roles[local.firehose_plan.destination_role_key], null)
      source_role_arn = try(var.streaming_identity_ref.roles[local.firehose_plan.source_role_key], null)
      key_arn         = local.streaming_data_key
      topic_name      = local.firehose_plan.topic_name
      prefix          = local.firehose_plan.sink_prefix
      error_prefix    = local.firehose_plan.error_prefix
      log_key_arn     = local.streaming_log_key
    }
  }
}
