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
  generic_actions = sort([for action in var.read_actions : action if var.s3_read == null || action != "s3:GetBucketLocation"])
  has_log_keys    = try(length(var.s3_read.kms_key_arns) > 0, false)
  role_name       = "${var.name_prefix}-role-${var.purpose}"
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
  dynamic "statement" {
    for_each = length(local.generic_actions) == 0 ? [] : [local.generic_actions]
    content {
      sid       = "VendorDocumentedReadOnly"
      actions   = statement.value
      resources = ["*"]
    }
  }

  dynamic "statement" {
    for_each = var.s3_read == null ? [] : [var.s3_read]
    content {
      sid       = "LogBucketLocation"
      actions   = ["s3:GetBucketLocation"]
      resources = sort(tolist(statement.value.bucket_arns))
    }
  }

  dynamic "statement" {
    for_each = var.s3_read == null ? [] : [var.s3_read]
    content {
      sid       = "LogBucketList"
      actions   = ["s3:ListBucket", "s3:ListBucketVersions"]
      resources = sort(tolist(statement.value.bucket_arns))
      condition {
        test     = "StringLike"
        variable = "s3:prefix"
        values   = sort(tolist(statement.value.prefixes))
      }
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
    for_each = local.has_log_keys ? [var.s3_read] : []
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

  dynamic "statement" {
    for_each = var.s3_read == null ? [true] : []
    content {
      sid       = "DenyObjectReadsOutsideNamedLogBuckets"
      effect    = "Deny"
      actions   = ["s3:GetObject", "s3:GetObjectVersion"]
      resources = ["*"]
    }
  }

  dynamic "statement" {
    for_each = var.s3_read == null ? [] : [var.s3_read]
    content {
      sid           = "DenyObjectReadsOutsideNamedLogBuckets"
      effect        = "Deny"
      actions       = ["s3:GetObject", "s3:GetObjectVersion"]
      not_resources = sort(flatten([for b in statement.value.bucket_arns : [for p in statement.value.prefixes : "${b}/${p}"]]))
    }
  }

  dynamic "statement" {
    for_each = local.has_log_keys ? [] : [true]
    content {
      sid       = "DenyDecryptOutsideNamedKeys"
      effect    = "Deny"
      actions   = ["kms:Decrypt"]
      resources = ["*"]
    }
  }

  dynamic "statement" {
    for_each = local.has_log_keys ? [var.s3_read] : []
    content {
      sid           = "DenyDecryptOutsideNamedKeys"
      effect        = "Deny"
      actions       = ["kms:Decrypt"]
      not_resources = sort(tolist(statement.value.kms_key_arns))
    }
  }

  dynamic "statement" {
    for_each = local.has_log_keys ? [var.s3_read] : []
    content {
      sid       = "DenyDecryptOutsideS3Service"
      effect    = "Deny"
      actions   = ["kms:Decrypt"]
      resources = sort(tolist(statement.value.kms_key_arns))
      condition {
        test     = "StringNotEquals"
        variable = "kms:ViaService"
        values   = ["s3.${statement.value.region}.amazonaws.com"]
      }
    }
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
