# gate main.tf.json var.prepared_configuration == null
# Offline plan behind the gate. The repository keeps the gate closed.
mock_provider "aws" {}

variables {
  scope = { project = "project-b", environment = "prod", partition = "aws", account_id = "222222222222", region = "ca-central-1" }
  prepared_configuration = {
    orders = {
      name                = "project-b-prod-dq-orders"
      ruleset             = "Rules = [RowCount > 0]"
      ruleset_sha256      = "d6fb358128c6be5e0824b94beb0d9241e326bee51a9d2cc2a9ccedd81d6bc9d1"
      database_name       = "project_b_prod_raw"
      table_name          = "orders"
      catalog_id          = "222222222222"
      evaluation_role_arn = "arn:aws:iam::222222222222:role/project-b-prod-role-quality"
    }
  }
}

run "rules_belong_to_one_table" {
  command = plan
  assert {
    condition     = aws_glue_data_quality_ruleset.prepared["orders"].target_table[0].table_name == "orders" && aws_glue_data_quality_ruleset.prepared["orders"].target_table[0].catalog_id == "222222222222"
    error_message = "A ruleset names its table and the catalog of this account."
  }
}
