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
