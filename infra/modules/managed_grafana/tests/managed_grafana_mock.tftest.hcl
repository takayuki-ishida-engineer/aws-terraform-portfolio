# Pre-implementation native test candidate (not run). Mock provider only; synthetic
# account 000000000000 and synthetic resource IDs.
mock_provider "aws" {
  mock_resource "aws_grafana_workspace" {
    defaults = {
      id       = "g-0000000000"
      arn      = "arn:aws:grafana:ca-central-1:000000000000:/workspaces/g-0000000000"
      endpoint = "g-0000000000.grafana-workspace.ca-central-1.amazonaws.com"
    }
  }
  mock_resource "aws_iam_role" {
    defaults = { arn = "arn:aws:iam::000000000000:role/test-dev-role-grafana" }
  }
}

variables {
  metrics_storage = "amazon_managed_prometheus"
  network_binding = {
    vpc_id     = "vpc-00000000"
    partition  = "aws"
    account_id = "000000000000"
    region     = "ca-central-1"
    subnets = {
      "subnet-0123456789abcdef0" = { vpc_id = "vpc-00000000", availability_zone_id = "cac1-az1", private = true, available_ipv4 = 16 }
      "subnet-0123456789abcdef1" = { vpc_id = "vpc-00000000", availability_zone_id = "cac1-az2", private = true, available_ipv4 = 16 }
    }
    security_groups = { "sg-0123456789abcdef0" = { vpc_id = "vpc-00000000" } }
    workspace_endpoints = {
      "vpce-0123456789abcdef0" = { vpc_id = "vpc-00000000", service_name = "com.amazonaws.ca-central-1.grafana-workspace", endpoint_type = "Interface", state = "available", private_dns_enabled = true }
    }
    aps_workspace_endpoint = { id = "vpce-0123456789abcdef1", vpc_id = "vpc-00000000", service_name = "com.amazonaws.ca-central-1.aps-workspaces", endpoint_type = "Interface", state = "available", private_dns_enabled = true }
  }
  expected_scope     = { environment = "dev", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
  name_prefix        = "test-dev"
  grafana_version    = "10.4"
  amp_workspace_arns = ["arn:aws:aps:ca-central-1:000000000000:workspace/ws-00000000-0000-0000-0000-000000000000"]
  cloudwatch_read    = true
  vpc_configuration = {
    subnet_ids         = ["subnet-0123456789abcdef0", "subnet-0123456789abcdef1"]
    security_group_ids = ["sg-0123456789abcdef0"]
  }
  network_access_vpce_ids = ["vpce-0123456789abcdef0"]
}

run "private_workspace" {
  command = plan

  assert {
    condition     = aws_grafana_workspace.this.name == "test-dev-grafana" && aws_grafana_workspace.this.permission_type == "CUSTOMER_MANAGED" && aws_grafana_workspace.this.account_access_type == "CURRENT_ACCOUNT"
    error_message = "Workspace name and customer-managed permission model."
  }
  assert {
    condition     = one(aws_grafana_workspace.this.network_access_control).vpce_ids == toset(["vpce-0123456789abcdef0"]) && length(one(aws_grafana_workspace.this.network_access_control).prefix_list_ids) == 0
    error_message = "Only the listed interface endpoints may reach the workspace."
  }
  assert {
    condition     = length(one(aws_grafana_workspace.this.vpc_configuration).subnet_ids) == 2
    error_message = "The workspace reaches data sources through the VPC."
  }
  assert {
    condition     = toset(aws_grafana_workspace.this.data_sources) == toset(["PROMETHEUS", "CLOUDWATCH"])
    error_message = "Data sources follow the granted permissions."
  }
  assert {
    condition     = jsondecode(aws_iam_role.workspace.assume_role_policy).Statement[0].Condition.StringEquals["aws:SourceAccount"] == "000000000000"
    error_message = "The Grafana service trust must be confined to the account."
  }
  assert {
    condition     = jsondecode(aws_iam_role_policy.workspace[0].policy).Statement[0].Resource == "arn:aws:aps:ca-central-1:000000000000:workspace/ws-00000000-0000-0000-0000-000000000000"
    error_message = "Prometheus query is limited to the listed workspaces."
  }
  assert {
    condition     = jsondecode(aws_iam_role_policy.workspace[0].policy).Statement[1].Condition.StringEquals["aws:RequestedRegion"] == "ca-central-1"
    error_message = "CloudWatch read is Region-bounded."
  }
  assert {
    condition     = jsondecode(aws_grafana_workspace.this.configuration).plugins.pluginAdminEnabled == false
    error_message = "Plugin administration stays disabled."
  }
}

run "no_data_source_no_policy" {
  command = plan
  variables {
    metrics_storage = "self_managed_prometheus"
    network_binding = {
      vpc_id     = "vpc-00000000"
      partition  = "aws"
      account_id = "000000000000"
      region     = "ca-central-1"
      subnets = {
        "subnet-0123456789abcdef0" = { vpc_id = "vpc-00000000", availability_zone_id = "cac1-az1", private = true, available_ipv4 = 16 }
        "subnet-0123456789abcdef1" = { vpc_id = "vpc-00000000", availability_zone_id = "cac1-az2", private = true, available_ipv4 = 16 }
      }
      security_groups = { "sg-0123456789abcdef0" = { vpc_id = "vpc-00000000" } }
      workspace_endpoints = {
        "vpce-0123456789abcdef0" = { vpc_id = "vpc-00000000", service_name = "com.amazonaws.ca-central-1.grafana-workspace", endpoint_type = "Interface", state = "available", private_dns_enabled = true }
      }
    }
    amp_workspace_arns = []
    cloudwatch_read    = false
  }

  assert {
    condition     = length(aws_iam_role_policy.workspace) == 0 && length(aws_grafana_workspace.this.data_sources) == 0
    error_message = "Without data sources the role has no permissions."
  }
}

run "rejects_cross_account_workspace" {
  command = plan
  variables {
    amp_workspace_arns = ["arn:aws:aps:ca-central-1:111111111111:workspace/ws-00000000-0000-0000-0000-000000000000"]
  }
  expect_failures = [var.amp_workspace_arns]
}

run "rejects_public_access" {
  command = plan
  variables {
    network_access_vpce_ids = []
  }
  expect_failures = [var.network_access_vpce_ids, var.network_binding]
}

run "rejects_unknown_auth_provider" {
  command = plan
  variables {
    authentication_providers = ["AWS_SSO", "PUBLIC"]
  }
  expect_failures = [var.authentication_providers]
}

run "rejects_single_subnet" {
  command = plan
  variables {
    vpc_configuration = { subnet_ids = ["subnet-0123456789abcdef0"], security_group_ids = ["sg-0123456789abcdef0"] }
  }
  expect_failures = [var.vpc_configuration, var.network_binding]
}
