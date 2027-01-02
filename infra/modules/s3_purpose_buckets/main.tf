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
    # Documented principals of the vended log service and of load balancers in every Region.
    log_delivery = "delivery.logs.amazonaws.com"
    elb          = "logdelivery.elasticloadbalancing.amazonaws.com"
  }
  failure_routes = {
    for purpose in try(var.buckets["delivery-failures"].failure_delivery_purposes, toset([])) : purpose => {
      role_arn   = "arn:aws:iam::${local.account_id}:role/${var.name_prefix}-role-firehose-${purpose}"
      prefix     = purpose == "nr-metrics" ? "${var.name_prefix}/nr-metrics" : purpose
      bucket_arn = local.arns["delivery-failures"]
    }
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
    blocked_encryption_types = ["SSE-C"]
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

  depends_on = [aws_s3_bucket_policy.this, aws_s3_bucket_ownership_controls.this, aws_s3_bucket_server_side_encryption_configuration.this]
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

  # Absent headers use the bucket default. Reject explicit overrides and partial KMS headers.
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
        test     = "Null"
        variable = "s3:x-amz-server-side-encryption-aws-kms-key-id"
        values   = ["false"]
      }
      condition {
        test     = "StringNotEquals"
        variable = "s3:x-amz-server-side-encryption-aws-kms-key-id"
        values   = [each.value.kms_key_arn]
      }
    }
  }

  dynamic "statement" {
    for_each = each.value.encryption == "kms" ? [1] : []
    content {
      sid       = "DenyExplicitNonKms"
      effect    = "Deny"
      actions   = ["s3:PutObject"]
      resources = ["${local.arns[each.key]}/*"]
      principals {
        type        = "*"
        identifiers = ["*"]
      }
      condition {
        test     = "Null"
        variable = "s3:x-amz-server-side-encryption"
        values   = ["false"]
      }
      condition {
        test     = "StringNotEquals"
        variable = "s3:x-amz-server-side-encryption"
        values   = ["aws:kms"]
      }
    }
  }

  dynamic "statement" {
    for_each = each.value.encryption == "kms" ? [1] : []
    content {
      sid       = "DenyKmsWithoutKey"
      effect    = "Deny"
      actions   = ["s3:PutObject"]
      resources = ["${local.arns[each.key]}/*"]
      principals {
        type        = "*"
        identifiers = ["*"]
      }
      condition {
        test     = "StringEquals"
        variable = "s3:x-amz-server-side-encryption"
        values   = ["aws:kms"]
      }
      condition {
        test     = "Null"
        variable = "s3:x-amz-server-side-encryption-aws-kms-key-id"
        values   = ["true"]
      }
    }
  }

  dynamic "statement" {
    for_each = each.value.encryption == "kms" ? [1] : []
    content {
      sid       = "DenyKeyWithoutAlgorithm"
      effect    = "Deny"
      actions   = ["s3:PutObject"]
      resources = ["${local.arns[each.key]}/*"]
      principals {
        type        = "*"
        identifiers = ["*"]
      }
      condition {
        test     = "Null"
        variable = "s3:x-amz-server-side-encryption-aws-kms-key-id"
        values   = ["false"]
      }
      condition {
        test     = "Null"
        variable = "s3:x-amz-server-side-encryption"
        values   = ["true"]
      }
    }
  }

  dynamic "statement" {
    for_each = each.value.encryption == "s3" ? [1] : []
    content {
      sid       = "DenyExplicitNonS3"
      effect    = "Deny"
      actions   = ["s3:PutObject"]
      resources = ["${local.arns[each.key]}/*"]
      principals {
        type        = "*"
        identifiers = ["*"]
      }
      condition {
        test     = "Null"
        variable = "s3:x-amz-server-side-encryption"
        values   = ["false"]
      }
      condition {
        test     = "StringNotEquals"
        variable = "s3:x-amz-server-side-encryption"
        values   = ["AES256"]
      }
    }
  }

  dynamic "statement" {
    for_each = each.value.encryption == "s3" ? [1] : []
    content {
      sid       = "DenyKmsHeaderOnS3"
      effect    = "Deny"
      actions   = ["s3:PutObject"]
      resources = ["${local.arns[each.key]}/*"]
      principals {
        type        = "*"
        identifiers = ["*"]
      }
      condition {
        test     = "Null"
        variable = "s3:x-amz-server-side-encryption-aws-kms-key-id"
        values   = ["false"]
      }
    }
  }

  dynamic "statement" {
    for_each = length(each.value.readers) == 0 ? [] : [1]
    content {
      sid       = "AllowNamedReaders"
      effect    = "Allow"
      actions   = each.key == "audit" ? ["s3:GetObject", "s3:GetObjectVersion"] : ["s3:GetObject", "s3:GetObjectVersion", "s3:ListBucket"]
      resources = each.key == "audit" ? ["${local.arns[each.key]}/AWSLogs/${local.account_id}/*"] : [local.arns[each.key], "${local.arns[each.key]}/*"]
      principals {
        type        = "AWS"
        identifiers = sort(tolist(each.value.readers))
      }
    }
  }

  # Readers of the audit bucket list and read the records of this account only.
  dynamic "statement" {
    for_each = each.key == "audit" && length(each.value.readers) > 0 ? [1] : []
    content {
      sid       = "AllowNamedReadersList"
      effect    = "Allow"
      actions   = ["s3:ListBucket"]
      resources = [local.arns[each.key]]
      principals {
        type        = "AWS"
        identifiers = sort(tolist(each.value.readers))
      }
      condition {
        test     = "StringLike"
        variable = "s3:prefix"
        values   = ["AWSLogs/${local.account_id}/*"]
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

  dynamic "statement" {
    for_each = each.key == "delivery-failures" ? local.failure_routes : {}
    content {
      sid       = "B08B2FailureBucket${index(["logs", "siem", "nr-metrics"], statement.key)}"
      effect    = "Allow"
      actions   = ["s3:GetBucketLocation", "s3:ListBucket", "s3:ListBucketMultipartUploads"]
      resources = [statement.value.bucket_arn]
      principals {
        type        = "AWS"
        identifiers = ["arn:aws:iam::${local.account_id}:root"]
      }
      condition {
        test     = "ArnEquals"
        variable = "aws:PrincipalArn"
        values   = [statement.value.role_arn]
      }
    }
  }

  dynamic "statement" {
    for_each = each.key == "delivery-failures" ? local.failure_routes : {}
    content {
      sid     = "B08B2FailureObjects${index(["logs", "siem", "nr-metrics"], statement.key)}"
      effect  = "Allow"
      actions = ["s3:GetObject", "s3:PutObject", "s3:AbortMultipartUpload"]
      resources = [
        "${statement.value.bucket_arn}/${statement.value.prefix}/failed/*",
        "${statement.value.bucket_arn}/${statement.value.prefix}/error/*",
      ]
      principals {
        type        = "AWS"
        identifiers = ["arn:aws:iam::${local.account_id}:root"]
      }
      condition {
        test     = "ArnEquals"
        variable = "aws:PrincipalArn"
        values   = [statement.value.role_arn]
      }
    }
  }

  # Empty audit source lists grant nothing. Access log sources come from the inventory.
  dynamic "statement" {
    for_each = { for i, w in each.value.service_writers : tostring(i) => w if contains(["cloudtrail", "config"], w.service) && length(w.source_arns) > 0 }
    content {
      sid       = "AllowAclCheck${statement.key}"
      effect    = "Allow"
      actions   = statement.value.service == "config" ? ["s3:GetBucketAcl", "s3:ListBucket"] : ["s3:GetBucketAcl"]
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
      condition {
        test     = statement.value.service == "config" ? "ArnLike" : "ArnEquals"
        variable = "aws:SourceArn"
        values   = statement.value.source_arns
      }
    }
  }

  dynamic "statement" {
    for_each = { for i, w in each.value.service_writers : tostring(i) => w if contains(["cloudtrail", "config"], w.service) && length(w.source_arns) > 0 }
    content {
      sid       = "AllowDelivery${statement.key}"
      effect    = "Allow"
      actions   = ["s3:PutObject"]
      resources = ["${local.arns[each.key]}/${statement.value.prefix == "" ? "" : "${statement.value.prefix}/"}AWSLogs/${local.account_id}/${statement.value.service == "config" ? "Config/*" : "*"}"]
      principals {
        type        = "Service"
        identifiers = [local.service_principal[statement.value.service]]
      }
      condition {
        test     = "StringEquals"
        variable = "aws:SourceAccount"
        values   = [local.account_id]
      }
      condition {
        test     = "StringEquals"
        variable = "s3:x-amz-acl"
        values   = ["bucket-owner-full-control"]
      }
      condition {
        test     = statement.value.service == "config" ? "ArnLike" : "ArnEquals"
        variable = "aws:SourceArn"
        values   = statement.value.source_arns
      }
    }
  }

  # Vended logs (flow logs, CloudFront). The account is bound by the source conditions, because
  # Hive-style partitions write below AWSLogs/aws-account-id=<account>.
  dynamic "statement" {
    for_each = { for i, w in each.value.service_writers : tostring(i) => w if w.service == "log_delivery" }
    content {
      sid       = "AllowLogDeliveryCheck${statement.key}"
      effect    = "Allow"
      actions   = ["s3:GetBucketAcl", "s3:ListBucket"]
      resources = [local.arns[each.key]]
      principals {
        type        = "Service"
        identifiers = [local.service_principal.log_delivery]
      }
      condition {
        test     = "StringEquals"
        variable = "aws:SourceAccount"
        values   = [local.account_id]
      }
      condition {
        test     = "ArnLike"
        variable = "aws:SourceArn"
        values   = statement.value.source_arns
      }
    }
  }

  dynamic "statement" {
    for_each = { for i, w in each.value.service_writers : tostring(i) => w if w.service == "log_delivery" }
    content {
      sid       = "AllowLogDelivery${statement.key}"
      effect    = "Allow"
      actions   = ["s3:PutObject"]
      resources = ["${local.arns[each.key]}/${statement.value.prefix}/AWSLogs/*"]
      principals {
        type        = "Service"
        identifiers = [local.service_principal.log_delivery]
      }
      condition {
        test     = "StringEquals"
        variable = "aws:SourceAccount"
        values   = [local.account_id]
      }
      condition {
        test     = "StringEquals"
        variable = "s3:x-amz-acl"
        values   = ["bucket-owner-full-control"]
      }
      condition {
        test     = "ArnLike"
        variable = "aws:SourceArn"
        values   = statement.value.source_arns
      }
    }
  }

  dynamic "statement" {
    for_each = { for i, w in each.value.service_writers : tostring(i) => w if w.service == "elb" }
    content {
      sid       = "AllowLoadBalancerLogs${statement.key}"
      effect    = "Allow"
      actions   = ["s3:PutObject"]
      resources = ["${local.arns[each.key]}/${statement.value.prefix}/AWSLogs/${local.account_id}/*"]
      principals {
        type        = "Service"
        identifiers = [local.service_principal.elb]
      }
      condition {
        test     = "ArnLike"
        variable = "aws:SourceArn"
        values   = statement.value.source_arns
      }
    }
  }

  # Nobody removes a log or evidence object. Lifecycle rules still work, because a bucket policy does not bind them.
  dynamic "statement" {
    for_each = each.value.protect_objects ? [1] : []
    content {
      sid       = "DenyObjectRemoval"
      effect    = "Deny"
      actions   = ["s3:DeleteObject", "s3:DeleteObjectVersion"]
      resources = ["${local.arns[each.key]}/*"]
      principals {
        type        = "*"
        identifiers = ["*"]
      }
    }
  }

  # An existing key is never written again, so a second writer cannot replace a record.
  dynamic "statement" {
    for_each = each.value.conditional_writes ? [1] : []
    content {
      sid       = "DenyOverwrite"
      effect    = "Deny"
      actions   = ["s3:PutObject"]
      resources = ["${local.arns[each.key]}/*"]
      principals {
        type        = "*"
        identifiers = ["*"]
      }
      condition {
        test     = "Null"
        variable = "s3:if-none-match"
        values   = ["true"]
      }
      condition {
        test     = "Bool"
        variable = "s3:ObjectCreationOperation"
        values   = ["true"]
      }
    }
  }

  dynamic "statement" {
    for_each = { for source, b in var.buckets : source => b if b.access_log_purpose == each.key }
    content {
      sid       = "AllowAccessLogs${index(sort(keys(var.buckets)), statement.key)}"
      effect    = "Allow"
      actions   = ["s3:PutObject"]
      resources = ["${local.arns[each.key]}/${statement.key}/*"]
      principals {
        type        = "Service"
        identifiers = [local.service_principal.access_logs]
      }
      condition {
        test     = "StringEquals"
        variable = "aws:SourceAccount"
        values   = [local.account_id]
      }
      condition {
        test     = "ArnEquals"
        variable = "aws:SourceArn"
        values   = [local.arns[statement.key]]
      }
    }
  }
}

resource "aws_s3_bucket_policy" "this" {
  for_each = var.buckets
  bucket   = aws_s3_bucket.this[each.key].id
  policy   = data.aws_iam_policy_document.this[each.key].json

  depends_on = [aws_s3_bucket_public_access_block.this, aws_s3_bucket_server_side_encryption_configuration.this]
}
