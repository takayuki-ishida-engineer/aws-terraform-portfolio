# Pre-implementation PROD root for the customer-managed S3 bucket inventory (pass 9;
# design page 1 "Amazon S3 - Bucket Inventory"). s3_inventory = null (committed
# default) creates nothing.
#
# Design decision (recorded, change condition below): page 1 leaves "bucket vs prefix"
# open for raw/processed data. This root uses separate buckets for data-raw and
# data-processed because the writer (Firehose, MSK Connect) and the readers (EMR
# Serverless, Glue, Redshift) differ and bucket policies are the reliable boundary.
# Change condition: a single bucket with prefixes is acceptable only if one principal set
# writes and reads both and the retention matches.

variable "project" {
  type     = string
  nullable = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,14}[a-z0-9]$", var.project))
    error_message = "project must be lowercase letters, digits or hyphens."
  }
}

variable "aws_account_id" {
  type     = string
  nullable = false
  validation {
    condition     = can(regex("^[0-9]{12}$", var.aws_account_id))
    error_message = "aws_account_id must be 12 digits."
  }
}

variable "s3_inventory" {
  description = <<-EOT
    null creates nothing. Set only in untracked local.auto.tfvars after approval.
    key_ref: six explicit domain CMKs from an independently bound key-ref payload.
    failure_delivery: optional selected routes and explicit retention for failed records.
    trail_arns / config_source_arns: empty lists grant no audit delivery.
    access: optional same-account role ARNs that read or write each purpose
    (for example the Firehose delivery role writes data-raw, the EMR job role reads
    data-raw and writes data-processed, the API truststore updater writes mtls-truststore).
  EOT
  type = object({
    key_ref = object({
      keys = map(object({
        key_arn    = string
        alias_name = string
      }))
    })
    failure_delivery = optional(object({
      purposes        = set(string)
      expiration_days = number
      noncurrent_days = number
    }))
    trail_arns         = optional(list(string), [])
    config_source_arns = optional(list(string), [])
    access = optional(map(object({
      readers = optional(set(string), [])
      writers = optional(set(string), [])
    })), {})
  })
  default = null

  validation {
    condition = var.s3_inventory == null ? true : alltrue([
      for purpose, principals in var.s3_inventory.access :
      length(principals.readers) == 0 && length(principals.writers) == 0
      if contains(["data-raw", "data-processed", "data-artifacts", "mtls-truststore"], purpose)
    ])
    error_message = "Prefix-scoped consumers must not use bucket-wide named grants."
  }
  validation {
    condition     = var.s3_inventory == null || alltrue([for k, _ in try(var.s3_inventory.access, {}) : contains(["app-data", "mtls-truststore", "audit", "data-raw", "data-processed", "data-artifacts"], k)])
    error_message = "access keys must be bucket purposes defined by this root."
  }
  validation {
    condition     = var.s3_inventory == null ? true : try(length(var.s3_inventory.access["audit"].writers) == 0, true)
    error_message = "Audit writers are service-bound; named audit writer roles are not supported."
  }
  validation {
    condition = var.s3_inventory == null ? true : try(
      toset(keys(var.s3_inventory.key_ref.keys)) == toset(local.kms_domains) &&
      length(distinct([for key in var.s3_inventory.key_ref.keys : key.key_arn])) == 6 &&
      alltrue([for domain, key in var.s3_inventory.key_ref.keys :
        can(regex("^arn:aws:kms:ca-central-1:${var.aws_account_id}:key/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", key.key_arn)) &&
        key.alias_name == "alias/${local.name_prefix}-kms-${domain}"
      ]), false
    )
    error_message = "Supply exactly six distinct same-scope CMK UUID ARNs with their canonical project, environment and domain aliases."
  }
  validation {
    condition = var.s3_inventory == null ? true : try(
      var.s3_inventory.failure_delivery == null ? true : (
        length(var.s3_inventory.failure_delivery.purposes) > 0 &&
        length(setsubtract(var.s3_inventory.failure_delivery.purposes, ["logs", "siem", "nr-metrics"])) == 0 &&
        var.s3_inventory.failure_delivery.noncurrent_days > 0 &&
        var.s3_inventory.failure_delivery.noncurrent_days <= var.s3_inventory.failure_delivery.expiration_days &&
        floor(var.s3_inventory.failure_delivery.noncurrent_days) == var.s3_inventory.failure_delivery.noncurrent_days &&
        floor(var.s3_inventory.failure_delivery.expiration_days) == var.s3_inventory.failure_delivery.expiration_days
      ), false
    )
    error_message = "Select logs, siem or nr-metrics and positive whole retention days with noncurrent days no greater than expiration."
  }
}

locals {
  environment = "prod"
  name_prefix = "${var.project}-${local.environment}"

  # Environment matrix (shared mechanism; local.environment selects the row).
  # Values are portfolio defaults chosen for cost and audit needs, not contractual
  # retention requirements. Change condition: a recorded retention or legal requirement.
  #   audit: dev 90 days; stg 400 days (13 months); prod 2557 days (7 years) with
  #          GOVERNANCE Object Lock (COMPLIANCE cannot be shortened, so it needs an
  #          Owner decision) and IA/Glacier IR transitions.
  #   data:  raw kept 30/90/400 days; processed has no expiry (warehouse source).
  matrix = {
    dev  = { audit_days = 90, audit_lock = null, raw_days = 30, noncurrent = 7, ia = null, gir = null }
    stg  = { audit_days = 400, audit_lock = { mode = "GOVERNANCE", days = 30 }, raw_days = 90, noncurrent = 30, ia = 30, gir = 90 }
    prod = { audit_days = 2557, audit_lock = { mode = "GOVERNANCE", days = 365 }, raw_days = 400, noncurrent = 90, ia = 30, gir = 90 }
  }
  m = local.matrix[local.environment]

  # Built unconditionally (try() for the null case) so no conditional has to unify an
  # empty object with the bucket objects; the module call is what is gated on null.
  access      = try(var.s3_inventory.access, {})
  kms_domains = ["logs", "data", "ops", "security", "backup", "eks-secrets"]
  kms = {
    for domain in local.kms_domains : domain => var.s3_inventory == null ? null : var.s3_inventory.key_ref.keys[domain].key_arn
  }
  failure_delivery = var.s3_inventory == null ? null : var.s3_inventory.failure_delivery
  kms_domain_by_purpose = merge({
    audit           = "logs"
    app-data        = "data"
    data-raw        = "data"
    data-processed  = "data"
    data-artifacts  = "data"
    mtls-truststore = "security"
  }, local.failure_delivery == null ? {} : { delivery-failures = "logs" })

  existing_buckets = {
    access-logs = {
      encryption      = "s3"
      versioning      = false
      lifecycle       = { expiration_days = local.m.audit_days }
      service_writers = [{ service = "access_logs" }]
    }
    audit = {
      kms_key_arn        = local.kms.logs
      access_log_purpose = "access-logs"
      object_lock        = local.m.audit_lock
      lifecycle = {
        noncurrent_days            = local.m.noncurrent
        expiration_days            = local.m.audit_days
        transition_ia_days         = local.m.ia
        transition_glacier_ir_days = local.m.gir
      }
      service_writers = [
        { service = "cloudtrail", source_arns = try(var.s3_inventory.trail_arns, []) },
        { service = "config", source_arns = try(var.s3_inventory.config_source_arns, []) },
      ]
      readers = try(local.access["audit"].readers, [])
    }
    # backup_tier "standard": application data is a system of record, so AWS Backup
    # takes daily recovery points (backup-recovery.md section 3) on top of versioning.
    app-data = {
      kms_key_arn        = local.kms.data
      access_log_purpose = "access-logs"
      backup_tier        = "standard"
      lifecycle          = { noncurrent_days = local.m.noncurrent }
      readers            = try(local.access["app-data"].readers, [])
      writers            = try(local.access["app-data"].writers, [])
    }
    # Versioned truststore object for API Gateway mutual TLS (REST API custom domain).
    # API Gateway reads the object by S3 URI and version; keep versions for rollback.
    mtls-truststore = {
      kms_key_arn        = local.kms.security
      access_log_purpose = "access-logs"
      lifecycle          = { noncurrent_days = 90 }
      readers            = try(local.access["mtls-truststore"].readers, [])
      writers            = try(local.access["mtls-truststore"].writers, [])
    }
    # backup_tier "standard": the raw landing zone is the replay source for data-processed
    # within raw_days; data-processed, data-artifacts and logs are rebuilt or re-delivered
    # (versioning only), which keeps recovery-point storage to the non-derivable data.
    data-raw = {
      kms_key_arn        = local.kms.data
      access_log_purpose = "access-logs"
      backup_tier        = "standard"
      eventbridge        = true
      lifecycle          = { noncurrent_days = local.m.noncurrent, expiration_days = local.m.raw_days }
      readers            = try(local.access["data-raw"].readers, [])
      writers            = try(local.access["data-raw"].writers, [])
    }
    data-processed = {
      kms_key_arn        = local.kms.data
      access_log_purpose = "access-logs"
      lifecycle          = { noncurrent_days = local.m.noncurrent, transition_ia_days = local.m.ia }
      readers            = try(local.access["data-processed"].readers, [])
      writers            = try(local.access["data-processed"].writers, [])
    }
    # Flink application JARs and EMR Serverless Spark entry points (versioned artifacts).
    data-artifacts = {
      kms_key_arn        = local.kms.data
      access_log_purpose = "access-logs"
      lifecycle          = { noncurrent_days = 90 }
      readers            = try(local.access["data-artifacts"].readers, [])
      writers            = try(local.access["data-artifacts"].writers, [])
    }
  }
  buckets = merge(local.existing_buckets, local.failure_delivery == null ? {} : {
    delivery-failures = {
      encryption                = "kms"
      kms_key_arn               = local.kms.logs
      versioning                = true
      access_log_purpose        = "access-logs"
      failure_delivery_purposes = local.failure_delivery.purposes
      lifecycle = {
        expiration_days = local.failure_delivery.expiration_days
        noncurrent_days = local.failure_delivery.noncurrent_days
      }
    }
  })
}

provider "aws" {
  region              = "ca-central-1"
  allowed_account_ids = [var.aws_account_id]
  default_tags {
    tags = {
      project = var.project
      env     = local.environment
      managed = "terraform"
    }
  }
}

module "s3_purpose_buckets" {
  source   = "../../../../modules/s3_purpose_buckets"
  for_each = var.s3_inventory == null ? {} : { inventory = true }

  expected_scope = { environment = local.environment, partition = "aws", region = "ca-central-1", account_id = var.aws_account_id }
  name_prefix    = local.name_prefix
  buckets        = local.buckets
}

output "s3_inventory" {
  description = "Bucket name and ARN per purpose, plus the consumer bindings that other roots take as inputs."
  value = { for k, m in module.s3_purpose_buckets : k => {
    buckets                            = m.buckets
    failure_delivery_bindings          = m.failure_delivery_bindings
    required_kms_key_policy_statements = m.required_kms_key_policy_statements
    # Consumer bindings (hand-off inputs for other roots; none is read through remote State):
    consumer_bindings = {
      "security-baseline.audit_logging.bucket_name"           = m.buckets["audit"].name
      "security-baseline.audit_logging.config_channel_bucket" = m.buckets["audit"].name
      "api.mtls_truststore_uri"                               = "s3://${m.buckets["mtls-truststore"].name}/truststore.pem"
      "data-streaming.firehose.destination_bucket_arn"        = m.buckets["data-raw"].arn
      "data-streaming.flink_artifact.bucket_arn"              = m.buckets["data-artifacts"].arn
      "data-processing.emr.entry_point_bucket_arn"            = m.buckets["data-artifacts"].arn
      "data-processing.emr.output_bucket_arn"                 = m.buckets["data-processed"].arn
      "data-catalog.glue.raw_location"                        = "s3://${m.buckets["data-raw"].name}/"
      "data-catalog.glue.processed_location"                  = "s3://${m.buckets["data-processed"].name}/"
      "backup.backup_protection.standard_resource_arns"       = [for purpose in sort(keys(m.buckets)) : m.buckets[purpose].arn if try(local.buckets[purpose].backup_tier == "standard", false)]
    }
  } }
}

output "storage_reference_candidate" {
  description = "Unpublished storage-ref candidate; never a readiness receipt or handoff authorization."
  value = {
    schema_version = 1
    status         = "BLOCKED"
    scope = {
      project     = var.project
      environment = local.environment
      partition   = "aws"
      account_id  = var.aws_account_id
      region      = "ca-central-1"
    }
    failure_delivery_bindings = try(module.s3_purpose_buckets["inventory"].failure_delivery_bindings, {})
    kms_domain_by_purpose     = var.s3_inventory == null ? {} : local.kms_domain_by_purpose
    buckets = try({ for purpose, bucket in module.s3_purpose_buckets["inventory"].buckets : purpose => {
      bucket_name = bucket.name
      bucket_arn  = bucket.arn
    } }, {})
  }
}

output "audit_delivery_reference_candidate" {
  description = "Bucket identity and configured audit delivery sources. Live retention and policy readback remain pending."
  value = {
    schema_version       = 1
    status               = "BLOCKED"
    activation_permitted = false
    scope = {
      project     = var.project
      environment = local.environment
      partition   = "aws"
      account_id  = var.aws_account_id
      region      = "ca-central-1"
    }
    audit = var.s3_inventory == null ? null : {
      bucket_name                   = module.s3_purpose_buckets["inventory"].buckets["audit"].name
      bucket_arn                    = module.s3_purpose_buckets["inventory"].buckets["audit"].arn
      encryption                    = module.s3_purpose_buckets["inventory"].buckets["audit"].encryption
      kms_key_arn                   = module.s3_purpose_buckets["inventory"].buckets["audit"].kms_key_arn
      object_lock                   = module.s3_purpose_buckets["inventory"].buckets["audit"].object_lock
      trail_arns                    = sort(tolist(toset(var.s3_inventory.trail_arns)))
      config_source_arns            = sort(tolist(toset(var.s3_inventory.config_source_arns)))
      s3_key_prefix                 = ""
      config_destination_compatible = module.s3_purpose_buckets["inventory"].buckets["audit"].object_lock == null
    }
  }
}

output "storage_purpose_candidate" {
  description = "Inventory only; not an access grant or a published storage-ref."
  value = { for k, m in module.s3_purpose_buckets : k => {
    for purpose, b in m.buckets : purpose => {
      bucket_arn  = b.arn
      bucket_name = b.name
      encryption  = b.encryption
      key_arn     = b.kms_key_arn
      readers     = try(local.access[purpose].readers, toset([]))
      writers     = try(local.access[purpose].writers, toset([]))
      status      = "BLOCKED"
    }
  } }
}
