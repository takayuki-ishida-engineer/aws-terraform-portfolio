# Offline plan of the DNS firewall with synthetic list IDs and a mock provider.
mock_provider "aws" {}

override_data {
  target = data.aws_route53_resolver_firewall_domain_list.managed["AWSManagedDomainsAggregateThreatList"]
  values = { name = "AWSManagedDomainsAggregateThreatList", managed_owner_name = "Route 53 Resolver DNS Firewall" }
}
override_data {
  target = data.aws_route53_resolver_firewall_domain_list.managed["AWSManagedDomainsAmazonGuardDutyThreatList"]
  values = { name = "AWSManagedDomainsAmazonGuardDutyThreatList", managed_owner_name = "Route 53 Resolver DNS Firewall" }
}

variables {
  scope           = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  vpc_id          = "vpc-0123456789abcdef0"
  allowed_domains = [".vendor.example", "sts.ca-central-1.amazonaws.com"]
  managed_domain_lists = {
    AWSManagedDomainsAggregateThreatList       = { list_id = "rslvr-fdl-00000000000000a1" }
    AWSManagedDomainsAmazonGuardDutyThreatList = { list_id = "rslvr-fdl-00000000000000a2" }
  }
}

run "threats_first_then_reviewed_then_block" {
  command = plan
  assert {
    condition     = output.rules["allowed"].priority > max([for k, r in output.rules : r.priority if !contains(["allowed", "everything_else"], k)]...) && output.rules["everything_else"].priority > output.rules["allowed"].priority
    error_message = "Threat rules must run before the reviewed list and the final rule must be last."
  }
  assert {
    condition     = output.rules["everything_else"].action == "BLOCK" && output.rules["allowed"].action == "ALLOW" && length(output.rules) == 7
    error_message = "Names outside the reviewed list must be blocked."
  }
  assert {
    condition     = join(",", output.allowed_entries) == "*.vendor.example,sts.ca-central-1.amazonaws.com,vendor.example"
    error_message = "A suffix entry must cover the domain and its subdomains."
  }
  assert {
    condition     = aws_route53_resolver_firewall_rule_group_association.this.vpc_id == "vpc-0123456789abcdef0" && aws_route53_resolver_firewall_rule_group_association.this.mutation_protection == "ENABLED" && aws_route53_resolver_firewall_config.this.firewall_fail_open == "DISABLED"
    error_message = "The group must be associated, protected against changes and closed on failure."
  }
}

run "alert_only_is_refused_in_prod" {
  command = plan
  variables {
    unlisted_domains = "ALERT"
  }
  expect_failures = [var.unlisted_domains]
}

run "missing_threat_list_is_refused" {
  command = plan
  variables {
    managed_domain_lists = { AWSManagedDomainsAggregateThreatList = { list_id = "rslvr-fdl-00000000000000a1" } }
  }
  expect_failures = [var.managed_domain_lists]
}

run "open_suffix_is_refused" {
  command = plan
  variables {
    allowed_domains = [".amazonaws.com"]
  }
  expect_failures = [var.allowed_domains]
}

run "other_list_behind_the_id_is_refused" {
  command = plan
  override_data {
    target = data.aws_route53_resolver_firewall_domain_list.managed["AWSManagedDomainsAggregateThreatList"]
    values = { name = "customer-list", managed_owner_name = "" }
  }
  expect_failures = [data.aws_route53_resolver_firewall_domain_list.managed["AWSManagedDomainsAggregateThreatList"]]
}
