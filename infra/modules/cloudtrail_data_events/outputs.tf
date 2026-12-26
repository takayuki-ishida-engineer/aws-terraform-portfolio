output "trail_arn" {
  description = "Trail ARN for the audit bucket and key policies."
  value       = aws_cloudtrail.this.arn
}

output "expected_trail_arn" {
  description = "The same ARN from the names, usable before the trail exists (trail_arns input of the storage root)."
  value       = "arn:aws:cloudtrail:${var.scope.region}:${var.scope.account_id}:trail/${local.name}"
}

output "logging_enabled" {
  description = "Configured delivery state."
  value       = aws_cloudtrail.this.enable_logging
}
