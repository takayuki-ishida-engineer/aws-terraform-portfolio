# Pre-implementation (pass 10): parameterized Redshift Serverless warehouse.
#
# Architecture R5 "Redshift Serverless": private SQL endpoint in isolated warehouse
# subnets, CMK encryption, managed admin secret, least-privilege S3 role and a cost cap.
# The Closed Draft infra/modules/redshift_serverless stays fixture-gated (Q2R); this
# module is the parameterized activation path, and the data-warehouse root refuses
# to enable both at once.
#
# Two supported topologies (AWS "Considerations when using Amazon Redshift
# Serverless", checked 2026-12-12):
# - enhanced_vpc_routing = false: at least two subnets in two supported AZ IDs, with at
#   least 3 free IP addresses per subnet. This is the R5 two-AZ reference design. COPY
#   and UNLOAD traffic to S3 then leaves through the AWS network, not this VPC, so S3
#   gateway endpoint policies and VPC flow logs do not see it. The output
#   security_exception records that as an exception that needs a formal approval;
#   this module records no approval.
# - enhanced_vpc_routing = true: at least three subnets in three supported AZ IDs, and
#   free IP addresses per subnet that scale with the base RPU (table below). Data
#   traffic goes through the VPC: S3 gateway endpoint, endpoint policy, bucket policy
#   aws:SourceVpce conditions and flow logs apply.
#
# Note: the AWS provider 6.72 documentation still says subnet_ids needs three subnets
# in three AZs. The AWS service document above is authoritative; the two-AZ variant
# stays OPEN until an emulator or real plan confirms the provider sends it unchanged.
#
# Not included, by design: data sharing, cross-Region snapshot copy (out of scope by
# AGENTS.md), Redshift managed VPC endpoints for other VPCs, and the Lake Formation /
# Glue catalog permissions (owned by the data platform design, not this module).

locals {
  subnet_ids = sort([for s in values(var.network.subnets) : s.id])
  az_ids     = toset([for s in values(var.network.subnets) : s.az_id])

  # EVR free-IP requirement by base RPU, as the smallest subnet prefix that leaves
  # enough usable addresses (AWS reserves 5 per subnet): 4-8 RPU need 9, 16-32 need
  # 13, 64 needs 21 (all /27), 128 needs 37 (/26), 256 needs 69 (/25), 512 needs 133
  # (/24), 1024 needs 261 (/23). Intermediate RPUs use the next tier up.
  evr_max_prefix = (
    var.capacity.base_rpu <= 64 ? 27 :
    var.capacity.base_rpu <= 128 ? 26 :
    var.capacity.base_rpu <= 256 ? 25 :
    var.capacity.base_rpu <= 512 ? 24 : 23
  )
  # Without EVR, 3 free addresses per subnet: a /28 (11 usable) is enough.
  max_prefix = var.enhanced_vpc_routing ? local.evr_max_prefix : 28

  namespace_name = "${var.name_prefix}-redshift-ns"
  workgroup_name = "${var.name_prefix}-redshift-wg"

  read_buckets  = sort(tolist(var.data_access.read_bucket_arns))
  write_buckets = sort(tolist(var.data_access.write_bucket_arns))
}

# ---------------------------------------------------------------------------
# Security group: SQL only from approved client security groups. No egress unless
# EVR routes data traffic through the VPC (then S3 by prefix list and, optionally,
# interface endpoints for KMS/STS/Glue). Terraform removes the AWS default allow-all
# egress rule from a new group.
# ---------------------------------------------------------------------------
resource "aws_security_group" "this" {
  name        = "${var.name_prefix}-sg-redshift"
  description = "Redshift Serverless workgroup: SQL from approved clients only"
  vpc_id      = var.network.vpc_id
  tags        = merge(var.tags, { Name = "${var.name_prefix}-sg-redshift", service = "sg" })

  lifecycle {
    precondition {
      condition     = length(local.az_ids) >= (var.enhanced_vpc_routing ? 3 : 2) && length(var.network.subnets) >= (var.enhanced_vpc_routing ? 3 : 2)
      error_message = "Redshift Serverless needs subnets in at least three distinct supported AZ IDs with enhanced VPC routing, and two without it."
    }
    precondition {
      condition     = alltrue([for s in values(var.network.subnets) : tonumber(split("/", s.cidr_block)[1]) <= local.max_prefix])
      error_message = "A warehouse subnet is too small for the base RPU: each subnet must be /${local.max_prefix} or larger and dedicated to the workgroup."
    }
    precondition {
      condition     = !var.enhanced_vpc_routing || var.network.s3_prefix_list_id != null
      error_message = "Enhanced VPC routing needs the S3 gateway endpoint prefix list (network.s3_prefix_list_id); otherwise COPY/UNLOAD cannot reach S3."
    }
  }
}

resource "aws_vpc_security_group_ingress_rule" "sql" {
  for_each = var.network.allowed_source_security_group_ids

  security_group_id            = aws_security_group.this.id
  description                  = "SQL (TLS required) from ${each.key}"
  ip_protocol                  = "tcp"
  from_port                    = 5439
  to_port                      = 5439
  referenced_security_group_id = each.value
  tags                         = merge(var.tags, { Name = "${var.name_prefix}-sg-redshift-in-${each.key}-sql", service = "sg" })
}

resource "aws_vpc_security_group_egress_rule" "s3" {
  for_each = var.enhanced_vpc_routing ? { s3 = var.network.s3_prefix_list_id } : {}

  security_group_id = aws_security_group.this.id
  description       = "COPY/UNLOAD to S3 through the gateway endpoint (EVR)"
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
  prefix_list_id    = each.value
  tags              = merge(var.tags, { Name = "${var.name_prefix}-sg-redshift-out-s3-https", service = "sg" })
}

resource "aws_vpc_security_group_egress_rule" "endpoints" {
  for_each = var.enhanced_vpc_routing && var.network.endpoint_security_group_id != null ? { endpoints = var.network.endpoint_security_group_id } : {}

  security_group_id            = aws_security_group.this.id
  description                  = "KMS/STS/Glue interface endpoints (EVR)"
  ip_protocol                  = "tcp"
  from_port                    = 443
  to_port                      = 443
  referenced_security_group_id = each.value
  tags                         = merge(var.tags, { Name = "${var.name_prefix}-sg-redshift-out-vpce-https", service = "sg" })
}

# ---------------------------------------------------------------------------
# Namespace default IAM role: COPY reads and UNLOAD writes on named buckets only.
# The confused-deputy guard pins the calling account.
# ---------------------------------------------------------------------------
data "aws_iam_policy_document" "trust" {
  statement {
    sid     = "RedshiftServerless"
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["redshift.amazonaws.com", "redshift-serverless.amazonaws.com"]
    }
    condition {
      test     = "StringEquals"
      variable = "aws:SourceAccount"
      values   = [var.expected_scope.account_id]
    }
  }
}

data "aws_iam_policy_document" "data_access" {
  statement {
    sid       = "ListReadBuckets"
    actions   = length(var.data_access.read_prefixes) == 0 ? ["s3:ListBucket", "s3:GetBucketLocation"] : ["s3:GetBucketLocation"]
    resources = local.read_buckets
  }
  dynamic "statement" {
    for_each = var.data_access.read_prefixes
    content {
      actions   = ["s3:ListBucket"]
      resources = [statement.key]
      condition {
        test     = "StringLike"
        variable = "s3:prefix"
        values   = flatten([for p in sort(tolist(statement.value)) : [trimsuffix(p, "/"), "${p}*"]])
      }
    }
  }
  statement {
    sid     = "ReadObjects"
    actions = ["s3:GetObject"]
    resources = length(var.data_access.read_prefixes) == 0 ? [for b in local.read_buckets : "${b}/*"] : flatten([
      for b, prefixes in var.data_access.read_prefixes : [for p in sort(tolist(prefixes)) : "${b}/${p}*"]
    ])
  }
  dynamic "statement" {
    for_each = length(local.write_buckets) == 0 ? [] : [1]
    content {
      sid       = "UnloadObjects"
      actions   = ["s3:PutObject", "s3:AbortMultipartUpload", "s3:ListMultipartUploadParts"]
      resources = [for b in local.write_buckets : "${b}/${var.data_access.write_prefix}*"]
    }
  }
  statement {
    sid       = "BucketKeysThroughS3"
    actions   = length(local.write_buckets) == 0 ? ["kms:Decrypt"] : ["kms:Decrypt", "kms:GenerateDataKey"]
    resources = sort(tolist(var.data_access.kms_key_arns))
    condition {
      test     = "StringEquals"
      variable = "kms:ViaService"
      values   = ["s3.${var.expected_scope.region}.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "this" {
  name                 = "${var.name_prefix}-role-redshift"
  description          = "Redshift Serverless namespace default role (COPY/UNLOAD on named buckets)"
  permissions_boundary = var.permissions_boundary_arn
  assume_role_policy   = data.aws_iam_policy_document.trust.json
  max_session_duration = 3600
  tags                 = merge(var.tags, { Name = "${var.name_prefix}-role-redshift", service = "role" })

  lifecycle {
    precondition {
      condition     = alltrue([for k in values(var.encryption) : split(":", k)[3] == var.expected_scope.region && split(":", k)[4] == var.expected_scope.account_id])
      error_message = "The namespace and admin secret keys must be in the expected Region and account."
    }
  }
}

resource "aws_iam_role_policy" "data_access" {
  name   = "${var.name_prefix}-policy-redshift-data"
  role   = aws_iam_role.this.id
  policy = data.aws_iam_policy_document.data_access.json
}

# ---------------------------------------------------------------------------
# Namespace and workgroup.
# ---------------------------------------------------------------------------
resource "aws_redshiftserverless_namespace" "this" {
  namespace_name = local.namespace_name
  db_name        = var.database_name
  admin_username = var.admin_username
  # Approach A: Redshift creates and rotates the admin secret in Secrets Manager; the
  # value never passes through Terraform, plans or State. No *_wo arguments.
  manage_admin_password            = true
  admin_password_secret_kms_key_id = var.encryption.admin_secret_kms_key_arn
  kms_key_id                       = var.encryption.namespace_kms_key_arn
  iam_roles                        = [aws_iam_role.this.arn]
  default_iam_role_arn             = aws_iam_role.this.arn
  log_exports                      = ["connectionlog", "useractivitylog", "userlog"]
  tags = merge(var.tags, var.backup_tier == null ? {} : { backup = var.backup_tier }, {
    Name    = local.namespace_name
    service = "redshift"
  })
  lifecycle {
    prevent_destroy = true
  }
}

resource "aws_redshiftserverless_workgroup" "this" {
  workgroup_name       = local.workgroup_name
  namespace_name       = aws_redshiftserverless_namespace.this.namespace_name
  base_capacity        = var.capacity.base_rpu
  max_capacity         = var.capacity.max_rpu
  enhanced_vpc_routing = var.enhanced_vpc_routing
  publicly_accessible  = false
  port                 = 5439
  subnet_ids           = local.subnet_ids
  security_group_ids   = [aws_security_group.this.id]

  # require_ssl: TLS on every SQL connection (clients verify the Redshift CA and host
  # name with sslmode=verify-full; see README). User activity logging feeds the
  # useractivitylog export. max_query_execution_time stops runaway queries.
  config_parameter {
    parameter_key   = "require_ssl"
    parameter_value = "true"
  }
  config_parameter {
    parameter_key   = "enable_user_activity_logging"
    parameter_value = "true"
  }
  config_parameter {
    parameter_key   = "max_query_execution_time"
    parameter_value = tostring(var.max_query_execution_seconds)
  }

  tags = merge(var.tags, { Name = local.workgroup_name, service = "redshift" })
}

resource "aws_redshiftserverless_usage_limit" "compute" {
  resource_arn  = aws_redshiftserverless_workgroup.this.arn
  usage_type    = "serverless-compute"
  amount        = var.usage_limit.rpu_hours
  period        = var.usage_limit.period
  breach_action = var.usage_limit.breach_action
}
