# SEC: pure identity-policy projection. This file attaches no IAM/S3/KMS policy.
# Caller must use a non-secret, independently bound C3 readback; never infer an issuer here.
variable "prefix_candidate" {
  type = object({
    purpose            = string
    prefix             = string
    role_arn           = string
    operation          = string
    bucket_key_enabled = bool
  })
  default = null
  validation {
    condition = var.prefix_candidate == null ? true : try(
      contains(["data-raw", "data-processed", "data-artifacts"], var.prefix_candidate.purpose) &&
      contains(["read_version", "put_singlepart"], var.prefix_candidate.operation) &&
      can(regex("^[a-z0-9][a-z0-9_-]*(/[a-z0-9][a-z0-9_-]*)*$", var.prefix_candidate.prefix)) &&
      length(var.prefix_candidate.prefix) <= 512 &&
      var.prefix_candidate.bucket_key_enabled != null &&
    can(regex("^arn:aws:iam::${var.aws_account_id}:role/[A-Za-z0-9_+=,.@/-]+$", var.prefix_candidate.role_arn)), false)
    error_message = "Choose one scoped role, bounded prefix and approved data operation."
  }
}
locals {
  pc             = var.prefix_candidate
  pc_bkt         = try(module.s3_purpose_buckets["inventory"].buckets[local.pc.purpose], null)
  pc_obj         = try("${local.pc_bkt.arn}/${local.pc.prefix}/*", null)
  pc_key_context = try(local.pc.bucket_key_enabled ? local.pc_bkt.arn : local.pc_obj, null)
  pc_statements = try([
    {
      Effect   = "Allow", Action = [local.pc.operation == "read_version" ? "s3:GetObjectVersion" : "s3:PutObject"],
      Resource = local.pc_obj,
      Condition = { StringEquals = local.pc.operation == "put_singlepart" ? {
        "s3:x-amz-server-side-encryption"                = "aws:kms",
        "s3:x-amz-server-side-encryption-aws-kms-key-id" = local.pc_bkt.kms_key_arn
      } : {} }
    },
    {
      Effect   = "Allow", Action = [local.pc.operation == "read_version" ? "kms:Decrypt" : "kms:GenerateDataKey"],
      Resource = local.pc_bkt.kms_key_arn,
      Condition = {
        StringEquals = merge({
          "kms:ViaService"    = "s3.ca-central-1.amazonaws.com",
          "kms:CallerAccount" = var.aws_account_id
        }, local.pc.bucket_key_enabled ? { "kms:EncryptionContext:aws:s3:arn" = local.pc_key_context } : {}),
        StringLike = local.pc.bucket_key_enabled ? {} : { "kms:EncryptionContext:aws:s3:arn" = local.pc_key_context }
      }
    }
  ], [])
}
output "prefix_policy_candidate" {
  # Omit empty condition operators; never publish an effective permission.
  value = var.prefix_candidate == null ? null : {
    role_arn = local.pc.role_arn
    proposed_json = jsonencode({
      Version = "2012-10-17", Statement = [
        for s in local.pc_statements : merge(
          { for k, v in s : k => v if k != "Condition" },
          { for label, entry in { Condition = { for op, fields in s.Condition : op => fields if length(fields) > 0 } } : label => entry if length(entry) > 0 }
        )
      ]
    })
    activation_permitted = false
  }
  precondition {
    condition = local.pc == null ? true : try(
      local.environment == "prod" && var.aws_account_id != "000000000000" &&
      local.pc_bkt.arn == "arn:aws:s3:::${local.pc_bkt.name}" &&
      local.pc_bkt.kms_key_arn == var.s3_inventory.key_ref.keys["data"].key_arn &&
      length(local.pc_statements) == 2 && local.pc_obj != null &&
      length(try(local.access[local.pc.purpose].readers, [])) == 0 &&
    length(try(local.access[local.pc.purpose].writers, [])) == 0, false)
    error_message = "Refuse a missing bucket, wrong data key, unscoped role or broad existing named grant."
  }
}
