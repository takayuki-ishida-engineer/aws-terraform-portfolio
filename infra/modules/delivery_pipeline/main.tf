# Delivery path (pre-implementation, unverified): GitHub Actions OIDC publish role,
# private CodeBuild verify/deploy project with a namespace-scoped EKS access entry,
# and build state notifications (docs/architecture-v2.md "Delivery, operations and
# shared notifications"; foundation design "CI/CD OIDC / delivery owner").
#
# Split of duties:
#   GitHub Actions (publish role): in DEV build, scan, push by digest, keyless sign/attest,
#     then StartBuild of this project with the digest. STG and PROD receive images only by the
#     promote role, so there the publish role reads. No EKS access, no IAM, no State.
#   CodeBuild (deploy role): verify signature and digest, then gitops (read rollout
#     status) or helm (namespace-scoped edit). No ECR push, no IAM.
#   Terraform owns the infrastructure; Helm or GitOps owns application releases.

locals {
  account  = var.expected_scope.account_id
  region   = var.expected_scope.region
  oidc_url = "token.actions.githubusercontent.com"

  oidc_provider_arn = coalesce(var.github_oidc.existing_provider_arn, try(aws_iam_openid_connect_provider.github["this"].arn, null))

  project_name = "${var.name_prefix}-codebuild-deploy"
  project_arn  = "arn:aws:codebuild:${local.region}:${local.account}:project/${local.project_name}"
  log_group    = "/aws/codebuild/${local.project_name}"

  access_policy = var.eks.mode == "helm" ? "arn:aws:eks::aws:cluster-access-policy/AmazonEKSEditPolicy" : "arn:aws:eks::aws:cluster-access-policy/AmazonEKSViewPolicy"

  tags = merge(var.tags, { service = "codebuild" })
}

# --- GitHub OIDC provider and publish role -----------------------------------------

resource "aws_iam_openid_connect_provider" "github" {
  for_each = var.github_oidc.existing_provider_arn == null ? { this = true } : {}

  url            = "https://${local.oidc_url}"
  client_id_list = ["sts.amazonaws.com"]
  # No thumbprint_list: IAM validates GitHub tokens against its trusted root CAs for
  # this provider (IAM user guide, "Create an OpenID Connect identity provider").
  tags = merge(local.tags, { Name = "${var.name_prefix}-oidc-github", service = "oidc" })
}

resource "aws_iam_role" "publish" {
  name                 = "${var.name_prefix}-role-github-publish"
  permissions_boundary = var.permissions_boundary_arn
  max_session_duration = 3600
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid       = "GitHubActionsExactSubjects"
      Effect    = "Allow"
      Principal = { Federated = local.oidc_provider_arn }
      Action    = "sts:AssumeRoleWithWebIdentity"
      Condition = {
        StringEquals = {
          "${local.oidc_url}:aud" = "sts.amazonaws.com"
          "${local.oidc_url}:sub" = var.github_oidc.subjects
        }
      }
    }]
  })
  tags = merge(local.tags, { Name = "${var.name_prefix}-role-github-publish", service = "role" })
}

resource "aws_iam_role_policy" "publish" {
  name = "${var.name_prefix}-policy-github-publish"
  role = aws_iam_role.publish.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [for grant in [
      {
        # GetAuthorizationToken has no resource-level permission.
        Sid      = "RegistryLogin"
        Effect   = "Allow"
        Action   = ["ecr:GetAuthorizationToken"]
        Resource = ["*"]
      },
      {
        Sid    = var.expected_scope.environment == "dev" ? "PushToListedRepositories" : "VerifyListedRepositories"
        Effect = "Allow"
        Action = var.expected_scope.environment == "dev" ? [
          "ecr:BatchCheckLayerAvailability", "ecr:InitiateLayerUpload", "ecr:UploadLayerPart",
          "ecr:CompleteLayerUpload", "ecr:PutImage", "ecr:BatchGetImage", "ecr:DescribeImages",
          "ecr:GetDownloadUrlForLayer",
          ] : [
          "ecr:BatchCheckLayerAvailability", "ecr:BatchGetImage", "ecr:DescribeImages", "ecr:GetDownloadUrlForLayer",
        ]
        Resource = var.ecr_repository_arns
      },
      {
        Sid      = "StartThisDeployProjectOnly"
        Effect   = "Allow"
        Action   = var.application_registry == null ? ["codebuild:StartBuild", "codebuild:BatchGetBuilds"] : ["codebuild:BatchGetBuilds"]
        Resource = [local.project_arn]
      },
      {
        Sid      = "ReadThisDeployLogs"
        Effect   = "Allow"
        Action   = ["logs:GetLogEvents", "logs:FilterLogEvents"]
        Resource = ["arn:aws:logs:${local.region}:${local.account}:log-group:${local.log_group}:*"]
      },
    ] : grant if var.application_registry != "jfrog_artifactory" || contains(["StartThisDeployProjectOnly", "ReadThisDeployLogs"], grant.Sid)]
  })
}

# --- CodeBuild deploy role ---------------------------------------------------------

resource "aws_iam_role" "deploy" {
  name                 = "${var.name_prefix}-role-codebuild-deploy"
  permissions_boundary = var.permissions_boundary_arn
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid       = "ThisProjectOnly"
      Effect    = "Allow"
      Principal = { Service = "codebuild.amazonaws.com" }
      Action    = "sts:AssumeRole"
      Condition = {
        StringEquals = { "aws:SourceAccount" = local.account }
        ArnLike      = { "aws:SourceArn" = local.project_arn }
      }
    }]
  })
  tags = merge(local.tags, { Name = "${var.name_prefix}-role-codebuild-deploy", service = "role" })
}

resource "aws_iam_role_policy" "deploy" {
  name = "${var.name_prefix}-policy-codebuild-deploy"
  role = aws_iam_role.deploy.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = concat([for grant in [
      {
        Sid      = "WriteOwnLogs"
        Effect   = "Allow"
        Action   = ["logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = ["${aws_cloudwatch_log_group.this.arn}:log-stream:*"]
      },
      {
        # VPC builds: documented CodeBuild VPC policy (CodeBuild user guide,
        # "Allow CodeBuild access to AWS services required to create a VPC network
        # interface"). Describe actions have no resource-level permission.
        Sid      = "VpcNetworkInterfaceLifecycle"
        Effect   = "Allow"
        Action   = ["ec2:CreateNetworkInterface", "ec2:DescribeDhcpOptions", "ec2:DescribeNetworkInterfaces", "ec2:DeleteNetworkInterface", "ec2:DescribeSubnets", "ec2:DescribeSecurityGroups", "ec2:DescribeVpcs"]
        Resource = ["*"]
      },
      {
        Sid      = "NetworkInterfacePermissionInListedSubnets"
        Effect   = "Allow"
        Action   = ["ec2:CreateNetworkInterfacePermission"]
        Resource = ["arn:aws:ec2:${local.region}:${local.account}:network-interface/*"]
        Condition = {
          StringEquals = {
            "ec2:AuthorizedService" = "codebuild.amazonaws.com"
          }
          ArnEquals = {
            "ec2:Subnet" = [for s in var.network.subnet_ids : "arn:aws:ec2:${local.region}:${local.account}:subnet/${s}"]
          }
        }
      },
      {
        Sid      = "DescribeTargetCluster"
        Effect   = "Allow"
        Action   = ["eks:DescribeCluster"]
        Resource = [var.eks.cluster_arn]
      },
      {
        Sid      = "RegistryLogin"
        Effect   = "Allow"
        Action   = ["ecr:GetAuthorizationToken"]
        Resource = ["*"]
      },
      {
        # Pull-only: read manifests, signatures and attestations for verification.
        Sid      = "VerifyListedRepositories"
        Effect   = "Allow"
        Action   = ["ecr:BatchGetImage", "ecr:DescribeImages", "ecr:GetDownloadUrlForLayer", "ecr:BatchCheckLayerAvailability"]
        Resource = var.ecr_repository_arns
      }] : grant if var.application_registry != "jfrog_artifactory" || !contains(["RegistryLogin", "VerifyListedRepositories"], grant.Sid)],
      [for artifactory in var.artifactory[*] : {
        Sid      = "ReadArtifactoryToken"
        Effect   = "Allow"
        Action   = ["secretsmanager:GetSecretValue"]
        Resource = [artifactory.read_token_secret_arn]
      }],
      [for artifactory in var.artifactory[*] : {
        Sid      = "DecryptArtifactoryToken"
        Effect   = "Allow"
        Action   = ["kms:Decrypt"]
        Resource = [artifactory.secret_kms_key_arn]
        Condition = { StringEquals = {
          "kms:ViaService"                  = "secretsmanager.${local.region}.amazonaws.com"
          "kms:EncryptionContext:SecretARN" = artifactory.read_token_secret_arn
        } }
      } if artifactory.secret_kms_key_arn != null],
      var.codebuild.artifact_kms_key_arn == null ? [] : [{
        Sid       = "ArtifactKeyThroughS3"
        Effect    = "Allow"
        Action    = ["kms:GenerateDataKey", "kms:Decrypt"]
        Resource  = [var.codebuild.artifact_kms_key_arn]
        Condition = { StringEquals = { "kms:ViaService" = "s3.${local.region}.amazonaws.com" } }
      }]
    )
  })
}

# --- Network and logs --------------------------------------------------------------

resource "aws_security_group" "this" {
  name        = "${var.name_prefix}-sg-codebuild-deploy"
  description = "CodeBuild deploy project: no inbound, HTTPS egress only."
  vpc_id      = var.network.vpc_id
  tags        = merge(local.tags, { Name = "${var.name_prefix}-sg-codebuild-deploy", service = "sg" })
}

resource "aws_vpc_security_group_egress_rule" "vpc_https" {
  security_group_id = aws_security_group.this.id
  description       = "Interface endpoints and the private EKS API endpoint."
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
  cidr_ipv4         = var.network.vpc_cidr
  tags              = merge(local.tags, { Name = "${var.name_prefix}-sg-codebuild-deploy", service = "sg" })
}

resource "aws_vpc_security_group_egress_rule" "prefix_list_https" {
  for_each          = toset(var.network.https_egress_prefix_list_ids)
  security_group_id = aws_security_group.this.id
  description       = "S3 gateway endpoint (ECR layers)."
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
  prefix_list_id    = each.value
  tags              = merge(local.tags, { Name = "${var.name_prefix}-sg-codebuild-deploy", service = "sg" })
}

resource "aws_vpc_security_group_egress_rule" "internet_https" {
  for_each          = var.network.allow_internet_https ? { this = true } : {}
  security_group_id = aws_security_group.this.id
  description       = "Sigstore (keyless verification) through NAT and the Network Firewall domain allowlist."
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
  cidr_ipv4         = "0.0.0.0/0"
  tags              = merge(local.tags, { Name = "${var.name_prefix}-sg-codebuild-deploy", service = "sg" })
}

resource "aws_cloudwatch_log_group" "this" {
  name              = local.log_group
  retention_in_days = var.codebuild.log_retention_in_days
  kms_key_id        = var.codebuild.log_kms_key_arn
  tags              = merge(local.tags, { Name = local.log_group, service = "codebuild" })
}

# --- CodeBuild project -------------------------------------------------------------

resource "aws_codebuild_project" "deploy" {
  name                   = local.project_name
  description            = "Verify keyless signature and digest, then deploy (${var.eks.mode}) to the private EKS cluster."
  service_role           = aws_iam_role.deploy.arn
  build_timeout          = var.codebuild.build_timeout_minutes
  queued_timeout         = var.codebuild.queued_timeout_minutes
  encryption_key         = var.codebuild.artifact_kms_key_arn
  concurrent_build_limit = 1 # serialized deploys per environment

  artifacts {
    type = "NO_ARTIFACTS"
  }

  source {
    type      = "NO_SOURCE"
    buildspec = file("${path.module}/buildspec-deploy.yml")
  }

  environment {
    type                        = "LINUX_CONTAINER"
    compute_type                = var.codebuild.compute_type
    image                       = var.codebuild.image
    image_pull_credentials_type = "CODEBUILD"
    privileged_mode             = false

    # Fixed by Terraform. IMAGE_REF and RELEASE_NAMESPACE are supplied per build by
    # StartBuild; the buildspec refuses a namespace outside ALLOWED_NAMESPACES and the
    # EKS access policy scope enforces the same boundary server-side.
    environment_variable {
      name  = "CLUSTER_NAME"
      value = var.eks.cluster_name
    }
    environment_variable {
      name  = "DEPLOY_MODE"
      value = var.eks.mode
    }
    environment_variable {
      name  = "ALLOWED_NAMESPACES"
      value = join(",", var.eks.namespaces)
    }
    environment_variable {
      name = "ALLOWED_REPOSITORY_PREFIXES"
      value = var.application_registry == "jfrog_artifactory" ? join(",", [
        for p in sort(tolist(var.app_release_purposes)) : "${var.artifactory.host}/${var.artifactory.repository_prefix}${p}@sha256:"
        ]) : join(",", concat(
        [for a in var.ecr_repository_arns : "${local.account}.dkr.ecr.${local.region}.amazonaws.com/${join("/", slice(split("/", a), 1, length(split("/", a))))}@sha256:"],
        var.artifactory == null ? [] : ["${var.artifactory.host}/${var.artifactory.repository_prefix}"],
      ))
    }
    environment_variable {
      name  = "TARGET_ENVIRONMENT"
      value = var.expected_scope.environment
    }
    dynamic "environment_variable" {
      for_each = var.application_registry == null ? [] : [var.application_registry]
      content {
        name  = "APPLICATION_REGISTRY"
        value = environment_variable.value
      }
    }
    dynamic "environment_variable" {
      # Artifactory option: host and user are plain values; the read token is resolved
      # by CodeBuild from Secrets Manager at build time (type SECRETS_MANAGER), so the
      # value never passes through Terraform, the plan or the State.
      for_each = var.artifactory == null ? {} : {
        ARTIFACTORY_HOST  = { value = var.artifactory.host, type = "PLAINTEXT" }
        ARTIFACTORY_USER  = { value = var.artifactory.username, type = "PLAINTEXT" }
        ARTIFACTORY_TOKEN = { value = var.artifactory.read_token_secret_arn, type = "SECRETS_MANAGER" }
      }
      content {
        name  = environment_variable.key
        value = environment_variable.value.value
        type  = environment_variable.value.type
      }
    }
    environment_variable {
      name  = "SIGNATURE_IDENTITY"
      value = var.signature_identity.certificate_identity
    }
    environment_variable {
      name  = "SIGNATURE_ISSUER"
      value = var.signature_identity.oidc_issuer
    }
  }

  vpc_config {
    vpc_id             = var.network.vpc_id
    subnets            = var.network.subnet_ids
    security_group_ids = [aws_security_group.this.id]
  }

  logs_config {
    cloudwatch_logs {
      status     = "ENABLED"
      group_name = aws_cloudwatch_log_group.this.name
    }
    s3_logs {
      status = "DISABLED"
    }
  }

  tags = merge(local.tags, { Name = local.project_name })

  depends_on = [aws_iam_role_policy.deploy]
}

# --- EKS access (namespace-scoped, access entries API) ------------------------------

resource "aws_eks_access_entry" "deploy" {
  cluster_name  = var.eks.cluster_name
  principal_arn = aws_iam_role.deploy.arn
  type          = "STANDARD"
  tags          = merge(local.tags, { Name = "${var.name_prefix}-role-codebuild-deploy", service = "eks" })
}

resource "aws_eks_access_policy_association" "deploy" {
  cluster_name  = var.eks.cluster_name
  principal_arn = aws_eks_access_entry.deploy.principal_arn
  policy_arn    = local.access_policy
  access_scope {
    type       = "namespace"
    namespaces = var.eks.namespaces
  }
}

# --- Notifications -----------------------------------------------------------------
# GitHub events do not become EventBridge events (architecture text); the CodeBuild
# state change of this project is the correlated deploy event.

resource "aws_cloudwatch_event_rule" "build_state" {
  name        = "${var.name_prefix}-rule-codebuild-deploy"
  description = "Deploy project build succeeded, failed or stopped."
  event_pattern = jsonencode({
    source      = ["aws.codebuild"]
    detail-type = ["CodeBuild Build State Change"]
    detail = {
      project-name = [local.project_name]
      build-status = ["SUCCEEDED", "FAILED", "STOPPED", "FAULT", "TIMED_OUT"]
    }
  })
  tags = merge(local.tags, { Name = "${var.name_prefix}-rule-codebuild-deploy", service = "rule" })
}

resource "aws_cloudwatch_event_target" "build_state" {
  rule      = aws_cloudwatch_event_rule.build_state.name
  target_id = "shared-notifications"
  arn       = var.notification_topic_arn
  input_transformer {
    input_paths = {
      project = "$.detail.project-name"
      status  = "$.detail.build-status"
      build   = "$.detail.build-id"
    }
    input_template = "\"Deploy build <build> of <project> finished with <status>.\""
  }
}
