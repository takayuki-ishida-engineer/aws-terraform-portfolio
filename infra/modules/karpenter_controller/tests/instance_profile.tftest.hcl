# Offline plan of the two node identities with synthetic values and a mock provider.
mock_provider "aws" {
  mock_data "aws_partition" {
    defaults = { partition = "aws" }
  }
}

variables {
  expected_scope = { environment = "prod", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
  name_prefix    = "project-prod"
  cluster_name   = "project-prod-eks"
  node_role_arn  = "arn:aws:iam::000000000000:role/project-prod-role-eks-node"
}

run "controller_creates_profiles_without_a_prepared_one" {
  command = plan
  assert {
    condition     = length(local.policies["iam-integration"].Statement) == 4 && length(aws_iam_instance_profile.node) == 0 && output.node_class_identity.role == "project-prod-role-eks-node"
    error_message = "The published controller policy stays complete for spec.role."
  }
}

run "prepared_profile_removes_every_iam_write" {
  command = plan
  variables {
    node_instance_profile_name = "project-prod-profile-karpenter-node"
  }
  assert {
    condition     = [for s in local.policies["iam-integration"].Statement : s.Sid] == ["AllowPassingInstanceRole"]
    error_message = "With a prepared profile only the node role is passed."
  }
  assert {
    condition     = aws_iam_instance_profile.node["project-prod-profile-karpenter-node"].role == "project-prod-role-eks-node" && output.node_class_identity.role == null
    error_message = "Exactly one identity field is used."
  }
}
