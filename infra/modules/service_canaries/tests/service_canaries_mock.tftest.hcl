# Offline plan of the outside checks with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  scope                    = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  runtime                  = { version = "syn-nodejs-puppeteer-19.0", review_before = "2027-06-30T00:00:00Z" }
  script                   = { bucket_name = "project-prod-s3-artifacts", key = "canary/health.zip", version_id = "synthetic-v1" }
  results                  = { bucket_name = "project-prod-s3-canary", key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001" }
  canaries                 = { api = { endpoint = "https://api.example.invalid/health" } }
  permissions_boundary_arn = "arn:aws:iam::000000000000:policy/project-prod-policy-boundary-service"
  topic_arn                = "arn:aws:sns:ca-central-1:000000000000:project-prod-sns-operations"
}

run "encrypted_results_and_no_run_before_activation" {
  command = plan
  assert {
    condition     = !aws_synthetics_canary.this["api"].start_canary && one(one(aws_synthetics_canary.this["api"].artifact_config).s3_encryption).encryption_mode == "SSE_KMS" && one(aws_synthetics_canary.this["api"].schedule).expression == "rate(5 minutes)"
    error_message = "Results use the logs key, and the check waits for the activation."
  }
  assert {
    condition     = strcontains(aws_iam_role_policy.canary["api"].policy, "project-prod-s3-canary/canary/api/*") && !strcontains(aws_iam_role_policy.canary["api"].policy, "s3:GetObject\"")
    error_message = "A check writes its own results only."
  }
}

run "region_without_readback_is_refused" {
  command = plan
  variables {
    scope                    = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "eu-west-1" }
    script                   = { bucket_name = "project-prod-s3-artifacts", key = "canary/health.zip", version_id = "synthetic-v1" }
    results                  = { bucket_name = "project-prod-s3-canary", key_arn = "arn:aws:kms:eu-west-1:000000000000:key/00000000-0000-0000-0000-000000000001" }
    topic_arn                = "arn:aws:sns:eu-west-1:000000000000:project-prod-sns-operations"
    permissions_boundary_arn = "arn:aws:iam::000000000000:policy/project-prod-policy-boundary-service"
  }
  expect_failures = [var.scope]
}

run "address_with_a_query_is_refused" {
  command = plan
  variables {
    canaries = { api = { endpoint = "https://api.example.invalid/health?key=1" } }
  }
  expect_failures = [var.canaries]
}

run "old_runtime_is_refused" {
  command = plan
  variables {
    runtime = { version = "syn-nodejs-puppeteer-9.1", review_before = "2027-06-30T00:00:00Z" }
  }
  expect_failures = [var.runtime]
}
