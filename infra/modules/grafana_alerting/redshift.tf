# Second data source: the warehouse, read only, with the AWS credentials of the workspace. The
# plugin must be part of the private image (kubernetes/addons/grafana/plugins.candidate.json).

variable "redshift_source" {
  description = "Serverless workgroup and database that Grafana shows. Null creates no data source."
  type        = object({ workgroup_name = string, database = string })
  default     = null
  validation {
    condition     = var.redshift_source == null ? true : can(regex("^[a-z0-9-]{3,64}$", var.redshift_source.workgroup_name)) && can(regex("^[a-z][a-z0-9_]{0,62}$", var.redshift_source.database))
    error_message = "redshift_source needs a workgroup name and a database name."
  }
}

resource "grafana_data_source" "redshift" {
  for_each = var.redshift_source == null ? {} : { this = var.redshift_source }
  name     = "${local.name}-warehouse"
  type     = "grafana-redshift-datasource"
  json_data_encoded = jsonencode({
    authType         = "default"
    defaultRegion    = var.expected_scope.region
    useServerless    = true
    useManagedSecret = false
    workgroupName    = each.value.workgroup_name
    database         = each.value.database
  })
}
