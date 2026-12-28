# gate main.tf.json var.prepared_configuration == null
# Offline plan behind the gate. The repository keeps the gate closed.
mock_provider "aws" {}

variables {
  scope = { project = "project-b", environment = "prod", partition = "aws", account_id = "222222222222", region = "ca-central-1" }
  prepared_configuration = {
    root        = { organization = "Project B", common_name = "root.project-b.example.invalid", validity_days = 3650 }
    subordinate = { organization = "Project B", common_name = "workload.project-b.example.invalid", validity_days = 1825 }
  }
}

run "hierarchy_has_one_level" {
  command = plan
  assert {
    condition     = aws_acmpca_certificate_authority.root["candidate"].type == "ROOT" && aws_acmpca_certificate_authority.this["candidate"].type == "SUBORDINATE" && aws_acmpca_certificate.subordinate["candidate"].template_arn == "arn:aws:acm-pca:::template/SubordinateCACertificate_PathLen0/V1"
    error_message = "The root signs one workload authority that ends earlier and cannot sign another authority."
  }
  assert {
    condition     = aws_acmpca_certificate.root["candidate"].validity[0].value == "3650" && aws_acmpca_certificate.subordinate["candidate"].validity[0].value == "1825"
    error_message = "The root signs one workload authority that ends earlier and cannot sign another authority."
  }
}

run "a_longer_subordinate_is_refused" {
  command = plan
  variables {
    prepared_configuration = {
      root        = { organization = "Project B", common_name = "root.project-b.example.invalid", validity_days = 1825 }
      subordinate = { organization = "Project B", common_name = "workload.project-b.example.invalid", validity_days = 1825 }
    }
  }
  expect_failures = [var.prepared_configuration]
}
