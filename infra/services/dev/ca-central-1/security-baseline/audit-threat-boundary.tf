# Configured producer metadata only. B10 independently confirms policy and lineage.
locals {
  at_prefix        = "${var.scope.project}-${var.scope.environment}"
  at_trail_arn     = "arn:aws:cloudtrail:${var.scope.region}:${var.scope.account_id}:trail/${local.at_prefix}-audit-trail"
  at_config_source = "arn:aws:config:${var.scope.region}:${var.scope.account_id}:*"
  at_audit         = try(var.audit_storage_reference.audit, null)
  at_logs          = try(var.audit_key_reference.logs, null)
  at_app_data      = try(var.security_storage_reference.buckets["app-data"], null)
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
      trail_arns         = list(string)
      config_source_arns = list(string)
    })
  })
  default = null

  validation {
    condition = var.audit_storage_reference == null ? true : try(
      var.audit_storage_reference.schema_version == 1 && var.audit_storage_reference.status == "BLOCKED" &&
      var.audit_storage_reference.scope == var.scope && var.audit_storage_reference.activation_permitted == false &&
      (var.audit_storage_reference.audit == null ? true : (
        can(regex("^[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$", var.audit_storage_reference.audit.bucket_name)) && !strcontains(var.audit_storage_reference.audit.bucket_name,"..") && !can(regex("^[0-9]+([.][0-9]+){3}$", var.audit_storage_reference.audit.bucket_name)) && var.audit_storage_reference.audit.bucket_arn == "arn:aws:s3:::${var.audit_storage_reference.audit.bucket_name}" &&
        var.audit_storage_reference.audit.encryption == "kms" && var.audit_storage_reference.audit.s3_key_prefix == "" &&
        var.audit_storage_reference.audit.config_destination_compatible == (var.audit_storage_reference.audit.object_lock == null) &&
        (var.audit_storage_reference.audit.object_lock == null ? true : (
          contains(["GOVERNANCE","COMPLIANCE"], var.audit_storage_reference.audit.object_lock.mode) &&
          var.audit_storage_reference.audit.object_lock.days > 0 && floor(var.audit_storage_reference.audit.object_lock.days) == var.audit_storage_reference.audit.object_lock.days
        )) &&
        can(regex("^arn:aws:kms:${var.scope.region}:${var.scope.account_id}:key/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.audit_storage_reference.audit.kms_key_arn)) &&
        var.audit_storage_reference.audit.trail_arns == sort(distinct(var.audit_storage_reference.audit.trail_arns)) &&
        var.audit_storage_reference.audit.config_source_arns == sort(distinct(var.audit_storage_reference.audit.config_source_arns)) &&
        alltrue([for arn in var.audit_storage_reference.audit.trail_arns :
          can(regex("^arn:aws:cloudtrail:${var.scope.region}:${var.scope.account_id}:trail/[A-Za-z0-9][A-Za-z0-9._-]{1,126}[A-Za-z0-9]$", arn)) &&
          !can(regex("[._-][._-]",split("/",arn)[1])) &&
          !can(regex("^[0-9]+([.][0-9]+){3}$",split("/",arn)[1]))
        ]) &&
        alltrue([for arn in var.audit_storage_reference.audit.config_source_arns : arn == local.at_config_source])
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
      key_arn    = string
      alias_name = string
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
          !can(regex("[._-][._-]",split("/",arn)[1])) &&
          !can(regex("^[0-9]+([.][0-9]+){3}$",split("/",arn)[1]))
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
        can(regex("^[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$", b.bucket_name)) && !strcontains(b.bucket_name,"..") && !can(regex("^[0-9]+([.][0-9]+){3}$", b.bucket_name)) && b.bucket_arn == "arn:aws:s3:::${b.bucket_name}" &&
        (purpose == "app-data" ? var.security_storage_reference.kms_domain_by_purpose[purpose] == "data" : true)
      ]), false)
    error_message = "Require unique scoped bucket identities and data-domain encryption for app-data."
  }
}

locals {
  at_threat_keys = toset(["securityhub_cspm","securityhub_unified","guardduty","inspector","access_analyzer","macie"])
  at_keys        = setunion(local.at_threat_keys, toset(["cloudtrail", "config", "security_lake"]))
  at_modes       = var.audit_threat_design == null ? tomap({}) : try(tomap({ for k,v in var.operator_inputs.service_modes : k => v }), tomap({}))
  at_threat_modes = { for k,v in local.at_modes : k => v if contains(local.at_threat_keys,k) }
  at_create_threat = contains(values(local.at_threat_modes), "create")
  at_create_trail  = try(local.at_modes.cloudtrail == "create", false)
  at_create_config = try(local.at_modes.config == "create", false)
  at_detection     = try(var.audit_threat_design.detection, null)
  at_scan          = try(local.at_detection.macie_scan, null)
  at_config        = try(var.audit_threat_design.config, null)
  at_trail         = try(var.audit_threat_design.cloudtrail, null)
  at_recorder_role = try(var.security_identity_reference.roles[local.at_config.recorder_role_key], null)
  at_locked        = try(local.at_audit.object_lock != null || local.at_audit.config_destination_compatible == false, false)
}

variable "audit_threat_design" {
  type = object({
    cloudtrail = optional(object({name=string}))
    config = optional(object({name=string,recorder_role_key=string,include_global_resource_types=bool}))
    detection = optional(object({
      analyzer_name=optional(string)
      approved_standard_arns=optional(set(string),[])
      guardduty_eks_audit_logs=optional(bool)
      macie_scan=optional(object({name=string,sampling_percentage=number}))
    }))
    existing = optional(map(object({reference=string,evidence_sha256=string})),{})
  })
  default = null

  validation {
    condition     = var.audit_threat_design == null
    error_message = "M2a draft only. audit_threat_design must remain null pending authorization."
  }

  validation {
    condition = var.audit_threat_design == null ? true : try(
      var.configuration == null &&
      toset(keys(local.at_modes)) == local.at_keys &&
      alltrue([for mode in local.at_modes : contains(["create","existing","disabled"], mode)]) &&
      (local.at_trail != null) == local.at_create_trail &&
      (local.at_config != null) == local.at_create_config &&
      (local.at_detection != null) == local.at_create_threat &&
      (local.at_modes.securityhub_cspm != "create" || contains(["create","existing"],local.at_modes.config)) &&
      toset(keys(var.audit_threat_design.existing)) == toset([for k,mode in local.at_modes : k if mode == "existing"]) &&
      alltrue([for record in var.audit_threat_design.existing :
        length(record.reference) <= 1024 && can(regex("^[!-~]+$",record.reference)) &&
        can(regex("^[0-9a-f]{64}$",record.evidence_sha256))
      ]), false)
    error_message = "Require exactly nine explicit service modes, matching create inputs, independent evidence for each existing service and Config for CSPM."
  }

  validation {
    condition = var.audit_threat_design == null ? true : try(
      (local.at_create_trail ? (
        local.at_trail.name == "${local.at_prefix}-audit-trail" &&
        can(regex("^[A-Za-z0-9][A-Za-z0-9._-]{1,126}[A-Za-z0-9]$",local.at_trail.name)) &&
        local.at_audit.kms_key_arn == local.at_logs.key_arn &&
        contains(local.at_audit.trail_arns,local.at_trail_arn) &&
        contains(local.at_logs.trail_arns,local.at_trail_arn)
      ) : true) &&
      (local.at_create_config ? (
        var.scope.environment == "dev" && local.at_config.name == "${local.at_prefix}-config" &&
        can(regex("^[a-z0-9-]{1,256}$",local.at_config.name)) &&
        local.at_config.include_global_resource_types != null &&
        local.at_audit.object_lock == null && local.at_audit.config_destination_compatible == true &&
        local.at_audit.kms_key_arn == local.at_logs.key_arn &&
        contains(local.at_audit.config_source_arns,local.at_config_source) &&
        contains(local.at_logs.config_source_arns,local.at_config_source) &&
        can(regex("^arn:aws:iam::${var.scope.account_id}:role/([A-Za-z0-9+=,.@_-]+/)*[A-Za-z0-9+=,.@_-]{1,64}$", local.at_recorder_role)) &&
        (!strcontains(local.at_recorder_role,":role/aws-service-role/") || local.at_recorder_role == "arn:aws:iam::${var.scope.account_id}:role/aws-service-role/config.amazonaws.com/AWSServiceRoleForConfig") &&
        !strcontains(lower(local.at_recorder_role),"cloudtrail")
      ) : true), false)
    error_message = "Require exact names, matching storage and logs key sources, an explicit Config role and compatible DEV delivery destination."
  }

  validation {
    condition     = var.audit_threat_design == null ? true : !(local.at_create_config && local.at_locked)
    error_message = "CONFIG_DESTINATION_OBJECT_LOCK_DEFAULT_RETENTION_UNSUPPORTED"
  }

  validation {
    condition = var.audit_threat_design == null ? true : try(
      local.at_detection == null ? true : (
        (local.at_modes.access_analyzer == "create" ? (local.at_detection.analyzer_name == "${var.scope.project}-${var.scope.environment}-access-analyzer" && can(regex("^[A-Za-z0-9_-]{1,248}$",local.at_detection.analyzer_name))) : local.at_detection.analyzer_name == null) &&
        (local.at_modes.securityhub_cspm == "create" ? (length(local.at_detection.approved_standard_arns) >= 1 && length(local.at_detection.approved_standard_arns) <= 32 && alltrue([for arn in local.at_detection.approved_standard_arns : can(regex("^arn:aws:securityhub:(${var.scope.region}::standards|::ruleset)/[a-zA-Z0-9][a-zA-Z0-9_-]{0,127}/v/[0-9]+([.][0-9]+){1,3}$", arn))])) : length(local.at_detection.approved_standard_arns) == 0) &&
        ((local.at_modes.guardduty == "create") == (local.at_detection.guardduty_eks_audit_logs != null)) &&
        (local.at_detection.macie_scan == null ? true : (local.at_modes.macie == "create" && local.at_detection.macie_scan.name == "${var.scope.project}-${var.scope.environment}-macie-app-data" && can(regex("^[a-z0-9-]{1,100}$",local.at_detection.macie_scan.name)) && local.at_detection.macie_scan.sampling_percentage >= 1 && local.at_detection.macie_scan.sampling_percentage <= 100 && floor(local.at_detection.macie_scan.sampling_percentage) == local.at_detection.macie_scan.sampling_percentage)) &&
        (local.at_scan == null ? true : (
          local.at_app_data != null && var.security_storage_reference.kms_domain_by_purpose["app-data"] == "data" &&
          local.at_app_data.bucket_arn != try(local.at_audit.bucket_arn,null)
        ))
      ), false)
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
    } : null
    config = local.at_create_config ? {
      name                           = try(local.at_config.name, null)
      bucket_name                    = try(local.at_audit.bucket_name, null)
      bucket_arn                     = try(local.at_audit.bucket_arn, null)
      key_arn                        = try(local.at_logs.key_arn, null)
      recorder_role_arn              = local.at_recorder_role
      include_global_resource_types  = try(local.at_config.include_global_resource_types, null)
      source_arn                     = local.at_config_source
      object_lock_default_retention  = try(local.at_audit.object_lock != null, null)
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
      try(contains(["create","existing"],local.at_modes.security_lake),false) ? ["SECURITY_LAKE_ORG_TRAIL_EVIDENCE_PENDING"] : [],
      local.at_audit_prepared == null ? [] : ["CMK_MODE_SELECTION_PENDING"]
    )))
  }
}
