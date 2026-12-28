# Pre-implementation native test (mock provider only, synthetic account
# 000000000000). No real AWS call.
mock_provider "aws" {}

variables {
  expected_scope         = { environment = "stg", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
  name_prefix            = "test-stg"
  purpose                = "sys"
  cluster_name           = "test-stg-eks"
  kubernetes_version     = "1.33"
  node_role_arn          = "arn:aws:iam::000000000000:role/test-stg-role-eks-node"
  node_security_group_id = "sg-0123456789abcdef0"
  subnet_ids_by_az = {
    "ca-central-1a" = ["subnet-0aaaaaaaaaaaaaaa1"]
    "ca-central-1b" = ["subnet-0bbbbbbbbbbbbbbb1"]
    "ca-central-1d" = ["subnet-0ddddddddddddddd1"]
  }
  node_pool         = { instance_types = ["m7i.large"], min_size = 1, desired_size = 1, max_size = 3, release_version = "1.33.4-20250904" }
  kubernetes_labels = { "workload-class" = "system" }
  kubernetes_taints = [{ key = "dedicated", value = "system", effect = "NO_SCHEDULE" }]
  node_repair       = true
}

run "one_group_per_az" {
  command = plan

  assert {
    condition     = length(aws_eks_node_group.this) == 3 && alltrue([for az, g in aws_eks_node_group.this : length(g.subnet_ids) == 1])
    error_message = "Each AZ must get its own single-AZ managed node group (AZ-local ASG)."
  }
  assert {
    condition     = aws_eks_node_group.this["ca-central-1a"].node_group_name == "test-stg-a-ng-sys" && aws_eks_node_group.this["ca-central-1d"].node_group_name == "test-stg-d-ng-sys"
    error_message = "Names must follow <prefix>-<az>-ng-<purpose>."
  }
  assert {
    condition     = alltrue([for az, g in aws_eks_node_group.this : one(g.scaling_config).min_size == 1 && one(g.scaling_config).max_size == 3 && one(g.node_repair_config).enabled])
    error_message = "Every AZ group must have the same sizing and node repair."
  }
  assert {
    condition     = aws_eks_node_group.this["ca-central-1b"].labels["topology.portfolio/node-pool"] == "sys" && aws_eks_node_group.this["ca-central-1b"].labels["workload-class"] == "system"
    error_message = "Labels must include the pool label and the requested labels."
  }
  assert {
    condition     = one(aws_eks_node_group.this["ca-central-1b"].taint).effect == "NO_SCHEDULE"
    error_message = "Requested taints must be applied."
  }
}

run "hardened_launch_template" {
  command = plan

  assert {
    condition     = one(aws_launch_template.this.metadata_options).http_tokens == "required" && one(aws_launch_template.this.metadata_options).http_put_response_hop_limit == 1
    error_message = "IMDSv2 must be required with hop limit 1."
  }
  assert {
    condition     = one(aws_launch_template.this.network_interfaces).associate_public_ip_address != "true" && one(one(aws_launch_template.this.network_interfaces).security_groups) == "sg-0123456789abcdef0"
    error_message = "Nodes must have no public IP and only the existing node security group."
  }
  assert {
    condition     = one(one(aws_launch_template.this.block_device_mappings).ebs).encrypted != "false" && one(one(aws_launch_template.this.block_device_mappings).ebs).volume_type == "gp3"
    error_message = "Root volumes must be encrypted gp3."
  }
}

run "rejects_reserved_label" {
  command = plan

  variables {
    kubernetes_labels = { "node.kubernetes.io/role" = "x" }
  }

  expect_failures = [var.kubernetes_labels]
}

run "rejects_shared_subnet" {
  command = plan

  variables {
    subnet_ids_by_az = {
      "ca-central-1a" = ["subnet-0aaaaaaaaaaaaaaa1"]
      "ca-central-1b" = ["subnet-0aaaaaaaaaaaaaaa1"]
    }
  }

  expect_failures = [var.subnet_ids_by_az]
}

run "rejects_foreign_region_az" {
  command = plan

  variables {
    subnet_ids_by_az = { "us-east-1a" = ["subnet-0aaaaaaaaaaaaaaa1"] }
  }

  expect_failures = [var.subnet_ids_by_az]
}

run "rejects_bad_sizing" {
  command = plan

  variables {
    node_pool = { instance_types = ["m7i.large"], min_size = 3, desired_size = 1, max_size = 3, release_version = "1.33.4-20250904" }
  }

  expect_failures = [var.node_pool]
}
