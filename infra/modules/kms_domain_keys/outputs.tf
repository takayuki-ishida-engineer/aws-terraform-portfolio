output "key_ref" {
  description = "Key ARN and alias per domain, in the form that the consuming roots take as key_ref."
  value       = { keys = { for domain, key in aws_kms_key.this : domain => { key_arn = key.arn, alias_name = aws_kms_alias.this[domain].name } } }
}

output "policy_sha256" {
  description = "Digest of each planned key policy, for the readback."
  value       = { for domain, text in local.policies : domain => sha256(text) }
}

output "audit_delivery" {
  description = "Logs key with the trails and the Config source that its policy admits. The audit root checks them against its own names."
  value = {
    key_arn            = aws_kms_key.this["logs"].arn
    alias_name         = aws_kms_alias.this["logs"].name
    trail_arns         = sort(local.trails)
    config_source_arns = ["arn:aws:config:${local.region}:${local.account}:*"]
  }
}
