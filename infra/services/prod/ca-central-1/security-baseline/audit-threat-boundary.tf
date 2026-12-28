# Configured producer metadata only. B10 independently confirms policy and lineage.
locals {
  at_prefix        = "${var.scope.project}-${var.scope.environment}"
  at_trail_arn     = "arn:aws:cloudtrail:${var.scope.region}:${var.scope.account_id}:trail/${local.at_prefix}-audit-trail"
  at_config_source = "arn:aws:config:${var.scope.region}:${var.scope.account_id}:*"
  at_audit         = try(var.audit_storage_reference.audit, null)
  at_logs          = try(var.audit_key_reference.logs, null)
  at_app_data      = try(var.security_storage_reference.buckets["app-data"], null)
  # AWS Config cannot deliver to a bucket with an Object Lock default retention, so it has its own bucket.
  at_config_bucket = try(var.audit_storage_reference.config_delivery, null)
}

variable "audit_storage_reference" {
  type = object({
    schema_version       = number
    status               = string
    scope                = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    activation_permitted = bool
    audit = object({
      bucket_name                   = string
      bucket_arn                    = string
      encryption                    = string
      kms_key_arn                   = string
      object_lock                   = object({ mode = string, days = number })
      s3_key_prefix                 = string
      config_destination_compatible = bool
      trail_arns                    = list(string)
      config_source_arns            = list(string)
    })
    config_delivery = optional(object({
      bucket_name = string
      bucket_arn  = string
      kms_key_arn = string
      object_lock = optional(object({ mode = string, days = number }))
    }))
  })
  default = null

  validation {
    condition = var.audit_storage_reference == null ? true : try(
      var.audit_storage_reference.schema_version == 1 && var.audit_storage_reference.status == "BLOCKED" &&
      var.audit_storage_reference.scope == var.scope && var.audit_storage_reference.activation_permitted == false &&
      (var.audit_storage_reference.audit == null ? true : (
        can(regex("^[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$", var.audit_storage_reference.audit.bucket_name)) && !strcontains(var.audit_storage_reference.audit.bucket_name, "..") && !can(regex("^[0-9]+([.][0-9]+){3}$", var.audit_storage_reference.audit.bucket_name)) && var.audit_storage_reference.audit.bucket_arn == "arn:aws:s3:::${var.audit_storage_reference.audit.bucket_name}" &&
        var.audit_storage_reference.audit.encryption == "kms" && var.audit_storage_reference.audit.s3_key_prefix == "" &&
        var.audit_storage_reference.audit.config_destination_compatible == (var.audit_storage_reference.audit.object_lock == null) &&
        (var.audit_storage_reference.audit.object_lock == null ? true : (
          contains(["GOVERNANCE", "COMPLIANCE"], var.audit_storage_reference.audit.object_lock.mode) &&
          var.audit_storage_reference.audit.object_lock.days > 0 && floor(var.audit_storage_reference.audit.object_lock.days) == var.audit_storage_reference.audit.object_lock.days
        )) &&
        can(regex("^arn:aws:kms:${var.scope.region}:${var.scope.account_id}:key/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.audit_storage_reference.audit.kms_key_arn)) &&
        var.audit_storage_reference.audit.trail_arns == sort(distinct(var.audit_storage_reference.audit.trail_arns)) &&
        var.audit_storage_reference.audit.config_source_arns == sort(distinct(var.audit_storage_reference.audit.config_source_arns)) &&
        alltrue([for arn in var.audit_storage_reference.audit.trail_arns :
          can(regex("^arn:aws:cloudtrail:${var.scope.region}:${var.scope.account_id}:trail/[A-Za-z0-9][A-Za-z0-9._-]{1,126}[A-Za-z0-9]$", arn)) &&
          !can(regex("[._-][._-]", split("/", arn)[1])) &&
          !can(regex("^[0-9]+([.][0-9]+){3}$", split("/", arn)[1]))
        ]) &&
        alltrue([for arn in var.audit_storage_reference.audit.config_source_arns : arn == local.at_config_source])
        )) && (var.audit_storage_reference.config_delivery == null ? true : (
        var.audit_storage_reference.config_delivery.bucket_name == "${local.at_prefix}-s3-config-delivery" &&
        var.audit_storage_reference.config_delivery.bucket_arn == "arn:aws:s3:::${local.at_prefix}-s3-config-delivery" &&
        var.audit_storage_reference.audit != null && length(var.audit_storage_reference.audit.config_source_arns) == 0 &&
        var.audit_storage_reference.config_delivery.kms_key_arn == var.audit_storage_reference.audit.kms_key_arn
    )), false)
    error_message = "Require a scoped blocked audit projection with exact delivery metadata and sorted unique source ARNs."
  }
}

variable "audit_key_reference" {
  type = object({
    schema_version       = number
    status               = string
    scope                = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    activation_permitted = bool
    logs = object({
      key_arn            = string
      alias_name         = string
      trail_arns         = list(string)
      config_source_arns = list(string)
    })
  })
  default = null

  validation {
    condition = var.audit_key_reference == null ? true : try(
      var.audit_key_reference.schema_version == 1 && var.audit_key_reference.status == "BLOCKED" &&
      var.audit_key_reference.scope == var.scope && var.audit_key_reference.activation_permitted == false &&
      (var.audit_key_reference.logs == null ? true : (
        var.audit_key_reference.logs.alias_name == "alias/${local.at_prefix}-kms-logs" &&
        can(regex("^arn:aws:kms:${var.scope.region}:${var.scope.account_id}:key/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.audit_key_reference.logs.key_arn)) &&
        var.audit_key_reference.logs.trail_arns == sort(distinct(var.audit_key_reference.logs.trail_arns)) &&
        var.audit_key_reference.logs.config_source_arns == sort(distinct(var.audit_key_reference.logs.config_source_arns)) &&
        alltrue([for arn in var.audit_key_reference.logs.trail_arns :
          can(regex("^arn:aws:cloudtrail:${var.scope.region}:${var.scope.account_id}:trail/[A-Za-z0-9][A-Za-z0-9._-]{1,126}[A-Za-z0-9]$", arn)) &&
          !can(regex("[._-][._-]", split("/", arn)[1])) &&
          !can(regex("^[0-9]+([.][0-9]+){3}$", split("/", arn)[1]))
        ]) &&
        alltrue([for arn in var.audit_key_reference.logs.config_source_arns : arn == local.at_config_source])
    )), false)
    error_message = "Require a scoped blocked logs projection with exact delivery metadata and sorted unique source ARNs."
  }
}

variable "security_identity_reference" {
  type    = object({ roles = map(string), permission_boundary_arn = string })
  default = null

  validation {
    condition = var.security_identity_reference == null ? true : try(
      length(var.security_identity_reference.roles) > 0 &&
      can(regex("^arn:aws:iam::${var.scope.account_id}:policy/([A-Za-z0-9+=,.@_-]+/)*[A-Za-z0-9+=,.@_-]{1,128}$", var.security_identity_reference.permission_boundary_arn)) &&
      alltrue([for key, arn in var.security_identity_reference.roles :
        can(regex("^[a-z][a-z0-9_]{1,40}$", key)) &&
        can(regex("^arn:aws:iam::${var.scope.account_id}:role/([A-Za-z0-9+=,.@_-]+/)*[A-Za-z0-9+=,.@_-]{1,64}$", arn))
    ]), false)
    error_message = "Supply named in-account IAM roles and an exact permissions boundary policy ARN."
  }
}

variable "security_storage_reference" {
  type = object({
    schema_version        = number
    status                = string
    scope                 = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    buckets               = map(object({ bucket_name = string, bucket_arn = string }))
    kms_domain_by_purpose = map(string)
  })
  default = null

  validation {
    condition = var.security_storage_reference == null ? true : try(
      var.security_storage_reference.schema_version == 1 && var.security_storage_reference.status == "BLOCKED" &&
      var.security_storage_reference.scope == var.scope &&
      length(distinct([for b in var.security_storage_reference.buckets : b.bucket_arn])) == length(var.security_storage_reference.buckets) &&
      alltrue([for purpose, b in var.security_storage_reference.buckets :
        can(regex("^[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$", b.bucket_name)) && !strcontains(b.bucket_name, "..") && !can(regex("^[0-9]+([.][0-9]+){3}$", b.bucket_name)) && b.bucket_arn == "arn:aws:s3:::${b.bucket_name}" &&
        (purpose == "app-data" ? var.security_storage_reference.kms_domain_by_purpose[purpose] == "data" : true)
    ]), false)
    error_message = "Require unique scoped bucket identities and data-domain encryption for app-data."
  }
}

locals {
  at_threat_keys   = toset(["securityhub_cspm", "securityhub_unified", "guardduty", "inspector", "access_analyzer", "macie"])
  at_keys          = setunion(local.at_threat_keys, toset(["cloudtrail", "config", "security_lake"]))
  at_modes         = var.audit_threat_design == null ? tomap({}) : try(tomap({ for k, v in var.operator_inputs.service_modes : k => v }), tomap({}))
  at_threat_modes  = { for k, v in local.at_modes : k => v if contains(local.at_threat_keys, k) }
  at_create_threat = contains(values(local.at_threat_modes), "create")
  at_create_trail  = try(local.at_modes.cloudtrail == "create", false)
  at_create_config = try(local.at_modes.config == "create", false)
  at_detection     = try(var.audit_threat_design.detection, null)
  at_scan          = try(local.at_detection.macie_scan, null)
  at_config        = try(var.audit_threat_design.config, null)
  at_trail         = try(var.audit_threat_design.cloudtrail, null)
  at_recorder_role = try(var.security_identity_reference.roles[local.at_config.recorder_role_key], null)
  at_locked        = try(local.at_config_bucket.object_lock != null, false)
}

variable "audit_threat_design" {
  type = object({
    cloudtrail = optional(object({ name = string, insights = optional(bool, true) }))
    config     = optional(object({ name = string, recorder_role_key = string, include_global_resource_types = bool }))
    # One writer per account and Region: no organization setup and no other State creates these services.
    account_ownership = optional(object({ sole_owner = bool, decision_id = string }))
    detection = optional(object({
      analyzer_name            = optional(string)
      approved_standard_arns   = optional(set(string), [])
      guardduty_eks_audit_logs = optional(bool)
      macie_scan               = optional(object({ name = string, sampling_percentage = number }))
    }))
    existing = optional(map(object({ reference = string, evidence_sha256 = string })), {})
  })
  default = null

  validation {
    condition     = var.audit_threat_design == null
    error_message = "M2a draft only. audit_threat_design must remain null pending authorization."
  }

  validation {
    condition = var.audit_threat_design == null || !contains(try(values(var.operator_inputs.service_modes), []), "create") ? true : try(
      var.audit_threat_design.account_ownership.sole_owner && can(regex("^OD-[A-Z0-9-]{3,60}$", var.audit_threat_design.account_ownership.decision_id)), false
    )
    error_message = "Creating an account service needs one agreed owner in this account and Region and the Owner decision that accepts its cost."
  }

  validation {
    condition = try(alltrue([
      for at_config in [try(var.audit_threat_design.config, null)] : alltrue([
        for at_modes in [var.audit_threat_design == null ? tomap({}) : try(tomap({ for k, v in var.operator_inputs.service_modes : k => v }), tomap({}))] : alltrue([
          for at_create_config in [try(at_modes.config == "create", false)] : alltrue([
            for at_threat_modes in [{ for k, v in at_modes : k => v if contains(local.at_threat_keys, k) }] : alltrue([
              for at_create_threat in [contains(values(at_threat_modes), "create")] : alltrue([
                for at_create_trail in [try(at_modes.cloudtrail == "create", false)] : alltrue([
                  for at_detection in [try(var.audit_threat_design.detection, null)] : alltrue([
                    for at_trail in [try(var.audit_threat_design.cloudtrail, null)] : (
                      var.audit_threat_design == null ? true : try(
                        var.configuration == null &&
                        toset(keys(at_modes)) == local.at_keys &&
                        alltrue([for mode in at_modes : contains(["create", "existing", "disabled"], mode)]) &&
                        (at_trail != null) == at_create_trail &&
                        (at_config != null) == at_create_config &&
                        (at_detection != null) == at_create_threat &&
                        (at_modes.securityhub_cspm != "create" || contains(["create", "existing"], at_modes.config)) &&
                        join(",", keys(var.audit_threat_design.existing)) == join(",", sort([for k, mode in at_modes : k if mode == "existing"])) &&
                        alltrue([for record in var.audit_threat_design.existing :
                          length(record.reference) <= 1024 && can(regex("^[!-~]+$", record.reference)) &&
                          can(regex("^[0-9a-f]{64}$", record.evidence_sha256))
                      ]), false)
                    )
                  ])
                ])
              ])
            ])
          ])
        ])
      ])
    ]), false)
    error_message = "Require exactly nine explicit service modes, matching create inputs, independent evidence for each existing service and Config for CSPM."
  }

  validation {
    condition = try(alltrue([
      for at_config in [try(var.audit_threat_design.config, null)] : alltrue([
        for at_modes in [var.audit_threat_design == null ? tomap({}) : try(tomap({ for k, v in var.operator_inputs.service_modes : k => v }), tomap({}))] : alltrue([
          for at_create_config in [try(at_modes.config == "create", false)] : alltrue([
            for at_create_trail in [try(at_modes.cloudtrail == "create", false)] : alltrue([
              for at_recorder_role in [try(var.security_identity_reference.roles[at_config.recorder_role_key], null)] : alltrue([
                for at_trail in [try(var.audit_threat_design.cloudtrail, null)] : (
                  var.audit_threat_design == null ? true : try(
                    (at_create_trail ? (
                      at_trail.name == "${local.at_prefix}-audit-trail" &&
                      can(regex("^[A-Za-z0-9][A-Za-z0-9._-]{1,126}[A-Za-z0-9]$", at_trail.name)) &&
                      local.at_audit.kms_key_arn == local.at_logs.key_arn &&
                      contains(local.at_audit.trail_arns, local.at_trail_arn) &&
                      contains(local.at_logs.trail_arns, local.at_trail_arn)
                    ) : true) &&
                    (at_create_config ? (
                      at_config.name == "${local.at_prefix}-config" &&
                      can(regex("^[a-z0-9-]{1,256}$", at_config.name)) &&
                      at_config.include_global_resource_types != null &&
                      local.at_config_bucket.object_lock == null &&
                      local.at_config_bucket.kms_key_arn == local.at_logs.key_arn &&
                      contains(local.at_logs.config_source_arns, local.at_config_source) &&
                      can(regex("^arn:aws:iam::${var.scope.account_id}:role/([A-Za-z0-9+=,.@_-]+/)*[A-Za-z0-9+=,.@_-]{1,64}$", at_recorder_role)) &&
                      (!strcontains(at_recorder_role, ":role/aws-service-role/") || at_recorder_role == "arn:aws:iam::${var.scope.account_id}:role/aws-service-role/config.amazonaws.com/AWSServiceRoleForConfig") &&
                      !strcontains(lower(at_recorder_role), "cloudtrail")
                  ) : true), false)
                )
              ])
            ])
          ])
        ])
      ])
    ]), false)
    error_message = "Require exact names, matching storage and logs key sources, an explicit Config role and separately authorized delivery destination."
  }

  validation {
    condition = try(alltrue([
      for at_modes in [var.audit_threat_design == null ? tomap({}) : try(tomap({ for k, v in var.operator_inputs.service_modes : k => v }), tomap({}))] : alltrue([
        for at_create_config in [try(at_modes.config == "create", false)] : (var.audit_threat_design == null ? true : !(at_create_config && local.at_locked))
      ])
    ]), false)
    error_message = "CONFIG_DESTINATION_OBJECT_LOCK_DEFAULT_RETENTION_UNSUPPORTED"
  }

  validation {
    condition = try(alltrue([
      for at_detection in [try(var.audit_threat_design.detection, null)] : alltrue([
        for at_modes in [var.audit_threat_design == null ? tomap({}) : try(tomap({ for k, v in var.operator_inputs.service_modes : k => v }), tomap({}))] : alltrue([
          for at_scan in [try(at_detection.macie_scan, null)] : (
            var.audit_threat_design == null ? true : try(
              at_detection == null ? true : (
                (at_modes.access_analyzer == "create" ? (at_detection.analyzer_name == "${var.scope.project}-${var.scope.environment}-access-analyzer" && can(regex("^[A-Za-z0-9_-]{1,248}$", at_detection.analyzer_name))) : at_detection.analyzer_name == null) &&
                (at_modes.securityhub_cspm == "create" ? (length(at_detection.approved_standard_arns) >= 1 && length(at_detection.approved_standard_arns) <= 32 && alltrue([for arn in at_detection.approved_standard_arns : can(regex("^arn:aws:securityhub:(${var.scope.region}::standards|::ruleset)/[a-zA-Z0-9][a-zA-Z0-9_-]{0,127}/v/[0-9]+([.][0-9]+){1,3}$", arn))])) : length(at_detection.approved_standard_arns) == 0) &&
                ((at_modes.guardduty == "create") == (at_detection.guardduty_eks_audit_logs != null)) &&
                (at_detection.macie_scan == null ? true : (at_modes.macie == "create" && at_detection.macie_scan.name == "${var.scope.project}-${var.scope.environment}-macie-app-data" && can(regex("^[a-z0-9-]{1,100}$", at_detection.macie_scan.name)) && at_detection.macie_scan.sampling_percentage >= 1 && at_detection.macie_scan.sampling_percentage <= 100 && floor(at_detection.macie_scan.sampling_percentage) == at_detection.macie_scan.sampling_percentage)) &&
                (at_scan == null ? true : (
                  local.at_app_data != null && var.security_storage_reference.kms_domain_by_purpose["app-data"] == "data" &&
                  local.at_app_data.bucket_arn != try(local.at_audit.bucket_arn, null)
                ))
            ), false)
          )
        ])
      ])
    ]), false)
    error_message = "Match analyzer, CSPM standards and GuardDuty EKS choices to create modes. Optional Macie discovery requires scoped app-data and explicit sampling."
  }
}

locals {
  at_audit_prepared = !local.at_create_trail && !local.at_create_config ? null : {
    cloudtrail = local.at_create_trail ? {
      name               = try(local.at_trail.name, null)
      bucket_name        = try(local.at_audit.bucket_name, null)
      bucket_arn         = try(local.at_audit.bucket_arn, null)
      key_arn            = try(local.at_logs.key_arn, null)
      expected_trail_arn = local.at_trail_arn
      log_group_arn      = try(module.audit_log_delivery["this"].trail_destination.log_group_arn, null)
      logs_role_arn      = try(module.audit_log_delivery["this"].trail_destination.role_arn, null)
      insights           = try(local.at_trail.insights, true)
    } : null
    config = local.at_create_config ? {
      name                          = try(local.at_config.name, null)
      bucket_name                   = try(local.at_config_bucket.bucket_name, null)
      bucket_arn                    = try(local.at_config_bucket.bucket_arn, null)
      key_arn                       = try(local.at_logs.key_arn, null)
      recorder_role_arn             = local.at_recorder_role
      include_global_resource_types = try(local.at_config.include_global_resource_types, null)
      source_arn                    = local.at_config_source
      object_lock_default_retention = local.at_config_bucket == null ? null : local.at_locked
    } : null
  }

  at_detection_prepared = !local.at_create_threat ? null : {
    service_modes            = local.at_threat_modes
    analyzer_name            = try(local.at_detection.analyzer_name, null)
    approved_standard_arns   = try(local.at_detection.approved_standard_arns, null)
    guardduty_eks_audit_logs = try(local.at_detection.guardduty_eks_audit_logs, null)
    macie_scan = local.at_scan == null ? null : {
      name                = local.at_scan.name
      sampling_percentage = local.at_scan.sampling_percentage
      bucket_name         = try(local.at_app_data.bucket_name, null)
      bucket_arn          = try(local.at_app_data.bucket_arn, null)
    }
  }

  at_prepared = local.at_audit_prepared == null && local.at_detection_prepared == null ? null : {
    audit_logging    = local.at_audit_prepared
    threat_detection = local.at_detection_prepared
  }
}

output "audit_threat_reference_candidate" {
  description = "Offline source projection only. Matching metadata grants no operational authority."
  value = {
    schema_version       = 1
    status               = "BLOCKED"
    scope                = var.scope
    activation_permitted = false
    modes                = local.at_modes
    existing             = try(var.audit_threat_design.existing, {})
    resources            = module.composition.audit_threat_resources_candidate
    blockers = sort(distinct(concat(
      [
        "Q3_ACTIVATION_PENDING",
        "B09_EFFECTIVE_SERVICE_MODES_PENDING",
        "B10_TRUSTED_HANDOFF_PENDING",
        "AUDIT_POLICY_READBACK_PENDING",
        "NATIVE_FINDINGS_INTEGRATION_UNVERIFIED"
      ],
      local.at_locked ? ["CONFIG_DESTINATION_OBJECT_LOCK_DEFAULT_RETENTION_UNSUPPORTED"] : [],
      local.at_create_config ? ["CONFIG_RECORDER_ROLE_PERMISSION_PENDING"] : [],
      local.at_scan == null ? [] : ["MACIE_SCAN_OWNER_COST_APPROVAL_PENDING"],
      try(contains(["create", "existing"], local.at_modes.security_lake), false) ? ["SECURITY_LAKE_ORG_TRAIL_EVIDENCE_PENDING"] : [],
      local.at_audit_prepared == null ? [] : ["CMK_MODE_SELECTION_PENDING"]
    )))
  }
}

# Output-only metadata. Neither configured destinations nor subscriber status
# demonstrate delivery, logging, organization membership or permission to read.
locals {
  at_output_trail       = module.composition.audit_threat_resources_candidate.audit_logging.cloudtrail
  at_output_lake        = module.composition.candidate_resources.security_lake
  at_output_subscribers = local.at_output_lake.subscriber_candidate
  at_output_subscriber  = length(local.at_output_subscribers) == 0 ? null : local.at_output_subscribers["candidate"]
  at_output_lake_config = var.configuration == null ? null : var.configuration.security_lake
}

output "audit_service_reference_candidate" {
  description = "Account trail identity only. The broad account prefix does not authorize complementary polling."
  value = {
    schema_version       = 1
    status               = "BLOCKED"
    activation_permitted = false
    scope                = var.scope
    trail = local.at_output_trail == null ? null : {
      trail_arn                = local.at_output_trail.trail_arn
      trail_name               = local.at_output_trail.name
      trail_bucket_arn         = local.at_output_trail.bucket_arn
      trail_kms_key_arn        = local.at_output_trail.key_arn
      region                   = var.scope.region
      trail_prefix             = local.at_output_trail.is_organization_trail || !try(var.audit_storage_reference.audit.s3_key_prefix == "", false) ? null : "AWSLogs/${var.scope.account_id}/CloudTrail/"
      prefix_contract_required = local.at_output_trail.is_organization_trail || !try(var.audit_storage_reference.audit.s3_key_prefix == "", false)
      logging_enabled          = local.at_output_trail.logging_enabled
      is_organization_trail    = local.at_output_trail.is_organization_trail
    }
  }
}

output "security_lake_reference_candidate" {
  description = "Configured native sources and S3 subscriber metadata only. Independent readback remains required."
  precondition {
    condition = local.at_output_lake.data_lake_arn == null ? (
      length(local.at_output_lake.native_sources_candidate) == 0 && length(local.at_output_subscribers) == 0
    ) : (local.at_output_lake_config == null ? false : local.at_output_lake_config.mode == "create")
    error_message = "Security Lake output requires consistent lake and source identities."
  }
  precondition {
    condition = length(local.at_output_subscribers) == 0 ? true : (
      toset(keys(local.at_output_subscribers)) == toset(["candidate"]) &&
      (local.at_output_lake_config == null ? false : local.at_output_lake_config.subscriber != null)
    )
    error_message = "Only a single configured candidate subscriber may be projected."
  }
  value = {
    schema_version       = 1
    status               = "BLOCKED"
    activation_permitted = false
    scope                = var.scope
    lake = local.at_output_lake.data_lake_arn == null ? null : {
      data_lake_arn          = local.at_output_lake.data_lake_arn
      organization_trail_arn = local.at_output_lake_config.org_trail_arn
      native_sources         = local.at_output_lake.native_sources_candidate
      subscriber = local.at_output_subscriber == null ? null : {
        vendor             = local.at_output_subscriber.vendor
        data_lake_arn      = local.at_output_subscriber.data_lake_arn
        subscriber_id      = local.at_output_subscriber.subscriber_id
        subscriber_arn     = local.at_output_subscriber.subscriber_arn
        role_arn           = local.at_output_subscriber.role_arn
        s3_bucket_arn      = local.at_output_subscriber.s3_bucket_arn
        source_names       = local.at_output_subscriber.source_names
        source_version     = local.at_output_subscriber.source_version
        notification_mode  = local.at_output_subscriber.notification_mode
        subscriber_status  = local.at_output_subscriber.subscriber_status
        access_type        = "S3"
        reader_account_id  = local.at_output_lake_config.subscriber.subscriber_account_id
        external_id_sha256 = sha256(local.at_output_lake_config.subscriber.external_id)
        notification_endpoint = {
          sqs_arn = local.at_output_subscriber.notification_endpoint.sqs_arn
          sqs_url = local.at_output_subscriber.notification_endpoint.sqs_url
        }
      }
    }
  }
}
