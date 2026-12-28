output "web_acl_arn" {
  description = "Web ACL ARN. For viewer: web_acl_id of the distribution."
  value       = aws_wafv2_web_acl.this.arn
}

output "log_group_name" {
  description = "Web ACL log group, input of the detection metrics."
  value       = aws_cloudwatch_log_group.this.name
}

output "metric_dimensions" {
  description = "CloudWatch dimensions of the web ACL."
  value       = { WebACL = local.name, Region = local.acl_region }
}

output "rule_order" {
  description = "Rule names in evaluation order."
  value       = [for p in sort([for r in aws_wafv2_web_acl.this.rule : format("%05d %s", r.priority, r.name)]) : split(" ", p)[1]]
}
