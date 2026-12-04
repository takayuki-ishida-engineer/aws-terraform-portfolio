mock_provider "aws" {}

variables {
  scope = { "project" : "fixture", "environment" : "dev", "partition" : "aws", "region" : "ca-central-1", "account_id" : "000000000000" }
}

run "synthetic_selected" {
  command = plan
  variables {
    configuration = {
      "cluster_name" : "fixture-dev-eks",
      "capability_name" : "fixture-dev-argocd",
      "capability_role_arn" : "arn:aws:iam::000000000000:role/fixture-dev-argocd",
      "instance_arn" : "arn:aws:sso:::instance/ssoins-0000000000000001",
      "approved_access" : {
        "policy_arn" : "arn:aws:eks::aws:cluster-access-policy/AmazonEKSEditPolicy",
        "principal_arn" : "arn:aws:iam::000000000000:role/fixture-dev-argocd",
        "namespaces" : [
          "workloads"
        ]
      }
    }
  }
  assert {
    condition     = aws_eks_capability.this["candidate"].delete_propagation_policy == "RETAIN" && one(aws_eks_access_policy_association.argocd_workloads["candidate"].access_scope).type == "namespace" && toset(one(aws_eks_access_policy_association.argocd_workloads["candidate"].access_scope).namespaces) == toset(["workloads"])
    error_message = "Argo must retain managed objects and limit the policy to the workload namespace."
  }
}

run "reject_outside_contract" {
  command = plan
  variables {
    configuration = {
      "cluster_name" : "other-cluster",
      "capability_name" : "fixture-dev-argocd",
      "capability_role_arn" : "arn:aws:iam::000000000000:role/fixture-dev-argocd",
      "instance_arn" : "arn:aws:sso:::instance/ssoins-0000000000000001",
      "approved_access" : {
        "policy_arn" : "arn:aws:eks::aws:cluster-access-policy/AmazonEKSEditPolicy",
        "principal_arn" : "arn:aws:iam::000000000000:role/fixture-dev-argocd",
        "namespaces" : [
          "workloads"
        ]
      }
    }
  }
  expect_failures = [var.configuration]
}
