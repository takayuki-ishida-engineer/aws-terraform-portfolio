# Pre-implementation pass 10 (unverified): GitHub Actions role for the image mirror
# workflow candidate (cicd/github-actions/image-mirror.workflow-candidate.yml).
#
# The mirror workflow copies lock-pinned upstream images by digest into the mirror
# repositories (kubernetes/images.lock.json purposes), then signs and attests the
# unchanged digest (signature and attestation are tags in the same repository). This
# role is separate from the publish and promote roles: it may push only to the mirror
# repositories, the publish role never may (registry root validation), and it can
# start no deploy. No delete, lifecycle or repository policy actions.
#
# null (default): no role; the operator workstation mirror
# (scripts/local-workflow/mirror_images.py) stays the only writer of those repositories.

variable "mirror" {
  description = "Mirror workflow role: exact GitHub environment subjects (image-mirror-<env>, required reviewers) and the mirror repository ARNs. null creates nothing."
  type = object({
    subjects        = list(string)
    repository_arns = list(string)
  })
  default = null
  validation {
    condition = var.mirror == null || (
      length(var.mirror.subjects) > 0 &&
      alltrue([for s in var.mirror.subjects : can(regex("^repo:[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+:environment:image-mirror-(dev|stg|prod)$", s)) && !strcontains(s, "*")]) &&
      length(var.mirror.repository_arns) > 0 &&
      alltrue([for a in var.mirror.repository_arns : can(regex("^arn:aws:ecr:[a-z]{2}(-[a-z]+)+-[0-9]:[0-9]{12}:repository/[a-z0-9][a-z0-9._-]*-${var.expected_scope.environment}-ecr-[a-z0-9._-]+$", a)) && split(":", a)[4] == var.expected_scope.account_id])
    )
    error_message = "mirror needs exact image-mirror-<env> GitHub environment subjects and this environment's ECR repository ARNs (no wildcard)."
  }
}

resource "aws_iam_role" "mirror" {
  for_each             = var.mirror == null ? {} : { this = var.mirror }
  name                 = "${var.name_prefix}-role-github-mirror"
  permissions_boundary = var.permissions_boundary_arn
  max_session_duration = 3600
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid       = "GitHubMirrorEnvironmentOnly"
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
  tags = merge(local.tags, { Name = "${var.name_prefix}-role-github-mirror", service = "role" })
}

resource "aws_iam_role_policy" "mirror" {
  for_each = aws_iam_role.mirror
  name     = "${var.name_prefix}-policy-github-mirror"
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
        Sid    = "PushAndReadMirrorRepositories"
        Effect = "Allow"
        Action = [
          "ecr:BatchCheckLayerAvailability", "ecr:InitiateLayerUpload", "ecr:UploadLayerPart",
          "ecr:CompleteLayerUpload", "ecr:PutImage", "ecr:BatchGetImage", "ecr:GetDownloadUrlForLayer", "ecr:DescribeImages",
        ]
        Resource = var.mirror.repository_arns
      },
    ]
  })
}

output "github_mirror_role_arn" {
  description = "Role for the image mirror workflow variable ECR_MIRROR_ROLE_ARN. null while mirror is null."
  value       = try(aws_iam_role.mirror["this"].arn, null)
}
