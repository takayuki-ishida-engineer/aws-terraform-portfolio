mock_provider "aws" {}

variables {
  scope = { project = "fixture", environment = "dev", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
}

run "disabled_inventory" {
  command = plan
  assert {
    condition     = length(aws_db_instance.this) == 0 && length(aws_rds_cluster.aurora) == 0 && length(aws_rds_cluster_instance.aurora) == 0
    error_message = "Unexpected draft resource inventory or contract."
  }
}
