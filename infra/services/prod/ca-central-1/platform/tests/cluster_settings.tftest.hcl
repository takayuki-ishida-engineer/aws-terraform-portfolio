# Offline plan of the shared cluster module: settings of the VPC CNI. All identifiers are dummies.
mock_provider "aws" {}

variables {
  expected_scope                    = { environment = "prod", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
  name_prefix                       = "test-prod"
  network_reference                 = { "interface_version" : 1, "scope" : { "environment" : "prod", "partition" : "aws", "region" : "ca-central-1", "account_id" : "000000000000" }, "routing_mode" : "per_az", "vpc_id" : "vpc-0123456789abcdef0", "vpc_cidr" : "10.70.0.0/16", "private_subnet_ids" : { "private-a" : "subnet-00000000000000001", "private-b" : "subnet-00000000000000002" }, "public_subnet_ids" : { "public-a" : "subnet-00000000000000003" }, "subnet_azs" : { "private" : { "private-a" : "ca-central-1a", "private-b" : "ca-central-1b" } }, "private_route_table_ids_by_subnet" : { "private-a" : "rtb-00000000000000001", "private-b" : "rtb-00000000000000002" }, "public_route_table_id" : "rtb-00000000000000003", "nat_gateway_ids_by_az" : { "ca-central-1a" : "nat-00000000000000001", "ca-central-1b" : "nat-00000000000000002" } }
  kubernetes_version                = "1.34"
  service_ipv4_cidr                 = "172.20.0.0/16"
  cluster_subnet_keys               = ["private-a", "private-b"]
  node_group                        = { "subnet_keys" : ["private-a", "private-b"], "instance_type" : "m6i.large", "ami_type" : "AL2023_x86_64_STANDARD", "release_version" : "1.34.0-20260101", "disk_size_gib" : 30, "min_size" : 2, "desired_size" : 2, "max_size" : 4 }
  bootstrap_admin_role_arn          = "arn:aws:iam::000000000000:role/test-platform-bootstrap"
  api_client_cidrs                  = ["10.70.20.0/24"]
  node_https_egress_cidrs           = ["203.0.113.0/24"]
  addon_versions                    = { "vpc_cni" : "v1.20.0-eksbuild.1", "coredns" : "v1.12.0-eksbuild.1", "kube_proxy" : "v1.34.0-eksbuild.1" }
  node_https_egress_prefix_list_ids = []
}

run "the_add_on_has_no_settings_by_default" {
  command = plan
  module {
    source = "../../../../modules/eks_platform"
  }
  assert {
    condition     = aws_eks_addon.vpc_cni.configuration_values == "{}" && aws_eks_addon.coredns.configuration_values == "{}"
    error_message = "An existing cluster keeps its add-ons unchanged."
  }
}

run "address_targets_and_policy_mode_stand_in_one_document" {
  command = plan
  module {
    source = "../../../../modules/eks_platform"
  }
  variables {
    pod_addressing             = { warm_ip_target = 2, minimum_ip_target = 10 }
    network_policy_enforcement = { mode = "standard", runtime_contract = "np2b-v6", approval_id = "OD-SYNTHETIC-01" }
  }
  assert {
    condition = jsondecode(aws_eks_addon.vpc_cni.configuration_values) == {
      enableNetworkPolicy = "true"
      env                 = { NETWORK_POLICY_ENFORCING_MODE = "standard", WARM_IP_TARGET = "2", MINIMUM_IP_TARGET = "10" }
    }
    error_message = "Both settings belong to the same add-on document."
  }
}

run "a_minimum_below_the_warm_target_is_refused" {
  command = plan
  module {
    source = "../../../../modules/eks_platform"
  }
  variables {
    pod_addressing = { warm_ip_target = 12, minimum_ip_target = 10 }
  }
  expect_failures = [var.pod_addressing]
}

run "enforcement_without_its_decision_is_refused" {
  command = plan
  module {
    source = "../../../../modules/eks_platform"
  }
  variables {
    network_policy_enforcement = { mode = "standard", runtime_contract = "np2b-v6", approval_id = "none" }
  }
  expect_failures = [var.network_policy_enforcement]
}

run "the_monitoring_exclusion_is_no_plain_tag" {
  command = plan
  module {
    source = "../../../../modules/eks_platform"
  }
  variables {
    tags         = { GuardDutyManaged = "false" }
    default_tags = { GuardDutyManaged = "false" }
  }
  expect_failures = [var.tags, var.default_tags]
}
