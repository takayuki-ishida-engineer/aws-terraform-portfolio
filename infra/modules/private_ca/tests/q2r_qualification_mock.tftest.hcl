mock_provider "aws" {}

variables {
  scope = { project = "fixture", environment = "dev", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
}

run "fixed_positive" {
  command = plan
  variables {
    configuration = { organization = "Fixture", common_name = "ca.example.invalid" }
  }
  assert {
    condition     = aws_acmpca_certificate_authority.this["candidate"].type == "SUBORDINATE" && aws_acmpca_certificate_authority.this["candidate"].certificate_authority_configuration[0].signing_algorithm == "SHA256WITHRSA"
    error_message = "The scoped configuration must produce only its approved synthetic plan boundary."
  }
}

run "unqualified_binding_refused" {
  command = plan
  variables {
    configuration = { organization = "Fixture", common_name = "external.example" }
  }
  expect_failures = [var.configuration]
}
