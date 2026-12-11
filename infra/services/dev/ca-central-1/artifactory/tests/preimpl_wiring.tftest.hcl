# Pre-implementation native test candidate (not run). Mock provider only.
mock_provider "artifactory" {}

variables {
  project = "project"
}

run "inert_by_default" {
  command = plan
  assert {
    condition     = length(output.artifactory_repositories_candidate) == 0
    error_message = "Nothing may be created while artifactory_repositories is null."
  }
}

run "configuration_refused" {
  command = plan
  variables {
    artifactory_repositories = {}
  }
  expect_failures = [var.artifactory_repositories]
}
