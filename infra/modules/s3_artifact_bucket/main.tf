resource "aws_s3_bucket" "this" {
  bucket           = var.bucket_name
  bucket_namespace = "global"
  force_destroy    = false
  # Module-owned Name and service tags (docs/deployment-configuration.md section 5).
  tags = merge(var.tags, { Name = var.bucket_name, service = "s3" })

  lifecycle {
    postcondition {
      condition = length(self.tags_all) <= 50 && alltrue([for key, value in self.tags_all :
        length(key) >= 1 && length(key) <= 128 && !startswith(lower(key), "aws:") &&
        try(length(value) <= 256, false)
      ])
      error_message = "Effective bucket tags, including root-owned provider default_tags, must contain at most 50 non-secret tags with 1-128-character non-reserved keys and non-null values up to 256 characters."
    }
  }
}

resource "aws_s3_bucket_versioning" "this" {
  bucket = aws_s3_bucket.this.id

  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_public_access_block" "this" {
  bucket = aws_s3_bucket.this.id

  block_public_acls       = true
  ignore_public_acls      = true
  block_public_policy     = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_ownership_controls" "this" {
  bucket = aws_s3_bucket.this.id

  rule {
    object_ownership = "BucketOwnerEnforced"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "this" {
  bucket = aws_s3_bucket.this.id

  rule {
    bucket_key_enabled       = var.artifact_encryption == null ? null : true
    blocked_encryption_types = var.artifact_encryption == null ? null : ["SSE-C"]

    apply_server_side_encryption_by_default {
      sse_algorithm     = var.artifact_encryption == null ? "AES256" : "aws:kms"
      kms_master_key_id = var.artifact_encryption == null ? null : var.artifact_encryption.kms_key_arn
    }
  }
}

resource "aws_s3_bucket_policy" "this" {
  bucket = aws_s3_bucket.this.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = concat([{
      Sid       = "DenyInsecureTransport"
      Effect    = "Deny"
      Principal = "*"
      Action    = "s3:*"
      Resource  = [aws_s3_bucket.this.arn, "${aws_s3_bucket.this.arn}/*"]
      Condition = {
        Bool = {
          "aws:SecureTransport"       = "false"
          "aws:PrincipalIsAWSService" = "false"
        }
      }
      }], [for statement in [
      {
        Sid       = "DenyOtherAlgorithm"
        Effect    = "Deny"
        Principal = "*"
        Action    = "s3:PutObject"
        Resource  = ["${aws_s3_bucket.this.arn}/*"]
        Condition = {
          Null            = { "s3:x-amz-server-side-encryption" = "false" }
          StringNotEquals = { "s3:x-amz-server-side-encryption" = "aws:kms" }
        }
      },
      {
        Sid       = "DenyMissingKey"
        Effect    = "Deny"
        Principal = "*"
        Action    = "s3:PutObject"
        Resource  = ["${aws_s3_bucket.this.arn}/*"]
        Condition = {
          StringEquals = { "s3:x-amz-server-side-encryption" = "aws:kms" }
          Null         = { "s3:x-amz-server-side-encryption-aws-kms-key-id" = "true" }
        }
      },
      {
        Sid       = "DenyWrongKey"
        Effect    = "Deny"
        Principal = "*"
        Action    = "s3:PutObject"
        Resource  = ["${aws_s3_bucket.this.arn}/*"]
        Condition = {
          Null            = { "s3:x-amz-server-side-encryption-aws-kms-key-id" = "false" }
          StringNotEquals = { "s3:x-amz-server-side-encryption-aws-kms-key-id" = try(var.artifact_encryption.kms_key_arn, null) }
        }
      },
      {
        Sid       = "DenyKeyWithoutAlgorithm"
        Effect    = "Deny"
        Principal = "*"
        Action    = "s3:PutObject"
        Resource  = ["${aws_s3_bucket.this.arn}/*"]
        Condition = {
          Null = {
            "s3:x-amz-server-side-encryption-aws-kms-key-id" = "false"
            "s3:x-amz-server-side-encryption"                = "true"
          }
        }
      }
    ] : statement if var.artifact_encryption != null])
  })

  depends_on = [aws_s3_bucket_public_access_block.this, aws_s3_bucket_server_side_encryption_configuration.this]
}
