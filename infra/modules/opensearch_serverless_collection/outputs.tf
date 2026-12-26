output "collection_arn" {
  value = aws_opensearchserverless_collection.this.arn
}

output "collection_endpoint" {
  description = "Private collection endpoint (reachable through the VPC endpoint only)."
  value       = aws_opensearchserverless_collection.this.collection_endpoint
}

output "collection_name" {
  value = aws_opensearchserverless_collection.this.name
}

output "vpc_endpoint_id" {
  value = aws_opensearchserverless_vpc_endpoint.this.id
}

output "endpoint_security_group_id" {
  value = aws_security_group.endpoint.id
}

output "required_identity_statement" {
  description = "IAM statement each writer or reader role also needs in its own identity policy; the data access policy alone grants nothing without it."
  value = {
    Sid      = "OpenSearchServerless${title(var.purpose)}"
    Effect   = "Allow"
    Action   = ["aoss:APIAccessAll"]
    Resource = aws_opensearchserverless_collection.this.arn
  }
}

output "data_access_boundary_candidate" {
  value = {
    purpose                            = var.purpose
    collection_name                    = aws_opensearchserverless_collection.this.name
    collection_arn                     = aws_opensearchserverless_collection.this.arn
    collection_endpoint                = aws_opensearchserverless_collection.this.collection_endpoint
    vpc_endpoint_id                    = aws_opensearchserverless_vpc_endpoint.this.id
    endpoint_security_group_id         = aws_security_group.endpoint.id
    approved_source_security_group_ids = var.network.approved_source_security_group_ids
    writer_principal_arns              = sort(tolist(var.writer_principal_arns))
    reader_principal_arns              = sort(tolist(var.reader_principal_arns))
    index_resources                    = local.data_index_refs
    dashboards_access                  = var.dashboards_access
    required_identity_statement = {
      Sid      = "OpenSearchServerless${title(var.purpose)}"
      Effect   = "Allow"
      Action   = ["aoss:APIAccessAll"]
      Resource = aws_opensearchserverless_collection.this.arn
    }
    activation_permitted = false
  }
}
