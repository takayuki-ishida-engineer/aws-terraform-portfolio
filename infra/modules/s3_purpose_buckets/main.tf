# Customer-managed S3 bucket inventory (design page 1, "Amazon S3 - Bucket Inventory").
# Terraform State and Lambda artifacts keep their own Core modules (tfstate_bucket,
# s3_artifact_bucket); MWAA DAG storage (external owner) and the Security Lake bucket
# (service-created) are not created here.
#
# Every bucket: Object Ownership BucketOwnerEnforced (ACLs off), all four Block Public
# Access settings, default encryption, TLS 1.2+ only, versioning by default, noncurrent
# expiry and multipart cleanup. Cross-Region replication is out of scope (AGENTS.md).

locals {
  account_id = var.expected_scope.account_id
  region     = var.expected_scope.region
  partition  = var.expected_scope.partition

  names = { for k, _ in var.buckets : k => "${var.name_prefix}-s3-${k}" }
  arns  = { for k, n in local.names : k => "arn:${local.partition}:s3:::${n}" }

  # Writer principals per bucket; flattened for policy statements.
  service_principal = {
    cloudtrail  = "cloudtrail.amazonaws.com"
    config      = "config.amazonaws.com"
    access_logs = "logging.s3.amazonaws.com"
  }
  locked = { for k, b in var.buckets : k => b if b.object_lock != null }
}

resource "aws_s3_bucket" "this" {
  for_each = var.buckets

  bucket              = local.names[each.key]
  force_destroy       = false
  object_lock_enabled = each.value.object_lock != null

  tags = merge(each.value.backup_tier == null ? {} : { backup = each.value.backup_tier }, {
    Name    = local.names[each.key]
    service = "s3"
    purpose = each.key
  })

  # Data buckets are never removed by a routine apply. Removing one is an explicit
  # operator decision: empty it, remove this guard in a reviewed change, then destroy.
  lifecycle {
    prevent_destroy = true
  }
}

resource "aws_s3_bucket_ownership_controls" "this" {
  for_each = var.buckets
  bucket   = aws_s3_bucket.this[each.key].id
  rule {
    object_ownership = "BucketOwnerEnforced"
  }
}

resource "aws_s3_bucket_public_access_block" "this" {
  for_each                = var.buckets
  bucket                  = aws_s3_bucket.this[each.key].id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "this" {
  for_each = var.buckets
  bucket   = aws_s3_bucket.this[each.key].id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm     = each.value.encryption == "kms" ? "aws:kms" : "AES256"
      kms_master_key_id = each.value.encryption == "kms" ? each.value.kms_key_arn : null
    }
    # Bucket Key cuts KMS request cost for high-volume writers (Firehose, CloudTrail).
    bucket_key_enabled = each.value.encryption == "kms"
  }
}

resource "aws_s3_bucket_versioning" "this" {
  for_each = var.buckets
  bucket   = aws_s3_bucket.this[each.key].id
  versioning_configuration {
    status = each.value.versioning ? "Enabled" : "Suspended"
  }
}

resource "aws_s3_bucket_object_lock_configuration" "this" {
  for_each = local.locked
  bucket   = aws_s3_bucket.this[each.key].id
  rule {
    default_retention {
      mode = each.value.object_lock.mode
      days = each.value.object_lock.days
    }
  }
  depends_on = [aws_s3_bucket_versioning.this]
}

resource "aws_s3_bucket_lifecycle_configuration" "this" {
  for_each = var.buckets
  bucket   = aws_s3_bucket.this[each.key].id

  rule {
    id     = "cleanup"
    status = "Enabled"
    filter {}

    abort_incomplete_multipart_upload {
      days_after_initiation = each.value.lifecycle.abort_multipart_days
    }

    dynamic "noncurrent_version_expiration" {
      for_each = each.value.versioning ? [1] : []
      content {
        noncurrent_days = each.value.lifecycle.noncurrent_days
      }
    }

    dynamic "transition" {
      for_each = each.value.lifecycle.transition_ia_days == null ? [] : [each.value.lifecycle.transition_ia_days]
      content {
        days          = transition.value
        storage_class = "STANDARD_IA"
      }
    }

    dynamic "transition" {
      for_each = each.value.lifecycle.transition_glacier_ir_days == null ? [] : [each.value.lifecycle.transition_glacier_ir_days]
      content {
        days          = transition.value
        storage_class = "GLACIER_IR"
      }
    }

    dynamic "expiration" {
      for_each = each.value.lifecycle.expiration_days == null ? [] : [each.value.lifecycle.expiration_days]
      content {
        days = expiration.value
      }
    }
  }

  depends_on = [aws_s3_bucket_versioning.this]
}

resource "aws_s3_bucket_logging" "this" {
  for_each      = { for k, b in var.buckets : k => b if b.access_log_purpose != null }
  bucket        = aws_s3_bucket.this[each.key].id
  target_bucket = aws_s3_bucket.this[each.value.access_log_purpose].id
  target_prefix = "${each.key}/"
}

resource "aws_s3_bucket_notification" "this" {
  for_each    = { for k, b in var.buckets : k => b if b.eventbridge }
  bucket      = aws_s3_bucket.this[each.key].id
  eventbridge = true
}

data "aws_iam_policy_document" "this" {
  for_each = var.buckets

  statement {
    sid       = "DenyInsecureTransport"
    effect    = "Deny"
    actions   = ["s3:*"]
    resources = [local.arns[each.key], "${local.arns[each.key]}/*"]
    principals {
      type        = "*"
      identifiers = ["*"]
    }
    condition {
      test     = "Bool"
      variable = "aws:SecureTransport"
      values   = ["false"]
    }
  }

  statement {
    sid       = "DenyOutdatedTls"
    effect    = "Deny"
    actions   = ["s3:*"]
    resources = [local.arns[each.key], "${local.arns[each.key]}/*"]
    principals {
      type        = "*"
      identifiers = ["*"]
    }
    condition {
      test     = "NumericLessThan"
      variable = "s3:TlsVersion"
      values   = ["1.2"]
    }
  }

  # A writer that names a KMS key must name this bucket's key; omitted headers fall back
  # to the default encryption above.
  dynamic "statement" {
    for_each = each.value.encryption == "kms" ? [1] : []
    content {
      sid       = "DenyOtherKmsKey"
      effect    = "Deny"
      actions   = ["s3:PutObject"]
      resources = ["${local.arns[each.key]}/*"]
      principals {
        type        = "*"
        identifiers = ["*"]
      }
      condition {
        test     = "StringNotEqualsIfExists"
        variable = "s3:x-amz-server-side-encryption-aws-kms-key-id"
        values   = [each.value.kms_key_arn]
      }
    }
  }

  dynamic "statement" {
    for_each = length(each.value.readers) == 0 ? [] : [1]
    content {
      sid       = "AllowNamedReaders"
      effect    = "Allow"
      actions   = ["s3:GetObject", "s3:GetObjectVersion", "s3:ListBucket"]
      resources = [local.arns[each.key], "${local.arns[each.key]}/*"]
      principals {
        type        = "AWS"
        identifiers = sort(tolist(each.value.readers))
      }
    }
  }

  dynamic "statement" {
    for_each = length(each.value.writers) == 0 ? [] : [1]
    content {
      sid       = "AllowNamedWriters"
      effect    = "Allow"
      actions   = ["s3:PutObject", "s3:AbortMultipartUpload"]
      resources = ["${local.arns[each.key]}/*"]
      principals {
        type        = "AWS"
        identifiers = sort(tolist(each.value.writers))
      }
    }
  }

  # Service delivery (CloudTrail, Config, server access logging). AWS documents these
  # bucket policy statements; aws:SourceAccount (and aws:SourceArn when given) prevents
  # the confused-deputy case.
  dynamic "statement" {
    for_each = { for i, w in each.value.service_writers : "${w.service}-${i}" => w if w.service != "access_logs" }
    content {
      sid       = "AllowAclCheck${replace(title(replace(statement.key, "/[-_]/", " ")), " ", "")}"
      effect    = "Allow"
      actions   = ["s3:GetBucketAcl", "s3:ListBucket"]
      resources = [local.arns[each.key]]
      principals {
        type        = "Service"
        identifiers = [local.service_principal[statement.value.service]]
      }
      condition {
        test     = "StringEquals"
        variable = "aws:SourceAccount"
        values   = [local.account_id]
      }
      dynamic "condition" {
        for_each = length(statement.value.source_arns) == 0 ? [] : [1]
        content {
          test     = "ArnLike"
          variable = "aws:SourceArn"
          values   = statement.value.source_arns
        }
      }
    }
  }

  dynamic "statement" {
    for_each = { for i, w in each.value.service_writers : "${w.service}-${i}" => w }
    content {
      sid       = "AllowDelivery${replace(title(replace(statement.key, "/[-_]/", " ")), " ", "")}"
      effect    = "Allow"
      actions   = ["s3:PutObject"]
      resources = ["${local.arns[each.key]}/${statement.value.prefix}${statement.value.prefix == "" ? "" : "/"}${statement.value.service == "access_logs" ? "*" : "AWSLogs/${local.account_id}/*"}"]
      principals {
        type        = "Service"
        identifiers = [local.service_principal[statement.value.service]]
      }
      condition {
        test     = "StringEquals"
        variable = "aws:SourceAccount"
        values   = [local.account_id]
      }
      dynamic "condition" {
        for_each = length(statement.value.source_arns) == 0 ? [] : [1]
        content {
          test     = "ArnLike"
          variable = "aws:SourceArn"
          values   = statement.value.source_arns
        }
      }
    }
  }
}

resource "aws_s3_bucket_policy" "this" {
  for_each = var.buckets
  bucket   = aws_s3_bucket.this[each.key].id
  policy   = data.aws_iam_policy_document.this[each.key].json

  depends_on = [aws_s3_bucket_public_access_block.this]
}
