# Pre-implementation native test candidate (not run): the identity wiring stays inert
# under the M2a rule.
mock_provider "aws" {}

variables {
  scope = {
    project     = "project"
    environment = "dev"
    partition   = "aws"
    account_id  = "000000000000"
    region      = "ca-central-1"
  }
}

run "identities_inert_by_default" {
  command = plan
  assert {
    condition     = length(output.karpenter_controller_candidate) == 0 && length(output.vault_aws_dependencies_candidate) == 0 && length(output.workload_identity_candidate) == 0
    error_message = "No identity candidate may be created while its input is null."
  }
}

run "karpenter_controller_refused" {
  command = plan
  variables {
    karpenter_controller = { node_role_arn = "arn:aws:iam::000000000000:role/project-dev-role-eks-node" }
  }
  expect_failures = [var.karpenter_controller]
}

run "vault_dependencies_refused" {
  command = plan
  variables {
    vault_aws_dependencies = {}
  }
  expect_failures = [var.vault_aws_dependencies]
}

run "workload_identity_refused" {
  command = plan
  variables {
    workload_identity = {
      sample-api = {
        namespace       = "project-app"
        service_account = "project-application"
        secret_arns     = ["arn:aws:secretsmanager:ca-central-1:000000000000:secret:/project/dev/app/config-AbCdEf"]
      }
    }
  }
  expect_failures = [var.workload_identity]
}
