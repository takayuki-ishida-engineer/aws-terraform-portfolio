# Regional and account-wide defaults that hold even when a single resource forgets a
# setting. One State per account and Region may own them: every resource here is an
# account singleton. The launch templates, buckets and volumes of the project keep their
# own explicit settings; these defaults catch everything else.
#
# Existing instances, public snapshots and buckets are not changed by a default. The
# inventory of non-compliant existing resources comes from Config and Security Hub.
#
# Evidence: EC2 User Guide "Configure instance metadata options" (account default),
# VPC User Guide "Block public access to VPCs and subnets" (block-ingress keeps NAT
# gateway egress), Systems Manager User Guide "Block public sharing for SSM documents",
# provider documentation hashicorp/aws 6.72.0.

resource "aws_ec2_instance_metadata_defaults" "this" {
  http_endpoint               = "enabled"
  http_tokens                 = "required"
  http_put_response_hop_limit = 1
  instance_metadata_tags      = "disabled"
}

resource "aws_ebs_encryption_by_default" "this" {
  enabled = true
}

resource "aws_ebs_default_kms_key" "this" {
  key_arn = var.ebs_key_arn
}

resource "aws_ebs_snapshot_block_public_access" "this" {
  state = "block-all-sharing"
}

resource "aws_ec2_image_block_public_access" "this" {
  state = "block-new-sharing"
}

resource "aws_ec2_serial_console_access" "this" {
  enabled = false
}

# The workload VPC takes no request from an internet gateway: CloudFront, API Gateway and
# Cognito stand outside the VPC, and the NAT gateways only open connections outwards.
resource "aws_vpc_block_public_access_options" "this" {
  internet_gateway_block_mode = "block-ingress"
}

resource "aws_s3_account_public_access_block" "this" {
  account_id              = var.scope.account_id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_ssm_service_setting" "document_sharing" {
  setting_id    = "/ssm/documents/console/public-sharing-permission"
  setting_value = "Disable"
}

# The design has no IAM user. The policy stands for an emergency user only.
resource "aws_iam_account_password_policy" "this" {
  minimum_password_length        = 16
  require_lowercase_characters   = true
  require_uppercase_characters   = true
  require_numbers                = true
  require_symbols                = true
  allow_users_to_change_password = true
  max_password_age               = 90
  password_reuse_prevention      = 24
  hard_expiry                    = false
}
