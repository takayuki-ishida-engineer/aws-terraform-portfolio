output "endpoint_id" {
  description = "DynamoDB gateway endpoint ID."
  value       = aws_vpc_endpoint.this.id
}

output "prefix_list_id" {
  description = "DynamoDB prefix list ID, for security group egress rules of DynamoDB clients."
  value       = aws_vpc_endpoint.this.prefix_list_id
}
