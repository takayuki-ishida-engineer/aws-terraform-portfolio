locals {
  environment = var.environment
  region      = "ca-central-1"

  # Names follow docs/deployment-configuration.md section 4: <project>-<env>-<type>[-<purpose>],
  # with the path form for the secret and the API access log group.
  name_prefix = "${var.project}-${local.environment}"
  path_prefix = "/${var.project}/${local.environment}"
}

module "artifact_bucket" {
  source = "../../modules/s3_artifact_bucket"

  bucket_name = "${local.name_prefix}-s3-artifact"
  artifact_encryption = var.artifact_key_ref == null ? null : {
    region      = local.region
    account_id  = var.aws_account_id
    kms_key_arn = var.artifact_key_ref.keys["data"].key_arn
  }
}

module "secret_metadata" {
  source = "../../modules/secrets_manager"

  name        = "${local.path_prefix}/secret/app"
  project_tag = var.project
  # Recovery window for metadata; does not authorize deleting or restoring a secret.
  recovery_window_in_days = local.environment == "prod" ? 30 : 7
}

module "lambda_workload" {
  source                   = "../../modules/lambda_workload"
  permissions_boundary_arn = var.permissions_boundary_arn

  function_name  = "${local.name_prefix}-lambda"
  role_name      = "${local.name_prefix}-role-lambda"
  policy_name    = "${local.name_prefix}-policy-lambda"
  partition      = "aws"
  account_id     = var.aws_account_id
  region         = local.region
  log_group_name = "/aws/lambda/${local.name_prefix}-lambda"
  # Teardown switch (Root Override of the module default true): set false and
  # apply before destroy, otherwise the protected log group blocks deletion.
  log_deletion_protection_enabled = var.log_deletion_protection

  s3_bucket         = module.artifact_bucket.bucket_name
  s3_key            = var.artifact_key
  s3_object_version = var.artifact_object_version
  runtime           = var.lambda_runtime
  handler           = var.lambda_handler

  enable_secret_read = var.enable_secret_read
  secret_arn         = var.enable_secret_read ? module.secret_metadata.secret_arn : null
  secret_kms_key_arn = null
  environment_variables = var.enable_secret_read ? {
    SECRET_ARN = module.secret_metadata.secret_arn
  } : {}
}

module "http_api" {
  source = "../../modules/api_gateway_http"

  api_name              = "${local.name_prefix}-apigw-http"
  lambda_function_arn   = module.lambda_workload.function_arn
  lambda_invoke_arn     = module.lambda_workload.invoke_arn
  access_log_group_name = "${local.path_prefix}/apigw/http"

  access_log_deletion_protection_enabled = var.log_deletion_protection
}
