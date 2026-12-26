# gate main.tf.json var.prepared_configuration == null
# Offline plan behind the gate. The repository keeps the gate closed.
mock_provider "aws" {}

variables {
  scope                  = { project = "project-b", environment = "prod", partition = "aws", account_id = "222222222222", region = "ca-central-1" }
  prepared_configuration = { certificate_parameter_name = "/project-b/prod/ca-central-1/pki/backend-client-certificate-arn" }
}

run "only_a_reference_is_kept" {
  command = plan
  assert {
    condition     = aws_ssm_parameter.backend_client_certificate["candidate"].type == "String" && aws_ssm_parameter.backend_client_certificate["candidate"].insecure_value == "UNINITIALIZED" && length(aws_acm_certificate.this) == 0
    error_message = "Terraform keeps the name of a parameter for a certificate ARN and no certificate."
  }
}
