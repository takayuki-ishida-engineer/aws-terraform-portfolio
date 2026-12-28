# PROD serverless API: reviewed artifact boundary and the operational stack behind it.
locals {
  environment = "prod"
  region      = "ca-central-1"
  name_prefix = "${var.scope.project}-${local.environment}"
}
variable "scope" {
  type     = object({ project = string, environment = string, partition = string, account_id = string, region = string })
  nullable = false
  validation {
    condition     = var.scope.environment == "prod" && var.scope.partition == "aws" && var.scope.region == "ca-central-1" && can(regex("^[0-9]{12}$", var.scope.account_id)) && trimspace(var.scope.project) != ""
    error_message = "Use only the reviewed PROD scope in ca-central-1."
  }
}

# 公開してよい参照座標のみ。秘密・生ログ・stateは入力しない。
variable "binding_witness" {
  default = null
  type = object({
    scope        = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    generation   = string
    producer     = string
    reviewer     = string
    receipt_id   = string
    evaluated_at = string
    valid_from   = string
    valid_until  = string
    input_sha256 = string
  })
  validation {
    condition = var.binding_witness == null ? true : try(
      var.binding_witness.scope == var.scope &&
      var.scope.environment == "prod" && var.scope.region == "ca-central-1" && var.scope.partition == "aws" &&
      trimspace(var.binding_witness.generation) != "" && trimspace(var.binding_witness.receipt_id) != "" &&
      trimspace(var.binding_witness.producer) != "" && trimspace(var.binding_witness.reviewer) != "" &&
      var.binding_witness.producer != var.binding_witness.reviewer &&
      timecmp(var.binding_witness.valid_from, var.binding_witness.evaluated_at) <= 0 &&
      timecmp(var.binding_witness.evaluated_at, var.binding_witness.valid_until) < 0 &&
    can(regex("^[0-9a-f]{64}$", var.binding_witness.input_sha256)), false)
    error_message = "Require coherent scoped review metadata, independent roles, generation and validity."
  }
}

variable "artifact_receipt" {
  default = null
  type = object({
    account_id  = string
    region      = string
    bucket      = string
    key         = string
    version_id  = string
    sha256      = string
    cmk_arn     = string
    generation  = string
    kms_domains = map(object({ key_arn = string, alias_name = string }))
  })
}
output "artifact_candidate" {
  value = { activation_permitted = false, status = var.artifact_receipt == null ? "INPUT_REQUIRED" : "BLOCKED" }
  precondition {
    condition = var.artifact_receipt == null ? var.binding_witness == null : try(
      var.artifact_receipt.generation == var.binding_witness.generation &&
      var.artifact_receipt.account_id == var.scope.account_id && var.artifact_receipt.region == local.region &&
      var.artifact_receipt.bucket == "${local.name_prefix}-s3-artifact" && var.artifact_receipt.key == "lambda/function.zip" &&
      var.artifact_receipt.version_id == trimspace(var.artifact_receipt.version_id) &&
      !contains(["", "null", "latest"], lower(var.artifact_receipt.version_id)) &&
      can(regex("^[a-f0-9]{64}$", var.artifact_receipt.sha256)) &&
      toset(keys(var.artifact_receipt.kms_domains)) == toset(["logs", "data", "ops", "security", "backup", "eks-secrets"]) &&
      length(distinct([for k in var.artifact_receipt.kms_domains : k.key_arn])) == 6 &&
      alltrue([for d, k in var.artifact_receipt.kms_domains :
        k.alias_name == "alias/${local.name_prefix}-kms-${d}" &&
      can(regex("^arn:aws:kms:ca-central-1:${var.scope.account_id}:key/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", k.key_arn))]) &&
      var.artifact_receipt.cmk_arn == var.artifact_receipt.kms_domains["data"].key_arn &&
    var.binding_witness.input_sha256 == sha256(jsonencode({ scope = var.scope, generation = var.binding_witness.generation, artifact_receipt = var.artifact_receipt })), false)
    error_message = "Require a versioned, scoped ZIP and an independently reviewed SA06/B293 generation."
  }
}

# The operational stack has no instance until the reviewed ZIP and key references are both supplied.
module "serverless_api" {
  count                    = var.artifact_receipt != null && var.artifact_key_ref != null ? 1 : 0
  source                   = "../../../../stacks/serverless-api"
  permissions_boundary_arn = try(var.role_boundaries.service, null)
  environment              = local.environment
  artifact_key_ref         = var.artifact_key_ref
  aws_account_id           = var.aws_account_id
  project                  = var.project
  artifact_key             = var.artifact_key
  artifact_object_version  = var.artifact_object_version
  lambda_runtime           = var.lambda_runtime
  lambda_handler           = var.lambda_handler
  enable_secret_read       = var.enable_secret_read
  log_deletion_protection  = var.log_deletion_protection
}

output "deployment_binding_check" {
  value = "BLOCKED"
  precondition {
    condition = length(module.serverless_api) == 0 ? true : try(
      var.scope.account_id == var.aws_account_id && var.scope.project == var.project &&
      var.artifact_key_ref.keys == var.artifact_receipt.kms_domains &&
      var.artifact_receipt.key == var.artifact_key &&
      var.artifact_receipt.version_id == var.artifact_object_version &&
      var.lambda_runtime == "python3.13" && var.lambda_handler == "main.handler" &&
    var.log_deletion_protection && !var.enable_secret_read, false)
    error_message = "Do not attach the operational stack before the separately approved artifact generation."
  }
}
