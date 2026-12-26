output "lake" {
  description = "Identity and state for subscribers and warehouse readers. The bucket, catalog and grants belong to the service."
  value = {
    arn                = aws_securitylake_data_lake.this.arn
    s3_bucket_arn      = aws_securitylake_data_lake.this.s3_bucket_arn
    kms_key_arn        = var.kms_key_arn
    lifecycle_state    = var.lifecycle_state
    sources            = sort(keys(aws_securitylake_aws_log_source.this))
    accounts           = sort(tolist(var.collected_account_ids))
    organization_trail = var.organization_trail_arn
    glue_owner         = "securitylake.amazonaws.com"
  }
}
