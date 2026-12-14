# Pre-implementation pass 10 (unverified): read-only role for the release-lock workflow
# candidate (cicd/github-actions/release-lock.workflow-candidate.yml). Before the
# workflow records a digest in an environment release lock it verifies the image's
# signature and attestations; that needs registry reads only. It never pushes, deletes
# or deploys; the lock change itself goes through a pull request (GitHub App token),
# not AWS.
#
# null (default): no role.

variable "release_verify_subjects" {
  description = "Exact GitHub environment subjects of the release-lock workflow (repo:<owner>/<repo>:environment:release-<env>). null creates nothing."
  type        = list(string)
  validation {
    condition = var.release_verify_subjects == null || var.application_registry != "jfrog_artifactory"
    error_message = "Artifactory cannot request ECR release verification."
  }
  default     = null
  validation {
    condition = var.release_verify_subjects == null || (
      length(var.release_verify_subjects) > 0 &&
      alltrue([for s in var.release_verify_subjects : can(regex("^repo:[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+:environment:release-${var.expected_scope.environment}$", s)) && !strcontains(s, "*")])
    )
    error_message = "release_verify_subjects must be exact release-<this environment> GitHub environment subjects."
  }
}

resource "aws_iam_role" "release_verify" {
  for_each             = var.release_verify_subjects == null ? {} : { this = var.release_verify_subjects }
  name                 = "${var.name_prefix}-role-github-release"
  max_session_duration = 3600
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid       = "GitHubReleaseEnvironmentOnly"
      Effect    = "Allow"
      Principal = { Federated = local.oidc_provider_arn }
      Action    = "sts:AssumeRoleWithWebIdentity"
      Condition = {
        StringEquals = {
          "${local.oidc_url}:aud" = "sts.amazonaws.com"
          "${local.oidc_url}:sub" = each.value
        }
      }
    }]
  })
  tags = merge(local.tags, { Name = "${var.name_prefix}-role-github-release", service = "role" })
}

resource "aws_iam_role_policy" "release_verify" {
  for_each = aws_iam_role.release_verify
  name     = "${var.name_prefix}-policy-github-release"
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
        # Signatures and attestations are tags of the same application repositories.
        Sid      = "ReadApplicationRepositories"
        Effect   = "Allow"
        Action   = ["ecr:BatchGetImage", "ecr:GetDownloadUrlForLayer", "ecr:BatchCheckLayerAvailability", "ecr:DescribeImages"]
        Resource = var.ecr_repository_arns
      },
    ]
  })
}

output "github_release_verify_role_arn" {
  description = "Role for the release-lock workflow variable ECR_RELEASE_VERIFY_ROLE_ARN. null while release_verify_subjects is null."
  value       = try(aws_iam_role.release_verify["this"].arn, null)
}
