# Offline refusals of the prefix list reference and of a weaker profile. The other inputs are those of platform.tftest.hcl.
mock_provider "aws" {}

variables {
  network_reference        = { "interface_version" : 1, "scope" : { "environment" : "prod", "partition" : "aws", "region" : "ca-central-1", "account_id" : "000000000000" }, "routing_mode" : "per_az", "vpc_id" : "vpc-0123456789abcdef0", "vpc_cidr" : "10.70.0.0/16", "private_subnet_ids" : { "private-a" : "subnet-00000000000000001", "private-b" : "subnet-00000000000000002" }, "public_subnet_ids" : { "public-a" : "subnet-00000000000000003" }, "subnet_azs" : { "private" : { "private-a" : "ca-central-1a", "private-b" : "ca-central-1b" } }, "private_route_table_ids_by_subnet" : { "private-a" : "rtb-00000000000000001", "private-b" : "rtb-00000000000000002" }, "public_route_table_id" : "rtb-00000000000000003", "nat_gateway_ids_by_az" : { "ca-central-1a" : "nat-00000000000000001", "ca-central-1b" : "nat-00000000000000002" } }
  project                  = "test"
  kubernetes_version       = "1.34"
  service_ipv4_cidr        = "172.20.0.0/16"
  cluster_subnet_keys      = ["private-a", "private-b"]
  node_group               = { "subnet_keys" : ["private-a", "private-b"], "instance_type" : "m6i.large", "ami_type" : "AL2023_x86_64_STANDARD", "release_version" : "1.34.0-20260101", "disk_size_gib" : 30, "min_size" : 2, "desired_size" : 2, "max_size" : 4 }
  bootstrap_admin_role_arn = "arn:aws:iam::000000000000:role/test-platform-bootstrap"
  api_client_cidrs         = ["10.70.20.0/24"]
  node_https_egress_cidrs  = ["203.0.113.0/24"]
  addon_versions           = { "vpc_cni" : "v1.20.0-eksbuild.1", "coredns" : "v1.12.0-eksbuild.1", "kube_proxy" : "v1.34.0-eksbuild.1" }
  aws_account_id           = "000000000000"
  cluster_kms_key_arn      = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
  cluster_log_kms_key_arn  = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000002"
  active_workload_az       = "ca-central-1a"
  ingress_subnet_key       = "private-a"
  gateway_target_port      = 8443
}

run "the_baseline_profile_is_refused" {
  command = plan
  variables {
    security_profile = "baseline"
  }
  expect_failures = [var.security_profile]
}

run "the_strict_profile_needs_both_keys" {
  command = plan
  variables {
    cluster_kms_key_arn     = null
    cluster_log_kms_key_arn = null
  }
  expect_failures = [var.security_profile]
}

run "list_of_another_owner_is_refused" {
  command = plan
  variables {
    node_https_egress_prefix_list_ids = ["pl-0123456789abcdef0"]
    node_prefix_list_reference = {
      region          = "ca-central-1"
      evidence_sha256 = "0000000000000000000000000000000000000000000000000000000000000000"
      lists           = { ecr-layers = { id = "pl-0123456789abcdef0", name = "com.amazonaws.ca-central-1.s3", owner = "111111111111" } }
    }
  }
  expect_failures = [var.node_prefix_list_reference]
}

run "service_of_another_region_is_refused" {
  command = plan
  variables {
    node_https_egress_prefix_list_ids = ["pl-0123456789abcdef0"]
    node_prefix_list_reference = {
      region          = "ca-central-1"
      evidence_sha256 = "0000000000000000000000000000000000000000000000000000000000000000"
      lists           = { ecr-layers = { id = "pl-0123456789abcdef0", name = "com.amazonaws.us-east-1.s3", owner = "AWS" } }
    }
  }
  expect_failures = [var.node_prefix_list_reference]
}

run "extra_list_without_a_row_is_refused" {
  command = plan
  variables {
    node_https_egress_prefix_list_ids = ["pl-0123456789abcdef0", "pl-0123456789abcdef1"]
    node_prefix_list_reference = {
      region          = "ca-central-1"
      evidence_sha256 = "0000000000000000000000000000000000000000000000000000000000000000"
      lists           = { ecr-layers = { id = "pl-0123456789abcdef0", name = "com.amazonaws.ca-central-1.s3", owner = "AWS" } }
    }
  }
  expect_failures = [var.node_prefix_list_reference]
}

run "way_to_the_image_layers_is_needed" {
  command = plan
  variables {
    node_https_egress_prefix_list_ids = ["pl-0123456789abcdef0"]
    node_prefix_list_reference = {
      region          = "ca-central-1"
      evidence_sha256 = "0000000000000000000000000000000000000000000000000000000000000000"
      lists           = { tables = { id = "pl-0123456789abcdef0", name = "com.amazonaws.ca-central-1.dynamodb", owner = "AWS" } }
    }
  }
  expect_failures = [var.node_prefix_list_reference]
}
