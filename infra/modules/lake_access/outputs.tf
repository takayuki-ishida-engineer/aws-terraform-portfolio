output "access" {
  description = "Configured rights for the readback. default_permissions is empty by design: no table is readable through IAM alone."
  value = {
    mode                = "LAKE_FORMATION_ONLY"
    default_permissions = concat([for p in aws_lakeformation_data_lake_settings.this.create_database_default_permissions : p.principal], [for p in aws_lakeformation_data_lake_settings.this.create_table_default_permissions : p.principal])
    grants              = { for k, g in local.grants : k => { principal = g.principal_arn, permissions = sort(tolist(g.permissions)) } }
    security_lake       = var.security_lake_query == null ? null : { access_type = "LAKEFORMATION", sources = sort(tolist(var.security_lake_query.sources)), owner_of_tables = "Security Lake" }
  }
}
