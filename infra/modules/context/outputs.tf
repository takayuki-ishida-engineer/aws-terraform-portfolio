output "scope" {
  description = "Validated five-field scope."
  value       = local.scope
}

output "legacy_scope" {
  description = "Legacy network v1 scope projection; no project field."
  value = {
    environment = local.scope.environment
    partition   = local.scope.partition
    account_id  = local.scope.account_id
    region      = local.scope.region
  }
}
