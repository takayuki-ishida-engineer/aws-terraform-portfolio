# gate main.tf.json var.prepared_configuration == null
# Offline plan behind the gate. The repository keeps the gate closed.
mock_provider "aws" {}

variables {
  scope = { project = "project-b", environment = "prod", partition = "aws", account_id = "222222222222", region = "ca-central-1" }
  prepared_configuration = {
    database_name = "project_b_prod_raw"
    location_uri  = "s3://project-b-prod-data-raw/catalog/"
    tables = {
      orders = {
        location_uri      = "s3://project-b-prod-data-raw/catalog/orders/"
        columns           = [{ name = "order_id", type = "string" }, { name = "amount", type = "decimal(12,2)" }]
        partition_keys    = [{ name = "order_date", type = "date" }]
        definition_sha256 = "a2c799262a3ce3c19ef5cdd983bf3d12b43ab3c426227091b909dcb7054738c0"
      }
    }
  }
}

run "tables_are_external_and_typed" {
  command = plan
  assert {
    condition     = aws_glue_catalog_table.prepared["orders"].table_type == "EXTERNAL_TABLE" && aws_glue_catalog_table.prepared["orders"].storage_descriptor[0].columns[1].type == "decimal(12,2)" && aws_glue_catalog_database.this["candidate"].catalog_id == "222222222222"
    error_message = "The catalog holds the reviewed external table of this account."
  }
}

run "overlapping_tables_are_refused" {
  command = plan
  variables {
    prepared_configuration = {
      database_name = "project_b_prod_raw"
      location_uri  = "s3://project-b-prod-data-raw/catalog/"
      tables = {
        orders = { location_uri = "s3://project-b-prod-data-raw/catalog/", columns = [{ name = "order_id", type = "string" }], partition_keys = [], definition_sha256 = "a2c799262a3ce3c19ef5cdd983bf3d12b43ab3c426227091b909dcb7054738c0" }
        lines  = { location_uri = "s3://project-b-prod-data-raw/catalog/lines/", columns = [{ name = "line_id", type = "string" }], partition_keys = [], definition_sha256 = "a2c799262a3ce3c19ef5cdd983bf3d12b43ab3c426227091b909dcb7054738c0" }
      }
    }
  }
  expect_failures = [var.prepared_configuration]
}
