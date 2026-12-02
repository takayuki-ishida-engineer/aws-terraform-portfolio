locals {
  scope = {
    project     = try(var.scope.project, null)
    environment = try(var.scope.environment, null)
    partition   = try(var.scope.partition, null)
    account_id  = try(var.scope.account_id, null)
    region      = try(var.scope.region, null)
  }
}
