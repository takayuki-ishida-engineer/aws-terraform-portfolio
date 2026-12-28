mock_provider "aws" {}

variables {
  scope = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
}

run "w2_notifications_are_inert" {
  command = plan
  assert {
    condition     = output.notification_design_offline.account_id == "000000000000" && output.notification_design_offline.key_arn == null && output.notification_design_offline.activation_permitted == false && output.notification_design_offline.status == "OFFLINE_ONLY" && output.notification_design_offline.rotation_days == 365 && toset(output.notification_design_offline.topic_roles) == toset(["primary", "failure"])
    error_message = "W2 source contract mismatch: w2_notifications_are_inert."
  }
}

run "w2_no_real_key_from_synthetic_design" {
  command = plan
  assert {
    condition     = alltrue([for arn in values(output.prod_key_domains_candidate.domains) : arn == null]) && output.prod_key_domains_candidate.activation_permitted == false
    error_message = "W2 source contract mismatch: w2_no_real_key_from_synthetic_design."
  }
}

run "w2_notification_identity_and_domain_are_not_interchangeable" {
  command = plan
  assert {
    condition = (
      output.notification_design_offline.environment == "prod" &&
      output.notification_design_offline.region == "ca-central-1" &&
      output.notification_design_offline.key_domain == "ops" &&
      output.notification_design_offline.mode == "customer_managed" &&
      output.notification_design_offline.key_spec == "SYMMETRIC_DEFAULT" &&
      output.notification_design_offline.key_usage == "ENCRYPT_DECRYPT" &&
      length(output.notification_design_offline.topic_roles) == 2 &&
      length(output.prod_key_domains_candidate.domains) == 6 &&
      toset(keys(output.prod_key_domains_candidate.domains)) == toset(["data", "logs", "ops", "security", "backup", "eks-secrets"]) &&
      output.candidate_interfaces.produced["key-ref"].value == null
    )
    error_message = "Offline topic intent is not a key, receipt, source ARN, publisher authorization or key policy."
  }
}

run "w2_refuse_nonnull_notification_contract" {
  command = plan
  variables {
    notification_key_policy_design = {
      schema_version           = 1
      scope                    = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
      selection_payload_sha256 = "00"
      profile_binding_sha256   = "00"
      inventory_sha256         = "00"
      bindings                 = {}
    }
  }
  expect_failures = [var.notification_key_policy_design]
}
