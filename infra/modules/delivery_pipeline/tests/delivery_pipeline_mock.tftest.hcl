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

# TF-D10 (MR) | explicit existing OIDC provider so the Federated principal is known at plan
run "trust_is_exact_subject" {
  command = plan
  variables {
    github_oidc = {
      existing_provider_arn = "arn:aws:iam::000000000000:oidc-provider/token.actions.githubusercontent.com"
      subjects              = ["repo:example-owner/example-repo:environment:image-publish"]
    }
  }
  assert {
    condition     = jsonencode(jsondecode(aws_iam_role.publish.assume_role_policy)) == jsonencode({ Version = "2012-10-17", Statement = [{ Sid = "GitHubActionsExactSubjects", Effect = "Allow", Principal = { Federated = "arn:aws:iam::000000000000:oidc-provider/token.actions.githubusercontent.com" }, Action = "sts:AssumeRoleWithWebIdentity", Condition = { StringEquals = { "token.actions.githubusercontent.com:aud" = "sts.amazonaws.com", "token.actions.githubusercontent.com:sub" = ["repo:example-owner/example-repo:environment:image-publish"] } } }] })
    error_message = "The publish trust is exactly one web-identity statement for the OIDC provider, audience sts.amazonaws.com and the exact subject list."
  }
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

# =============================================================================
# Batch 12A (A08, SA04 section 4; TF-D01..D10; RT-08 is mapped only to the IAM
# conditions below). Two independent strict fixtures in synthetic account
# 999999999999: J (JFrog Artifactory) and P (ECR). Each run changes one condition.
# The log group and publish role ARNs get distinct plan-time mock values
# (override_during = plan); policies, Sids, conditions and outputs are never mocked.
# S is a Secrets Manager ARN reference, not a secret value. Tests: NOT EXECUTED; a pass
# shows generated policy documents only, never effective AWS permission, a build or a
# registry call. Runs are command = plan with the mock provider only.
# =============================================================================

# TF-D01, RT-08 (mapped) | J
run "jfrog_explicit_cmk_policy" {
  command = plan
  override_resource {
    target          = aws_cloudwatch_log_group.this
    override_during = plan
    values          = { arn = "arn:aws:logs:ca-central-1:999999999999:log-group:/aws/codebuild/project-dev-codebuild-deploy" }
  }
  override_resource {
    target          = aws_iam_role.publish
    override_during = plan
    values          = { arn = "arn:aws:iam::999999999999:role/project-dev-role-github-publish" }
  }
  variables {
    expected_scope          = {
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "999999999999"
    }
    name_prefix             = "project-dev"
    github_oidc             = {
      existing_provider_arn = "arn:aws:iam::999999999999:oidc-provider/token.actions.githubusercontent.com"
      subjects              = ["repo:example-owner/example-repo:environment:image-publish"]
    }
    network                 = {
      vpc_id               = "vpc-0123456789abcdef0"
      vpc_cidr             = "10.40.0.0/16"
      subnet_ids           = ["subnet-00000000000000001"]
      allow_internet_https = false
    }
    eks                     = {
      cluster_name = "project-dev-eks"
      cluster_arn  = "arn:aws:eks:ca-central-1:999999999999:cluster/project-dev-eks"
      mode         = "gitops"
      namespaces   = ["sample"]
    }
    notification_topic_arn  = "arn:aws:sns:ca-central-1:999999999999:project-dev-sns-ops"
    application_registry    = "jfrog_artifactory"
    app_release_purposes    = ["synthetic-app", "dbt"]
    ecr_repository_arns     = []
    promotion               = null
    release_verify_subjects = null
    mirror                  = null
    codebuild               = {}
    artifactory             = {
      host                  = "registry.example.invalid"
      repository_prefix     = "project-dev-docker-local/"
      username              = "codebuild-reader"
      read_token_secret_arn = "arn:aws:secretsmanager:ca-central-1:999999999999:secret:project/dev/artifactory/read-Ab12Cd"
      secret_kms_key_arn    = "arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003"
    }
  }

  assert {
    condition     = jsonencode(jsondecode(aws_iam_role_policy.deploy.policy)) == jsonencode({ Version = "2012-10-17", Statement = [{ Sid = "WriteOwnLogs", Effect = "Allow", Action = ["logs:CreateLogStream", "logs:PutLogEvents"], Resource = ["arn:aws:logs:ca-central-1:999999999999:log-group:/aws/codebuild/project-dev-codebuild-deploy:log-stream:*"] }, { Sid = "VpcNetworkInterfaceLifecycle", Effect = "Allow", Action = ["ec2:CreateNetworkInterface", "ec2:DescribeDhcpOptions", "ec2:DescribeNetworkInterfaces", "ec2:DeleteNetworkInterface", "ec2:DescribeSubnets", "ec2:DescribeSecurityGroups", "ec2:DescribeVpcs"], Resource = ["*"] }, { Sid = "NetworkInterfacePermissionInListedSubnets", Effect = "Allow", Action = ["ec2:CreateNetworkInterfacePermission"], Resource = ["arn:aws:ec2:ca-central-1:999999999999:network-interface/*"], Condition = { StringEquals = { "ec2:AuthorizedService" = "codebuild.amazonaws.com" }, ArnEquals = { "ec2:Subnet" = ["arn:aws:ec2:ca-central-1:999999999999:subnet/subnet-00000000000000001"] } } }, { Sid = "DescribeTargetCluster", Effect = "Allow", Action = ["eks:DescribeCluster"], Resource = ["arn:aws:eks:ca-central-1:999999999999:cluster/project-dev-eks"] }, { Sid = "ReadArtifactoryToken", Effect = "Allow", Action = ["secretsmanager:GetSecretValue"], Resource = ["arn:aws:secretsmanager:ca-central-1:999999999999:secret:project/dev/artifactory/read-Ab12Cd"] }, { Sid = "DecryptArtifactoryToken", Effect = "Allow", Action = ["kms:Decrypt"], Resource = ["arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003"], Condition = { StringEquals = { "kms:ViaService" = "secretsmanager.ca-central-1.amazonaws.com", "kms:EncryptionContext:SecretARN" = "arn:aws:secretsmanager:ca-central-1:999999999999:secret:project/dev/artifactory/read-Ab12Cd" } } }] })
    error_message = "The deploy policy is exactly the J document (no ArtifactKeyThroughS3 without that key)."
  }

  assert {
    condition     = length(distinct([for s in jsondecode(aws_iam_role_policy.deploy.policy).Statement : s.Sid])) == length(jsondecode(aws_iam_role_policy.deploy.policy).Statement)
    error_message = "Every Sid is unique."
  }

  assert {
    condition     = jsonencode(sort([for s in jsondecode(aws_iam_role_policy.deploy.policy).Statement : s.Sid])) == jsonencode(["DecryptArtifactoryToken", "DescribeTargetCluster", "NetworkInterfacePermissionInListedSubnets", "ReadArtifactoryToken", "VpcNetworkInterfaceLifecycle", "WriteOwnLogs"])
    error_message = "The Sid set is exactly the expected set."
  }

  assert {
    condition     = jsonencode(one([for s in jsondecode(aws_iam_role_policy.deploy.policy).Statement : s if s.Sid == "WriteOwnLogs"])) == jsonencode({ Sid = "WriteOwnLogs", Effect = "Allow", Action = ["logs:CreateLogStream", "logs:PutLogEvents"], Resource = ["arn:aws:logs:ca-central-1:999999999999:log-group:/aws/codebuild/project-dev-codebuild-deploy:log-stream:*"] })
    error_message = "WriteOwnLogs: effect, action, resource and condition are exact with no extra key."
  }

  assert {
    condition     = jsonencode(one([for s in jsondecode(aws_iam_role_policy.deploy.policy).Statement : s if s.Sid == "VpcNetworkInterfaceLifecycle"])) == jsonencode({ Sid = "VpcNetworkInterfaceLifecycle", Effect = "Allow", Action = ["ec2:CreateNetworkInterface", "ec2:DescribeDhcpOptions", "ec2:DescribeNetworkInterfaces", "ec2:DeleteNetworkInterface", "ec2:DescribeSubnets", "ec2:DescribeSecurityGroups", "ec2:DescribeVpcs"], Resource = ["*"] })
    error_message = "VpcNetworkInterfaceLifecycle: effect, action, resource and condition are exact with no extra key."
  }

  assert {
    condition     = jsonencode(one([for s in jsondecode(aws_iam_role_policy.deploy.policy).Statement : s if s.Sid == "NetworkInterfacePermissionInListedSubnets"])) == jsonencode({ Sid = "NetworkInterfacePermissionInListedSubnets", Effect = "Allow", Action = ["ec2:CreateNetworkInterfacePermission"], Resource = ["arn:aws:ec2:ca-central-1:999999999999:network-interface/*"], Condition = { StringEquals = { "ec2:AuthorizedService" = "codebuild.amazonaws.com" }, ArnEquals = { "ec2:Subnet" = ["arn:aws:ec2:ca-central-1:999999999999:subnet/subnet-00000000000000001"] } } })
    error_message = "NetworkInterfacePermissionInListedSubnets: effect, action, resource and condition are exact with no extra key."
  }

  assert {
    condition     = jsonencode(one([for s in jsondecode(aws_iam_role_policy.deploy.policy).Statement : s if s.Sid == "DescribeTargetCluster"])) == jsonencode({ Sid = "DescribeTargetCluster", Effect = "Allow", Action = ["eks:DescribeCluster"], Resource = ["arn:aws:eks:ca-central-1:999999999999:cluster/project-dev-eks"] })
    error_message = "DescribeTargetCluster: effect, action, resource and condition are exact with no extra key."
  }

  assert {
    condition     = jsonencode(one([for s in jsondecode(aws_iam_role_policy.deploy.policy).Statement : s if s.Sid == "ReadArtifactoryToken"])) == jsonencode({ Sid = "ReadArtifactoryToken", Effect = "Allow", Action = ["secretsmanager:GetSecretValue"], Resource = ["arn:aws:secretsmanager:ca-central-1:999999999999:secret:project/dev/artifactory/read-Ab12Cd"] })
    error_message = "ReadArtifactoryToken: effect, action, resource and condition are exact with no extra key."
  }

  assert {
    condition     = jsonencode(one([for s in jsondecode(aws_iam_role_policy.deploy.policy).Statement : s if s.Sid == "DecryptArtifactoryToken"])) == jsonencode({ Sid = "DecryptArtifactoryToken", Effect = "Allow", Action = ["kms:Decrypt"], Resource = ["arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003"], Condition = { StringEquals = { "kms:ViaService" = "secretsmanager.ca-central-1.amazonaws.com", "kms:EncryptionContext:SecretARN" = "arn:aws:secretsmanager:ca-central-1:999999999999:secret:project/dev/artifactory/read-Ab12Cd" } } })
    error_message = "DecryptArtifactoryToken: effect, action, resource and condition are exact with no extra key."
  }

  assert {
    condition     = jsonencode([for s in jsondecode(aws_iam_role_policy.deploy.policy).Statement : s.Sid if contains(s.Resource, "*")]) == jsonencode(["VpcNetworkInterfaceLifecycle"])
    error_message = "Only the documented VPC describe statement uses Resource \"*\"."
  }

  assert {
    condition     = alltrue([for a in one([for s in jsondecode(aws_iam_role_policy.deploy.policy).Statement : s if s.Sid == "VpcNetworkInterfaceLifecycle"]).Action : startswith(a, "ec2:")])
    error_message = "The VPC lifecycle statement holds ec2 actions only."
  }
}

# TF-D02, RT-08 (mapped) | J with secret_kms_key_arn = null: no CMK delegation (not proof of an AWS managed key)
run "jfrog_no_cmk_no_decrypt" {
  command = plan
  override_resource {
    target          = aws_cloudwatch_log_group.this
    override_during = plan
    values          = { arn = "arn:aws:logs:ca-central-1:999999999999:log-group:/aws/codebuild/project-dev-codebuild-deploy" }
  }
  override_resource {
    target          = aws_iam_role.publish
    override_during = plan
    values          = { arn = "arn:aws:iam::999999999999:role/project-dev-role-github-publish" }
  }
  variables {
    expected_scope          = {
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "999999999999"
    }
    name_prefix             = "project-dev"
    github_oidc             = {
      existing_provider_arn = "arn:aws:iam::999999999999:oidc-provider/token.actions.githubusercontent.com"
      subjects              = ["repo:example-owner/example-repo:environment:image-publish"]
    }
    network                 = {
      vpc_id               = "vpc-0123456789abcdef0"
      vpc_cidr             = "10.40.0.0/16"
      subnet_ids           = ["subnet-00000000000000001"]
      allow_internet_https = false
    }
    eks                     = {
      cluster_name = "project-dev-eks"
      cluster_arn  = "arn:aws:eks:ca-central-1:999999999999:cluster/project-dev-eks"
      mode         = "gitops"
      namespaces   = ["sample"]
    }
    notification_topic_arn  = "arn:aws:sns:ca-central-1:999999999999:project-dev-sns-ops"
    application_registry    = "jfrog_artifactory"
    app_release_purposes    = ["synthetic-app", "dbt"]
    ecr_repository_arns     = []
    promotion               = null
    release_verify_subjects = null
    mirror                  = null
    codebuild               = {}
    artifactory             = {
      host                  = "registry.example.invalid"
      repository_prefix     = "project-dev-docker-local/"
      username              = "codebuild-reader"
      read_token_secret_arn = "arn:aws:secretsmanager:ca-central-1:999999999999:secret:project/dev/artifactory/read-Ab12Cd"
      secret_kms_key_arn    = null
    }
  }

  assert {
    condition     = jsonencode(jsondecode(aws_iam_role_policy.deploy.policy)) == jsonencode({ Version = "2012-10-17", Statement = [{ Sid = "WriteOwnLogs", Effect = "Allow", Action = ["logs:CreateLogStream", "logs:PutLogEvents"], Resource = ["arn:aws:logs:ca-central-1:999999999999:log-group:/aws/codebuild/project-dev-codebuild-deploy:log-stream:*"] }, { Sid = "VpcNetworkInterfaceLifecycle", Effect = "Allow", Action = ["ec2:CreateNetworkInterface", "ec2:DescribeDhcpOptions", "ec2:DescribeNetworkInterfaces", "ec2:DeleteNetworkInterface", "ec2:DescribeSubnets", "ec2:DescribeSecurityGroups", "ec2:DescribeVpcs"], Resource = ["*"] }, { Sid = "NetworkInterfacePermissionInListedSubnets", Effect = "Allow", Action = ["ec2:CreateNetworkInterfacePermission"], Resource = ["arn:aws:ec2:ca-central-1:999999999999:network-interface/*"], Condition = { StringEquals = { "ec2:AuthorizedService" = "codebuild.amazonaws.com" }, ArnEquals = { "ec2:Subnet" = ["arn:aws:ec2:ca-central-1:999999999999:subnet/subnet-00000000000000001"] } } }, { Sid = "DescribeTargetCluster", Effect = "Allow", Action = ["eks:DescribeCluster"], Resource = ["arn:aws:eks:ca-central-1:999999999999:cluster/project-dev-eks"] }, { Sid = "ReadArtifactoryToken", Effect = "Allow", Action = ["secretsmanager:GetSecretValue"], Resource = ["arn:aws:secretsmanager:ca-central-1:999999999999:secret:project/dev/artifactory/read-Ab12Cd"] }] })
    error_message = "Read stays, Decrypt is absent, every other Sid unchanged."
  }
}

# TF-D03 | J
run "jfrog_token_and_purpose_only" {
  command = plan
  override_resource {
    target          = aws_cloudwatch_log_group.this
    override_during = plan
    values          = { arn = "arn:aws:logs:ca-central-1:999999999999:log-group:/aws/codebuild/project-dev-codebuild-deploy" }
  }
  override_resource {
    target          = aws_iam_role.publish
    override_during = plan
    values          = { arn = "arn:aws:iam::999999999999:role/project-dev-role-github-publish" }
  }
  variables {
    expected_scope          = {
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "999999999999"
    }
    name_prefix             = "project-dev"
    github_oidc             = {
      existing_provider_arn = "arn:aws:iam::999999999999:oidc-provider/token.actions.githubusercontent.com"
      subjects              = ["repo:example-owner/example-repo:environment:image-publish"]
    }
    network                 = {
      vpc_id               = "vpc-0123456789abcdef0"
      vpc_cidr             = "10.40.0.0/16"
      subnet_ids           = ["subnet-00000000000000001"]
      allow_internet_https = false
    }
    eks                     = {
      cluster_name = "project-dev-eks"
      cluster_arn  = "arn:aws:eks:ca-central-1:999999999999:cluster/project-dev-eks"
      mode         = "gitops"
      namespaces   = ["sample"]
    }
    notification_topic_arn  = "arn:aws:sns:ca-central-1:999999999999:project-dev-sns-ops"
    application_registry    = "jfrog_artifactory"
    app_release_purposes    = ["synthetic-app", "dbt"]
    ecr_repository_arns     = []
    promotion               = null
    release_verify_subjects = null
    mirror                  = null
    codebuild               = {}
    artifactory             = {
      host                  = "registry.example.invalid"
      repository_prefix     = "project-dev-docker-local/"
      username              = "codebuild-reader"
      read_token_secret_arn = "arn:aws:secretsmanager:ca-central-1:999999999999:secret:project/dev/artifactory/read-Ab12Cd"
      secret_kms_key_arn    = "arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003"
    }
  }

  assert {
    condition     = length([for v in aws_codebuild_project.deploy.environment[0].environment_variable : v if v.name == "ARTIFACTORY_TOKEN"]) == 1
    error_message = "Exactly one ARTIFACTORY_TOKEN variable."
  }

  assert {
    condition     = one([for v in aws_codebuild_project.deploy.environment[0].environment_variable : v if v.name == "ARTIFACTORY_TOKEN"]).type == "SECRETS_MANAGER" && one([for v in aws_codebuild_project.deploy.environment[0].environment_variable : v.value if v.name == "ARTIFACTORY_TOKEN"]) == "arn:aws:secretsmanager:ca-central-1:999999999999:secret:project/dev/artifactory/read-Ab12Cd"
    error_message = "The token is the Secrets Manager reference S, resolved by CodeBuild."
  }

  assert {
    condition     = one([for v in aws_codebuild_project.deploy.environment[0].environment_variable : v.value if v.name == "ARTIFACTORY_HOST"]) == "registry.example.invalid" && one([for v in aws_codebuild_project.deploy.environment[0].environment_variable : v.value if v.name == "ARTIFACTORY_USER"]) == "codebuild-reader"
    error_message = "Host and user are literal metadata."
  }

  assert {
    condition     = one([for v in aws_codebuild_project.deploy.environment[0].environment_variable : v.value if v.name == "ALLOWED_REPOSITORY_PREFIXES"]) == "registry.example.invalid/project-dev-docker-local/dbt@sha256:,registry.example.invalid/project-dev-docker-local/synthetic-app@sha256:"
    error_message = "Only the two purpose repositories, by digest; no mirror, ECR fallback or external connection."
  }

  assert {
    condition     = one([for v in aws_codebuild_project.deploy.environment[0].environment_variable : v.value if v.name == "APPLICATION_REGISTRY"]) == "jfrog_artifactory"
    error_message = "The selected registry is recorded."
  }

  assert {
    condition     = output.github_publish_role_arn == null && output.github_codebuild_readback_role_arn == "arn:aws:iam::999999999999:role/project-dev-role-github-publish"
    error_message = "JFrog has no ECR publish role output; the readback role is the publish stub."
  }
}

# TF-D04 | P
run "ecr_explicit_no_artifactory_grant" {
  command = plan
  override_resource {
    target          = aws_cloudwatch_log_group.this
    override_during = plan
    values          = { arn = "arn:aws:logs:ca-central-1:999999999999:log-group:/aws/codebuild/project-dev-codebuild-deploy" }
  }
  override_resource {
    target          = aws_iam_role.publish
    override_during = plan
    values          = { arn = "arn:aws:iam::999999999999:role/project-dev-role-github-publish" }
  }
  variables {
    expected_scope          = {
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "999999999999"
    }
    name_prefix             = "project-dev"
    github_oidc             = {
      existing_provider_arn = "arn:aws:iam::999999999999:oidc-provider/token.actions.githubusercontent.com"
      subjects              = ["repo:example-owner/example-repo:environment:image-publish"]
    }
    network                 = {
      vpc_id               = "vpc-0123456789abcdef0"
      vpc_cidr             = "10.40.0.0/16"
      subnet_ids           = ["subnet-00000000000000001"]
      allow_internet_https = false
    }
    eks                     = {
      cluster_name = "project-dev-eks"
      cluster_arn  = "arn:aws:eks:ca-central-1:999999999999:cluster/project-dev-eks"
      mode         = "gitops"
      namespaces   = ["sample"]
    }
    notification_topic_arn  = "arn:aws:sns:ca-central-1:999999999999:project-dev-sns-ops"
    application_registry    = "amazon_ecr"
    app_release_purposes    = ["synthetic-app", "dbt"]
    ecr_repository_arns     = ["arn:aws:ecr:ca-central-1:999999999999:repository/project-dev-ecr-dbt", "arn:aws:ecr:ca-central-1:999999999999:repository/project-dev-ecr-synthetic-app"]
    promotion               = null
    release_verify_subjects = null
    mirror                  = null
    codebuild               = {}
    artifactory             = null
  }

  assert {
    condition     = jsonencode(jsondecode(aws_iam_role_policy.deploy.policy)) == jsonencode({ Version = "2012-10-17", Statement = [{ Sid = "WriteOwnLogs", Effect = "Allow", Action = ["logs:CreateLogStream", "logs:PutLogEvents"], Resource = ["arn:aws:logs:ca-central-1:999999999999:log-group:/aws/codebuild/project-dev-codebuild-deploy:log-stream:*"] }, { Sid = "VpcNetworkInterfaceLifecycle", Effect = "Allow", Action = ["ec2:CreateNetworkInterface", "ec2:DescribeDhcpOptions", "ec2:DescribeNetworkInterfaces", "ec2:DeleteNetworkInterface", "ec2:DescribeSubnets", "ec2:DescribeSecurityGroups", "ec2:DescribeVpcs"], Resource = ["*"] }, { Sid = "NetworkInterfacePermissionInListedSubnets", Effect = "Allow", Action = ["ec2:CreateNetworkInterfacePermission"], Resource = ["arn:aws:ec2:ca-central-1:999999999999:network-interface/*"], Condition = { StringEquals = { "ec2:AuthorizedService" = "codebuild.amazonaws.com" }, ArnEquals = { "ec2:Subnet" = ["arn:aws:ec2:ca-central-1:999999999999:subnet/subnet-00000000000000001"] } } }, { Sid = "DescribeTargetCluster", Effect = "Allow", Action = ["eks:DescribeCluster"], Resource = ["arn:aws:eks:ca-central-1:999999999999:cluster/project-dev-eks"] }, { Sid = "RegistryLogin", Effect = "Allow", Action = ["ecr:GetAuthorizationToken"], Resource = ["*"] }, { Sid = "VerifyListedRepositories", Effect = "Allow", Action = ["ecr:BatchGetImage", "ecr:DescribeImages", "ecr:GetDownloadUrlForLayer", "ecr:BatchCheckLayerAvailability"], Resource = ["arn:aws:ecr:ca-central-1:999999999999:repository/project-dev-ecr-dbt", "arn:aws:ecr:ca-central-1:999999999999:repository/project-dev-ecr-synthetic-app"] }] })
    error_message = "The ECR deploy policy has RegistryLogin and VerifyListedRepositories and no Artifactory grant."
  }

  assert {
    condition     = jsonencode(jsondecode(aws_iam_role_policy.publish.policy)) == jsonencode({ Version = "2012-10-17", Statement = [{ Sid = "RegistryLogin", Effect = "Allow", Action = ["ecr:GetAuthorizationToken"], Resource = ["*"] }, { Sid = "PushToListedRepositories", Effect = "Allow", Action = ["ecr:BatchCheckLayerAvailability", "ecr:InitiateLayerUpload", "ecr:UploadLayerPart", "ecr:CompleteLayerUpload", "ecr:PutImage", "ecr:BatchGetImage", "ecr:DescribeImages", "ecr:GetDownloadUrlForLayer"], Resource = ["arn:aws:ecr:ca-central-1:999999999999:repository/project-dev-ecr-dbt", "arn:aws:ecr:ca-central-1:999999999999:repository/project-dev-ecr-synthetic-app"] }, { Sid = "StartThisDeployProjectOnly", Effect = "Allow", Action = ["codebuild:BatchGetBuilds"], Resource = ["arn:aws:codebuild:ca-central-1:999999999999:project/project-dev-codebuild-deploy"] }, { Sid = "ReadThisDeployLogs", Effect = "Allow", Action = ["logs:GetLogEvents", "logs:FilterLogEvents"], Resource = ["arn:aws:logs:ca-central-1:999999999999:log-group:/aws/codebuild/project-dev-codebuild-deploy:*"] }] })
    error_message = "The publish policy pushes to the two application repositories only and may only read build state."
  }

  assert {
    condition     = length([for v in aws_codebuild_project.deploy.environment[0].environment_variable : v if startswith(v.name, "ARTIFACTORY_")]) == 0
    error_message = "No ARTIFACTORY_* variable."
  }
}

# TF-D04 | J: the publish policy keeps only build-state and log reads
run "jfrog_publish_sids_without_push" {
  command = plan
  override_resource {
    target          = aws_cloudwatch_log_group.this
    override_during = plan
    values          = { arn = "arn:aws:logs:ca-central-1:999999999999:log-group:/aws/codebuild/project-dev-codebuild-deploy" }
  }
  override_resource {
    target          = aws_iam_role.publish
    override_during = plan
    values          = { arn = "arn:aws:iam::999999999999:role/project-dev-role-github-publish" }
  }
  variables {
    expected_scope          = {
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "999999999999"
    }
    name_prefix             = "project-dev"
    github_oidc             = {
      existing_provider_arn = "arn:aws:iam::999999999999:oidc-provider/token.actions.githubusercontent.com"
      subjects              = ["repo:example-owner/example-repo:environment:image-publish"]
    }
    network                 = {
      vpc_id               = "vpc-0123456789abcdef0"
      vpc_cidr             = "10.40.0.0/16"
      subnet_ids           = ["subnet-00000000000000001"]
      allow_internet_https = false
    }
    eks                     = {
      cluster_name = "project-dev-eks"
      cluster_arn  = "arn:aws:eks:ca-central-1:999999999999:cluster/project-dev-eks"
      mode         = "gitops"
      namespaces   = ["sample"]
    }
    notification_topic_arn  = "arn:aws:sns:ca-central-1:999999999999:project-dev-sns-ops"
    application_registry    = "jfrog_artifactory"
    app_release_purposes    = ["synthetic-app", "dbt"]
    ecr_repository_arns     = []
    promotion               = null
    release_verify_subjects = null
    mirror                  = null
    codebuild               = {}
    artifactory             = {
      host                  = "registry.example.invalid"
      repository_prefix     = "project-dev-docker-local/"
      username              = "codebuild-reader"
      read_token_secret_arn = "arn:aws:secretsmanager:ca-central-1:999999999999:secret:project/dev/artifactory/read-Ab12Cd"
      secret_kms_key_arn    = "arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003"
    }
  }

  assert {
    condition     = jsonencode(jsondecode(aws_iam_role_policy.publish.policy)) == jsonencode({ Version = "2012-10-17", Statement = [{ Sid = "StartThisDeployProjectOnly", Effect = "Allow", Action = ["codebuild:BatchGetBuilds"], Resource = ["arn:aws:codebuild:ca-central-1:999999999999:project/project-dev-codebuild-deploy"] }, { Sid = "ReadThisDeployLogs", Effect = "Allow", Action = ["logs:GetLogEvents", "logs:FilterLogEvents"], Resource = ["arn:aws:logs:ca-central-1:999999999999:log-group:/aws/codebuild/project-dev-codebuild-deploy:*"] }] })
    error_message = "With JFrog the publish policy holds no registry login or push."
  }
}

# TF-D05 | J
run "jfrog_private_codebuild_trust" {
  command = plan
  override_resource {
    target          = aws_cloudwatch_log_group.this
    override_during = plan
    values          = { arn = "arn:aws:logs:ca-central-1:999999999999:log-group:/aws/codebuild/project-dev-codebuild-deploy" }
  }
  override_resource {
    target          = aws_iam_role.publish
    override_during = plan
    values          = { arn = "arn:aws:iam::999999999999:role/project-dev-role-github-publish" }
  }
  variables {
    expected_scope          = {
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "999999999999"
    }
    name_prefix             = "project-dev"
    github_oidc             = {
      existing_provider_arn = "arn:aws:iam::999999999999:oidc-provider/token.actions.githubusercontent.com"
      subjects              = ["repo:example-owner/example-repo:environment:image-publish"]
    }
    network                 = {
      vpc_id               = "vpc-0123456789abcdef0"
      vpc_cidr             = "10.40.0.0/16"
      subnet_ids           = ["subnet-00000000000000001"]
      allow_internet_https = false
    }
    eks                     = {
      cluster_name = "project-dev-eks"
      cluster_arn  = "arn:aws:eks:ca-central-1:999999999999:cluster/project-dev-eks"
      mode         = "gitops"
      namespaces   = ["sample"]
    }
    notification_topic_arn  = "arn:aws:sns:ca-central-1:999999999999:project-dev-sns-ops"
    application_registry    = "jfrog_artifactory"
    app_release_purposes    = ["synthetic-app", "dbt"]
    ecr_repository_arns     = []
    promotion               = null
    release_verify_subjects = null
    mirror                  = null
    codebuild               = {}
    artifactory             = {
      host                  = "registry.example.invalid"
      repository_prefix     = "project-dev-docker-local/"
      username              = "codebuild-reader"
      read_token_secret_arn = "arn:aws:secretsmanager:ca-central-1:999999999999:secret:project/dev/artifactory/read-Ab12Cd"
      secret_kms_key_arn    = "arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003"
    }
  }

  assert {
    condition     = jsonencode(jsondecode(aws_iam_role.deploy.assume_role_policy)) == jsonencode({ Version = "2012-10-17", Statement = [{ Sid = "ThisProjectOnly", Effect = "Allow", Principal = { Service = "codebuild.amazonaws.com" }, Action = "sts:AssumeRole", Condition = { StringEquals = { "aws:SourceAccount" = "999999999999" }, ArnLike = { "aws:SourceArn" = "arn:aws:codebuild:ca-central-1:999999999999:project/project-dev-codebuild-deploy" } } }] })
    error_message = "Only this CodeBuild project in the synthetic account may assume the deploy role."
  }

  assert {
    condition     = aws_vpc_security_group_egress_rule.vpc_https.cidr_ipv4 == "10.40.0.0/16" && aws_vpc_security_group_egress_rule.vpc_https.ip_protocol == "tcp" && aws_vpc_security_group_egress_rule.vpc_https.from_port == 443 && aws_vpc_security_group_egress_rule.vpc_https.to_port == 443
    error_message = "Private TCP 443 to the VPC CIDR."
  }

  assert {
    condition     = length(aws_vpc_security_group_egress_rule.internet_https) == 0
    error_message = "No internet HTTPS element (a security group is not an FQDN route proof)."
  }
}

# TF-D05 | J with allow_internet_https = true
run "jfrog_public_https_refused" {
  command = plan
  override_resource {
    target          = aws_cloudwatch_log_group.this
    override_during = plan
    values          = { arn = "arn:aws:logs:ca-central-1:999999999999:log-group:/aws/codebuild/project-dev-codebuild-deploy" }
  }
  override_resource {
    target          = aws_iam_role.publish
    override_during = plan
    values          = { arn = "arn:aws:iam::999999999999:role/project-dev-role-github-publish" }
  }
  variables {
    expected_scope          = {
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "999999999999"
    }
    name_prefix             = "project-dev"
    github_oidc             = {
      existing_provider_arn = "arn:aws:iam::999999999999:oidc-provider/token.actions.githubusercontent.com"
      subjects              = ["repo:example-owner/example-repo:environment:image-publish"]
    }
    network                 = {
      vpc_id               = "vpc-0123456789abcdef0"
      vpc_cidr             = "10.40.0.0/16"
      subnet_ids           = ["subnet-00000000000000001"]
      allow_internet_https = true
    }
    eks                     = {
      cluster_name = "project-dev-eks"
      cluster_arn  = "arn:aws:eks:ca-central-1:999999999999:cluster/project-dev-eks"
      mode         = "gitops"
      namespaces   = ["sample"]
    }
    notification_topic_arn  = "arn:aws:sns:ca-central-1:999999999999:project-dev-sns-ops"
    application_registry    = "jfrog_artifactory"
    app_release_purposes    = ["synthetic-app", "dbt"]
    ecr_repository_arns     = []
    promotion               = null
    release_verify_subjects = null
    mirror                  = null
    codebuild               = {}
    artifactory             = {
      host                  = "registry.example.invalid"
      repository_prefix     = "project-dev-docker-local/"
      username              = "codebuild-reader"
      read_token_secret_arn = "arn:aws:secretsmanager:ca-central-1:999999999999:secret:project/dev/artifactory/read-Ab12Cd"
      secret_kms_key_arn    = "arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003"
    }
  }
  expect_failures = [var.application_registry]
}

# TF-D06 | J with only the key ARN changed; paired key ownership is an external comparison
run "jfrog_wrong_key_region" {
  command = plan
  override_resource {
    target          = aws_cloudwatch_log_group.this
    override_during = plan
    values          = { arn = "arn:aws:logs:ca-central-1:999999999999:log-group:/aws/codebuild/project-dev-codebuild-deploy" }
  }
  override_resource {
    target          = aws_iam_role.publish
    override_during = plan
    values          = { arn = "arn:aws:iam::999999999999:role/project-dev-role-github-publish" }
  }
  variables {
    expected_scope          = {
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "999999999999"
    }
    name_prefix             = "project-dev"
    github_oidc             = {
      existing_provider_arn = "arn:aws:iam::999999999999:oidc-provider/token.actions.githubusercontent.com"
      subjects              = ["repo:example-owner/example-repo:environment:image-publish"]
    }
    network                 = {
      vpc_id               = "vpc-0123456789abcdef0"
      vpc_cidr             = "10.40.0.0/16"
      subnet_ids           = ["subnet-00000000000000001"]
      allow_internet_https = false
    }
    eks                     = {
      cluster_name = "project-dev-eks"
      cluster_arn  = "arn:aws:eks:ca-central-1:999999999999:cluster/project-dev-eks"
      mode         = "gitops"
      namespaces   = ["sample"]
    }
    notification_topic_arn  = "arn:aws:sns:ca-central-1:999999999999:project-dev-sns-ops"
    application_registry    = "jfrog_artifactory"
    app_release_purposes    = ["synthetic-app", "dbt"]
    ecr_repository_arns     = []
    promotion               = null
    release_verify_subjects = null
    mirror                  = null
    codebuild               = {}
    artifactory             = {
      host                  = "registry.example.invalid"
      repository_prefix     = "project-dev-docker-local/"
      username              = "codebuild-reader"
      read_token_secret_arn = "arn:aws:secretsmanager:ca-central-1:999999999999:secret:project/dev/artifactory/read-Ab12Cd"
      secret_kms_key_arn    = "arn:aws:kms:us-east-1:999999999999:key/00000000-0000-4000-8000-000000000003"
    }
  }
  expect_failures = [var.application_registry]
}

# TF-D06 | J with only the key ARN changed; paired key ownership is an external comparison
run "jfrog_wrong_key_account" {
  command = plan
  override_resource {
    target          = aws_cloudwatch_log_group.this
    override_during = plan
    values          = { arn = "arn:aws:logs:ca-central-1:999999999999:log-group:/aws/codebuild/project-dev-codebuild-deploy" }
  }
  override_resource {
    target          = aws_iam_role.publish
    override_during = plan
    values          = { arn = "arn:aws:iam::999999999999:role/project-dev-role-github-publish" }
  }
  variables {
    expected_scope          = {
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "999999999999"
    }
    name_prefix             = "project-dev"
    github_oidc             = {
      existing_provider_arn = "arn:aws:iam::999999999999:oidc-provider/token.actions.githubusercontent.com"
      subjects              = ["repo:example-owner/example-repo:environment:image-publish"]
    }
    network                 = {
      vpc_id               = "vpc-0123456789abcdef0"
      vpc_cidr             = "10.40.0.0/16"
      subnet_ids           = ["subnet-00000000000000001"]
      allow_internet_https = false
    }
    eks                     = {
      cluster_name = "project-dev-eks"
      cluster_arn  = "arn:aws:eks:ca-central-1:999999999999:cluster/project-dev-eks"
      mode         = "gitops"
      namespaces   = ["sample"]
    }
    notification_topic_arn  = "arn:aws:sns:ca-central-1:999999999999:project-dev-sns-ops"
    application_registry    = "jfrog_artifactory"
    app_release_purposes    = ["synthetic-app", "dbt"]
    ecr_repository_arns     = []
    promotion               = null
    release_verify_subjects = null
    mirror                  = null
    codebuild               = {}
    artifactory             = {
      host                  = "registry.example.invalid"
      repository_prefix     = "project-dev-docker-local/"
      username              = "codebuild-reader"
      read_token_secret_arn = "arn:aws:secretsmanager:ca-central-1:999999999999:secret:project/dev/artifactory/read-Ab12Cd"
      secret_kms_key_arn    = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-4000-8000-000000000003"
    }
  }
  expect_failures = [var.application_registry]
}

# TF-D06 | J with only the key ARN changed; paired key ownership is an external comparison
run "jfrog_zero_key_refused" {
  command = plan
  override_resource {
    target          = aws_cloudwatch_log_group.this
    override_during = plan
    values          = { arn = "arn:aws:logs:ca-central-1:999999999999:log-group:/aws/codebuild/project-dev-codebuild-deploy" }
  }
  override_resource {
    target          = aws_iam_role.publish
    override_during = plan
    values          = { arn = "arn:aws:iam::999999999999:role/project-dev-role-github-publish" }
  }
  variables {
    expected_scope          = {
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "999999999999"
    }
    name_prefix             = "project-dev"
    github_oidc             = {
      existing_provider_arn = "arn:aws:iam::999999999999:oidc-provider/token.actions.githubusercontent.com"
      subjects              = ["repo:example-owner/example-repo:environment:image-publish"]
    }
    network                 = {
      vpc_id               = "vpc-0123456789abcdef0"
      vpc_cidr             = "10.40.0.0/16"
      subnet_ids           = ["subnet-00000000000000001"]
      allow_internet_https = false
    }
    eks                     = {
      cluster_name = "project-dev-eks"
      cluster_arn  = "arn:aws:eks:ca-central-1:999999999999:cluster/project-dev-eks"
      mode         = "gitops"
      namespaces   = ["sample"]
    }
    notification_topic_arn  = "arn:aws:sns:ca-central-1:999999999999:project-dev-sns-ops"
    application_registry    = "jfrog_artifactory"
    app_release_purposes    = ["synthetic-app", "dbt"]
    ecr_repository_arns     = []
    promotion               = null
    release_verify_subjects = null
    mirror                  = null
    codebuild               = {}
    artifactory             = {
      host                  = "registry.example.invalid"
      repository_prefix     = "project-dev-docker-local/"
      username              = "codebuild-reader"
      read_token_secret_arn = "arn:aws:secretsmanager:ca-central-1:999999999999:secret:project/dev/artifactory/read-Ab12Cd"
      secret_kms_key_arn    = "arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-0000-0000-000000000000"
    }
  }
  expect_failures = [var.application_registry]
}

# TF-D07 | J with a five-character secret suffix (old character-set check passes)
run "jfrog_incomplete_secret_suffix" {
  command = plan
  override_resource {
    target          = aws_cloudwatch_log_group.this
    override_during = plan
    values          = { arn = "arn:aws:logs:ca-central-1:999999999999:log-group:/aws/codebuild/project-dev-codebuild-deploy" }
  }
  override_resource {
    target          = aws_iam_role.publish
    override_during = plan
    values          = { arn = "arn:aws:iam::999999999999:role/project-dev-role-github-publish" }
  }
  variables {
    expected_scope          = {
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "999999999999"
    }
    name_prefix             = "project-dev"
    github_oidc             = {
      existing_provider_arn = "arn:aws:iam::999999999999:oidc-provider/token.actions.githubusercontent.com"
      subjects              = ["repo:example-owner/example-repo:environment:image-publish"]
    }
    network                 = {
      vpc_id               = "vpc-0123456789abcdef0"
      vpc_cidr             = "10.40.0.0/16"
      subnet_ids           = ["subnet-00000000000000001"]
      allow_internet_https = false
    }
    eks                     = {
      cluster_name = "project-dev-eks"
      cluster_arn  = "arn:aws:eks:ca-central-1:999999999999:cluster/project-dev-eks"
      mode         = "gitops"
      namespaces   = ["sample"]
    }
    notification_topic_arn  = "arn:aws:sns:ca-central-1:999999999999:project-dev-sns-ops"
    application_registry    = "jfrog_artifactory"
    app_release_purposes    = ["synthetic-app", "dbt"]
    ecr_repository_arns     = []
    promotion               = null
    release_verify_subjects = null
    mirror                  = null
    codebuild               = {}
    artifactory             = {
      host                  = "registry.example.invalid"
      repository_prefix     = "project-dev-docker-local/"
      username              = "codebuild-reader"
      read_token_secret_arn = "arn:aws:secretsmanager:ca-central-1:999999999999:secret:project/dev/artifactory/read-Ab12C"
      secret_kms_key_arn    = "arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003"
    }
  }
  expect_failures = [var.application_registry]
}

# TF-D07 | J with an RDS-managed secret name
run "jfrog_master_secret_refused" {
  command = plan
  override_resource {
    target          = aws_cloudwatch_log_group.this
    override_during = plan
    values          = { arn = "arn:aws:logs:ca-central-1:999999999999:log-group:/aws/codebuild/project-dev-codebuild-deploy" }
  }
  override_resource {
    target          = aws_iam_role.publish
    override_during = plan
    values          = { arn = "arn:aws:iam::999999999999:role/project-dev-role-github-publish" }
  }
  variables {
    expected_scope          = {
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "999999999999"
    }
    name_prefix             = "project-dev"
    github_oidc             = {
      existing_provider_arn = "arn:aws:iam::999999999999:oidc-provider/token.actions.githubusercontent.com"
      subjects              = ["repo:example-owner/example-repo:environment:image-publish"]
    }
    network                 = {
      vpc_id               = "vpc-0123456789abcdef0"
      vpc_cidr             = "10.40.0.0/16"
      subnet_ids           = ["subnet-00000000000000001"]
      allow_internet_https = false
    }
    eks                     = {
      cluster_name = "project-dev-eks"
      cluster_arn  = "arn:aws:eks:ca-central-1:999999999999:cluster/project-dev-eks"
      mode         = "gitops"
      namespaces   = ["sample"]
    }
    notification_topic_arn  = "arn:aws:sns:ca-central-1:999999999999:project-dev-sns-ops"
    application_registry    = "jfrog_artifactory"
    app_release_purposes    = ["synthetic-app", "dbt"]
    ecr_repository_arns     = []
    promotion               = null
    release_verify_subjects = null
    mirror                  = null
    codebuild               = {}
    artifactory             = {
      host                  = "registry.example.invalid"
      repository_prefix     = "project-dev-docker-local/"
      username              = "codebuild-reader"
      read_token_secret_arn = "arn:aws:secretsmanager:ca-central-1:999999999999:secret:rds-admin-Ab12Cd"
      secret_kms_key_arn    = "arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003"
    }
  }
  expect_failures = [var.application_registry]
}

# TF-D07 | J with the secret in another account: both validations refuse the same input (not a general failure allowance)
run "jfrog_foreign_secret_account" {
  command = plan
  override_resource {
    target          = aws_cloudwatch_log_group.this
    override_during = plan
    values          = { arn = "arn:aws:logs:ca-central-1:999999999999:log-group:/aws/codebuild/project-dev-codebuild-deploy" }
  }
  override_resource {
    target          = aws_iam_role.publish
    override_during = plan
    values          = { arn = "arn:aws:iam::999999999999:role/project-dev-role-github-publish" }
  }
  variables {
    expected_scope          = {
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "999999999999"
    }
    name_prefix             = "project-dev"
    github_oidc             = {
      existing_provider_arn = "arn:aws:iam::999999999999:oidc-provider/token.actions.githubusercontent.com"
      subjects              = ["repo:example-owner/example-repo:environment:image-publish"]
    }
    network                 = {
      vpc_id               = "vpc-0123456789abcdef0"
      vpc_cidr             = "10.40.0.0/16"
      subnet_ids           = ["subnet-00000000000000001"]
      allow_internet_https = false
    }
    eks                     = {
      cluster_name = "project-dev-eks"
      cluster_arn  = "arn:aws:eks:ca-central-1:999999999999:cluster/project-dev-eks"
      mode         = "gitops"
      namespaces   = ["sample"]
    }
    notification_topic_arn  = "arn:aws:sns:ca-central-1:999999999999:project-dev-sns-ops"
    application_registry    = "jfrog_artifactory"
    app_release_purposes    = ["synthetic-app", "dbt"]
    ecr_repository_arns     = []
    promotion               = null
    release_verify_subjects = null
    mirror                  = null
    codebuild               = {}
    artifactory             = {
      host                  = "registry.example.invalid"
      repository_prefix     = "project-dev-docker-local/"
      username              = "codebuild-reader"
      read_token_secret_arn = "arn:aws:secretsmanager:ca-central-1:111111111111:secret:project/dev/artifactory/read-Ab12Cd"
      secret_kms_key_arn    = "arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003"
    }
  }
  expect_failures = [var.artifactory, var.application_registry]
}

# TF-D07 | J with the secret in another Region
run "jfrog_foreign_secret_region" {
  command = plan
  override_resource {
    target          = aws_cloudwatch_log_group.this
    override_during = plan
    values          = { arn = "arn:aws:logs:ca-central-1:999999999999:log-group:/aws/codebuild/project-dev-codebuild-deploy" }
  }
  override_resource {
    target          = aws_iam_role.publish
    override_during = plan
    values          = { arn = "arn:aws:iam::999999999999:role/project-dev-role-github-publish" }
  }
  variables {
    expected_scope          = {
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "999999999999"
    }
    name_prefix             = "project-dev"
    github_oidc             = {
      existing_provider_arn = "arn:aws:iam::999999999999:oidc-provider/token.actions.githubusercontent.com"
      subjects              = ["repo:example-owner/example-repo:environment:image-publish"]
    }
    network                 = {
      vpc_id               = "vpc-0123456789abcdef0"
      vpc_cidr             = "10.40.0.0/16"
      subnet_ids           = ["subnet-00000000000000001"]
      allow_internet_https = false
    }
    eks                     = {
      cluster_name = "project-dev-eks"
      cluster_arn  = "arn:aws:eks:ca-central-1:999999999999:cluster/project-dev-eks"
      mode         = "gitops"
      namespaces   = ["sample"]
    }
    notification_topic_arn  = "arn:aws:sns:ca-central-1:999999999999:project-dev-sns-ops"
    application_registry    = "jfrog_artifactory"
    app_release_purposes    = ["synthetic-app", "dbt"]
    ecr_repository_arns     = []
    promotion               = null
    release_verify_subjects = null
    mirror                  = null
    codebuild               = {}
    artifactory             = {
      host                  = "registry.example.invalid"
      repository_prefix     = "project-dev-docker-local/"
      username              = "codebuild-reader"
      read_token_secret_arn = "arn:aws:secretsmanager:us-east-1:999999999999:secret:project/dev/artifactory/read-Ab12Cd"
      secret_kms_key_arn    = "arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003"
    }
  }
  expect_failures = [var.artifactory, var.application_registry]
}

# TF-D08 | P with J's artifactory block; ECR never takes Artifactory material
run "ecr_with_jfrog_material_refused" {
  command = plan
  override_resource {
    target          = aws_cloudwatch_log_group.this
    override_during = plan
    values          = { arn = "arn:aws:logs:ca-central-1:999999999999:log-group:/aws/codebuild/project-dev-codebuild-deploy" }
  }
  override_resource {
    target          = aws_iam_role.publish
    override_during = plan
    values          = { arn = "arn:aws:iam::999999999999:role/project-dev-role-github-publish" }
  }
  variables {
    expected_scope          = {
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "999999999999"
    }
    name_prefix             = "project-dev"
    github_oidc             = {
      existing_provider_arn = "arn:aws:iam::999999999999:oidc-provider/token.actions.githubusercontent.com"
      subjects              = ["repo:example-owner/example-repo:environment:image-publish"]
    }
    network                 = {
      vpc_id               = "vpc-0123456789abcdef0"
      vpc_cidr             = "10.40.0.0/16"
      subnet_ids           = ["subnet-00000000000000001"]
      allow_internet_https = false
    }
    eks                     = {
      cluster_name = "project-dev-eks"
      cluster_arn  = "arn:aws:eks:ca-central-1:999999999999:cluster/project-dev-eks"
      mode         = "gitops"
      namespaces   = ["sample"]
    }
    notification_topic_arn  = "arn:aws:sns:ca-central-1:999999999999:project-dev-sns-ops"
    application_registry    = "amazon_ecr"
    app_release_purposes    = ["synthetic-app", "dbt"]
    ecr_repository_arns     = ["arn:aws:ecr:ca-central-1:999999999999:repository/project-dev-ecr-dbt", "arn:aws:ecr:ca-central-1:999999999999:repository/project-dev-ecr-synthetic-app"]
    promotion               = null
    release_verify_subjects = null
    mirror                  = null
    codebuild               = {}
    artifactory             = {
      host                  = "registry.example.invalid"
      repository_prefix     = "project-dev-docker-local/"
      username              = "codebuild-reader"
      read_token_secret_arn = "arn:aws:secretsmanager:ca-central-1:999999999999:secret:project/dev/artifactory/read-Ab12Cd"
      secret_kms_key_arn    = "arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003"
    }
  }
  expect_failures = [var.application_registry]
}

# TF-D08 | J with only the repository prefix changed
run "jfrog_bad_prefix_refused" {
  command = plan
  override_resource {
    target          = aws_cloudwatch_log_group.this
    override_during = plan
    values          = { arn = "arn:aws:logs:ca-central-1:999999999999:log-group:/aws/codebuild/project-dev-codebuild-deploy" }
  }
  override_resource {
    target          = aws_iam_role.publish
    override_during = plan
    values          = { arn = "arn:aws:iam::999999999999:role/project-dev-role-github-publish" }
  }
  variables {
    expected_scope          = {
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "999999999999"
    }
    name_prefix             = "project-dev"
    github_oidc             = {
      existing_provider_arn = "arn:aws:iam::999999999999:oidc-provider/token.actions.githubusercontent.com"
      subjects              = ["repo:example-owner/example-repo:environment:image-publish"]
    }
    network                 = {
      vpc_id               = "vpc-0123456789abcdef0"
      vpc_cidr             = "10.40.0.0/16"
      subnet_ids           = ["subnet-00000000000000001"]
      allow_internet_https = false
    }
    eks                     = {
      cluster_name = "project-dev-eks"
      cluster_arn  = "arn:aws:eks:ca-central-1:999999999999:cluster/project-dev-eks"
      mode         = "gitops"
      namespaces   = ["sample"]
    }
    notification_topic_arn  = "arn:aws:sns:ca-central-1:999999999999:project-dev-sns-ops"
    application_registry    = "jfrog_artifactory"
    app_release_purposes    = ["synthetic-app", "dbt"]
    ecr_repository_arns     = []
    promotion               = null
    release_verify_subjects = null
    mirror                  = null
    codebuild               = {}
    artifactory             = {
      host                  = "registry.example.invalid"
      repository_prefix     = "other-dev-docker-local/"
      username              = "codebuild-reader"
      read_token_secret_arn = "arn:aws:secretsmanager:ca-central-1:999999999999:secret:project/dev/artifactory/read-Ab12Cd"
      secret_kms_key_arn    = "arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003"
    }
  }
  expect_failures = [var.application_registry]
}

# TF-D08 | J with one valid same-account ECR ARN
run "jfrog_cross_registry_refused" {
  command = plan
  override_resource {
    target          = aws_cloudwatch_log_group.this
    override_during = plan
    values          = { arn = "arn:aws:logs:ca-central-1:999999999999:log-group:/aws/codebuild/project-dev-codebuild-deploy" }
  }
  override_resource {
    target          = aws_iam_role.publish
    override_during = plan
    values          = { arn = "arn:aws:iam::999999999999:role/project-dev-role-github-publish" }
  }
  variables {
    expected_scope          = {
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "999999999999"
    }
    name_prefix             = "project-dev"
    github_oidc             = {
      existing_provider_arn = "arn:aws:iam::999999999999:oidc-provider/token.actions.githubusercontent.com"
      subjects              = ["repo:example-owner/example-repo:environment:image-publish"]
    }
    network                 = {
      vpc_id               = "vpc-0123456789abcdef0"
      vpc_cidr             = "10.40.0.0/16"
      subnet_ids           = ["subnet-00000000000000001"]
      allow_internet_https = false
    }
    eks                     = {
      cluster_name = "project-dev-eks"
      cluster_arn  = "arn:aws:eks:ca-central-1:999999999999:cluster/project-dev-eks"
      mode         = "gitops"
      namespaces   = ["sample"]
    }
    notification_topic_arn  = "arn:aws:sns:ca-central-1:999999999999:project-dev-sns-ops"
    application_registry    = "jfrog_artifactory"
    app_release_purposes    = ["synthetic-app", "dbt"]
    ecr_repository_arns     = ["arn:aws:ecr:ca-central-1:999999999999:repository/project-dev-ecr-dbt"]
    promotion               = null
    release_verify_subjects = null
    mirror                  = null
    codebuild               = {}
    artifactory             = {
      host                  = "registry.example.invalid"
      repository_prefix     = "project-dev-docker-local/"
      username              = "codebuild-reader"
      read_token_secret_arn = "arn:aws:secretsmanager:ca-central-1:999999999999:secret:project/dev/artifactory/read-Ab12Cd"
      secret_kms_key_arn    = "arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003"
    }
  }
  expect_failures = [var.application_registry]
}

# TF-D09, RT-08 (mapped) | J with only codebuild.artifact_kms_key_arn set to a separate same-scope key
run "jfrog_separate_s3_artifact_key" {
  command = plan
  override_resource {
    target          = aws_cloudwatch_log_group.this
    override_during = plan
    values          = { arn = "arn:aws:logs:ca-central-1:999999999999:log-group:/aws/codebuild/project-dev-codebuild-deploy" }
  }
  override_resource {
    target          = aws_iam_role.publish
    override_during = plan
    values          = { arn = "arn:aws:iam::999999999999:role/project-dev-role-github-publish" }
  }
  variables {
    expected_scope          = {
      environment = "dev"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "999999999999"
    }
    name_prefix             = "project-dev"
    github_oidc             = {
      existing_provider_arn = "arn:aws:iam::999999999999:oidc-provider/token.actions.githubusercontent.com"
      subjects              = ["repo:example-owner/example-repo:environment:image-publish"]
    }
    network                 = {
      vpc_id               = "vpc-0123456789abcdef0"
      vpc_cidr             = "10.40.0.0/16"
      subnet_ids           = ["subnet-00000000000000001"]
      allow_internet_https = false
    }
    eks                     = {
      cluster_name = "project-dev-eks"
      cluster_arn  = "arn:aws:eks:ca-central-1:999999999999:cluster/project-dev-eks"
      mode         = "gitops"
      namespaces   = ["sample"]
    }
    notification_topic_arn  = "arn:aws:sns:ca-central-1:999999999999:project-dev-sns-ops"
    application_registry    = "jfrog_artifactory"
    app_release_purposes    = ["synthetic-app", "dbt"]
    ecr_repository_arns     = []
    promotion               = null
    release_verify_subjects = null
    mirror                  = null
    codebuild               = {
      artifact_kms_key_arn = "arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000004"
    }
    artifactory             = {
      host                  = "registry.example.invalid"
      repository_prefix     = "project-dev-docker-local/"
      username              = "codebuild-reader"
      read_token_secret_arn = "arn:aws:secretsmanager:ca-central-1:999999999999:secret:project/dev/artifactory/read-Ab12Cd"
      secret_kms_key_arn    = "arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003"
    }
  }

  assert {
    condition     = jsonencode(jsondecode(aws_iam_role_policy.deploy.policy)) == jsonencode({ Version = "2012-10-17", Statement = [{ Sid = "WriteOwnLogs", Effect = "Allow", Action = ["logs:CreateLogStream", "logs:PutLogEvents"], Resource = ["arn:aws:logs:ca-central-1:999999999999:log-group:/aws/codebuild/project-dev-codebuild-deploy:log-stream:*"] }, { Sid = "VpcNetworkInterfaceLifecycle", Effect = "Allow", Action = ["ec2:CreateNetworkInterface", "ec2:DescribeDhcpOptions", "ec2:DescribeNetworkInterfaces", "ec2:DeleteNetworkInterface", "ec2:DescribeSubnets", "ec2:DescribeSecurityGroups", "ec2:DescribeVpcs"], Resource = ["*"] }, { Sid = "NetworkInterfacePermissionInListedSubnets", Effect = "Allow", Action = ["ec2:CreateNetworkInterfacePermission"], Resource = ["arn:aws:ec2:ca-central-1:999999999999:network-interface/*"], Condition = { StringEquals = { "ec2:AuthorizedService" = "codebuild.amazonaws.com" }, ArnEquals = { "ec2:Subnet" = ["arn:aws:ec2:ca-central-1:999999999999:subnet/subnet-00000000000000001"] } } }, { Sid = "DescribeTargetCluster", Effect = "Allow", Action = ["eks:DescribeCluster"], Resource = ["arn:aws:eks:ca-central-1:999999999999:cluster/project-dev-eks"] }, { Sid = "ReadArtifactoryToken", Effect = "Allow", Action = ["secretsmanager:GetSecretValue"], Resource = ["arn:aws:secretsmanager:ca-central-1:999999999999:secret:project/dev/artifactory/read-Ab12Cd"] }, { Sid = "DecryptArtifactoryToken", Effect = "Allow", Action = ["kms:Decrypt"], Resource = ["arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000003"], Condition = { StringEquals = { "kms:ViaService" = "secretsmanager.ca-central-1.amazonaws.com", "kms:EncryptionContext:SecretARN" = "arn:aws:secretsmanager:ca-central-1:999999999999:secret:project/dev/artifactory/read-Ab12Cd" } } }, { Sid = "ArtifactKeyThroughS3", Effect = "Allow", Action = ["kms:GenerateDataKey", "kms:Decrypt"], Resource = ["arn:aws:kms:ca-central-1:999999999999:key/00000000-0000-4000-8000-000000000004"], Condition = { StringEquals = { "kms:ViaService" = "s3.ca-central-1.amazonaws.com" } } }] })
    error_message = "The artifact key is a separate Sid for that key only, through S3; the secret statements are unchanged."
  }
}
