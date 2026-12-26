mock_provider "aws" { override_during = plan }

variables {
  project              = "test"
  aws_account_id       = "000000000000"
  vpc_cidr             = "10.40.0.0/16"
  active_workload_az   = "ca-central-1a"
  private_subnets      = { "private1" : { "availability_zone" : "ca-central-1a", "cidr_block" : "10.40.1.0/24" }, "private2" : { "availability_zone" : "ca-central-1b", "cidr_block" : "10.40.2.0/24" } }
  public_subnets       = { "public1" : { "availability_zone" : "ca-central-1a", "cidr_block" : "10.40.10.0/24" }, "public2" : { "availability_zone" : "ca-central-1b", "cidr_block" : "10.40.11.0/24" } }
  database_tier        = { "db1" : { "availability_zone" : "ca-central-1a", "cidr_block" : "10.40.20.0/24" }, "db2" : { "availability_zone" : "ca-central-1b", "cidr_block" : "10.40.21.0/24" } }
  warehouse_tier       = { "warehouse1" : { "availability_zone" : "ca-central-1a", "cidr_block" : "10.40.30.0/24" }, "warehouse2" : { "availability_zone" : "ca-central-1b", "cidr_block" : "10.40.31.0/24" }, "warehouse3" : { "availability_zone" : "ca-central-1d", "cidr_block" : "10.40.32.0/24" } }
  subnet_capacity_plan = { "database/db1" : { "planned_non_network_peak_ipv4" : 32, "required_free_ipv4" : 64 }, "database/db2" : { "planned_non_network_peak_ipv4" : 32, "required_free_ipv4" : 64 }, "firewall/firewall1" : { "planned_non_network_peak_ipv4" : 0, "required_free_ipv4" : 32 }, "firewall/firewall2" : { "planned_non_network_peak_ipv4" : 0, "required_free_ipv4" : 32 }, "private/private1" : { "planned_non_network_peak_ipv4" : 160, "required_free_ipv4" : 48 }, "private/private2" : { "planned_non_network_peak_ipv4" : 160, "required_free_ipv4" : 48 }, "public/public1" : { "planned_non_network_peak_ipv4" : 16, "required_free_ipv4" : 32 }, "public/public2" : { "planned_non_network_peak_ipv4" : 16, "required_free_ipv4" : 32 }, "warehouse/warehouse1" : { "planned_non_network_peak_ipv4" : 64, "required_free_ipv4" : 128 }, "warehouse/warehouse2" : { "planned_non_network_peak_ipv4" : 64, "required_free_ipv4" : 128 }, "warehouse/warehouse3" : { "planned_non_network_peak_ipv4" : 64, "required_free_ipv4" : 128 } }
  inspection           = { "firewall_endpoint_ids_by_az" : {}, "firewall_subnets" : { "firewall1" : { "availability_zone" : "ca-central-1a", "cidr_block" : "10.40.40.0/24" }, "firewall2" : { "availability_zone" : "ca-central-1b", "cidr_block" : "10.40.41.0/24" } }, "protected_private_azs" : ["ca-central-1a", "ca-central-1b"] }
  nat                  = { "nat_az_by_private_az" : { "ca-central-1a" : "ca-central-1a", "ca-central-1b" : "ca-central-1b" }, "public_subnet_key_by_nat_az" : { "ca-central-1a" : "public1", "ca-central-1b" : "public2" } }
  interface_endpoints  = { "ingress_mode" : "scoped", "policy_bindings" : { "ecr.api" : { "pull" : { "actions" : ["ecr:GetAuthorizationToken", "ecr:BatchGetImage", "ecr:GetDownloadUrlForLayer"], "purpose" : "ecr_pull", "resource_arns" : ["arn:aws:ecr:ca-central-1:000000000000:repository/fixture"], "role_arn" : "arn:aws:iam::000000000000:role/test-prod-pull" } }, "ecr.dkr" : { "pull" : { "actions" : ["ecr:GetAuthorizationToken", "ecr:BatchGetImage", "ecr:GetDownloadUrlForLayer"], "purpose" : "ecr_pull", "resource_arns" : ["arn:aws:ecr:ca-central-1:000000000000:repository/fixture"], "role_arn" : "arn:aws:iam::000000000000:role/test-prod-pull" } } }, "services" : ["acm-pca", "ec2", "ecr.api", "ecr.dkr", "eks-auth", "elasticloadbalancing", "kms", "logs", "secretsmanager", "sqs", "ssm", "ssmmessages", "sts"], "source_private_subnet_keys" : ["private1"], "subnet_keys" : ["private1", "private2"] }
  gateway_endpoints    = { "s3" : { "private_route_table_azs" : ["ca-central-1a", "ca-central-1b"], "structured_policy" : { "bindings" : {}, "ecr_layer_download" : true } } }
}

override_module {
  target          = module.network
  override_during = plan
  outputs         = { "endpoint_ids" : { "gateway" : { "s3" : "vpce-00000000000000063" } }, "firewall_subnet_ids_by_az" : { "ca-central-1a" : "subnet-00000000000000028", "ca-central-1b" : "subnet-00000000000000029" }, "inspection_routing_candidate" : { "direct_nat_azs" : [], "firewall_subnet_ids_by_az" : { "ca-central-1a" : "subnet-00000000000000028", "ca-central-1b" : "subnet-00000000000000029" }, "protected_private_azs" : ["ca-central-1a", "ca-central-1b"], "protected_private_subnets" : { "private1" : { "availability_zone" : "ca-central-1a", "cidr_block" : "10.40.1.0/24", "subnet_id" : "subnet-00000000000000001" }, "private2" : { "availability_zone" : "ca-central-1b", "cidr_block" : "10.40.2.0/24", "subnet_id" : "subnet-00000000000000002" } } }, "interface_version" : 1, "private_route_table_ids_by_az" : { "ca-central-1a" : "rtb-00000000000000001", "ca-central-1b" : "rtb-00000000000000002" }, "public_route_table_id" : "rtb-0000000000000000a", "routing_mode" : "per_az", "subnet_az_ids" : { "private" : { "private1" : "cac1-az1", "private2" : "cac1-az2" }, "public" : { "public1" : "cac1-az1", "public2" : "cac1-az2" } }, "subnet_identity_candidate" : { "firewall" : { "firewall1" : { "availability_zone" : "ca-central-1a", "availability_zone_id" : "cac1-az1", "cidr_block" : "10.40.40.0/24", "route_table_id" : "rtb-00000000000000028", "subnet_id" : "subnet-00000000000000028", "tier" : "firewall", "vpc_id" : "vpc-00000000000000001" }, "firewall2" : { "availability_zone" : "ca-central-1b", "availability_zone_id" : "cac1-az2", "cidr_block" : "10.40.41.0/24", "route_table_id" : "rtb-00000000000000029", "subnet_id" : "subnet-00000000000000029", "tier" : "firewall", "vpc_id" : "vpc-00000000000000001" } }, "private" : { "private1" : { "availability_zone" : "ca-central-1a", "availability_zone_id" : "cac1-az1", "cidr_block" : "10.40.1.0/24", "route_table_id" : "rtb-00000000000000001", "subnet_id" : "subnet-00000000000000001", "tier" : "private", "vpc_id" : "vpc-00000000000000001" }, "private2" : { "availability_zone" : "ca-central-1b", "availability_zone_id" : "cac1-az2", "cidr_block" : "10.40.2.0/24", "route_table_id" : "rtb-00000000000000002", "subnet_id" : "subnet-00000000000000002", "tier" : "private", "vpc_id" : "vpc-00000000000000001" } }, "public" : { "public1" : { "availability_zone" : "ca-central-1a", "availability_zone_id" : "cac1-az1", "cidr_block" : "10.40.10.0/24", "route_table_id" : "rtb-0000000000000000a", "subnet_id" : "subnet-0000000000000000a", "tier" : "public", "vpc_id" : "vpc-00000000000000001" }, "public2" : { "availability_zone" : "ca-central-1b", "availability_zone_id" : "cac1-az2", "cidr_block" : "10.40.11.0/24", "route_table_id" : "rtb-0000000000000000a", "subnet_id" : "subnet-0000000000000000b", "tier" : "public", "vpc_id" : "vpc-00000000000000001" } } }, "vpc_cidr" : "10.40.0.0/16", "vpc_id" : "vpc-00000000000000001" }
}
override_module {
  target          = module.vpc_database_tier["this"]
  override_during = plan
  outputs         = { "database_subnet_az_ids" : { "db1" : "cac1-az1", "db2" : "cac1-az2" }, "database_subnet_azs" : { "db1" : "ca-central-1a", "db2" : "ca-central-1b" }, "database_subnet_ids" : { "db1" : "subnet-00000000000000014", "db2" : "subnet-00000000000000015" }, "route_table_id" : "rtb-0000000000000005c" }
}
override_module {
  target          = module.vpc_warehouse_tier["this"]
  override_during = plan
  outputs         = { "database_subnet_az_ids" : { "warehouse1" : "cac1-az1", "warehouse2" : "cac1-az2", "warehouse3" : "cac1-az3" }, "database_subnet_azs" : { "warehouse1" : "ca-central-1a", "warehouse2" : "ca-central-1b", "warehouse3" : "ca-central-1d" }, "database_subnet_ids" : { "warehouse1" : "subnet-0000000000000001e", "warehouse2" : "subnet-0000000000000001f", "warehouse3" : "subnet-00000000000000020" }, "route_table_id" : "rtb-0000000000000005d" }
}
run "w2_bootstrap_two_az_no_direct_nat" {
  command = plan
  assert {
    condition     = toset(keys(output.prod_link_placement_candidate.subnets)) == toset(["cac1-az1", "cac1-az2"]) && output.prod_inspection_binding_candidate.binding == null && length(output.prod_inspection_binding_candidate.routing.direct_nat_azs) == 0 && !output.prod_inspection_binding_candidate.activation_permitted
    error_message = "W2 source contract mismatch: w2_bootstrap_two_az_no_direct_nat."
  }
}

run "w2_missing_ecr_dkr" {
  command = plan
  variables {
    interface_endpoints = { "ingress_mode" : "scoped", "policy_bindings" : { "ecr.api" : { "pull" : { "actions" : ["ecr:GetAuthorizationToken", "ecr:BatchGetImage", "ecr:GetDownloadUrlForLayer"], "purpose" : "ecr_pull", "resource_arns" : ["arn:aws:ecr:ca-central-1:000000000000:repository/fixture"], "role_arn" : "arn:aws:iam::000000000000:role/test-prod-pull" } }, "ecr.dkr" : { "pull" : { "actions" : ["ecr:GetAuthorizationToken", "ecr:BatchGetImage", "ecr:GetDownloadUrlForLayer"], "purpose" : "ecr_pull", "resource_arns" : ["arn:aws:ecr:ca-central-1:000000000000:repository/fixture"], "role_arn" : "arn:aws:iam::000000000000:role/test-prod-pull" } } }, "services" : ["acm-pca", "ec2", "ecr.api", "eks-auth", "elasticloadbalancing", "kms", "logs", "secretsmanager", "sqs", "ssm", "ssmmessages", "sts"], "source_private_subnet_keys" : ["private1"], "subnet_keys" : ["private1", "private2"] }
  }
  expect_failures = [var.interface_endpoints]
}

run "w2_s3_without_ecr_layers" {
  command = plan
  variables {
    gateway_endpoints = { "s3" : { "private_route_table_azs" : ["ca-central-1a", "ca-central-1b"], "structured_policy" : { "bindings" : {}, "ecr_layer_download" : false } } }
  }
  expect_failures = [var.interface_endpoints]
}

run "w2_partial_firewall_receipt" {
  command = plan
  variables {
    inspection_binding = { "attached_policy_arn" : "arn:aws:network-firewall:ca-central-1:000000000000:firewall-policy/fixture", "endpoint_ids_by_az" : { "ca-central-1a" : "vpce-00000000000000001" }, "firewall_subnet_ids_by_az" : { "ca-central-1a" : "subnet-00000000000000028", "ca-central-1b" : "subnet-00000000000000029" }, "policy_arn" : "arn:aws:network-firewall:ca-central-1:000000000000:firewall-policy/fixture", "policy_receipt_sha256" : "0000000000000000000000000000000000000000000000000000000000000000", "scope" : { "account_id" : "000000000000", "environment" : "prod", "partition" : "aws", "project" : "test", "region" : "ca-central-1" }, "selection_sha256" : "1111111111111111111111111111111111111111111111111111111111111111", "vpc_id" : "vpc-00000000000000001" }
  }
  expect_failures = [output.prod_inspection_binding_candidate]
}

run "w2_reserve_below_reviewed_minimum" {
  command = plan
  variables {
    subnet_capacity_plan = { "database/db1" : { "planned_non_network_peak_ipv4" : 32, "required_free_ipv4" : 64 }, "database/db2" : { "planned_non_network_peak_ipv4" : 32, "required_free_ipv4" : 64 }, "firewall/firewall1" : { "planned_non_network_peak_ipv4" : 0, "required_free_ipv4" : 32 }, "firewall/firewall2" : { "planned_non_network_peak_ipv4" : 0, "required_free_ipv4" : 32 }, "private/private1" : { "planned_non_network_peak_ipv4" : 160, "required_free_ipv4" : 47 }, "private/private2" : { "planned_non_network_peak_ipv4" : 160, "required_free_ipv4" : 48 }, "public/public1" : { "planned_non_network_peak_ipv4" : 16, "required_free_ipv4" : 32 }, "public/public2" : { "planned_non_network_peak_ipv4" : 16, "required_free_ipv4" : 32 }, "warehouse/warehouse1" : { "planned_non_network_peak_ipv4" : 64, "required_free_ipv4" : 128 }, "warehouse/warehouse2" : { "planned_non_network_peak_ipv4" : 64, "required_free_ipv4" : 128 }, "warehouse/warehouse3" : { "planned_non_network_peak_ipv4" : 64, "required_free_ipv4" : 128 } }
  }
  expect_failures = [output.prod_link_placement_candidate]
}

run "w2_route_projection_without_independent_observation" {
  command = plan
  assert {
    condition     = length(output.w2_protected_routes_review_projection.paths) == 0 && !output.w2_protected_routes_review_projection.formal_receipt && !output.w2_protected_routes_review_projection.activation_permitted
    error_message = "No observation may be inferred from the C3 selection or bootstrap intent."
  }
}

run "w2_route_projection_rejects_unmatched_policy_and_missing_az" {
  command = plan
  variables {
    w2_firewall_observation = {
      scope                   = { project = "test", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
      generation              = 1
      selection_sha256        = "0000000000000000000000000000000000000000000000000000000000000000"
      vpc_id                  = "vpc-00000000000000001"
      approved_policy_arn     = "arn:aws:network-firewall:ca-central-1:000000000000:firewall-policy/approved"
      attached_policy_arn     = "arn:aws:network-firewall:ca-central-1:000000000000:firewall-policy/unrelated"
      rule_group_arn          = "arn:aws:network-firewall:ca-central-1:000000000000:stateful-rulegroup/checked"
      attached_rule_group_arn = "arn:aws:network-firewall:ca-central-1:000000000000:stateful-rulegroup/checked"
      dns_log_receipt_sha256  = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      flow_log_receipt_sha256 = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
      producer_commit         = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      producer_tree           = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
      observed_at             = "2000-01-01T00:00:00Z"
      expires_at              = "2000-01-01T00:01:00Z"
      by_az                   = {}
    }
  }
  expect_failures = [output.w2_protected_routes_review_projection]
}
