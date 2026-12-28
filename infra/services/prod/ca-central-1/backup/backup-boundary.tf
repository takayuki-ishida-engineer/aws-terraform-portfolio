# Offline projections carry no activation or publication authority.
locals {
  backup_scope_valid = try(
    var.scope.partition == "aws" && var.scope.region == "ca-central-1" &&
    var.scope.environment == "prod" &&
    can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)) &&
    can(regex("^[0-9]{12}$", var.scope.account_id)) && var.scope.account_id != "000000000000", false
  )
  backup_region_account = "${var.scope.region}:${var.scope.account_id}"
  backup_key_pattern    = "^arn:aws:kms:${local.backup_region_account}:key/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
  backup_bucket_pattern = "^[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$"
  backup_keys           = try([for key in values(var.backup_key_reference.keys) : key.key_arn], [])
  backup_storage_arns   = try([for b in values(var.backup_storage_reference.buckets) : b.bucket_arn], [])
}

variable "backup_key_reference" {
  type    = object({ keys = map(object({ key_arn = string, alias_name = string })) })
  default = null

  validation {
    condition = var.backup_key_reference == null ? true : try(
      local.backup_scope_valid &&
      toset(keys(var.backup_key_reference.keys)) == toset(["logs", "data", "ops", "security", "backup", "eks-secrets"]) &&
      length(distinct([for key in values(var.backup_key_reference.keys) : key.key_arn])) == 6 &&
      alltrue([for domain, key in var.backup_key_reference.keys :
        can(regex(local.backup_key_pattern, key.key_arn)) &&
        key.alias_name == "alias/${local.backup_name_prefix}-kms-${domain}"
      ]), false
    )
    error_message = "Require complete scoped key metadata for independent backup review."
  }
}

variable "backup_storage_reference" {
  type = object({
    schema_version        = number, status = string
    scope                 = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    kms_domain_by_purpose = map(string)
    buckets               = map(object({ bucket_name = string, bucket_arn = string }))
  })
  default = null

  validation {
    condition = var.backup_storage_reference == null ? true : try(
      local.backup_scope_valid &&
      var.backup_storage_reference.scope == var.scope && var.backup_storage_reference.schema_version == 1 && var.backup_storage_reference.status == "BLOCKED" &&
      length(var.backup_storage_reference.buckets) > 0 && length(var.backup_storage_reference.buckets) <= 100 && length(var.backup_storage_reference.kms_domain_by_purpose) <= 100 &&
      length(distinct([for b in values(var.backup_storage_reference.buckets) : b.bucket_arn])) == length(var.backup_storage_reference.buckets) &&
      alltrue([for purpose, b in var.backup_storage_reference.buckets :
        can(regex("^[a-z][a-z0-9-]{0,62}$", purpose)) &&
        can(regex(local.backup_bucket_pattern, b.bucket_name)) && !strcontains(b.bucket_name, "..") &&
        !can(regex("^[0-9]+([.][0-9]+){3}$", b.bucket_name)) &&
        b.bucket_arn == "arn:aws:s3:::${b.bucket_name}" &&
        (contains(["app-data", "data-raw"], purpose) ? var.backup_storage_reference.kms_domain_by_purpose[purpose] == "data" : true)
      ]), false
    )
    error_message = "Require complete scoped storage metadata for independent backup review."
  }
}

variable "backup_database_reference" {
  type = object({
    schema_version       = number, status = string
    scope                = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    backup_target        = object({ resource_arn = string, backup_mode = string })
    activation_permitted = bool
  })
  default = null

  validation {
    condition = var.backup_database_reference == null ? true : try(
      local.backup_scope_valid &&
      var.backup_database_reference.scope == var.scope && var.backup_database_reference.schema_version == 1 && var.backup_database_reference.status == "BLOCKED" &&
      var.backup_database_reference.activation_permitted == false &&
      var.backup_database_reference.backup_target.backup_mode == "native" &&
      can(regex("^arn:aws:rds:${local.backup_region_account}:(db|cluster):[A-Za-z][A-Za-z0-9-]{0,62}$", var.backup_database_reference.backup_target.resource_arn)) &&
      !endswith(var.backup_database_reference.backup_target.resource_arn, "-") && !strcontains(var.backup_database_reference.backup_target.resource_arn, "--"), false
    )
    error_message = "Require complete scoped database metadata for independent backup review."
  }
}

variable "backup_warehouse_reference" {
  type = object({
    schema_version       = number, status = string
    scope                = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    warehouse_ref        = object({ namespace_arn = string, workgroup_arn = string, workgroup_name = string })
    activation_permitted = bool
  })
  default = null

  validation {
    condition = var.backup_warehouse_reference == null ? true : try(
      local.backup_scope_valid &&
      var.backup_warehouse_reference.scope == var.scope && var.backup_warehouse_reference.schema_version == 1 && var.backup_warehouse_reference.status == "BLOCKED" &&
      var.backup_warehouse_reference.activation_permitted == false &&
      can(regex("^arn:aws:redshift-serverless:${local.backup_region_account}:namespace/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.backup_warehouse_reference.warehouse_ref.namespace_arn)) &&
      can(regex("^arn:aws:redshift-serverless:${local.backup_region_account}:workgroup/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.backup_warehouse_reference.warehouse_ref.workgroup_arn)) &&
      can(regex("^[a-z0-9][a-z0-9-]{1,62}[a-z0-9]$", var.backup_warehouse_reference.warehouse_ref.workgroup_name)) &&
      !strcontains(var.backup_warehouse_reference.warehouse_ref.workgroup_name, "--"), false
    )
    error_message = "Require complete scoped warehouse metadata for independent backup review."
  }
}

variable "backup_backend_reference" {
  type    = object({ bucket_name = string, expected_bucket_owner = string, key = string, region = string, use_lockfile = bool })
  default = null

  validation {
    condition = var.backup_backend_reference == null ? true : try(
      local.backup_scope_valid &&
      var.backup_backend_reference.key == local.state_key_candidate &&
      var.backup_backend_reference.expected_bucket_owner == var.scope.account_id && var.backup_backend_reference.region == var.scope.region && var.backup_backend_reference.use_lockfile &&
      can(regex(local.backup_bucket_pattern, var.backup_backend_reference.bucket_name)) && !strcontains(var.backup_backend_reference.bucket_name, "..") &&
      !can(regex("^[0-9]+([.][0-9]+){3}$", var.backup_backend_reference.bucket_name)) &&
      !contains(local.backup_storage_arns, "arn:aws:s3:::${var.backup_backend_reference.bucket_name}"), false
    )
    error_message = "Require complete scoped backend metadata for independent backup review."
  }
}

variable "backup_explicit_resource_reference" {
  type = object({
    schema_version       = number, status = string
    scope                = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    resources            = map(object({ resource_arn = string, resource_type = string, source_key_arn = optional(string) }))
    activation_permitted = bool
  })
  default = null

  validation {
    condition = var.backup_explicit_resource_reference == null ? true : try(
      local.backup_scope_valid &&
      var.backup_explicit_resource_reference.scope == var.scope && var.backup_explicit_resource_reference.schema_version == 1 && var.backup_explicit_resource_reference.status == "BLOCKED" &&
      var.backup_explicit_resource_reference.activation_permitted == false &&
      length(var.backup_explicit_resource_reference.resources) > 0 && length(var.backup_explicit_resource_reference.resources) <= 100 &&
      length(distinct([for r in values(var.backup_explicit_resource_reference.resources) : r.resource_arn])) == length(var.backup_explicit_resource_reference.resources) &&
      alltrue([for k, r in var.backup_explicit_resource_reference.resources :
        can(regex("^[a-z][a-z0-9_-]{0,62}$", k)) &&
        can(regex({
          EBS      = "^arn:aws:ec2:${local.backup_region_account}:volume/vol-([0-9a-f]{8}|[0-9a-f]{17})$"
          DynamoDB = "^arn:aws:dynamodb:${local.backup_region_account}:table/[A-Za-z0-9_.-]{3,255}$"
          EC2      = "^arn:aws:ec2:${local.backup_region_account}:instance/i-([0-9a-f]{8}|[0-9a-f]{17})$"
        }[r.resource_type], r.resource_arn)) &&
        (r.source_key_arn == null ? true : contains(local.backup_keys, r.source_key_arn))
      ]), false
    )
    error_message = "Require complete scoped explicit resource metadata for independent backup review."
  }
}

variable "backup_restore_isolation_reference" {
  type = object({
    schema_version       = number, status = string
    scope                = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    activation_permitted = bool
    profiles = map(object({
      resource_type             = string
      db_subnet_group_name      = optional(string)
      isolated_vpc_id           = optional(string)
      security_group_ids        = optional(set(string), [])
      availability_zone         = optional(string)
      recovery_key_arn          = optional(string)
      isolation_evidence_sha256 = string
    }))
  })
  default = null

  validation {
    condition = var.backup_restore_isolation_reference == null ? true : try(
      local.backup_scope_valid &&
      var.backup_restore_isolation_reference.scope == var.scope && var.backup_restore_isolation_reference.schema_version == 1 && var.backup_restore_isolation_reference.status == "BLOCKED" &&
      var.backup_restore_isolation_reference.activation_permitted == false &&
      length(var.backup_restore_isolation_reference.profiles) > 0 && length(var.backup_restore_isolation_reference.profiles) <= 20 &&
      alltrue([for k, p in var.backup_restore_isolation_reference.profiles :
        can(regex("^[a-z][a-z0-9_]{0,62}$", k)) &&
        can(regex("^[a-f0-9]{64}$", p.isolation_evidence_sha256)) &&
        contains(local.backup_keys, p.recovery_key_arn) &&
        contains(["RDS", "Aurora", "DynamoDB", "S3", "EBS"], p.resource_type) &&
        (contains(["RDS", "Aurora"], p.resource_type) ? (
          can(regex("^vpc-([0-9a-f]{8}|[0-9a-f]{17})$", p.isolated_vpc_id)) &&
          can(regex("^[a-z][a-z0-9._-]{0,254}$", p.db_subnet_group_name)) &&
          p.db_subnet_group_name != "default" &&
          length(p.security_group_ids) > 0 && length(p.security_group_ids) <= 20 &&
          alltrue([for sg in p.security_group_ids : can(regex("^sg-([0-9a-f]{8}|[0-9a-f]{17})$", sg))])
        ) : p.isolated_vpc_id == null && p.db_subnet_group_name == null && length(p.security_group_ids) == 0) &&
        (p.resource_type == "EBS" ? can(regex("^${var.scope.region}[a-z]$", p.availability_zone)) : p.availability_zone == null) &&
        (p.resource_type == "S3" ? p.recovery_key_arn == var.backup_key_reference.keys.backup.key_arn : true)
      ]), false
    )
    error_message = "Require complete scoped restore isolation metadata for independent backup review."
  }
}

variable "backup_config_reference" {
  type    = object({ schema_version = number, status = string, scope = object({ project = string, environment = string, partition = string, account_id = string, region = string }), activation_permitted = bool, recorder_name = string })
  default = null

  validation {
    condition = var.backup_config_reference == null ? true : try(
      local.backup_scope_valid &&
      var.backup_config_reference.scope == var.scope && var.backup_config_reference.schema_version == 1 && var.backup_config_reference.status == "BLOCKED" &&
      var.backup_config_reference.activation_permitted == false &&
      can(regex("^[A-Za-z0-9_.-]{1,256}$", var.backup_config_reference.recorder_name)), false
    )
    error_message = "Require complete scoped config metadata for independent backup review."
  }
}

variable "backup_search_snapshot_reference" {
  type    = object({ schema_version = number, status = string, scope = object({ project = string, environment = string, partition = string, account_id = string, region = string }), activation_permitted = bool, purpose = string, domain_arn = string, bucket_arn = string, bucket_encryption = string, bucket_kms_key_arn = optional(string), base_path = string, bucket_owner_account_id = string, evidence_sha256 = string })
  default = null

  validation {
    condition = var.backup_search_snapshot_reference == null ? true : try(
      local.backup_scope_valid &&
      var.backup_search_snapshot_reference.scope == var.scope && var.backup_search_snapshot_reference.schema_version == 1 && var.backup_search_snapshot_reference.status == "BLOCKED" &&
      var.backup_search_snapshot_reference.activation_permitted == false &&
      var.backup_search_snapshot_reference.purpose == "a4-data" &&
      can(regex("^arn:aws:es:${local.backup_region_account}:domain/[a-z][a-z0-9-]{2,27}$", var.backup_search_snapshot_reference.domain_arn)) &&
      var.backup_search_snapshot_reference.bucket_owner_account_id == var.scope.account_id &&
      startswith(var.backup_search_snapshot_reference.bucket_arn, "arn:aws:s3:::") &&
      can(regex(local.backup_bucket_pattern, trimprefix(var.backup_search_snapshot_reference.bucket_arn, "arn:aws:s3:::"))) &&
      !strcontains(var.backup_search_snapshot_reference.bucket_arn, "..") && !can(regex(":::[0-9]+([.][0-9]+){3}$", var.backup_search_snapshot_reference.bucket_arn)) &&
      !contains(local.backup_storage_arns, var.backup_search_snapshot_reference.bucket_arn) &&
      var.backup_search_snapshot_reference.bucket_arn != try("arn:aws:s3:::${var.backup_backend_reference.bucket_name}", null) &&
      !strcontains(var.backup_search_snapshot_reference.bucket_arn, "delivery-failures") &&
      (var.backup_search_snapshot_reference.bucket_encryption == "SSE-S3" ? var.backup_search_snapshot_reference.bucket_kms_key_arn == null :
      var.backup_search_snapshot_reference.bucket_encryption == "SSE-KMS" && can(regex(local.backup_key_pattern, var.backup_search_snapshot_reference.bucket_kms_key_arn))) &&
      can(regex("^[a-z0-9][a-z0-9/_-]{0,62}$", var.backup_search_snapshot_reference.base_path)) &&
      !endswith(var.backup_search_snapshot_reference.base_path, "/") && !strcontains(var.backup_search_snapshot_reference.base_path, "//") &&
      can(regex("^[a-f0-9]{64}$", var.backup_search_snapshot_reference.evidence_sha256)), false
    )
    error_message = "Require complete scoped search snapshot metadata for independent backup review."
  }
}

variable "backup_alarm_reference" {
  type    = object({ schema_version = number, status = string, scope = object({ project = string, environment = string, partition = string, account_id = string, region = string }), activation_permitted = bool, topic_arn = string, topic_kms_key_arn = string })
  default = null

  validation {
    condition = var.backup_alarm_reference == null ? true : try(
      local.backup_scope_valid &&
      var.backup_alarm_reference.scope == var.scope && var.backup_alarm_reference.schema_version == 1 && var.backup_alarm_reference.status == "BLOCKED" &&
      var.backup_alarm_reference.activation_permitted == false &&
      can(regex("^arn:aws:sns:${local.backup_region_account}:[A-Za-z0-9_-]{1,256}$", var.backup_alarm_reference.topic_arn)) &&
      var.backup_alarm_reference.topic_arn != "arn:aws:sns:${local.backup_region_account}:${local.backup_name_prefix}-sns-backup" &&
      can(regex(local.backup_key_pattern, var.backup_alarm_reference.topic_kms_key_arn)), false
    )
    error_message = "Require complete scoped alarm metadata for independent backup review."
  }
}

locals {
  backup_selection = try(var.backup_protection.selection, null)
  backup_dynamic   = try(local.backup_selection.ebs_tagged, false)
  backup_state     = try(local.backup_selection.state_continuous, false)
  backup_state_arn = local.backup_state ? try("arn:aws:s3:::${var.backup_backend_reference.bucket_name}", null) : null
  backup_db_arn    = try(var.backup_database_reference.backup_target.resource_arn, null)

  backup_periodic_targets = merge(
    try(local.backup_selection.database, false) ? {
      database = {
        resource_arn   = local.backup_db_arn
        resource_type  = try(strcontains(local.backup_db_arn, ":cluster:"), false) ? "Aurora" : "RDS"
        source_key_arn = null
      }
    } : {},
    try(local.backup_selection.warehouse, false) ? {
      warehouse = {
        resource_arn   = try(var.backup_warehouse_reference.warehouse_ref.namespace_arn, null)
        resource_type  = "RedshiftServerless"
        source_key_arn = null
      }
    } : {},
    { for purpose in try(local.backup_selection.storage_purposes, []) : "storage_${replace(purpose, "-", "_")}" => {
      resource_arn   = try(var.backup_storage_reference.buckets[purpose].bucket_arn, null)
      resource_type  = "S3"
      source_key_arn = try(var.backup_key_reference.keys.data.key_arn, null)
    } },
    { for key in try(local.backup_selection.inventory_keys, []) : "inventory_${key}" => {
      resource_arn   = try(var.backup_explicit_resource_reference.resources[key].resource_arn, null)
      resource_type  = try(var.backup_explicit_resource_reference.resources[key].resource_type, null)
      source_key_arn = try(var.backup_explicit_resource_reference.resources[key].source_key_arn, null)
    } }
  )
  backup_static_targets = merge(local.backup_periodic_targets, local.backup_state ? {
    state = { resource_arn = local.backup_state_arn, resource_type = "S3", source_key_arn = null }
  } : {})
  backup_operator_map = tomap({ for k, t in local.backup_static_targets : k => {
    resource_arn = t.resource_arn, source_region = var.scope.region
  } })
  backup_snapshot     = try(var.backup_protection.search_snapshot_repository, null)
  backup_restore      = try(var.backup_protection.restore_testing, null)
  backup_restore_keys = flatten([for s in try(values(local.backup_restore.selections), []) : tolist(s.resource_keys)])

  # Generate only the metadata supported for each isolated target type.
  backup_overrides = { for k, p in try(var.backup_restore_isolation_reference.profiles, {}) : k => {
    RDS = {
      dbSubnetGroupName   = p.db_subnet_group_name
      vpcSecurityGroupIds = jsonencode(sort(tolist(p.security_group_ids)))
      publiclyAccessible  = "false"
    }
    Aurora = {
      dbSubnetGroupName   = p.db_subnet_group_name
      vpcSecurityGroupIds = jsonencode(sort(tolist(p.security_group_ids)))
    }
    EBS      = { availabilityZone = p.availability_zone, kmsKeyId = p.recovery_key_arn }
    DynamoDB = { encryptionType = "KMS", kmsMasterKeyArn = p.recovery_key_arn }
    S3       = { encryptionType = "SSE-KMS", kmsKey = p.recovery_key_arn, restoreACLs = "false" }
  }[p.resource_type] }
  backup_restore_testing = local.backup_restore == null ? null : {
    schedule              = local.backup_restore.schedule
    selection_window_days = local.backup_restore.selection_window_days
    start_window_hours    = local.backup_restore.start_window_hours
    selections = { for k, s in local.backup_restore.selections : k => {
      protected_resource_type    = s.protected_resource_type
      tier                       = s.tier
      validation_window_hours    = s.validation_window_hours
      protected_resource_arns    = toset([for id in s.resource_keys : local.backup_periodic_targets[id].resource_arn])
      restore_metadata_overrides = local.backup_overrides[s.restore_profile_key]
    } }
  }
  backup_child = try(module.backup_protection["env"], null)
}

output "backup_reference_candidate" {
  description = "Selection and permission requirements only. No coverage, restore success or trusted handoff."
  value = var.backup_protection == null ? null : {
    schema_version       = 1
    status               = "BLOCKED"
    scope                = var.scope
    activation_permitted = false
    vault = {
      vault_arn       = local.backup_child.vault_arn
      vault_name      = local.backup_child.vault_name
      vault_lock_mode = local.backup_child.vault_lock_mode
      key_arn         = local.backup_child.backup_permission_requirements_candidate.vault_key_arn
    }
    selection_details = local.backup_child.selection_details_candidate
    selected_targets  = local.backup_periodic_targets
    state_target      = local.backup_state_arn
    ebs_tagged        = try(local.backup_child.selection_details_candidate.ebs, null)
    backup_role_arn   = local.backup_child.backup_role_arn
    alert_topic_arn   = local.backup_child.alert_topic_arn
    restore_testing   = local.backup_child.restore_testing_details_candidate
    permission_requirements = merge(local.backup_child.backup_permission_requirements_candidate, {
      alarm_topic_key_arn = try(var.backup_alarm_reference.topic_kms_key_arn, null)
      source_keys = { for k, t in local.backup_static_targets : k => {
        resource_arn   = t.resource_arn
        resource_type  = t.resource_type
        source_key_arn = t.source_key_arn
        status         = t.source_key_arn == null ? "INPUT_REQUIRED" : "BLOCKED"
      } }
      dynamic_ebs_source_keys = local.backup_dynamic ? "INPUT_REQUIRED" : null
      recovery_keys = { for k, s in try(local.backup_restore.selections, {}) : k =>
        var.backup_restore_isolation_reference.profiles[s.restore_profile_key].recovery_key_arn
      }
    })
  }
}

output "prod_recovery_objectives" {
  value = {
    scope                = var.scope
    status               = "BLOCKED"
    activation_permitted = false
    target_minutes = {
      database  = { rpo = 15, rto = 240, primary = "native-pitr" }
      state     = { rpo = 60, rto = 240, primary = "continuous" }
      storage   = { rpo = 1440, rto = 480, primary = "periodic" }
      warehouse = { rpo = 1440, rto = 1440, primary = "snapshot-and-replay" }
    }
    profile_keys = try(sort(keys(var.backup_restore_isolation_reference.profiles)), [])
    target_arns  = { for k, t in local.backup_periodic_targets : k => t.resource_arn }
    measured     = false
  }
}

# E062 offline payload only. No fallback from impossible/missing child to "unlocked".
output "vault-ref-prod-nolock-v2" {
  description = "Configured absence only, not evidence that an AWS vault is unlocked or recoverable."
  value = var.backup_protection == null ? null : (
    local.backup_child.vault_arn == null || local.backup_child.vault_lock_mode != null ? null : {
      vault_arn             = local.backup_child.vault_arn
      vault_lock_configured = false
    }
  )
}
