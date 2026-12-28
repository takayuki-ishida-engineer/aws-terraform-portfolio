# Offline plan of the address budget. No provider is used.
variables {
  consumer   = "platform"
  tier       = "private"
  scope      = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  subnet_ids = ["subnet-00000000000000001", "subnet-00000000000000002"]
  node_ipv4  = 11
  demand     = { cluster = true, nodes = 2, node_groups = 1 }
  plan = {
    scope = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
    subnets = {
      "private/private1" = { tier = "private", subnet_id = "subnet-00000000000000001", planning_status = "within_static_ceiling", planned_non_network_peak_ipv4 = 160, planned_remaining_ipv4 = 70, required_free_ipv4 = 48 }
      "private/private2" = { tier = "private", subnet_id = "subnet-00000000000000002", planning_status = "within_static_ceiling", planned_non_network_peak_ipv4 = 160, planned_remaining_ipv4 = 70, required_free_ipv4 = 48 }
      "database/db1"     = { tier = "database", subnet_id = "subnet-00000000000000003", planning_status = "within_static_ceiling", planned_non_network_peak_ipv4 = 32, planned_remaining_ipv4 = 219, required_free_ipv4 = 64 }
    }
  }
}

run "the_reviewed_sizes_fit_their_share" {
  command = plan
  assert {
    condition     = output.result.needed_ipv4 == 49 && output.result.share_ipv4 >= output.result.needed_ipv4
    error_message = "Two nodes per zone, their replacement during an update and the cluster interfaces are counted."
  }
}

run "a_larger_node_group_is_refused" {
  command = plan
  variables {
    demand = { cluster = true, nodes = 3, node_groups = 1 }
  }
  expect_failures = [output.result]
}

run "a_subnet_without_a_budget_is_refused" {
  command = plan
  variables {
    subnet_ids = ["subnet-00000000000000001", "subnet-00000000000000009"]
  }
  expect_failures = [output.result]
}

run "a_subnet_of_another_tier_is_refused" {
  command = plan
  variables {
    subnet_ids = ["subnet-00000000000000003"]
  }
  expect_failures = [output.result]
}

run "a_smaller_plan_than_all_shares_is_refused" {
  command = plan
  variables {
    subnet_ids = ["subnet-00000000000000001"]
    plan = {
      scope = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
      subnets = {
        "private/private1" = { tier = "private", subnet_id = "subnet-00000000000000001", planning_status = "within_static_ceiling", planned_non_network_peak_ipv4 = 100, planned_remaining_ipv4 = 130, required_free_ipv4 = 48 }
      }
    }
  }
  expect_failures = [output.result]
}

run "an_unassessed_subnet_is_refused" {
  command = plan
  variables {
    subnet_ids = ["subnet-00000000000000001"]
    plan = {
      scope = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
      subnets = {
        "private/private1" = { tier = "private", subnet_id = "subnet-00000000000000001", planning_status = "unassessed", planned_non_network_peak_ipv4 = null, planned_remaining_ipv4 = null, required_free_ipv4 = null }
      }
    }
  }
  expect_failures = [output.result]
}

run "nodes_need_fixed_address_targets" {
  command = plan
  variables {
    node_ipv4 = null
  }
  expect_failures = [output.result]
}

run "a_plan_of_another_account_is_refused" {
  command = plan
  variables {
    scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
  }
  expect_failures = [output.result]
}
