# gate main.tf.json var.prepared_configuration == null
# Offline plan behind the gate. The repository keeps the gate closed.
mock_provider "aws" {}

variables {
  scope = { project = "project-b", environment = "prod", partition = "aws", account_id = "222222222222", region = "ca-central-1" }
  prepared_configuration = {
    policy_store = { application_name = "project-b-prod-operations", environment_name = "prod", profile_name = "project-b-prod-policy" }
  }
}

run "policy_store_belongs_to_the_environment" {
  command = plan
  assert {
    condition     = aws_appconfig_environment.policy["candidate"].name == "prod" && aws_appconfig_configuration_profile.policy["candidate"].location_uri == "hosted" && length(aws_sfn_state_machine.this) == 0
    error_message = "The policy store is separate per environment and creates no workflow."
  }
}
