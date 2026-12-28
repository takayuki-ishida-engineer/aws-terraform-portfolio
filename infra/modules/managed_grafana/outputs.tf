output "workspace_id" {
  value = aws_grafana_workspace.this.id
}

output "workspace_endpoint" {
  description = "Raw provider endpoint. Connectivity requires separate evidence."
  value       = aws_grafana_workspace.this.endpoint
}

output "role_arn" {
  value = aws_iam_role.workspace.arn
}

locals {
  endpoint_base = trimsuffix(aws_grafana_workspace.this.endpoint, "/")
  workspace_url = startswith(local.endpoint_base, "https://") ? local.endpoint_base : "https://${local.endpoint_base}"
  expected_host = "${aws_grafana_workspace.this.id}.grafana-workspace.${var.expected_scope.region}.amazonaws.com"
}

output "workspace_arn" {
  value = aws_grafana_workspace.this.arn
}

output "workspace_url" {
  value = local.workspace_url
  precondition {
    condition = try(
      can(regex("^g-[0-9a-f]{10}$", aws_grafana_workspace.this.id)) &&
      aws_grafana_workspace.this.arn == "arn:${var.expected_scope.partition}:grafana:${var.expected_scope.region}:${var.expected_scope.account_id}:/workspaces/${aws_grafana_workspace.this.id}" &&
      contains([local.expected_host, "https://${local.expected_host}"], local.endpoint_base), false
    )
    error_message = "Provider workspace ID, ARN and endpoint must identify the same scoped Grafana workspace."
  }
}

output "query_workspace_arn" {
  value = local.query_workspace_arn
}

output "query_url" {
  value = local.query_url
}

output "binding" {
  description = "SOURCE_CANDIDATE_ONLY metadata for independent producer verification."
  value = {
    expected_scope            = var.expected_scope
    name_prefix               = var.name_prefix
    workspace_id              = aws_grafana_workspace.this.id
    workspace_arn             = aws_grafana_workspace.this.arn
    workspace_url             = local.workspace_url
    role_arn                  = aws_iam_role.workspace.arn
    metrics_storage           = var.metrics_storage
    query_workspace_arn       = local.query_workspace_arn
    query_url                 = local.query_url
    vpc_id                    = var.network_binding.vpc_id
    network_access_vpce_ids   = sort(tolist(var.network_access_vpce_ids))
    subnet_ids                = sort(tolist(var.vpc_configuration.subnet_ids))
    security_group_ids        = sort(tolist(var.vpc_configuration.security_group_ids))
    aps_workspace_endpoint_id = try(var.network_binding.aps_workspace_endpoint.id, null)
    authentication_providers  = var.authentication_providers
    association_roles         = keys(var.role_associations)
  }
}
