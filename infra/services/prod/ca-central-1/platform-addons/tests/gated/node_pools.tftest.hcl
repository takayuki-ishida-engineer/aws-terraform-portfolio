# gate preimpl-eks-addons.tf var.zonal_node_groups == null
# Offline plan behind the gate: one node pool per zone and its static address budget. All identifiers are dummies.
mock_provider "aws" {}

variables {
  scope = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  compute_reference = {
    schema_version         = 1
    scope                  = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
    cluster_name           = "project-prod-eks"
    cluster_arn            = "arn:aws:eks:ca-central-1:000000000000:cluster/project-prod-eks"
    kubernetes_version     = "1.35"
    node_role_arn          = "arn:aws:iam::000000000000:role/project-prod-role-eks-node"
    node_security_group_id = "sg-00000000000000002"
    vpc_id                 = "vpc-00000000000000001"
    cluster_subnet_keys    = ["private1", "private2"]
    core_node_group_arn    = "arn:aws:eks:ca-central-1:000000000000:nodegroup/project-prod-eks/project-prod-ng/00000000-0000-0000-0000-000000000001"
    core_node_subnet_keys  = ["private1", "private2"]
    active_workload_az     = "ca-central-1a"
  }
  compute_network_reference = {
    interface_version     = 2
    scope                 = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
    vpc_id                = "vpc-00000000000000001"
    private_subnet_ids    = { private1 = "subnet-00000000000000001", private2 = "subnet-00000000000000002" }
    public_subnet_ids     = { public1 = "subnet-00000000000000005", public2 = "subnet-00000000000000006" }
    subnet_azs            = { private = { private1 = "ca-central-1a", private2 = "ca-central-1b" } }
    subnet_az_ids         = { private = { private1 = "cac1-az1", private2 = "cac1-az2" } }
    nat_gateway_ids_by_az = { ca-central-1a = "nat-00000000000000001", ca-central-1b = "nat-00000000000000002" }
    routing_mode          = "per_az"
  }
  zonal_node_groups = {
    app = {
      kubernetes_version     = "1.35"
      node_role_arn          = "arn:aws:iam::000000000000:role/project-prod-role-eks-node"
      node_security_group_id = "sg-00000000000000002"
      subnet_ids_by_az       = { ca-central-1a = ["subnet-00000000000000001"], ca-central-1b = ["subnet-00000000000000002"] }
      node_pool              = { instance_types = ["m7i.2xlarge"], min_size = 1, desired_size = 1, max_size = 1, release_version = "1.33.4-20250904" }
    }
  }
  address_plan = {
    node_ipv4 = 11
    scope     = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
    subnets = {
      "private/private1" = { tier = "private", subnet_id = "subnet-00000000000000001", planning_status = "within_static_ceiling", planned_non_network_peak_ipv4 = 160, planned_remaining_ipv4 = 70, required_free_ipv4 = 48 }
      "private/private2" = { tier = "private", subnet_id = "subnet-00000000000000002", planning_status = "within_static_ceiling", planned_non_network_peak_ipv4 = 160, planned_remaining_ipv4 = 70, required_free_ipv4 = 48 }
    }
  }
}

run "a_pool_per_zone_fits_the_share" {
  command = plan
  assert {
    condition     = length(output.zonal_node_groups_candidate["app"].subnet_ids_by_az) == 2 && module.address_plan["this"].result.needed_ipv4 == 33
    error_message = "One node per zone and two more during an update are counted for each zone."
  }
}

run "a_pool_with_another_role_is_refused" {
  command = plan
  variables {
    zonal_node_groups = {
      app = {
        kubernetes_version     = "1.35"
        node_role_arn          = "arn:aws:iam::000000000000:role/project-prod-role-other"
        node_security_group_id = "sg-00000000000000002"
        subnet_ids_by_az       = { ca-central-1a = ["subnet-00000000000000001"], ca-central-1b = ["subnet-00000000000000002"] }
        node_pool              = { instance_types = ["m7i.2xlarge"], min_size = 1, desired_size = 1, max_size = 1, release_version = "1.33.4-20250904" }
      }
    }
  }
  expect_failures = [var.zonal_node_groups]
}
