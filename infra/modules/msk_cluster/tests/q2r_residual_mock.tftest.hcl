mock_provider "aws" {}

variables {
  scope = { project = "fixture", environment = "dev", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
}

run "residual_positive" {
  command = plan
  variables {
    configuration = { name = "", kafka_version = "", broker_count = 0, instance_type = "", subnet_ids = [], security_group_ids = [], key_arn = "", schemas_registry_name = "fixture-dev-schema-registry" }
  }
  assert {
    condition     = length(aws_msk_cluster.this) == 0 && length(aws_glue_registry.streaming) == 1 && aws_glue_registry.streaming["candidate"].registry_name == "fixture-dev-schema-registry"
    error_message = "The fixture must stay inside the registered synthetic resource boundary."
  }
}

run "residual_unqualified_input_rejected" {
  command = plan
  variables {
    configuration = { name = "", kafka_version = "", broker_count = 3, instance_type = "", subnet_ids = [], security_group_ids = [], key_arn = "", schemas_registry_name = "fixture-dev-schema-registry" }
  }
  expect_failures = [var.configuration]
}
