mock_provider "aws" {}
variables {
  scope = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
}
run "unbound_is_not_authority" {
  command = plan
  assert {
    condition = (output.o2_notification_contract_candidate.status == "INPUT_REQUIRED" &&
      !output.o2_notification_contract_candidate.execution_permitted &&
    !output.o2_notification_contract_candidate.dispatch_permitted)
    error_message = "A route projection is never permission to send or execute."
  }
}
run "valid_offline_is_still_inert" {
  command = plan
  variables {
    o2_notification_design_offline = {
      environment          = "prod", region = "ca-central-1", account_id = "000000000000", key_domain = "ops",
      mode                 = "customer_managed", key_spec = "SYMMETRIC_DEFAULT", key_usage = "ENCRYPT_DECRYPT",
      rotation_days        = 365, topic_roles = ["primary", "failure"], key_arn = null,
      activation_permitted = false, status = "OFFLINE_ONLY"
    }
  }
  assert {
    condition = (output.o2_notification_contract_candidate.status == "OFFLINE_ONLY" &&
      !output.o2_notification_contract_candidate.service_key_received &&
    !output.o2_notification_contract_candidate.receipt_verified)
    error_message = "The synthetic contract must not be promoted to a real receipt."
  }
}
run "refuse_logs_key_domain" {
  command = plan
  variables {
    o2_notification_design_offline = {
      environment          = "prod", region = "ca-central-1", account_id = "000000000000", key_domain = "logs",
      mode                 = "customer_managed", key_spec = "SYMMETRIC_DEFAULT", key_usage = "ENCRYPT_DECRYPT",
      rotation_days        = 365, topic_roles = ["primary", "failure"], key_arn = null,
      activation_permitted = false, status = "OFFLINE_ONLY"
    }
  }
  expect_failures = [var.o2_notification_design_offline]
}
