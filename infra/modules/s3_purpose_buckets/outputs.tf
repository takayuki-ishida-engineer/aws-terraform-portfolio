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
  description = "Key policy grants the KMS root must add before a service writes to an SSE-KMS bucket (CloudTrail encrypts log files itself; Config and the named roles need GenerateDataKey). Returned as data; this module never edits a key policy."
  value = flatten([for k, b in var.buckets : [for w in b.service_writers : {
    bucket      = k
    kms_key_arn = b.kms_key_arn
    principal   = local.service_principal[w.service]
    actions     = ["kms:GenerateDataKey*", "kms:DescribeKey"]
    condition   = { "aws:SourceAccount" = local.account_id }
  } if b.encryption == "kms" && w.service != "access_logs"]])
}
