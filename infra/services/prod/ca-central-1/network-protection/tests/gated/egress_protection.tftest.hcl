# gate egress-protection.tf var.egress_protection == null
# Implementation behind the gate, with synthetic values and a mock provider. The runner first proves that the
# unchanged root refuses the same input.
mock_provider "aws" {}

override_data {
  target = module.dns_firewall_policy["this"].data.aws_route53_resolver_firewall_domain_list.managed["AWSManagedDomainsAggregateThreatList"]
  values = { name = "AWSManagedDomainsAggregateThreatList", managed_owner_name = "Route 53 Resolver DNS Firewall" }
}
override_data {
  target = module.dns_firewall_policy["this"].data.aws_route53_resolver_firewall_domain_list.managed["AWSManagedDomainsAmazonGuardDutyThreatList"]
  values = { name = "AWSManagedDomainsAmazonGuardDutyThreatList", managed_owner_name = "Route 53 Resolver DNS Firewall" }
}

variables {
  scope = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  egress_protection = {
    vpc_id                    = "vpc-0123456789abcdef0"
    firewall_subnet_ids_by_az = { "ca-central-1a" = "subnet-0123456789abcdef0", "ca-central-1b" = "subnet-0123456789abcdef1" }
    firewall_policy_arn       = "arn:aws:network-firewall:ca-central-1:000000000000:firewall-policy/project-prod-nfw-policy-egress"
    logs_key_arn              = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000"
    flow_log_bucket_arn       = "arn:aws:s3:::project-prod-s3-network-logs"
    aws_service_domains       = ["sts.ca-central-1.amazonaws.com", ".dkr.ecr.ca-central-1.amazonaws.com"]
    managed_domain_lists = {
      AWSManagedDomainsAggregateThreatList       = { list_id = "rslvr-fdl-00000000000000a1" }
      AWSManagedDomainsAmazonGuardDutyThreatList = { list_id = "rslvr-fdl-00000000000000a2" }
    }
  }
}

run "one_vpc_for_all_three_controls" {
  command = plan
  assert {
    condition     = join(",", output.egress_protection_candidate.firewall.availability_zones) == "ca-central-1a,ca-central-1b" && output.egress_protection_candidate.dns_rules["everything_else"].action == "BLOCK" && !output.egress_protection_candidate.activation_permitted
    error_message = "Firewall, DNS firewall and traffic logs must be planned together and stay without activation."
  }
}

run "vendor_name_outside_the_contract_is_refused" {
  command = plan
  variables {
    egress_protection = {
      vpc_id                    = "vpc-0123456789abcdef0"
      firewall_subnet_ids_by_az = { "ca-central-1a" = "subnet-0123456789abcdef0", "ca-central-1b" = "subnet-0123456789abcdef1" }
      firewall_policy_arn       = "arn:aws:network-firewall:ca-central-1:000000000000:firewall-policy/project-prod-nfw-policy-egress"
      logs_key_arn              = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000"
      flow_log_bucket_arn       = "arn:aws:s3:::project-prod-s3-network-logs"
      aws_service_domains       = ["vendor.example"]
      managed_domain_lists      = {}
    }
  }
  expect_failures = [var.egress_protection]
}
