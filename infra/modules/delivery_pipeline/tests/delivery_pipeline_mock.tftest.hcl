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

# Pass 7 (written, not run): promotion, environment binding, Artifactory and egress.

run "dev_has_no_promote_role" {
  command = plan
  assert {
    condition     = length(aws_iam_role.promote) == 0 && output.promotion_source_environment == null
    error_message = "DEV builds images; it has no promotion role."
  }
  assert {
    condition     = contains(output.egress_requirements.https_domains, "rekor.sigstore.dev") && !contains(output.egress_requirements.https_domains, "get.helm.sh")
    error_message = "gitops mode needs Sigstore and no Helm download."
  }
}

run "dev_refuses_promotion" {
  command = plan
  variables {
    promotion = {
      source_repository_arns = ["arn:aws:ecr:ca-central-1:000000000000:repository/project-dev-ecr-sample"]
      subjects               = ["repo:example-owner/example-repo:environment:promote-dev"]
    }
  }
  expect_failures = [var.promotion]
}

run "stg_promotes_from_dev_only" {
  command = plan
  variables {
    expected_scope      = { environment = "stg", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
    name_prefix         = "project-stg"
    ecr_repository_arns = ["arn:aws:ecr:ca-central-1:000000000000:repository/project-stg-ecr-sample"]
    eks = {
      cluster_name = "project-stg-eks"
      cluster_arn  = "arn:aws:eks:ca-central-1:000000000000:cluster/project-stg-eks"
      namespaces   = ["sample"]
    }
    promotion = {
      source_repository_arns = ["arn:aws:ecr:ca-central-1:000000000000:repository/project-dev-ecr-sample"]
      subjects               = ["repo:example-owner/example-repo:environment:promote-stg"]
    }
  }
  assert {
    condition     = length(aws_iam_role.promote) == 1 && output.promotion_source_environment == "dev"
    error_message = "STG gets one promote role sourcing DEV."
  }
  assert {
    condition     = strcontains(aws_iam_role_policy.promote["this"].policy, "project-dev-ecr-sample") && !strcontains(aws_iam_role_policy.promote["this"].policy, "ecr:BatchDeleteImage")
    error_message = "The promote role pulls DEV and never deletes images."
  }
}

run "prod_refuses_dev_sources" {
  command = plan
  variables {
    expected_scope      = { environment = "prod", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
    name_prefix         = "project-prod"
    ecr_repository_arns = ["arn:aws:ecr:ca-central-1:000000000000:repository/project-prod-ecr-sample"]
    eks = {
      cluster_name = "project-prod-eks"
      cluster_arn  = "arn:aws:eks:ca-central-1:000000000000:cluster/project-prod-eks"
      namespaces   = ["sample"]
    }
    promotion = {
      source_repository_arns = ["arn:aws:ecr:ca-central-1:000000000000:repository/project-dev-ecr-sample"]
      subjects               = ["repo:example-owner/example-repo:environment:promote-prod"]
    }
  }
  expect_failures = [var.promotion]
}

run "artifactory_token_is_a_secret_reference" {
  command = plan
  variables {
    artifactory = {
      host                  = "registry.example.com"
      repository_prefix     = "docker-local/project"
      username              = "codebuild-reader"
      read_token_secret_arn = "arn:aws:secretsmanager:ca-central-1:000000000000:secret:project/dev/artifactory/read-abc123"
    }
  }
  assert {
    condition     = one([for v in aws_codebuild_project.deploy.environment[0].environment_variable : v.type if v.name == "ARTIFACTORY_TOKEN"]) == "SECRETS_MANAGER"
    error_message = "The Artifactory token must be resolved by CodeBuild from Secrets Manager."
  }
  assert {
    condition     = contains(output.egress_requirements.https_domains, "registry.example.com")
    error_message = "The Artifactory host is part of the egress contract."
  }
}
