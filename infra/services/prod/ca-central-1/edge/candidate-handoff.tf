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

output "origin_receipt_check" {
  # C3 supplies the independent digest of the specified Terraform jsonencode projection.
  value = { activation_permitted = false, status = var.prepared_origin == null ? "INPUT_REQUIRED" : "BLOCKED" }
  precondition {
    condition = var.prepared_origin == null ? var.binding_witness == null : try(
      var.binding_witness.input_sha256 == sha256(jsonencode({
        scope = var.scope, generation = var.binding_witness.generation, prepared_origin = var.prepared_origin
    })), false)
    error_message = "Require the reviewer's independently approved origin/scope/generation projection."
  }
}
