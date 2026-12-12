# Pre-implementation mock test (written, not run): mock AWS provider, synthetic
# account 000000000000.
mock_provider "aws" {
  mock_resource "aws_iam_openid_connect_provider" {
    defaults = { arn = "arn:aws:iam::000000000000:oidc-provider/token.actions.githubusercontent.com" }
  }
  mock_resource "aws_iam_role" {
    defaults = { arn = "arn:aws:iam::000000000000:role/mock" }
  }
  mock_resource "aws_cloudwatch_log_group" {
    defaults = { arn = "arn:aws:logs:ca-central-1:000000000000:log-group:/aws/codebuild/mock" }
  }
}

variables {
  expected_scope      = { environment = "dev", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
  name_prefix         = "project-dev"
  github_oidc         = { subjects = ["repo:example-owner/example-repo:environment:image-publish"] }
  ecr_repository_arns = ["arn:aws:ecr:ca-central-1:000000000000:repository/project-dev-ecr-sample"]
  network = {
    vpc_id     = "vpc-0123456789abcdef0"
    vpc_cidr   = "10.40.0.0/16"
    subnet_ids = ["subnet-00000000000000001"]
  }
  eks = {
    cluster_name = "project-dev-eks"
    cluster_arn  = "arn:aws:eks:ca-central-1:000000000000:cluster/project-dev-eks"
    namespaces   = ["sample"]
  }
  signature_identity     = { certificate_identity = "https://github.com/example-owner/example-repo/.github/workflows/image-supply-chain.yml@refs/heads/main" }
  notification_topic_arn = "arn:aws:sns:ca-central-1:000000000000:project-dev-sns-ops"
}

run "gitops_mode_is_read_only_and_namespaced" {
  command = plan
  assert {
    condition     = aws_eks_access_policy_association.deploy.policy_arn == "arn:aws:eks::aws:cluster-access-policy/AmazonEKSViewPolicy" && one(aws_eks_access_policy_association.deploy.access_scope).type == "namespace"
    error_message = "gitops mode must use the namespace-scoped view policy."
  }
  assert {
    condition     = aws_codebuild_project.deploy.environment[0].privileged_mode == false
    error_message = "CodeBuild must not run privileged."
  }
}

run "trust_is_exact_subject" {
  command = plan
  assert {
    condition     = strcontains(aws_iam_role.publish.assume_role_policy, "repo:example-owner/example-repo:environment:image-publish") && !strcontains(aws_iam_role.publish.assume_role_policy, "*")
    error_message = "The publish role must trust exact subjects only."
  }
  assert {
    condition     = length(aws_vpc_security_group_egress_rule.internet_https) == 0
    error_message = "Internet egress is opt-in."
  }
}

run "wildcard_subject_refused" {
  command = plan
  variables {
    github_oidc = { subjects = ["repo:example-owner/*"] }
  }
  expect_failures = [var.github_oidc]
}

run "system_namespace_refused" {
  command = plan
  variables {
    eks = {
      cluster_name = "project-dev-eks"
      cluster_arn  = "arn:aws:eks:ca-central-1:000000000000:cluster/project-dev-eks"
      namespaces   = ["kube-system"]
    }
  }
  expect_failures = [var.eks]
}

run "existing_provider_reused" {
  command = plan
  variables {
    github_oidc = {
      existing_provider_arn = "arn:aws:iam::000000000000:oidc-provider/token.actions.githubusercontent.com"
      subjects              = ["repo:example-owner/example-repo:environment:image-publish"]
    }
  }
  assert {
    condition     = length(aws_iam_openid_connect_provider.github) == 0
    error_message = "An existing provider must not be duplicated."
  }
}
