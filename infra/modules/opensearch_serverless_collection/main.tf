# Pre-implementation (local branch asset). OpenSearch responsibilities are split by
# purpose so no index, policy or capacity is shared between them:
#
#   A4 data search          managed domain, infra/modules/opensearch (data-warehouse
#                           root, Closed Draft, unchanged)
#   log analytics (logs)    this module, TIMESERIES collection, observability root,
#                           written by log_stream_forwarder (Firehose)
#   AI search (vector)      this module, VECTORSEARCH collection, data-warehouse root,
#                           written by the RAG embedding pipeline only
#
# Private by construction: encryption with a customer managed key, a dedicated
# OpenSearch Serverless VPC endpoint, a network policy with AllowFromPublic = false
# and only that endpoint as source, and a data access policy that names exact roles.
#
# Evidence (read 2026-12-12): Terraform AWS provider 6.72.0
# aws_opensearchserverless_collection (type SEARCH | TIMESERIES | VECTORSEARCH,
# standby_replicas), aws_opensearchserverless_security_policy (encryption Rules /
# AWSOwnedKey / KmsARN; network Rules / AllowFromPublic / SourceVPCEs; the collection
# needs the encryption policy first), aws_opensearchserverless_vpc_endpoint (up to 6
# subnets, 5 security groups), aws_opensearchserverless_access_policy (type data) and
# aws_opensearchserverless_lifecycle_policy (type retention, MinIndexRetention).

locals {
  # Collection, endpoint and policy names: 3-32 lowercase characters. Policies of
  # different types may share a name, so every object uses the collection name.
  name            = "${var.name_prefix}-aoss-${var.purpose}"
  security_group  = "${var.name_prefix}-sg-aoss-${var.purpose}"
  collection_type = var.purpose == "logs" ? "TIMESERIES" : "VECTORSEARCH"
  collection_ref  = "collection/${local.name}"
  index_ref       = "index/${local.name}/*"
  data_index_refs = var.vector_index_names == null ? tolist([local.index_ref]) : tolist([
    for index in sort(tolist(var.vector_index_names)) : "index/${local.name}/${index}"
  ])

  access_statements = concat(
    length(var.writer_principal_arns) == 0 ? [] : [{
      Description = "Writers: create and update indexes, write documents"
      Rules = [
        { ResourceType = "collection", Resource = [local.collection_ref], Permission = ["aoss:DescribeCollectionItems", "aoss:CreateCollectionItems", "aoss:UpdateCollectionItems"] },
        { ResourceType = "index", Resource = local.data_index_refs, Permission = ["aoss:CreateIndex", "aoss:UpdateIndex", "aoss:DescribeIndex", "aoss:ReadDocument", "aoss:WriteDocument"] },
      ]
      Principal = sort(tolist(var.writer_principal_arns))
    }],
    length(var.reader_principal_arns) == 0 ? [] : [{
      Description = "Readers: describe and read only"
      Rules = [
        { ResourceType = "collection", Resource = [local.collection_ref], Permission = ["aoss:DescribeCollectionItems"] },
        { ResourceType = "index", Resource = local.data_index_refs, Permission = ["aoss:DescribeIndex", "aoss:ReadDocument"] },
      ]
      Principal = sort(tolist(var.reader_principal_arns))
    }],
  )
}

resource "aws_opensearchserverless_security_policy" "encryption" {
  name        = local.name
  type        = "encryption"
  description = "Customer managed key for ${local.name}"
  policy = jsonencode({
    Rules       = [{ ResourceType = "collection", Resource = [local.collection_ref] }]
    AWSOwnedKey = false
    KmsARN      = var.kms_key_arn
  })
}

resource "aws_security_group" "endpoint" {
  name        = local.security_group
  description = "OpenSearch Serverless ${var.purpose} endpoint: HTTPS from approved sources only; no egress"
  vpc_id      = var.network.vpc_id
  tags        = merge(var.tags, { Name = local.security_group, service = "sg" })
}

resource "aws_vpc_security_group_ingress_rule" "https" {
  for_each = var.network.approved_source_security_group_ids

  security_group_id            = aws_security_group.endpoint.id
  referenced_security_group_id = each.value
  ip_protocol                  = "tcp"
  from_port                    = 443
  to_port                      = 443
  description                  = "HTTPS from ${each.key}"
  tags                         = merge(var.tags, { Name = "${local.security_group}-in-${each.key}-https", service = "sg" })
}

resource "aws_opensearchserverless_vpc_endpoint" "this" {
  name               = local.name
  vpc_id             = var.network.vpc_id
  subnet_ids         = sort(tolist(var.network.subnet_ids))
  security_group_ids = [aws_security_group.endpoint.id]
}

resource "aws_opensearchserverless_security_policy" "network" {
  name        = local.name
  type        = "network"
  description = "Private access to ${local.name} through its VPC endpoint only"
  policy = jsonencode([{
    Description = "VPC endpoint access only"
    Rules = concat(
      [{ ResourceType = "collection", Resource = [local.collection_ref] }],
      var.dashboards_access ? [{ ResourceType = "dashboard", Resource = [local.collection_ref] }] : [],
    )
    AllowFromPublic = false
    SourceVPCEs     = [aws_opensearchserverless_vpc_endpoint.this.id]
  }])
}

resource "aws_opensearchserverless_collection" "this" {
  name             = local.name
  type             = local.collection_type
  description      = "${var.purpose == "logs" ? "Log analytics" : "AI search (RAG vector)"} for ${var.name_prefix}"
  standby_replicas = var.standby_replicas ? "ENABLED" : "DISABLED"
  tags             = merge(var.tags, { Name = local.name, service = "aoss" })

  depends_on = [aws_opensearchserverless_security_policy.encryption, aws_opensearchserverless_security_policy.network]
  lifecycle {
    prevent_destroy = true
  }
}

resource "aws_opensearchserverless_access_policy" "data" {
  count = length(local.access_statements) > 0 ? 1 : 0

  name        = local.name
  type        = "data"
  description = "Exact writer and reader roles for ${local.name}"
  policy      = jsonencode(local.access_statements)
}

resource "aws_opensearchserverless_lifecycle_policy" "retention" {
  count = var.retention_days == null ? 0 : 1

  name        = local.name
  type        = "retention"
  description = "Minimum index retention for ${local.name}"
  policy = jsonencode({
    Rules = [{ ResourceType = "index", Resource = [local.index_ref], MinIndexRetention = "${var.retention_days}d" }]
  })

  lifecycle {
    precondition {
      condition     = var.purpose == "logs"
      error_message = "retention_days applies to purpose logs only."
    }
  }
}
