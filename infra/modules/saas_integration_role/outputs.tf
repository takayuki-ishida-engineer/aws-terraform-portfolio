output "role_arn" {
  description = "ARN of the vendor-assumed read role (registered in the vendor integration)."
  value       = aws_iam_role.this.arn
}

output "role_name" {
  description = "Name of the vendor-assumed read role."
  value       = aws_iam_role.this.name
}
