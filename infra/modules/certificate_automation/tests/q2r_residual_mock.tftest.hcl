mock_provider "aws" {}

variables {
  scope = { project = "fixture", environment = "dev", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
}

run "residual_positive" {
  command = plan
  variables {
    configuration = { domain_name = "backend.example.invalid" }
  }
  assert {
    condition     = length(aws_acm_certificate.this) == 0 && length(aws_ssm_parameter.backend_client_certificate) == 1 && aws_ssm_parameter.backend_client_certificate["candidate"].type == "String" && aws_ssm_parameter.backend_client_certificate["candidate"].insecure_value == "UNINITIALIZED" && output.backend_client_parameter_name == "/fixture/dev/ca-central-1/pki/backend-client-certificate-arn"
    error_message = "The fixture must stay inside the registered synthetic resource boundary."
  }
}

run "residual_unqualified_input_rejected" {
  command = plan
  variables {
    configuration = { domain_name = "backend.example.net" }
  }
  expect_failures = [var.configuration]
}
