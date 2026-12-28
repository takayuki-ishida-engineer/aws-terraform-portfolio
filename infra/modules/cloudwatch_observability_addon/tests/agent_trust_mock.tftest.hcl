# Offline plan: only the agent of this cluster can use the role.
mock_provider "aws" {}

variables {
  name_prefix              = "project-prod"
  cluster_name             = "project-prod-eks"
  addon_version            = "v4.1.0-eksbuild.1"
  permissions_boundary_arn = "arn:aws:iam::000000000000:policy/project-prod-policy-boundary-workload"
}

run "one_service_account_of_one_cluster" {
  command = plan
  assert {
    condition = jsonencode(jsondecode(aws_iam_role.agent.assume_role_policy).Statement[0].Condition.StringEquals) == jsonencode({
      "aws:RequestTag/eks-cluster-name"           = "project-prod-eks"
      "aws:RequestTag/kubernetes-namespace"       = "amazon-cloudwatch"
      "aws:RequestTag/kubernetes-service-account" = "cloudwatch-agent"
      "aws:SourceAccount"                         = "000000000000"
    })
    error_message = "The trust policy needs account, cluster, namespace and service account."
  }
}
