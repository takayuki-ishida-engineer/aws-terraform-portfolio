# A separate review input. It never supplies an environment, delivery policy or IAM binding.
variable "mwaa_delivery_v2" {
  description = "Offline only. Exact release pin from the review channel and its subject, plan, owner and separate auditor observation."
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
    condition     = var.mwaa_delivery_v2 == null
    error_message = "B-01 HOLD. The PROD v2 review input must remain null pending independent release and delivery decisions."
  }
  validation {
    # The same rule as local.mwaa_review_v2_valid. A validation cannot read a local that reads this variable.
    condition = var.mwaa_delivery_v2 == null ? true : try(
      var.scope.environment == "prod" && var.scope.region == "ca-central-1" && var.scope.partition == "aws" &&
      try(var.operator_inputs.mwaa_delivery, null) == null && try(var.operator_inputs.mwaa_version, null) == null &&
      try(var.operator_inputs.mwaa_environment_class, null) == null && try(var.warehouse_processing_design.mwaa, null) == null &&
      var.configuration == null &&
      sha256(var.mwaa_delivery_v2.release_json) == var.mwaa_delivery_v2.release_sha256 &&
      jsondecode(var.mwaa_delivery_v2.release_json).schema == "mwaa-release-review-v2" &&
      jsondecode(var.mwaa_delivery_v2.release_json).plan_sha256 == sha256(var.mwaa_delivery_v2.plan_json) &&
      jsondecode(var.mwaa_delivery_v2.release_json).owner_sha256 == sha256(var.mwaa_delivery_v2.owner_json) &&
      jsondecode(var.mwaa_delivery_v2.release_json).seal_sha256 == var.mwaa_delivery_v2.seal_sha256 &&
      var.mwaa_delivery_v2.seal_sha256 == sha256(var.mwaa_delivery_v2.seal_json) &&
      jsondecode(var.mwaa_delivery_v2.seal_json).schema == "mwaa-seal-observation-v2" &&
      jsondecode(var.mwaa_delivery_v2.seal_json).owner_sha256 == jsondecode(var.mwaa_delivery_v2.release_json).owner_sha256 &&
      jsondecode(var.mwaa_delivery_v2.seal_json).plan_sha256 == jsondecode(var.mwaa_delivery_v2.release_json).plan_sha256 &&
      jsondecode(var.mwaa_delivery_v2.seal_json).generation == var.mwaa_delivery_v2.generation &&
      jsonencode(jsondecode(var.mwaa_delivery_v2.seal_json).scope) == jsonencode(var.scope) &&
      jsondecode(var.mwaa_delivery_v2.plan_json).schema == "warehouse-dbt-publication-plan-v2" && jsondecode(var.mwaa_delivery_v2.plan_json).status == "HOLD" &&
      alltrue([for doc in [jsondecode(var.mwaa_delivery_v2.release_json), jsondecode(var.mwaa_delivery_v2.plan_json)] :
        jsonencode(doc.scope) == jsonencode(var.scope) && doc.generation == var.mwaa_delivery_v2.generation &&
        jsonencode(doc.runtime) == jsonencode(var.mwaa_delivery_v2.runtime)
      ]) &&
      length(jsondecode(var.mwaa_delivery_v2.plan_json).reviewed_objects) == 9 && length(jsondecode(var.mwaa_delivery_v2.plan_json).bucket_policy.Statement) == 14 &&
      toset(keys(jsondecode(var.mwaa_delivery_v2.plan_json).writer_roles)) == toset(["Code", "Package", "JobConfig", "Trust"]) &&
      toset(keys(jsondecode(var.mwaa_delivery_v2.plan_json).code_sha256)) == toset([
        "warehouse_dbt.py", "warehouse_dbt_discovery.py", "warehouse_dbt_deployment.py", "data_jobs.py", "data_operations.py"
      ]), false
    )
    error_message = "Require one PROD generation, its reviewed runtime and all nine objects. Mixing delivery versions is forbidden."
  }
}

locals {
  mwaa_review_v2 = try(jsondecode(var.mwaa_delivery_v2.release_json), null)
  mwaa_plan_v2   = try(jsondecode(var.mwaa_delivery_v2.plan_json), null)
  mwaa_seal_v2   = try(jsondecode(var.mwaa_delivery_v2.seal_json), null)
  mwaa_review_v2_valid = try(
    var.scope.environment == "prod" && var.scope.region == "ca-central-1" && var.scope.partition == "aws" &&
    try(var.operator_inputs.mwaa_delivery, null) == null && try(var.operator_inputs.mwaa_version, null) == null &&
    try(var.operator_inputs.mwaa_environment_class, null) == null && try(var.warehouse_processing_design.mwaa, null) == null &&
    var.configuration == null &&
    sha256(var.mwaa_delivery_v2.release_json) == var.mwaa_delivery_v2.release_sha256 &&
    local.mwaa_review_v2.schema == "mwaa-release-review-v2" &&
    local.mwaa_review_v2.plan_sha256 == sha256(var.mwaa_delivery_v2.plan_json) &&
    local.mwaa_review_v2.owner_sha256 == sha256(var.mwaa_delivery_v2.owner_json) &&
    local.mwaa_review_v2.seal_sha256 == var.mwaa_delivery_v2.seal_sha256 &&
    var.mwaa_delivery_v2.seal_sha256 == sha256(var.mwaa_delivery_v2.seal_json) &&
    local.mwaa_seal_v2.schema == "mwaa-seal-observation-v2" &&
    local.mwaa_seal_v2.owner_sha256 == local.mwaa_review_v2.owner_sha256 &&
    local.mwaa_seal_v2.plan_sha256 == local.mwaa_review_v2.plan_sha256 &&
    local.mwaa_seal_v2.generation == var.mwaa_delivery_v2.generation &&
    jsonencode(local.mwaa_seal_v2.scope) == jsonencode(var.scope) &&
    local.mwaa_plan_v2.schema == "warehouse-dbt-publication-plan-v2" && local.mwaa_plan_v2.status == "HOLD" &&
    alltrue([for doc in [local.mwaa_review_v2, local.mwaa_plan_v2] :
      jsonencode(doc.scope) == jsonencode(var.scope) && doc.generation == var.mwaa_delivery_v2.generation &&
      jsonencode(doc.runtime) == jsonencode(var.mwaa_delivery_v2.runtime)
    ]) &&
    length(local.mwaa_plan_v2.reviewed_objects) == 9 && length(local.mwaa_plan_v2.bucket_policy.Statement) == 14 &&
    toset(keys(local.mwaa_plan_v2.writer_roles)) == toset(["Code", "Package", "JobConfig", "Trust"]) &&
    toset(keys(local.mwaa_plan_v2.code_sha256)) == toset([
      "warehouse_dbt.py", "warehouse_dbt_discovery.py", "warehouse_dbt_deployment.py", "data_jobs.py", "data_operations.py"
    ]), false
  )
}

output "mwaa_v2_review_status" {
  description = "No permission to schedule, deploy, write objects or provision MWAA."
  value       = module.composition.mwaa_v2_review_status
}
