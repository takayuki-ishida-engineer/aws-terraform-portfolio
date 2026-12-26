# gate operator-sign-in.tf var.operator_sign_in == null
# Offline plan behind the gate. The repository keeps the gate closed.
mock_provider "aws" {}

variables {
  scope            = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  operator_sign_in = { grafana_host = "grafana.internal.example.invalid", domain_prefix = "project-prod-operators" }
}

run "sign_in_is_wired" {
  command = plan
  assert {
    condition     = output.operator_sign_in_candidate.sign_in.domain == "project-prod-operators.auth.ca-central-1.amazoncognito.com" && !output.operator_sign_in_candidate.activation_permitted
    error_message = "The root passes the reviewed names."
  }
}
