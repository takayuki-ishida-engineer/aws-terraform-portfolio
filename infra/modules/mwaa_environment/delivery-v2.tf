# Review only. No resource, provider, execution role or v1 local consumes this input.
variable "delivery_v2" {
  description = "External review pin and the exact v2 documents. Unavailable while B-01 is open."
  type = object({
    release_sha256 = string
    release_json   = string
    plan_json      = string
    owner_json     = string
    seal_json      = string
    seal_sha256    = string
    generation     = number
    runtime = object({
      environment_name    = string
      build               = string
      airflow             = string
      python              = string
      constraints_sha256  = string
      providers_sha256    = string
      requirements_sha256 = string
      lock_sha256         = string
      b01_receipt_sha256  = string
    })
  })
  default = null

  validation {
    condition     = var.delivery_v2 == null
    error_message = "B-01 HOLD. No MWAA v2 delivery is enabled."
  }
}

locals {
  v2_subject = try(jsondecode(var.delivery_v2.release_json), null)
  v2_plan    = try(jsondecode(var.delivery_v2.plan_json), null)
  v2_owner   = try(jsondecode(var.delivery_v2.owner_json), null)
  v2_seal    = try(jsondecode(var.delivery_v2.seal_json), null)
  v2_gen     = try(coalesce(tostring(var.delivery_v2.generation), ""), "")
  v2_bucket  = try(coalesce(tostring(local.v2_plan.bucket_arn), ""), "")
  v2_prefix  = "releases/${local.v2_gen}/dags"
  v2_files   = ["warehouse_dbt.py", "warehouse_dbt_discovery.py", "warehouse_dbt_deployment.py", "data_jobs.py", "data_operations.py"]
  v2_writers = ["Code", "Package", "JobConfig", "Trust"]
  v2_roles   = { for role in local.v2_writers : role => try(coalesce(tostring(local.v2_plan.writer_roles[role]), ""), "") }
  v2_keys = {
    Code      = [for name in local.v2_files : "${local.v2_prefix}/${name}"]
    Package   = ["${local.v2_prefix}/warehouse-dbt.package.json"]
    JobConfig = ["${local.v2_prefix}/data_jobs.json"]
    Trust     = ["trust/${local.v2_gen}/startup.sh"]
    Supply    = ["supply/${local.v2_gen}/requirements.txt"]
  }
  v2_destinations = { for k, paths in local.v2_keys : k => [for key in paths : "${local.v2_bucket}/${key}"] }
  v2_all_keys     = flatten(values(local.v2_keys))
  v2_objects      = try(local.v2_plan.reviewed_objects, null)
  v2_actors       = try(concat(values(local.v2_roles), [local.v2_plan.execution_role_arn, local.v2_plan.audit_role_arn]), [])

  v2_subject_valid = try(
    var.scope.environment == "prod" && var.scope.region == "ca-central-1" && var.scope.partition == "aws" &&
    var.configuration == null && var.prepared_configuration == null && var.delivery == null &&
    var.delivery_v2.generation > 0 && var.delivery_v2.generation <= 9007199254740991 &&
    floor(var.delivery_v2.generation) == var.delivery_v2.generation &&
    var.delivery_v2.release_sha256 == sha256(var.delivery_v2.release_json) &&
    length(var.delivery_v2.release_json) <= 8192 && length(var.delivery_v2.plan_json) <= 32768 &&
    length(var.delivery_v2.owner_json) <= 65536 && length(var.delivery_v2.seal_json) <= 65536 &&
    local.v2_subject.schema == "mwaa-release-review-v2" && local.v2_plan.schema == "warehouse-dbt-publication-plan-v2" &&
    toset(keys(local.v2_subject)) == toset(["schema", "scope", "generation", "runtime", "plan_sha256", "owner_sha256", "seal_sha256", "expires_at"]) &&
    toset(keys(local.v2_plan)) == toset([
      "schema", "scope", "generation", "runtime", "status", "bucket_arn", "bucket_owner_account_id", "writer_roles",
      "execution_role_arn", "audit_role_arn", "code_sha256", "job_config_sha256", "reviewed_objects", "runtime_directory",
      "dag_s3_path", "package_s3_key", "job_config_s3_key", "startup_script_s3_path", "startup_script_s3_object_version",
      "requirements_s3_path", "requirements_s3_object_version", "trust_sha256", "authority_sha256", "issued_at", "expires_at",
      "destinations", "bucket_policy", "writer_identity_policies", "execution_read_policy", "warehouse_sha256", "network_status"
    ]) &&
    local.v2_subject.plan_sha256 == sha256(var.delivery_v2.plan_json) &&
    local.v2_subject.owner_sha256 == sha256(var.delivery_v2.owner_json) &&
    local.v2_subject.seal_sha256 == var.delivery_v2.seal_sha256 &&
    var.delivery_v2.seal_sha256 == sha256(var.delivery_v2.seal_json) &&
    contains(["HOLD", "AIRFLOW_CONSTRAINTS_NOT_CONFIRMED"], local.v2_plan.network_status) &&
    local.v2_subject.expires_at == local.v2_plan.expires_at && timecmp(plantimestamp(), local.v2_subject.expires_at) < 0 &&
    local.v2_plan.status == "HOLD" && local.v2_plan.runtime_directory == "/usr/local/airflow/dags" &&
    alltrue([for doc in [local.v2_subject, local.v2_plan] :
      jsonencode(doc.scope) == jsonencode(var.scope) && doc.generation == var.delivery_v2.generation &&
      jsonencode(doc.runtime) == jsonencode(var.delivery_v2.runtime)
    ]) &&
    can(regex("^[A-Za-z][A-Za-z0-9_-]{0,79}$", var.delivery_v2.runtime.environment_name)) &&
    can(regex("^[A-Za-z0-9][A-Za-z0-9._:+/-]{0,191}$", var.delivery_v2.runtime.build)) &&
    can(regex("^[0-9]+[.][0-9]+[.][0-9]+$", var.delivery_v2.runtime.airflow)) &&
    can(regex("^[0-9]+[.][0-9]+([.][0-9]+)?$", var.delivery_v2.runtime.python)) &&
    alltrue([for h in [
      var.delivery_v2.runtime.constraints_sha256, var.delivery_v2.runtime.lock_sha256,
      var.delivery_v2.runtime.requirements_sha256, var.delivery_v2.runtime.providers_sha256,
      var.delivery_v2.runtime.b01_receipt_sha256, local.v2_plan.authority_sha256, local.v2_plan.trust_sha256,
      local.v2_plan.warehouse_sha256
    ] : can(regex("^[0-9a-f]{64}$", h))]), false
  )

  v2_objects_valid = try(
    can(regex("^arn:aws:s3:::[a-z0-9][a-z0-9-]{1,61}[a-z0-9]$", local.v2_bucket)) &&
    can(regex("^[0-9]{12}$", local.v2_plan.bucket_owner_account_id)) &&
    local.v2_plan.dag_s3_path == local.v2_prefix &&
    local.v2_plan.package_s3_key == local.v2_keys.Package[0] &&
    local.v2_plan.job_config_s3_key == local.v2_keys.JobConfig[0] &&
    local.v2_plan.startup_script_s3_path == local.v2_keys.Trust[0] &&
    local.v2_plan.startup_script_s3_object_version == local.v2_objects[local.v2_keys.Trust[0]].version_id &&
    local.v2_plan.requirements_s3_path == local.v2_keys.Supply[0] &&
    local.v2_plan.requirements_s3_object_version == local.v2_objects[local.v2_keys.Supply[0]].version_id &&
    jsonencode(local.v2_plan.destinations) == jsonencode(local.v2_destinations) &&
    toset(keys(local.v2_plan.writer_roles)) == toset(local.v2_writers) &&
    length(distinct([for arn in local.v2_actors : lower(basename(arn))])) == 6 &&
    alltrue([for arn in local.v2_actors : can(regex("^arn:aws:iam::${var.scope.account_id}:role/([A-Za-z0-9+=,.@_-]+/)*[A-Za-z0-9+=,.@_-]{1,64}$", arn))]) &&
    toset(keys(local.v2_plan.code_sha256)) == toset(local.v2_files) &&
    toset(keys(local.v2_objects)) == toset(local.v2_all_keys) &&
    alltrue([for obj in values(local.v2_objects) :
      toset(keys(obj)) == toset(["sha256", "version_id"]) &&
      can(regex("^[0-9a-f]{64}$", obj.sha256)) && can(regex("^[A-Za-z0-9._~+/=-]+$", obj.version_id)) &&
      length(obj.version_id) <= 1024 && obj.version_id != "null"
    ]) &&
    alltrue([for name in local.v2_files : local.v2_objects["${local.v2_prefix}/${name}"].sha256 == local.v2_plan.code_sha256[name]]) &&
    local.v2_objects[local.v2_keys.JobConfig[0]].sha256 == local.v2_plan.job_config_sha256 &&
    local.v2_objects[local.v2_keys.Supply[0]].sha256 == var.delivery_v2.runtime.requirements_sha256, false
  )

  # Compare statement bodies and order, including NotAction, NotResource and both principal tests.
  v2_deny = { Effect = "Deny", Principal = "*" }
  v2_statements = concat([
    merge(local.v2_deny, {
      Sid       = "RejectUnassignedDagPublisher"
      Action    = "s3:PutObject"
      Resource  = "${local.v2_bucket}/${local.v2_prefix}/*"
      Condition = { ArnNotEquals = { "aws:PrincipalArn" = [for k in ["Code", "Package", "JobConfig"] : local.v2_roles[k]] } }
    }),
    merge(local.v2_deny, {
      Sid      = "RejectRemovalAndReplication"
      Action   = ["s3:DeleteObject", "s3:DeleteObjectVersion", "s3:ReplicateObject", "s3:ReplicateDelete"]
      Resource = ["${local.v2_bucket}/${local.v2_prefix}/*", local.v2_destinations.Trust[0], local.v2_destinations.Supply[0]]
    })
    ], flatten([for k in local.v2_writers : [
      merge(local.v2_deny, {
        Sid         = "Reject${k}WritesOutsideExactObjects"
        Action      = "s3:*"
        NotResource = local.v2_destinations[k]
        Condition   = { ArnEquals = { "aws:PrincipalArn" = local.v2_roles[k] } }
      }),
      merge(local.v2_deny, {
        Sid       = "RejectOther${k}Publishers"
        Action    = "s3:PutObject"
        Resource  = local.v2_destinations[k]
        Condition = { ArnNotEquals = { "aws:PrincipalArn" = local.v2_roles[k] } }
      }),
      merge(local.v2_deny, {
        Sid       = "${k}PutOnly"
        NotAction = "s3:PutObject"
        Resource  = local.v2_destinations[k]
        Condition = { ArnEquals = { "aws:PrincipalArn" = local.v2_roles[k] } }
      })
  ]]))
  v2_tls = merge(local.v2_deny, {
    Sid       = "DenyInsecureTransport"
    Action    = "s3:*"
    Resource  = [local.v2_bucket, "${local.v2_bucket}/*"]
    Condition = { Bool = { "aws:SecureTransport" = "false" } }
  })
  # No mutation by any principal after publication, including previously unassigned keys.
  v2_freeze = merge(local.v2_deny, {
    Sid       = "FreezePublishedGeneration"
    NotAction = ["s3:GetObject", "s3:GetObjectVersion"]
    Resource  = [for group in ["releases", "trust", "supply"] : "${local.v2_bucket}/${group}/${local.v2_gen}/*"]
  })
  v2_read = {
    Version = "2012-10-17"
    Statement = concat([
      { Sid = "DeliveryBucketLocation", Effect = "Allow", Action = "s3:GetBucketLocation", Resource = local.v2_bucket },
      {
        Sid       = "ListSyncedDags"
        Effect    = "Allow"
        Action    = "s3:ListBucket"
        Resource  = local.v2_bucket
        Condition = { StringLike = { "s3:prefix" = "${local.v2_prefix}/*" } }
      },
      {
        Sid      = "ReadSealedDags"
        Effect   = "Allow"
        Action   = "s3:GetObject"
        Resource = flatten([for k in ["Code", "Package", "JobConfig"] : local.v2_destinations[k]])
      }
      ], [for key in sort(local.v2_all_keys) : {
        Effect    = "Allow"
        Action    = "s3:GetObjectVersion"
        Resource  = "${local.v2_bucket}/${key}"
        Condition = { StringEquals = { "s3:VersionId" = try(local.v2_objects[key].version_id, null) } }
    }])
  }
  v2_policies_valid = try(
    length(local.v2_plan.bucket_policy.Statement) == 14 &&
    length(jsonencode(local.v2_read)) <= 10240 &&
    alltrue([for doc in values(local.v2_plan.writer_identity_policies) : length(jsonencode(doc)) <= 10240]) &&
    jsonencode(local.v2_plan.bucket_policy) == jsonencode({ Version = "2012-10-17", Statement = local.v2_statements }) &&
    jsonencode(local.v2_plan.execution_read_policy) == jsonencode(local.v2_read) &&
    jsonencode(local.v2_plan.writer_identity_policies) == jsonencode({
      for k in local.v2_writers : local.v2_roles[k] => {
        Version = "2012-10-17"
        Statement = [
          { Effect = "Allow", Action = "s3:PutObject", Resource = local.v2_destinations[k] },
          { Effect = "Deny", Action = "s3:*", NotResource = local.v2_destinations[k] },
          { Effect = "Deny", NotAction = "s3:PutObject", Resource = "*" }
        ]
      }
    }), false
  )
  v2_observation_valid = try(
    local.v2_owner.schema == "mwaa-owner-observation-v2" && local.v2_owner.sealed == true &&
    toset(keys(local.v2_owner)) == toset([
      "schema", "generation", "owner_account_id", "plan_sha256", "objects", "protections", "applied_policy",
      "writer_policies", "read_policy", "checked_at", "valid_until", "sealed"
    ]) &&
    local.v2_owner.owner_account_id == local.v2_plan.bucket_owner_account_id &&
    local.v2_owner.generation == var.delivery_v2.generation && local.v2_owner.plan_sha256 == local.v2_subject.plan_sha256 &&
    timecmp(local.v2_owner.checked_at, plantimestamp()) <= 0 &&
    timecmp(local.v2_subject.expires_at, local.v2_owner.valid_until) <= 0 &&
    jsonencode(local.v2_owner.objects) == jsonencode(local.v2_objects) &&
    jsonencode(local.v2_owner.protections) == jsonencode(local.delivery_protections) &&
    jsonencode(local.v2_owner.writer_policies) == jsonencode(local.v2_plan.writer_identity_policies) &&
    jsonencode(local.v2_owner.read_policy) == jsonencode(local.v2_read) &&
    length(jsonencode(local.v2_owner.applied_policy)) <= 20480 &&
    jsonencode(local.v2_owner.applied_policy) == jsonencode({ Version = "2012-10-17", Statement = concat(local.v2_statements, [local.v2_tls, local.v2_freeze]) }), false
  )
  v2_seal_valid = try(
    local.v2_seal.schema == "mwaa-seal-observation-v2" &&
    toset(keys(local.v2_seal)) == toset([
      "schema", "scope", "generation", "audit_role_arn", "owner_sha256", "plan_sha256", "bucket_arn", "owner_account_id",
      "objects", "current_sync", "writer_effective_puts", "mutation_deny", "active_uploads", "delete_markers",
      "changed_keys", "frozen_at", "checked_at", "valid_until"
    ]) &&
    jsonencode(local.v2_seal.scope) == jsonencode(var.scope) &&
    local.v2_seal.generation == var.delivery_v2.generation &&
    local.v2_seal.audit_role_arn == local.v2_plan.audit_role_arn &&
    local.v2_seal.owner_account_id == local.v2_plan.bucket_owner_account_id &&
    local.v2_seal.bucket_arn == local.v2_bucket &&
    local.v2_seal.plan_sha256 == local.v2_subject.plan_sha256 && local.v2_seal.owner_sha256 == local.v2_subject.owner_sha256 &&
    timecmp(local.v2_plan.issued_at, local.v2_seal.frozen_at) <= 0 &&
    timecmp(local.v2_seal.frozen_at, local.v2_owner.checked_at) <= 0 &&
    timecmp(local.v2_owner.checked_at, local.v2_seal.checked_at) <= 0 &&
    timecmp(local.v2_seal.checked_at, plantimestamp()) <= 0 &&
    timecmp(local.v2_subject.expires_at, local.v2_seal.valid_until) <= 0 &&
    jsonencode(local.v2_seal.objects) == jsonencode(local.v2_objects) &&
    jsonencode(local.v2_seal.current_sync) == jsonencode({
      for key in concat(local.v2_keys.Code, local.v2_keys.Package, local.v2_keys.JobConfig) : key => local.v2_objects[key]
    }) &&
    jsonencode(local.v2_seal.writer_effective_puts) == jsonencode({ for arn in values(local.v2_roles) : arn => [] }) &&
    jsonencode(local.v2_seal.mutation_deny) == jsonencode(local.v2_freeze) &&
    alltrue([for items in [local.v2_seal.active_uploads, local.v2_seal.delete_markers, local.v2_seal.changed_keys] :
      jsonencode(items) == "[]"
    ]), false
  )
}

output "delivery_v2_review_status" {
  description = "Even matching review documents confer no release or execution authority."
  value       = var.scope.environment == "prod" ? "HOLD" : null

  # The documents are decoded in locals, which a validation of the same variable cannot read.
  precondition {
    condition = var.delivery_v2 == null ? true : (
      local.v2_subject_valid && local.v2_objects_valid && local.v2_policies_valid && local.v2_observation_valid && local.v2_seal_valid
    )
    error_message = "Require the same scoped runtime, release, nine objects, separated writers, exact policies and current owner observation."
  }
}
