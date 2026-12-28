output "host_access_permission_set_arn" {
  description = "Port forwarding through the access host, or null."
  value       = one(values(aws_ssoadmin_permission_set.host_access)[*].arn)
}

output "permission_set_arns" {
  description = "Permission sets by profile. No assignment is created here."
  value = merge(
    { auditor = aws_ssoadmin_permission_set.auditor.arn, investigator = aws_ssoadmin_permission_set.investigator.arn },
    { for k, p in aws_ssoadmin_permission_set.responder : "responder" => p.arn },
  )
}
