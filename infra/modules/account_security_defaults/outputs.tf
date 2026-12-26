output "settings" {
  description = "Configured account and Region defaults, input of the readback before activation."
  value = {
    metadata_tokens        = aws_ec2_instance_metadata_defaults.this.http_tokens
    metadata_hop_limit     = aws_ec2_instance_metadata_defaults.this.http_put_response_hop_limit
    ebs_encryption         = aws_ebs_encryption_by_default.this.enabled
    ebs_key_arn            = aws_ebs_default_kms_key.this.key_arn
    snapshot_sharing       = aws_ebs_snapshot_block_public_access.this.state
    image_sharing          = aws_ec2_image_block_public_access.this.state
    serial_console         = aws_ec2_serial_console_access.this.enabled
    internet_gateway_mode  = aws_vpc_block_public_access_options.this.internet_gateway_block_mode
    s3_public_access_block = alltrue([aws_s3_account_public_access_block.this.block_public_acls, aws_s3_account_public_access_block.this.block_public_policy, aws_s3_account_public_access_block.this.ignore_public_acls, aws_s3_account_public_access_block.this.restrict_public_buckets])
    document_sharing       = aws_ssm_service_setting.document_sharing.setting_value
  }
}
