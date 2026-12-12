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
