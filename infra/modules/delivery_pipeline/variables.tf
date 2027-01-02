variable "expected_scope" {
  description = "Caller contract for the owning root (environment, partition, Region, account). Not authentication."
  type = object({
    environment = string
    partition   = string
    region      = string
    account_id  = string
  })
  validation {
    condition     = contains(["dev", "stg", "prod"], var.expected_scope.environment) && var.expected_scope.partition == "aws" && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.expected_scope.region)) && can(regex("^[0-9]{12}$", var.expected_scope.account_id))
    error_message = "expected_scope needs environment dev|stg|prod, partition aws, a Region name and a 12-digit account ID."
  }
}

variable "name_prefix" {
  description = "<project>-<env> prefix."
  type        = string
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{1,30}-(dev|stg|prod)$", var.name_prefix))
    error_message = "name_prefix must be <project>-<env> in lowercase with hyphens."
  }
}

# --- GitHub Actions OIDC -----------------------------------------------------------

variable "github_oidc" {
  description = <<-EOT
    GitHub Actions OIDC trust. One IAM OIDC provider exists per account and URL: set
    existing_provider_arn when another root already owns it, otherwise the module
    creates it. subjects are exact token subjects; wildcards are refused so that a
    fork, another branch or another environment can never assume the role. Use the
    GitHub environment form (repo:<owner>/<repo>:environment:<name>) and protect that
    environment with required reviewers in GitHub (GitHub docs, "About security
    hardening with OpenID Connect").
  EOT
  type = object({
    existing_provider_arn = optional(string)
    subjects              = list(string)
  })
  validation {
    condition = length(var.github_oidc.subjects) > 0 && alltrue([
      for s in var.github_oidc.subjects :
      can(regex("^repo:[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+:(environment:[A-Za-z0-9_.-]+|ref:refs/(heads|tags)/[A-Za-z0-9_./-]+)$", s)) && !strcontains(s, "*")
    ])
    error_message = "subjects must be exact repo:<owner>/<repo>:environment:<name> or :ref:refs/heads|tags/<name> values without wildcards."
  }
  validation {
    condition     = var.github_oidc.existing_provider_arn == null || can(regex("^arn:aws:iam::[0-9]{12}:oidc-provider/token\\.actions\\.githubusercontent\\.com$", var.github_oidc.existing_provider_arn))
    error_message = "existing_provider_arn must be the token.actions.githubusercontent.com OIDC provider ARN."
  }
}

variable "ecr_repository_arns" {
  description = "ECR repositories of the publish role (registry root outputs). It pushes in DEV only and reads in STG and PROD, where the promote role is the one writer. Pull-only actions are added for verification by CodeBuild."
  type        = list(string)
  validation {
    condition     = alltrue([for a in var.ecr_repository_arns : can(regex("^arn:aws:ecr:[a-z]{2}(-[a-z]+)+-[0-9]:[0-9]{12}:repository/[a-z0-9][a-z0-9._/-]*$", a)) && split(":", a)[4] == var.expected_scope.account_id])
    error_message = "ecr_repository_arns must be ECR repository ARNs in the expected account (no wildcard)."
  }
}

# --- Private CodeBuild -------------------------------------------------------------

variable "network" {
  description = "Private subnets and VPC for CodeBuild (no public IP). The security group allows HTTPS egress to the VPC CIDR (interface endpoints, private EKS API) and to the listed prefix lists (S3 gateway endpoint)."
  type = object({
    vpc_id                       = string
    vpc_cidr                     = string
    subnet_ids                   = list(string)
    https_egress_prefix_list_ids = optional(list(string), [])
    # Keyless Cosign verification reaches Sigstore (Rekor, Fulcio TUF) over HTTPS. Allow
    # it through NAT and the Network Firewall domain list, or verify offline with a
    # mirrored trust root; 0.0.0.0/0 on 443 is the explicit opt-in for the NAT path.
    allow_internet_https = optional(bool, false)
  })
  validation {
    condition     = can(regex("^vpc-([0-9a-f]{8}|[0-9a-f]{17})$", var.network.vpc_id)) && can(cidrhost(var.network.vpc_cidr, 0)) && length(var.network.subnet_ids) >= 1 && alltrue([for s in var.network.subnet_ids : can(regex("^subnet-([0-9a-f]{8}|[0-9a-f]{17})$", s))])
    error_message = "network needs a VPC ID, its CIDR and one or more private subnet IDs."
  }
}

variable "codebuild" {
  description = <<-EOT
    CodeBuild project settings. Defaults: Amazon Linux 2023 standard image 5.0 (x86_64)
    on BUILD_GENERAL1_SMALL (3 GB, 2 vCPU) with privileged mode off (no Docker daemon:
    images are built and signed in GitHub Actions; CodeBuild verifies and deploys).
    Timeout 20 minutes, queue timeout 60 minutes.
  EOT
  type = object({
    image                  = optional(string, "aws/codebuild/amazonlinux-x86_64-standard:5.0")
    compute_type           = optional(string, "BUILD_GENERAL1_SMALL")
    build_timeout_minutes  = optional(number, 20)
    queued_timeout_minutes = optional(number, 60)
    log_retention_in_days  = optional(number, 30)
    log_kms_key_arn        = optional(string)
    artifact_kms_key_arn   = optional(string)
  })
  default  = {}
  nullable = false
  validation {
    condition = (
      can(regex("^aws/codebuild/[a-z0-9._-]+:[0-9.]+$", var.codebuild.image)) &&
      contains(["BUILD_GENERAL1_SMALL", "BUILD_GENERAL1_MEDIUM", "BUILD_GENERAL1_LARGE"], var.codebuild.compute_type) &&
      var.codebuild.build_timeout_minutes >= 5 && var.codebuild.build_timeout_minutes <= 120 &&
      var.codebuild.queued_timeout_minutes >= 5 && var.codebuild.queued_timeout_minutes <= 480
    )
    error_message = "codebuild needs a CodeBuild-managed image, a general compute type and timeouts within 5-120 (build) and 5-480 (queue) minutes."
  }
}

# --- Deployment target -------------------------------------------------------------

variable "eks" {
  description = <<-EOT
    Private EKS target. mode "gitops": the cluster pulls from Git (Argo CD capability or
    Flux); CodeBuild only verifies and reads rollout status (AmazonEKSViewPolicy).
    mode "helm": CodeBuild runs helm upgrade in the listed namespaces
    (AmazonEKSEditPolicy). Both are namespace-scoped EKS access policies; no cluster
    admin and no aws-auth ConfigMap.
  EOT
  type = object({
    cluster_name = string
    cluster_arn  = string
    mode         = optional(string, "gitops")
    namespaces   = list(string)
  })
  validation {
    condition     = contains(["gitops", "helm"], var.eks.mode) && length(var.eks.namespaces) > 0 && alltrue([for n in var.eks.namespaces : can(regex("^[a-z0-9]([-a-z0-9]{0,61}[a-z0-9])?$", n)) && !contains(["kube-system", "kube-public", "kube-node-lease", "default"], n)])
    error_message = "eks.mode must be gitops or helm; namespaces must be DNS labels and not kube-system, kube-public, kube-node-lease or default."
  }
  validation {
    condition     = can(regex("^arn:aws:eks:[a-z]{2}(-[a-z]+)+-[0-9]:[0-9]{12}:cluster/[A-Za-z0-9-]+$", var.eks.cluster_arn)) && endswith(var.eks.cluster_arn, "/${var.eks.cluster_name}")
    error_message = "eks.cluster_arn must be the ARN of eks.cluster_name."
  }
}

variable "signature_identity" {
  description = "Keyless Cosign identity the deploy step requires: the GitHub workflow identity (certificate SAN) and the OIDC issuer of the signing workflow."
  type = object({
    certificate_identity = string
    oidc_issuer          = optional(string, "https://token.actions.githubusercontent.com")
  })
  validation {
    condition     = can(regex("^https://github\\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/\\.github/workflows/[A-Za-z0-9_.-]+\\.ya?ml@refs/(heads|tags)/[A-Za-z0-9_./-]+$", var.signature_identity.certificate_identity))
    error_message = "certificate_identity must be https://github.com/<owner>/<repo>/.github/workflows/<file>@refs/heads|tags/<ref>."
  }
}

variable "notification_topic_arn" {
  description = "Existing shared SNS topic (O7 eventing). Its policy must allow events.amazonaws.com to publish for the build rule, and its KMS key (if any) must allow EventBridge."
  type        = string
  validation {
    condition     = can(regex("^arn:aws:sns:[a-z]{2}(-[a-z]+)+-[0-9]:[0-9]{12}:[A-Za-z0-9_-]{1,256}$", var.notification_topic_arn))
    error_message = "notification_topic_arn must be an SNS topic ARN."
  }
}

variable "tags" {
  description = "Extra non-secret tags; module-owned Name and service tags win."
  type        = map(string)
  default     = {}
}

variable "app_release_purposes" {
  type     = set(string)
  default  = []
  nullable = false
}

variable "application_registry" {
  type    = string
  default = null
  validation {
    condition = var.artifactory == null ? var.application_registry != "jfrog_artifactory" : try(
      var.expected_scope.partition == "aws" && var.expected_scope.region == "ca-central-1" &&
      endswith(var.name_prefix, "-${var.expected_scope.environment}") &&
      length(var.artifactory.host) <= 253 &&
      can(regex("^([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?[.])+[a-z]([a-z0-9-]{0,61}[a-z0-9])?$", var.artifactory.host)) &&
      can(regex("^[a-zA-Z0-9._@+-]{1,128}$", var.artifactory.username)) &&
      can(regex("^arn:aws:secretsmanager:ca-central-1:${var.expected_scope.account_id}:secret:[A-Za-z0-9/_+=.@-]{1,512}-[A-Za-z0-9]{6}$", var.artifactory.read_token_secret_arn)) &&
      !can(regex("(?i):secret:rds[!-]", var.artifactory.read_token_secret_arn)) &&
      (var.artifactory.secret_kms_key_arn == null ? true : (
        can(regex("^arn:aws:kms:ca-central-1:${var.expected_scope.account_id}:key/[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$", var.artifactory.secret_kms_key_arn)) &&
        !endswith(var.artifactory.secret_kms_key_arn, "/00000000-0000-0000-0000-000000000000")
      )), false
    )
    error_message = "Require a scoped Artifactory DNS host, username and scoped read secret with an optional dedicated KMS key."
  }
  validation {
    condition = var.application_registry == null ? length(var.app_release_purposes) == 0 : try(
      var.expected_scope.partition == "aws" && var.expected_scope.region == "ca-central-1" &&
      endswith(var.name_prefix, "-${var.expected_scope.environment}") &&
      length(var.app_release_purposes) > 0 && length(setsubtract(var.app_release_purposes, ["synthetic-app", "dbt"])) == 0 &&
      var.eks.mode == "gitops" && !var.network.allow_internet_https &&
      (var.application_registry == "amazon_ecr" ? (
        var.artifactory == null && length(var.ecr_repository_arns) == length(var.app_release_purposes) &&
        toset(var.ecr_repository_arns) == toset([for p in var.app_release_purposes :
        "arn:aws:ecr:${var.expected_scope.region}:${var.expected_scope.account_id}:repository/${var.name_prefix}-ecr-${p}"])
        ) : (
        var.application_registry == "jfrog_artifactory" && length(var.ecr_repository_arns) == 0 &&
        var.artifactory.repository_prefix == "${var.name_prefix}-docker-local/" &&
        var.promotion == null && var.release_verify_subjects == null
      )), false
    )
    error_message = "Require scoped GitOps delivery with exact exclusive application repositories and no public HTTPS."
  }
  # Cross-variable rules stay on this variable only, so that no validation cycle can form.
  validation {
    condition     = var.application_registry == "jfrog_artifactory" ? var.release_verify_subjects == null : length(var.ecr_repository_arns) > 0
    error_message = "ECR delivery needs at least one repository; Artifactory cannot request ECR release verification."
  }
  validation {
    condition = var.promotion == null || var.application_registry == null ? true : try(
      var.application_registry == "amazon_ecr" && can(regex("^[0-9]{12}$", var.promotion.source_account_id)) &&
      var.promotion.source_account_id != var.expected_scope.account_id &&
      length(var.promotion.source_repository_arns) == length(var.app_release_purposes) &&
      toset(var.promotion.source_repository_arns) == toset([for p in var.app_release_purposes :
      "arn:aws:ecr:${var.expected_scope.region}:${var.promotion.source_account_id}:repository/${trimsuffix(var.name_prefix, "-${var.expected_scope.environment}")}-${local.lower_environment}-ecr-${p}"]), false
    )
    error_message = "Require an independent lower account and matching scoped ECR purposes."
  }
}

variable "permissions_boundary_arn" {
  description = "Permissions boundary of the pipeline roles (class service of the permissions_boundaries module). Null keeps the role without a ceiling."
  type        = string
  default     = null
  validation {
    condition     = var.permissions_boundary_arn == null ? true : can(regex("^arn:aws:iam::[0-9]{12}:policy/[A-Za-z0-9+=,.@_/-]+$", var.permissions_boundary_arn))
    error_message = "permissions_boundary_arn must be a customer managed policy ARN."
  }
}
