locals {
  environment = "dev"
  region      = "ca-central-1"

  # Names follow docs/deployment-configuration.md section 4: <project>-<env>-<type>[-<purpose>],
  # with the path form for the secret and the API access log group.
  name_prefix = "${var.project}-${local.environment}"
  path_prefix = "/${var.project}/${local.environment}"
}

module "serverless_api" {
  artifact_key_ref = var.artifact_key_ref
  source                  = "../../../../stacks/serverless-api"
  aws_account_id          = var.aws_account_id
  project                 = var.project
  artifact_key            = var.artifact_key
  artifact_object_version = var.artifact_object_version
  lambda_runtime          = var.lambda_runtime
  lambda_handler          = var.lambda_handler
  enable_secret_read      = var.enable_secret_read
  log_deletion_protection = var.log_deletion_protection
}
