# Pre-implementation pass 7 (unverified): artifact promotion, an Artifactory registry
# option for verification and the delivery egress contract.
#
# Promotion copies an image that is already signed in the next lower environment
# (DEV -> STG, STG -> PROD) to this environment's repository WITHOUT rebuilding it, so
# the digest, signature and SBOM attestation stay the same artifact
# (cicd/promotion/promote.py). The promote role is separate from the publish role: it
# can only pull from the listed lower-environment repositories and push to this
# environment's repositories, and only from the exact GitHub environment subjects
# (protect them with required reviewers).

variable "promotion" {
  description = <<-EOT
    Null (default): no promotion role (DEV, where images are built). For STG and PROD:
    source_repository_arns are the next lower environment's repositories (DEV for STG,
    STG for PROD; their repository policy must allow this role, an external input of
    the source registry root), subjects are exact GitHub environment subjects.
  EOT
  type = object({
    source_repository_arns = list(string)
    source_account_id = optional(string)
    subjects               = list(string)
  })
  default = null
  validation {
    condition = var.promotion == null ? true : (
      contains(["stg", "prod"], var.expected_scope.environment) &&
      length(var.promotion.source_repository_arns) > 0 &&
      alltrue([for a in var.promotion.source_repository_arns :
        can(regex("^arn:aws:ecr:[a-z]{2}(-[a-z]+)+-[0-9]:[0-9]{12}:repository/[a-z0-9][a-z0-9._-]*-${var.expected_scope.environment == "prod" ? "stg" : "dev"}-ecr-[a-z0-9._-]+$", a))]) &&
      length(var.promotion.subjects) > 0 &&
      alltrue([for s in var.promotion.subjects : can(regex("^repo:[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+:environment:[A-Za-z0-9_.-]+$", s)) && !strcontains(s, "*")])
    )
    error_message = "promotion is for stg (sources: -dev-ecr- repositories) or prod (sources: -stg-ecr- repositories) only, with exact GitHub environment subjects."
  }
  validation {
    condition = var.promotion == null || var.application_registry == null ? true : try(
      var.application_registry == "amazon_ecr" && can(regex("^[0-9]{12}$",var.promotion.source_account_id)) &&
      var.promotion.source_account_id != var.expected_scope.account_id &&
      length(var.promotion.source_repository_arns) == length(var.app_release_purposes) &&
      toset(var.promotion.source_repository_arns) == toset([for p in var.app_release_purposes :
        "arn:aws:ecr:${var.expected_scope.region}:${var.promotion.source_account_id}:repository/${trimsuffix(var.name_prefix,"-${var.expected_scope.environment}")}-${local.lower_environment}-ecr-${p}"]),false
    )
    error_message = "Require an independent lower account and matching scoped ECR purposes."
  }
}

variable "artifactory" {
  description = <<-EOT
    Null (default): images come from ECR. Set when Technology Selection chooses JFrog
    Artifactory: CodeBuild reads signatures and attestations from host with the read
    token in Secrets Manager (approach A: the value is registered outside Terraform and
    resolved by CodeBuild at build time, never by Terraform).
  EOT
  type = object({
    host                  = string
    repository_prefix     = string
    username              = string
    read_token_secret_arn = string
    secret_kms_key_arn    = optional(string)
  })
  default = null
  validation {
    condition = var.artifactory == null || (
      can(regex("^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$", var.artifactory.host)) &&
      can(regex("^[a-z0-9][a-z0-9._/-]*$", var.artifactory.repository_prefix)) &&
      can(regex("^arn:aws:secretsmanager:${var.expected_scope.region}:${var.expected_scope.account_id}:secret:[A-Za-z0-9/_+=.@-]+$", var.artifactory.read_token_secret_arn))
    )
    error_message = "artifactory needs a DNS host, a repository prefix, a username and a same-account, same-region Secrets Manager secret ARN."
  }
}

locals {
  lower_environment = var.expected_scope.environment == "prod" ? "stg" : "dev"

  # Hosts the private CodeBuild project must reach. VPC endpoints are preferred; the
  # rest goes through NAT and the Network Firewall domain allowlist (FQDN, TLS SNI).
  delivery_vpc_endpoints = ["com.amazonaws.${local.region}.ecr.api", "com.amazonaws.${local.region}.ecr.dkr", "com.amazonaws.${local.region}.s3 (gateway)", "com.amazonaws.${local.region}.logs", "com.amazonaws.${local.region}.sts", "com.amazonaws.${local.region}.eks", "com.amazonaws.${local.region}.secretsmanager"]
  delivery_egress_domains = concat(
    # Keyless Cosign verification: Rekor transparency log, Fulcio and the TUF trust root.
    ["rekor.sigstore.dev", "fulcio.sigstore.dev", "tuf-repo-cdn.sigstore.dev"],
    # Pinned tool downloads in buildspec-deploy.yml (checksums verified after download).
    ["github.com", "objects.githubusercontent.com", "release-assets.githubusercontent.com", "dl.k8s.io", "cdn.dl.k8s.io"],
    var.eks.mode == "helm" ? ["get.helm.sh"] : [],
    var.artifactory == null ? [] : [var.artifactory.host],
  )
}

resource "aws_iam_role" "promote" {
  for_each             = var.promotion == null ? {} : { this = var.promotion }
  name                 = "${var.name_prefix}-role-github-promote"
  max_session_duration = 3600
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid       = "GitHubPromotionEnvironmentsOnly"
      Effect    = "Allow"
      Principal = { Federated = local.oidc_provider_arn }
      Action    = "sts:AssumeRoleWithWebIdentity"
      Condition = {
        StringEquals = {
          "${local.oidc_url}:aud" = "sts.amazonaws.com"
          "${local.oidc_url}:sub" = each.value.subjects
        }
      }
    }]
  })
  tags = merge(local.tags, { Name = "${var.name_prefix}-role-github-promote", service = "role" })
}

resource "aws_iam_role_policy" "promote" {
  for_each = aws_iam_role.promote
  name     = "${var.name_prefix}-policy-github-promote"
  role     = each.value.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid      = "RegistryLogin"
        Effect   = "Allow"
        Action   = ["ecr:GetAuthorizationToken"]
        Resource = ["*"]
      },
      {
        Sid      = "PullFromLowerEnvironment"
        Effect   = "Allow"
        Action   = ["ecr:BatchGetImage", "ecr:GetDownloadUrlForLayer", "ecr:BatchCheckLayerAvailability", "ecr:DescribeImages"]
        Resource = var.promotion.source_repository_arns
      },
      {
        # Signatures and attestations are separate tags of the same repository; the
        # copy pushes them too. No delete, no lifecycle or policy changes.
        Sid    = "PushToThisEnvironment"
        Effect = "Allow"
        Action = [
          "ecr:BatchCheckLayerAvailability", "ecr:InitiateLayerUpload", "ecr:UploadLayerPart",
          "ecr:CompleteLayerUpload", "ecr:PutImage", "ecr:BatchGetImage", "ecr:DescribeImages",
        ]
        Resource = var.ecr_repository_arns
      },
      {
        Sid      = "StartThisDeployProjectOnly"
        Effect   = "Allow"
        Action   = var.application_registry == null ? ["codebuild:StartBuild", "codebuild:BatchGetBuilds"] : ["codebuild:BatchGetBuilds"]
        Resource = [local.project_arn]
      },
    ]
  })
}

output "github_promote_role_arn" {
  description = "Role for the GitHub workflow variable ECR_PROMOTE_ROLE_ARN (promote job); null without promotion."
  value       = try(aws_iam_role.promote["this"].arn, null)
}

output "promotion_source_environment" {
  description = "Environment whose signed images this environment promotes (null in DEV)."
  value       = var.promotion == null ? null : local.lower_environment
}

output "egress_requirements" {
  description = "Connectivity the private CodeBuild project needs: interface/gateway VPC endpoints and the HTTPS domains for the Network Firewall allowlist."
  value = {
    vpc_endpoints = local.delivery_vpc_endpoints
    https_domains = local.delivery_egress_domains
  }
}
