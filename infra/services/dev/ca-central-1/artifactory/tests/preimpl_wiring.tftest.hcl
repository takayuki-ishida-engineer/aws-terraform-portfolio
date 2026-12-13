# Pre-implementation native test candidate (not run). Mock providers only.
mock_provider "artifactory" {}
mock_provider "platform" {}

variables {
  project = "project"
}

run "inert_by_default" {
  command = plan
  assert {
    condition     = length(output.artifactory_repositories_candidate) == 0 && length(output.artifactory_oidc_candidate) == 0
    error_message = "Nothing may be created while artifactory_repositories and artifactory_oidc are null."
  }
}

run "configuration_refused" {
  command = plan
  variables {
    artifactory_repositories = {}
  }
  expect_failures = [var.artifactory_repositories]
}

# Pass 11: the OIDC candidate is gated like the repositories.
run "oidc_configuration_refused" {
  command = plan
  variables {
    artifactory_oidc = {
      github_repository = "example-owner/example-repo"
    }
  }
  expect_failures = [var.artifactory_oidc]
}
