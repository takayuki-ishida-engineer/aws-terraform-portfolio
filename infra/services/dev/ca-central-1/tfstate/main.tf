locals {
  region      = "ca-central-1"
  environment = "dev"
  # Names and tags follow docs/deployment-configuration.md sections 4 and 5.
  name_prefix = "${var.project}-${local.environment}"
  default_tags = {
    project = var.project
    env     = local.environment
    managed = "terraform"
  }
  # Roots that may use the optional S3 backend; one State key per root (section 3).
  # The list follows infra/catalog/directories.json backend_modes (every root but
  # tfstate admits S3); the first six are the legacy roots.
  backend_roots = [
    "network",
    "platform",
    "serverless-api",
    "api",
    "developer-access",
    "registry",
    "kms",
    "access",
    "security-baseline",
    "network-protection",
    "edge",
    "database",
    "observability",
    "ops-automation",
    "backup",
    "data-streaming",
    "data-warehouse",
    "platform-addons",
    "ec2-service",
  ]
}

module "state_bucket" {
  source = "../../../../modules/tfstate_bucket"

  bucket_name = "${local.name_prefix}-s3-tfstate"
  tags        = var.tags
}
