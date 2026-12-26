output "function_arns" {
  description = "Function ARN by duty."
  value       = { for k, f in module.function : k => f.function_arn }
  depends_on  = [aws_iam_role_policy.this]
}

output "function_names" {
  description = "Function name by duty."
  value       = { for k, f in module.function : k => f.function_name }
}

output "role_arns" {
  description = "Role ARN by duty. The names are fixed, so the plan knows them."
  value       = { for k in keys(var.functions) : k => "arn:aws:iam::${var.scope.account_id}:role/${local.prefix}-role-sec-${k}" }
}

output "policies" {
  description = "Policy and boundary text by duty, input of the policy readback before activation."
  value       = { for k in keys(var.functions) : k => { policy = aws_iam_role_policy.this[k].policy, boundary = aws_iam_policy.ceiling[k].policy } }
}
