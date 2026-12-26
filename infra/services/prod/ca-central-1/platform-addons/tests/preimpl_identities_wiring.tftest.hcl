# Pre-implementation native test candidate (not run): the identity wiring stays inert
# under the M2a rule.
mock_provider "aws" {}

variables {
  scope = {
    project     = "project"
    environment = "prod"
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
    karpenter_controller = { node_role_arn = "arn:aws:iam::000000000000:role/project-prod-role-eks-node" }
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
        secret_arns     = ["arn:aws:secretsmanager:ca-central-1:000000000000:secret:/project/prod/app/config-AbCdEf"]
      }
    }
  }
  expect_failures = [var.workload_identity]
}

run "eks_addons_inert_by_default" {
  command = plan
  assert {
    condition     = length(output.eks_cluster_addons_candidate) == 0 && length(output.zonal_node_groups_candidate) == 0
    error_message = "No EKS add-on or node pool may be created while its input is null."
  }
}

run "eks_cluster_addons_refused" {
  command = plan
  variables {
    eks_cluster_addons = { pod_identity_agent_addon_version = "v1.3.10-eksbuild.2" }
  }
  expect_failures = [var.eks_cluster_addons]
}

run "zonal_node_groups_refused" {
  command = plan
  variables {
    zonal_node_groups = {
      sys = {
        kubernetes_version     = "1.33"
        node_role_arn          = "arn:aws:iam::000000000000:role/project-prod-role-eks-node"
        node_security_group_id = "sg-0123456789abcdef0"
        subnet_ids_by_az       = { "ca-central-1a" = ["subnet-0aaaaaaaaaaaaaaa1"] }
        node_pool              = { instance_types = ["t3.medium"], min_size = 1, desired_size = 1, max_size = 2 }
      }
    }
  }
  expect_failures = [var.zonal_node_groups]
}
