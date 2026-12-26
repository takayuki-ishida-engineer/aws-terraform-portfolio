output "buckets" {
  description = "Per purpose: bucket name, ARN, encryption and KMS key (null for SSE-S3). Consumers bind to these by purpose, never by a guessed name."
  value = { for k, b in var.buckets : k => {
    name        = aws_s3_bucket.this[k].bucket
    arn         = aws_s3_bucket.this[k].arn
    encryption  = b.encryption
    kms_key_arn = b.encryption == "kms" ? b.kms_key_arn : null
    object_lock = b.object_lock
  } }
}

output "required_kms_key_policy_statements" {
  description = "Incomplete legacy KMS policy requirements for configured service writers; not a deployable key policy or permission. Source-specific key-policy conditions, named-role grants and encryption context must be resolved by the KMS owner before activation."
  value = flatten([for k, b in var.buckets : [for w in b.service_writers : {
    bucket      = k
    kms_key_arn = b.kms_key_arn
    principal   = local.service_principal[w.service]
    actions     = ["kms:GenerateDataKey*", "kms:DescribeKey"]
    condition   = { "aws:SourceAccount" = local.account_id }
  } if b.encryption == "kms" && contains(["cloudtrail", "config", "log_delivery"], w.service) && length(w.source_arns) > 0]])
}

output "failure_delivery_bindings" {
  description = "Selected failure routes only. Role names are desired identities pending independent binding."
  value = {
    for purpose, route in local.failure_routes : purpose => {
      bucket_arn  = aws_s3_bucket.this["delivery-failures"].arn
      kms_key_arn = var.buckets["delivery-failures"].kms_key_arn
      prefix      = route.prefix
      role_arn    = route.role_arn
    }
  }
}
