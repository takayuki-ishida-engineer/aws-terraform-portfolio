# gate entrance-protection.tf var.entrance_protection == null
# Implementation behind the gate, with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  scope = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  origin_certificate_ref = {
    status            = "READY"
    section           = "origin-client"
    certificate_arn   = "arn:aws:acm:us-east-1:000000000000:certificate/00000000-0000-0000-0000-000000000002"
    parameter_name    = "/project/prod/ca-central-1/pki/origin-client-certificate-arn"
    parameter_version = 2
    receipt_sha256    = "0000000000000000000000000000000000000000000000000000000000000000"
    not_after         = "2027-04-01T00:00:00Z"
  }
  entrance_protection = {
    viewer         = { domain = "app.example.invalid", certificate_arn = "arn:aws:acm:us-east-1:000000000000:certificate/00000000-0000-0000-0000-000000000001" }
    origin         = { domain = "origin.example.invalid", client_certificate_arn = "arn:aws:acm:us-east-1:000000000000:certificate/00000000-0000-0000-0000-000000000002" }
    api            = { stage_arns = ["arn:aws:apigateway:ca-central-1::/restapis/a1b2c3d4e5/stages/v1"] }
    login          = { user_pool_arns = ["arn:aws:cognito-idp:ca-central-1:000000000000:userpool/ca-central-1_EXAMPLE12"], sensitive_paths = { sign-in = { path_prefix = "/login", limit = 20 } } }
    logs_key_arn   = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000"
    log_bucket_arn = "arn:aws:s3:::project-prod-s3-network-logs"
  }
}

run "every_entrance_has_its_own_acl" {
  command = plan
  assert {
    condition     = toset(keys(output.entrance_protection_candidate.web_acls)) == toset(["viewer", "api", "login"]) && alltrue([for a in output.entrance_protection_candidate.web_acls : contains(a.rules, "AWSManagedRulesAmazonIpReputationList") && contains(a.rules, "rate-all")])
    error_message = "Viewer, API stage and sign-in need the hostile source lists and a rate limit."
  }
  assert {
    condition     = contains(output.entrance_protection_candidate.web_acls["viewer"].rules, "AWSManagedRulesBotControlRuleSet") && !contains(output.entrance_protection_candidate.web_acls["api"].rules, "AWSManagedRulesBotControlRuleSet") && !output.entrance_protection_candidate.activation_permitted
    error_message = "Bot Control belongs to the entrances that see the real client address."
  }
}

run "certificate_without_its_reference_is_refused" {
  command = plan
  variables {
    origin_certificate_ref = null
  }
  expect_failures = [var.entrance_protection]
}

run "enabling_with_the_first_change_is_refused" {
  command = plan
  variables {
    entrance_protection = {
      viewer         = { domain = "app.example.invalid", certificate_arn = "arn:aws:acm:us-east-1:000000000000:certificate/00000000-0000-0000-0000-000000000001" }
      origin         = { domain = "origin.example.invalid", client_certificate_arn = "arn:aws:acm:us-east-1:000000000000:certificate/00000000-0000-0000-0000-000000000002" }
      api            = { stage_arns = ["arn:aws:apigateway:ca-central-1::/restapis/a1b2c3d4e5/stages/v1"] }
      login          = { user_pool_arns = ["arn:aws:cognito-idp:ca-central-1:000000000000:userpool/ca-central-1_EXAMPLE12"], sensitive_paths = { sign-in = { path_prefix = "/login", limit = 20 } } }
      logs_key_arn   = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000"
      log_bucket_arn = "arn:aws:s3:::project-prod-s3-network-logs"
      enabled        = true
    }
  }
  expect_failures = [var.entrance_protection]
}
