mock_provider "aws" {}

variables {
  scope = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
}

run "w2_empty_runtime_roles_not_ready" {
  command = plan
  assert {
    condition     = length(output.service_permission_reference_candidate.roles) == 0 && !output.service_permission_reference_candidate.activation_permitted
    error_message = "W2 source contract mismatch: w2_empty_runtime_roles_not_ready."
  }
}

run "w2_no_identity_in_absence_of_producer" {
  command = plan
  assert {
    condition = (
      output.service_identity_reference_candidate.identity_ref == null &&
      length(output.service_identity_reference_candidate.role_metadata) == 0 &&
      !output.service_identity_reference_candidate.activation_permitted &&
      output.candidate_interfaces.produced["identity-ref"].value == null
    )
    error_message = "An unissued identity or empty role list must not project a trusted role."
  }
}

run "w2_refuse_unapproved_service_role" {
  command = plan
  variables {
    service_identity_design = {}
  }
  expect_failures = [var.service_identity_design]
}
