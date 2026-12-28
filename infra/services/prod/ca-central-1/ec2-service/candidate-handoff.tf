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

variable "compute_reference" {
  default = null
  type = object({
    generation             = string
    ami_owner              = string
    manifest_sha256        = string
    ami_id                 = string
    ami_arch               = string
    zone_by_private_subnet = map(string)
    allowed_sg_ids         = set(string)
    profile_arn            = string
    lt_version             = number
    key_ref_id             = string
    backend_ref_id         = string
  })
}
output "compute_receipt_check" {
  value = { activation_permitted = false, status = var.prepared == null ? "INPUT_REQUIRED" : "BLOCKED" }
  precondition {
    condition = var.prepared == null ? (var.compute_reference == null && var.binding_witness == null) : try(
      var.compute_reference.generation == var.binding_witness.generation &&
      var.compute_reference.ami_owner == var.scope.account_id && var.compute_reference.ami_arch == "arm64" &&
      trimspace(var.compute_reference.key_ref_id) != "" && trimspace(var.compute_reference.backend_ref_id) != "" &&
      var.compute_reference.manifest_sha256 == var.verified_ami.manifest_sha256 &&
      var.compute_reference.ami_id == var.prepared.ami_id && var.compute_reference.profile_arn == var.prepared.instance_profile_arn &&
      toset(keys(var.compute_reference.zone_by_private_subnet)) == toset(var.prepared.private_subnet_ids) &&
      length(toset(values(var.compute_reference.zone_by_private_subnet))) == 2 &&
      length(setsubtract(toset(var.prepared.security_group_ids), var.compute_reference.allowed_sg_ids)) == 0 &&
      var.compute_reference.lt_version == var.lt_version && !try(var.operator_inputs.schedule.enabled, false) &&
    var.binding_witness.input_sha256 == sha256(jsonencode({ scope = var.scope, generation = var.binding_witness.generation, prepared = var.prepared, reference = var.compute_reference })), false)
    error_message = "The reviewed network, IAM, key, backend, AMI, LT and closed capacity must describe one generation."
  }
}

output "schedule_closed" {
  value = false
  precondition {
    condition     = !try(coalesce(var.operator_inputs.schedule.enabled, false), false)
    error_message = "Scheduled capacity changes stay disabled, including when no AMI is prepared."
  }
}
