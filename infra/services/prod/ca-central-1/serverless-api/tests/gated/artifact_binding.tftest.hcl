# gate variables.tf var.artifact_key_ref == null
# gate infra/stacks/serverless-api/variables.tf var.artifact_key_ref == null
# Offline plan behind the gates: the function takes only the reviewed version of its archive. The repository keeps every gate closed. All identifiers are dummies.
mock_provider "aws" {}

variables {
  scope                   = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
  project                 = "project"
  aws_account_id          = "111111111111"
  artifact_key            = "lambda/function.zip"
  artifact_object_version = "synthetic-v1"
  lambda_runtime          = "python3.13"
  lambda_handler          = "main.handler"
  artifact_key_ref        = { keys = { logs = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001", alias_name = "alias/project-prod-kms-logs" }, data = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000002", alias_name = "alias/project-prod-kms-data" }, ops = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003", alias_name = "alias/project-prod-kms-ops" }, security = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000004", alias_name = "alias/project-prod-kms-security" }, backup = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000005", alias_name = "alias/project-prod-kms-backup" }, eks-secrets = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000006", alias_name = "alias/project-prod-kms-eks-secrets" } } }
  artifact_receipt        = { account_id = "111111111111", region = "ca-central-1", bucket = "project-prod-s3-artifact", key = "lambda/function.zip", version_id = "synthetic-v1", sha256 = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", cmk_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000002", generation = "synthetic-generation-1", kms_domains = { logs = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001", alias_name = "alias/project-prod-kms-logs" }, data = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000002", alias_name = "alias/project-prod-kms-data" }, ops = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003", alias_name = "alias/project-prod-kms-ops" }, security = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000004", alias_name = "alias/project-prod-kms-security" }, backup = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000005", alias_name = "alias/project-prod-kms-backup" }, eks-secrets = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000006", alias_name = "alias/project-prod-kms-eks-secrets" } } }
  binding_witness         = { scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, generation = "synthetic-generation-1", producer = "synthetic-producer", reviewer = "synthetic-reviewer", receipt_id = "synthetic-receipt", evaluated_at = "2000-01-01T00:00:01Z", valid_from = "2000-01-01T00:00:00Z", valid_until = "2000-01-02T00:00:00Z", input_sha256 = "a06b47791f9b102c04b7e1323ffa49dd0d71948cf7b4b994cc44cf72ac1953b1" }
}

run "the_reviewed_archive_is_used" {
  command = plan
  assert {
    condition     = length(module.serverless_api) == 1 && output.deployment_binding_check == "BLOCKED" && output.artifact_candidate.status == "BLOCKED" && !output.artifact_candidate.activation_permitted
    error_message = "The stack is planned from the reviewed archive and stays blocked."
  }
  assert {
    condition     = join(",", output.telemetry_log_groups_candidate.log_group_arns) == "arn:aws:logs:ca-central-1:111111111111:log-group:/aws/lambda/project-prod-lambda,arn:aws:logs:ca-central-1:111111111111:log-group:/project/prod/apigw/http"
    error_message = "The two log groups are handed to the monitoring root."
  }
}

run "another_version_of_the_archive_is_refused" {
  command = plan
  variables {
    artifact_object_version = "synthetic-v2"
  }
  expect_failures = [output.deployment_binding_check]
}
