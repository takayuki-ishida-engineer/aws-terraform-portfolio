# gate domain-keys.tf var.domain_keys == null
# Offline plan behind the gate. The repository keeps the gate closed.
mock_provider "aws" {}

variables {
  scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
  domain_keys = { administrator_role_arns = [
    "arn:aws:iam::111111111111:role/project-prod-role-deploy",
    "arn:aws:iam::111111111111:role/project-prod-role-sec-recovery",
  ] }
}

run "keys_reach_the_consumers" {
  command = plan
  assert {
    condition     = length(output.domain_keys_candidate.policy_sha256) == 6 && !output.domain_keys_candidate.activation_permitted
    error_message = "The root must publish six key references without any permission to use them."
  }
}

run "the_synthetic_account_is_refused" {
  command = plan
  variables {
    scope = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
    domain_keys = { administrator_role_arns = [
      "arn:aws:iam::000000000000:role/project-prod-role-deploy",
      "arn:aws:iam::000000000000:role/project-prod-role-sec-recovery",
    ] }
  }
  expect_failures = [var.domain_keys]
}

run "no_input_creates_no_key" {
  command = plan
  variables {
    domain_keys = null
  }
  assert {
    condition     = output.domain_keys_candidate == null && length(module.kms_domain_keys) == 0
    error_message = "Without input nothing is created."
  }
}
