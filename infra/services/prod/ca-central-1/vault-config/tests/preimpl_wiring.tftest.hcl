# Pre-implementation native test candidate (not run). Mock Vault provider only.
mock_provider "vault" {}

variables {
  project = "project"
}

run "inert_by_default" {
  command = plan
  assert {
    condition     = length(output.vault_platform_config_candidate) == 0
    error_message = "Nothing may be created while vault_platform_config is null."
  }
}

run "configuration_refused" {
  command = plan
  variables {
    vault_platform_config = { applications = { "project-app" = { service_account = "project-application" } } }
  }
  expect_failures = [var.vault_platform_config]
}

run "plain_http_refused" {
  command = plan
  variables {
    vault_address = "http://vault.invalid:8200"
  }
  expect_failures = [var.vault_address]
}

run "vault_null_does_not_mint_reference" {
  command = plan
  assert {
    condition = (
      output.hashicorp_vault_reference_candidate == null &&
      output.effective_selection_candidate.input_status.vault == "SELECTION_REQUIRED" &&
      output.effective_selection_candidate.activation_permitted == false &&
      contains(output.effective_selection_candidate.blockers, "Q3_ACTIVATION_PENDING")
    )
    error_message = "An absent binding must not mint a Vault reference or authorize activation."
  }
}

run "admin_namespace_refused" {
  command = plan
  variables {
    vault_platform_config = {
      applications = { "kube-system" = { service_account = "default" } }
    }
  }
  expect_failures = [var.vault_platform_config]
}
