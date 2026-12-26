output "features" {
  description = "Configured status per protection plan. The agent coverage of nodes and hosts needs a readback."
  value       = { for k, f in aws_guardduty_detector_feature.this : k => f.status }
}

output "covered_regions" {
  description = "Regions with a detector of this account."
  value       = sort(concat([var.scope.region], keys(aws_guardduty_detector.other_region)))
}
