# gate pki-boundary.tf var.pki_design == null
# gate infra/stacks/security/main.tf.json var.pki_prepared_configuration == null
# gate infra/modules/private_ca/main.tf.json var.prepared_configuration == null
# gate infra/modules/certificate_automation/main.tf.json var.prepared_configuration == null
# Offline plan behind the gates: a root and an issuing authority with the reviewed lifetimes and the parameter of the client certificate. The repository keeps every gate closed. All identifiers are dummies.
mock_provider "aws" {}

variables {
  scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
  operator_inputs = {
    pca_subjects_and_validity = {
      root        = { common_name = "root.project.example.invalid", validity_days = 3650 }
      subordinate = { common_name = "issuing.project.example.invalid", validity_days = 1825 }
    }
    certificate_parameter_name = "/project/prod/ca-central-1/pki/backend-client-certificate-arn"
  }
  pki_design = {
    root        = { organization = "Synthetic Organization", common_name = "root.project.example.invalid", validity_days = 3650 }
    subordinate = { organization = "Synthetic Organization", common_name = "issuing.project.example.invalid", validity_days = 1825 }
  }
}

run "two_authorities_and_one_parameter" {
  command = plan
  assert {
    condition     = output.pki_reference_candidate.hierarchy.root_validity_days == 3650 && output.pki_reference_candidate.hierarchy.subordinate_validity_days == 1825 && output.pki_reference_candidate.hierarchy.subordinate_template == "SubordinateCACertificate_PathLen0/V1"
    error_message = "The issuing authority lives shorter than the root and signs no further authority."
  }
  assert {
    condition     = output.pki_reference_candidate.pki_ref.certificate_parameter_name == "/project/prod/ca-central-1/pki/backend-client-certificate-arn" && output.pki_reference_candidate.parameter.terraform_ignores_value && !output.pki_reference_candidate.activation_permitted
    error_message = "Terraform owns the parameter and never its value."
  }
}

run "another_lifetime_of_the_root_is_refused" {
  command = plan
  variables {
    operator_inputs = {
      pca_subjects_and_validity = {
        root        = { common_name = "root.project.example.invalid", validity_days = 1830 }
        subordinate = { common_name = "issuing.project.example.invalid", validity_days = 1825 }
      }
      certificate_parameter_name = "/project/prod/ca-central-1/pki/backend-client-certificate-arn"
    }
    pki_design = {
      root        = { organization = "Synthetic Organization", common_name = "root.project.example.invalid", validity_days = 1830 }
      subordinate = { organization = "Synthetic Organization", common_name = "issuing.project.example.invalid", validity_days = 1825 }
    }
  }
  expect_failures = [var.pki_design]
}
