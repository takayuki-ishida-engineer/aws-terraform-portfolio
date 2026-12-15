output "api_invoke_url" {
  description = "Actual API Gateway stage URL; a reference, not proof of deployed availability, SigV4 authorization or successful requests."
  value       = module.http_api.invoke_url
}

output "api_id" {
  description = "Actual API Gateway HTTP API ID."
  value       = module.http_api.api_id
}

output "lambda_function_name" {
  description = "Actual configured workload Lambda function name."
  value       = module.lambda_workload.function_name
}

output "lambda_function_arn" {
  description = "Actual provider-returned workload Lambda function ARN."
  value       = module.lambda_workload.function_arn
}

output "artifact_bucket_name" {
  description = "Actual artifact bucket name ordered after its versioning and security configuration; not evidence of an uploaded ZIP."
  value       = module.artifact_bucket.bucket_name
}

output "secret_metadata_arn" {
  description = "Actual metadata-container ARN for separately authorized initialization; no secret value or AWSCURRENT version is managed here."
  value       = module.secret_metadata.secret_arn
}

output "lambda_log_group_name" {
  description = "Actual Lambda application Log Group name."
  value       = module.lambda_workload.log_group_name
}

output "api_access_log_group_name" {
  description = "Actual separate API Gateway access Log Group name; not proof of log delivery."
  value       = module.http_api.access_log_group_name
}

output "verification" {
  description = "Offline test-only references; the Root exposes only its existing public outputs."
  value = {
    artifact_bucket = {
      bucket_name       = module.artifact_bucket.bucket_name
      versioning_status = module.artifact_bucket.versioning_status
    }
    http_api = {
      access_log_deletion_protection_enabled = module.http_api.access_log_deletion_protection_enabled
      access_log_group_arn                   = module.http_api.access_log_group_arn
      access_log_group_class                 = module.http_api.access_log_group_class
      access_log_group_name                  = module.http_api.access_log_group_name
      access_log_kms_key_arn                 = module.http_api.access_log_kms_key_arn
      access_log_retention_in_days           = module.http_api.access_log_retention_in_days
      api_id                                 = module.http_api.api_id
      invoke_url                             = module.http_api.invoke_url
    }
    lambda_workload = {
      architecture                    = module.lambda_workload.architecture
      execution_role_arn              = module.lambda_workload.execution_role_arn
      execution_role_name             = module.lambda_workload.execution_role_name
      function_arn                    = module.lambda_workload.function_arn
      function_name                   = module.lambda_workload.function_name
      inline_policy_name              = module.lambda_workload.inline_policy_name
      log_deletion_protection_enabled = module.lambda_workload.log_deletion_protection_enabled
      log_group_arn                   = module.lambda_workload.log_group_arn
      log_group_class                 = module.lambda_workload.log_group_class
      log_group_name                  = module.lambda_workload.log_group_name
      log_kms_key_arn                 = module.lambda_workload.log_kms_key_arn
      log_retention_in_days           = module.lambda_workload.log_retention_in_days
      permission_scope                = module.lambda_workload.permission_scope
      runtime                         = module.lambda_workload.runtime
      secret_read_enabled             = module.lambda_workload.secret_read_enabled
      vpc_configuration               = module.lambda_workload.vpc_configuration
    }
    secret_metadata = {
      kms_configuration       = module.secret_metadata.kms_configuration
      resource_policy_managed = module.secret_metadata.resource_policy_managed
      secret_arn              = module.secret_metadata.secret_arn
    }
  }
}

output "telemetry_log_groups_candidate" {
  description = "Actual Lambda and HTTP API access Log Group ARN references; not log-delivery or activation evidence."
  value = {
    log_group_arns = sort([
      module.lambda_workload.log_group_arn,
      module.http_api.access_log_group_arn,
    ])
  }
}
