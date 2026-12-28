# Who may read which table of the data lake. Lake Formation decides alone: new databases and
# tables get no default permission for IAMAllowedPrincipals, and the registered location has
# no hybrid mode. An IAM policy for Glue or S3 is then not enough to read a table.
#
# Security Lake owns its database, tables and grants. This module adds only the query
# subscriber that lets the warehouse read them, and never manages a table of the lake.
#
# Change of an existing account: databases that already carry IAMAllowedPrincipals keep it
# until the grants below exist and a person revokes it. That is a separate step with its own
# readback, because it can stop running jobs.
#
# Evidence: Lake Formation Developer Guide "Changing the default settings for your data
# lake", "Hybrid access mode"; Security Lake User Guide "Managing query access for
# subscribers"; provider documentation hashicorp/aws 6.72.0 (omitted default permissions are
# cleared).

locals {
  prefix = "${var.scope.project}-${var.scope.environment}"
  grants = merge([for name, g in var.grants : { for table in g.tables : "${name}/${g.database}/${table}" => merge(g, { table = table }) }]...)
}

resource "aws_lakeformation_data_lake_settings" "this" {
  admins                                = sort(tolist(var.administrator_role_arns))
  allow_external_data_filtering         = false
  allow_full_table_external_data_access = false
  parameters                            = { CROSS_ACCOUNT_VERSION = "4" }
}

resource "aws_lakeformation_resource" "this" {
  for_each                = var.locations
  arn                     = each.value.bucket_prefix_arn
  role_arn                = each.value.role_arn
  hybrid_access_enabled   = false
  use_service_linked_role = false
  depends_on              = [aws_lakeformation_data_lake_settings.this]
}

resource "aws_lakeformation_permissions" "database" {
  for_each    = { for name, g in var.grants : "${name}/${g.database}" => g }
  principal   = each.value.principal_arn
  permissions = ["DESCRIBE"]
  database {
    name = each.value.database
  }
  depends_on = [aws_lakeformation_data_lake_settings.this]
}

resource "aws_lakeformation_permissions" "table" {
  for_each    = local.grants
  principal   = each.value.principal_arn
  permissions = sort(tolist(each.value.permissions))
  table {
    database_name = each.value.database
    name          = each.value.table
  }
  depends_on = [aws_lakeformation_data_lake_settings.this]
}

resource "aws_securitylake_subscriber" "warehouse" {
  for_each               = var.security_lake_query == null ? {} : { this = var.security_lake_query }
  subscriber_name        = "${local.prefix}-securitylake-warehouse"
  subscriber_description = "Read-only query access of the warehouse. Notifications and S3 access belong to the SIEM subscriber."
  access_type            = "LAKEFORMATION"
  dynamic "source" {
    for_each = sort(tolist(each.value.sources))
    content {
      aws_log_source_resource {
        source_name    = source.value
        source_version = "2.0"
      }
    }
  }
  subscriber_identity {
    external_id = each.value.external_id
    principal   = var.scope.account_id
  }
  tags = { Name = "${local.prefix}-securitylake-warehouse", service = "securitylake" }
}
