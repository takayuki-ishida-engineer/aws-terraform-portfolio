# =============================================================================
# Cross-account read role for a SaaS observability / SIEM vendor (pass 11).
#
# One role per vendor and environment account. The vendor assumes it from the AWS
# principals it documents, always with its external ID (confused-deputy protection,
# IAM User Guide "access to AWS accounts owned by third parties"). The role:
# - allows only the read actions the vendor documents (passed in, validated as
#   read-only), plus optional object reads on named log buckets;
# - explicitly denies data-plane reads and secret reads even if a broader policy is
#   attached later (defense in depth: S3 objects outside s3_read, DynamoDB items,
#   Kinesis records, SQS messages, Secrets Manager values, SSM parameters, Lambda
#   code, KMS decrypt outside S3);
# - keeps sessions to one hour (the AWS default; vendors re-assume on expiry).
# No access keys are created: every vendor here supports role delegation, and
# access-key integrations would put a secret in Terraform state (Secrets Manager
# approach A forbids that).
# =============================================================================

locals {
  role_name = "${var.name_prefix}-role-${var.purpose}"
}

data "aws_iam_policy_document" "trust" {
  statement {
    sid     = "VendorAssumeWithExternalId"
    actions = ["sts:AssumeRole"]
    principals {
      type        = "AWS"
      identifiers = sort(tolist(var.vendor.principal_arns))
    }
    condition {
      test     = "StringEquals"
      variable = "sts:ExternalId"
      values   = [var.vendor.external_id]
    }
  }
}

data "aws_iam_policy_document" "read" {
  statement {
    sid       = "VendorDocumentedReadOnly"
    actions   = sort(tolist(var.read_actions))
    resources = ["*"]
  }

  dynamic "statement" {
    for_each = var.s3_read == null ? [] : [var.s3_read]
    content {
      sid       = "LogBucketList"
      actions   = ["s3:GetBucketLocation", "s3:ListBucket", "s3:ListBucketVersions"]
      resources = sort(tolist(statement.value.bucket_arns))
    }
  }

  dynamic "statement" {
    for_each = var.s3_read == null ? [] : [var.s3_read]
    content {
      sid       = "LogObjectRead"
      actions   = ["s3:GetObject", "s3:GetObjectVersion"]
      resources = sort(flatten([for b in statement.value.bucket_arns : [for p in statement.value.prefixes : "${b}/${p}"]]))
    }
  }

  dynamic "statement" {
    for_each = var.s3_read == null || length(try(var.s3_read.kms_key_arns, [])) == 0 ? [] : [var.s3_read]
    content {
      sid       = "LogObjectDecryptViaS3"
      actions   = ["kms:Decrypt"]
      resources = sort(tolist(statement.value.kms_key_arns))
      condition {
        test     = "StringEquals"
        variable = "kms:ViaService"
        values   = ["s3.${statement.value.region}.amazonaws.com"]
      }
    }
  }
}

data "aws_iam_policy_document" "deny" {
  statement {
    sid    = "DenyDataPlaneAndSecretReads"
    effect = "Deny"
    actions = [
      "dynamodb:BatchGetItem", "dynamodb:GetItem", "dynamodb:Query", "dynamodb:Scan",
      "kinesis:GetRecords", "kinesis:GetShardIterator", "sqs:ReceiveMessage",
      "secretsmanager:GetSecretValue", "ssm:GetParameter", "ssm:GetParameters", "ssm:GetParametersByPath",
      "lambda:GetFunction", "redshift-data:GetStatementResult", "athena:GetQueryResults",
      "glue:GetTable*", "rds-db:connect", "ec2:GetPasswordData",
    ]
    resources = ["*"]
  }
  statement {
    sid           = "DenyObjectReadsOutsideNamedLogBuckets"
    effect        = "Deny"
    actions       = ["s3:GetObject", "s3:GetObjectVersion"]
    not_resources = var.s3_read == null ? ["arn:aws:s3:::${local.role_name}-no-bucket/none"] : sort(flatten([for b in var.s3_read.bucket_arns : [for p in var.s3_read.prefixes : "${b}/${p}"]]))
  }
  statement {
    sid           = "DenyDecryptOutsideNamedKeys"
    effect        = "Deny"
    actions       = ["kms:Decrypt"]
    not_resources = var.s3_read == null || length(try(var.s3_read.kms_key_arns, [])) == 0 ? ["arn:aws:kms:*:000000000000:key/00000000-0000-0000-0000-000000000000"] : sort(tolist(var.s3_read.kms_key_arns))
  }
}

resource "aws_iam_role" "this" {
  name                 = local.role_name
  description          = "Cross-account read role for the ${var.purpose} integration (vendor-assumed, external ID required)"
  assume_role_policy   = data.aws_iam_policy_document.trust.json
  max_session_duration = 3600
  permissions_boundary = var.permissions_boundary_arn
  tags                 = merge(var.tags, { Name = local.role_name, service = "role" })
}

resource "aws_iam_role_policy" "read" {
  name   = "${var.name_prefix}-policy-${var.purpose}-read"
  role   = aws_iam_role.this.id
  policy = data.aws_iam_policy_document.read.json
}

resource "aws_iam_role_policy" "deny" {
  name   = "${var.name_prefix}-policy-${var.purpose}-deny"
  role   = aws_iam_role.this.id
  policy = data.aws_iam_policy_document.deny.json
}
