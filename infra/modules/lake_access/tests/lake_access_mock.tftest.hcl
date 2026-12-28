# Offline plan of the lake rights with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  scope                   = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  administrator_role_arns = ["arn:aws:iam::000000000000:role/project-prod-role-deploy"]
  locations               = { raw = { bucket_prefix_arn = "arn:aws:s3:::project-prod-s3-data-raw", role_arn = "arn:aws:iam::000000000000:role/project-prod-role-lake" } }
  grants = {
    warehouse = { principal_arn = "arn:aws:iam::000000000000:role/project-prod-role-redshift-copy", database = "project_prod_raw", tables = ["events", "orders"] }
  }
  security_lake_query = { sources = ["VPC_FLOW", "SH_FINDINGS"], external_id = "project-prod-warehouse" }
}

run "explicit_rights_only" {
  command = plan
  assert {
    condition     = length(aws_lakeformation_permissions.table) == 2 && length(aws_lakeformation_permissions.database) == 1 && !aws_lakeformation_resource.this["raw"].hybrid_access_enabled
    error_message = "Every table needs its own grant, and the location has no hybrid mode."
  }
  assert {
    condition     = aws_securitylake_subscriber.warehouse["this"].access_type == "LAKEFORMATION"
    error_message = "The warehouse queries, it receives no objects."
  }
}

run "wildcard_table_is_refused" {
  command = plan
  variables {
    grants = { warehouse = { principal_arn = "arn:aws:iam::000000000000:role/project-prod-role-redshift-copy", database = "project_prod_raw", tables = ["*"] } }
  }
  expect_failures = [var.grants]
}

run "security_lake_table_is_refused" {
  command = plan
  variables {
    grants = { x = { principal_arn = "arn:aws:iam::000000000000:role/project-prod-role-redshift-copy", database = "amazon_security_lake_glue_db_ca_central_1", tables = ["t"] } }
  }
  expect_failures = [var.grants]
}

run "allowed_principals_group_is_no_administrator" {
  command = plan
  variables {
    administrator_role_arns = ["IAM_ALLOWED_PRINCIPALS"]
  }
  expect_failures = [var.administrator_role_arns]
}
