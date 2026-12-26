# Offline plan of the managed Argo CD with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  scope                    = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  cluster_name             = "project-prod-eks"
  permissions_boundary_arn = "arn:aws:iam::000000000000:policy/project-prod-policy-boundary-service"
  vpc_endpoint_ids         = ["vpce-0123456789abcdef0"]
  identity = {
    instance_arn       = "arn:aws:sso:::instance/ssoins-0123456789abcdef"
    region             = "ca-central-1"
    viewer_group_ids   = ["00000000-0000-0000-0000-000000000001"]
    operator_group_ids = ["00000000-0000-0000-0000-000000000002"]
  }
  admission_receipt = {
    policies      = ["protected-namespaces", "protected-definitions", "argocd-applications", "argo-workload-destinations", "workload-subresources"]
    bundle_sha256 = "0000000000000000000000000000000000000000000000000000000000000000"
  }
}

run "rights_end_at_the_workload_namespaces" {
  command = plan
  assert {
    condition     = one(aws_eks_access_policy_association.workloads.access_scope).type == "namespace" && toset(one(aws_eks_access_policy_association.workloads.access_scope).namespaces) == toset(["project-app", "project-data"])
    error_message = "The association must equal the destinations of the project."
  }
  assert {
    condition     = aws_eks_capability.argocd.delete_propagation_policy == "RETAIN" && output.delivery.role_name == "project-prod-role-argocd"
    error_message = "Removal is an ordered procedure, and the admission policies need the role name."
  }
}

run "missing_admission_policy_is_refused" {
  command = plan
  variables {
    admission_receipt = {
      policies      = ["argocd-applications", "argo-workload-destinations", "workload-subresources"]
      bundle_sha256 = "0000000000000000000000000000000000000000000000000000000000000000"
    }
  }
  expect_failures = [var.admission_receipt]
}

run "public_api_is_refused" {
  command = plan
  variables {
    vpc_endpoint_ids = []
  }
  expect_failures = [var.vpc_endpoint_ids]
}

run "one_group_for_both_roles_is_refused" {
  command = plan
  variables {
    identity = {
      instance_arn       = "arn:aws:sso:::instance/ssoins-0123456789abcdef"
      region             = "ca-central-1"
      viewer_group_ids   = ["00000000-0000-0000-0000-000000000001"]
      operator_group_ids = ["00000000-0000-0000-0000-000000000001"]
    }
  }
  expect_failures = [var.identity]
}
