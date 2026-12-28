# gate preimpl-route53-dns.tf var.route53_dns == null
# Offline plan behind the gate: the public zone with DNSSEC and the name of the API origin. The repository keeps every gate closed. All identifiers are dummies.
mock_provider "aws" {}

variables {
  scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
  route53_dns = {
    zone               = { domain = "example.invalid", create = true }
    viewer_names       = []
    dnssec_kms_key_arn = "arn:aws:kms:us-east-1:111111111111:key/00000000-0000-0000-0000-000000000009"
    api_origin_ref = {
      scope  = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
      origin = { domain_name = "origin.example.invalid", regional_domain_name = "synthetic.execute-api.ca-central-1.amazonaws.com", regional_zone_id = "Z00000000000SYNTHETIC" }
    }
  }
}

run "the_zone_is_signed_and_names_the_origin" {
  command = plan
  assert {
    condition     = join(",", keys(output.preimpl_route53_dns)) == "public" && join(",", keys(output.preimpl_route53_dns["public"].api_origin_alias_fqdns)) == "regional-rest" && length(output.preimpl_route53_dns["public"].alias_fqdns) == 0
    error_message = "Only the origin has a name until a distribution exists."
  }
}

run "an_origin_of_another_account_is_refused" {
  command = plan
  variables {
    route53_dns = {
      zone               = { domain = "example.invalid", create = true }
      viewer_names       = []
      dnssec_kms_key_arn = "arn:aws:kms:us-east-1:111111111111:key/00000000-0000-0000-0000-000000000009"
      api_origin_ref = {
        scope  = { project = "project", environment = "prod", partition = "aws", account_id = "222222222222", region = "ca-central-1" }
        origin = { domain_name = "origin.example.invalid", regional_domain_name = "synthetic.execute-api.ca-central-1.amazonaws.com", regional_zone_id = "Z00000000000SYNTHETIC" }
      }
    }
  }
  expect_failures = [var.route53_dns]
}
