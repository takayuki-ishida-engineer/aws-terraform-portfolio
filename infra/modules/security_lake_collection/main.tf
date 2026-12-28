# Security Lake of the PROD account: long-term OCSF store of the security sources and
# the main path to the selected SIEM. The fixture-only security_lake module stays
# unchanged.
#
# Lifecycle is an explicit state, because switching the lake off in AWS leaves the
# bucket, the Glue catalog and the Lake Formation grants behind:
#   active   lake and sources exist
#   retired  the lake stays with its data and key, no source writes to it. A later
#            return to active uses the same lake.
# There is no "deleted" state. Purging the data is a separate, approved operation with
# its own record. prevent_destroy stops every plan that would remove the lake.
#
# Security Lake creates and owns its bucket, Glue database, Glue tables and Lake
# Formation permissions. Terraform must not adopt or change them; readers use the
# outputs below.
#
# Evidence: Security Lake User Guide "Collecting data from AWS services", "Disabling
# Security Lake"; provider documentation hashicorp/aws 6.72.0.

locals {
  prefix = "${var.scope.project}-${var.scope.environment}"
  active = var.lifecycle_state == "active"
}

# Security Lake assumes this role to register partitions in the Glue catalog.
resource "aws_iam_role" "meta_store" {
  name                 = "${local.prefix}-role-sec-lake-metastore"
  max_session_duration = 3600
  permissions_boundary = var.permissions_boundary_arn
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRole"
      Principal = { Service = "lambda.amazonaws.com" }
    }]
  })
  tags = { Name = "${local.prefix}-role-sec-lake-metastore", service = "role" }
}

resource "aws_iam_role_policy_attachment" "meta_store" {
  role       = aws_iam_role.meta_store.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonSecurityLakeMetastoreManager"
}

resource "aws_securitylake_data_lake" "this" {
  meta_store_manager_role_arn = aws_iam_role.meta_store.arn

  configuration {
    region = var.scope.region
    encryption_configuration {
      kms_key_id = var.kms_key_arn
    }
    lifecycle_configuration {
      transition {
        days          = 60
        storage_class = "ONEZONE_IA"
      }
      expiration {
        days = var.retention_days
      }
    }
  }

  tags       = { Name = "${local.prefix}-securitylake", service = "securitylake" }
  depends_on = [aws_iam_role_policy_attachment.meta_store]

  lifecycle {
    prevent_destroy = true
  }
}

resource "aws_securitylake_aws_log_source" "this" {
  for_each = local.active ? var.sources : toset([])

  source {
    accounts       = var.collected_account_ids
    regions        = [var.scope.region]
    source_name    = each.value
    source_version = "2.0"
  }
  depends_on = [aws_securitylake_data_lake.this]
}
