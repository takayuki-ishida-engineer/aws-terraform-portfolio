mock_provider "aws" {}

variables {
  scope = {
    project     = "project"
    environment = "prod"
    partition   = "aws"
    account_id  = "000000000000"
    region      = "ca-central-1"
  }
}

run "canonical_local_draft_scope" {
  command = plan

  assert {
    condition = (
      output.candidate_scope == var.scope &&
      output.prod_recovery_objectives.measured == false &&
      output.prod_recovery_objectives.activation_permitted == false &&
      output.prod_recovery_objectives.target_minutes.database.rpo == 15 &&
      output.backup_reference_candidate == null &&
      output.vault-ref-prod-nolock-v2 == null &&
      output.candidate_operator_fields.vault_lock_mode.bound == false &&
      output.candidate_operator_fields.vault_lock_mode.status == "NOT_CONFIGURED" &&
      output.candidate_interfaces.produced["vault-ref-prod-nolock-v2"].status == "BLOCKED" &&
      output.candidate_scope.account_id == "000000000000" &&
      output.candidate_state_key == "project/prod/ca-central-1/backup/terraform.tfstate"
    )
    error_message = "A Root must retain the exact synthetic scope and canonical isolated state key."
  }
}

run "wrong_environment_refused" {
  command = plan

  variables {
    scope = {
      project     = "project"
      environment = "dev"
      partition   = "aws"
      account_id  = "000000000000"
      region      = "ca-central-1"
    }
  }

  expect_failures = [var.scope]
}
