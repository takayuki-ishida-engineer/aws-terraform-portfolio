# Plans the shared VPC module with the PROD topology. The root fixture replaces that module by recorded outputs,
# so inspected routes, closed Availability Zones and endpoint limits are checked here. All identifiers are dummies.
mock_provider "aws" {
  override_during = plan
}

override_resource {
  target          = aws_vpc.this
  override_during = plan
  values = {
    arn = "arn:aws:ec2:ca-central-1:000000000000:vpc/vpc-00000000000000001"
    id  = "vpc-00000000000000001"
  }
}
override_resource {
  target          = aws_route_table.private_by_az["ca-central-1a"]
  override_during = plan
  values          = { id = "rtb-0000000000000000a" }
}
override_resource {
  target          = aws_route_table.private_by_az["ca-central-1b"]
  override_during = plan
  values          = { id = "rtb-0000000000000000b" }
}
override_resource {
  target          = aws_route_table.firewall_by_az["ca-central-1a"]
  override_during = plan
  values          = { id = "rtb-000000000000000fa" }
}
override_resource {
  target          = aws_route_table.firewall_by_az["ca-central-1b"]
  override_during = plan
  values          = { id = "rtb-000000000000000fb" }
}
override_resource {
  target          = aws_nat_gateway.this["ca-central-1a"]
  override_during = plan
  values          = { id = "nat-0000000000000000a" }
}
override_resource {
  target          = aws_nat_gateway.this["ca-central-1b"]
  override_during = plan
  values          = { id = "nat-0000000000000000b" }
}

variables {
  name_prefix = "test-prod"
  vpc_cidr    = "10.40.0.0/16"
  private_subnets = {
    private1 = { availability_zone = "ca-central-1a", cidr_block = "10.40.1.0/24" }
    private2 = { availability_zone = "ca-central-1b", cidr_block = "10.40.2.0/24" }
  }
  public_subnets = {
    public1 = { availability_zone = "ca-central-1a", cidr_block = "10.40.10.0/24" }
    public2 = { availability_zone = "ca-central-1b", cidr_block = "10.40.11.0/24" }
  }
  expected_scope = { partition = "aws", region = "ca-central-1", account_id = "000000000000" }
  private_routing = {
    mode = "per_az"
    nat = {
      public_subnet_key_by_nat_az = { "ca-central-1a" = "public1", "ca-central-1b" = "public2" }
      nat_az_by_private_az        = { "ca-central-1a" = "ca-central-1a", "ca-central-1b" = "ca-central-1b" }
    }
  }
  inspection = {
    firewall_subnets = {
      firewall1 = { availability_zone = "ca-central-1a", cidr_block = "10.40.40.0/24" }
      firewall2 = { availability_zone = "ca-central-1b", cidr_block = "10.40.41.0/24" }
    }
    protected_private_azs = ["ca-central-1a", "ca-central-1b"]
    firewall_endpoint_ids_by_az = {
      "ca-central-1a" = "vpce-0000000000000000a"
      "ca-central-1b" = "vpce-0000000000000000b"
    }
  }
  gateway_endpoints = {
    s3 = {
      private_route_table_azs = ["ca-central-1a", "ca-central-1b"]
      structured_policy = {
        ecr_layer_download = true
        bindings = {
          warehouse-copy = {
            purpose              = "redshift_copy"
            role_arn             = "arn:aws:iam::000000000000:role/test-prod-role-redshift-copy"
            bucket_arn           = "arn:aws:s3:::test-prod-s3-data"
            bucket_owner_account = "000000000000"
            bucket_region        = "ca-central-1"
            object_prefix        = "processed/"
            bucket_actions       = ["s3:GetBucketLocation"]
            list_actions         = ["s3:ListBucket"]
            object_actions       = ["s3:GetObject"]
          }
        }
      }
    }
  }
  interface_endpoints = {
    services                   = ["ecr.api", "ecr.dkr", "logs", "sts"]
    subnet_keys                = ["private1", "private2"]
    ingress_mode               = "scoped"
    source_private_subnet_keys = ["private1"]
    policy_bindings = {
      "ecr.api" = {
        pull = {
          purpose       = "ecr_pull"
          role_arn      = "arn:aws:iam::000000000000:role/test-prod-role-node"
          resource_arns = ["arn:aws:ecr:ca-central-1:000000000000:repository/test-prod-ecr-sample-api"]
          actions       = ["ecr:GetAuthorizationToken", "ecr:BatchGetImage", "ecr:GetDownloadUrlForLayer"]
        }
      }
      "ecr.dkr" = {
        pull = {
          purpose       = "ecr_pull"
          role_arn      = "arn:aws:iam::000000000000:role/test-prod-role-node"
          resource_arns = ["arn:aws:ecr:ca-central-1:000000000000:repository/test-prod-ecr-sample-api"]
          actions       = ["ecr:GetAuthorizationToken", "ecr:BatchGetImage", "ecr:GetDownloadUrlForLayer"]
        }
      }
    }
  }
  warehouse_s3_route_table_id = "rtb-0000000000000000d"
}

run "inspected_routes_stay_in_their_az" {
  command = plan
  module {
    source = "../../../../modules/vpc"
  }

  assert {
    condition = {
      for az, route in aws_route.private_firewall :
      az => "${route.route_table_id} ${route.destination_cidr_block} ${route.vpc_endpoint_id}"
      } == {
      "ca-central-1a" = "rtb-0000000000000000a 0.0.0.0/0 vpce-0000000000000000a"
      "ca-central-1b" = "rtb-0000000000000000b 0.0.0.0/0 vpce-0000000000000000b"
    }
    error_message = "Each private default route must enter the firewall endpoint of its own Availability Zone."
  }
  assert {
    condition = {
      for route in aws_route_table.public[0].route :
      route.cidr_block => route.vpc_endpoint_id if route.cidr_block != "0.0.0.0/0"
      } == {
      "10.40.1.0/24" = "vpce-0000000000000000a"
      "10.40.2.0/24" = "vpce-0000000000000000b"
    }
    error_message = "The return route of each private subnet must use the same endpoint as its default route."
  }
  assert {
    condition = {
      for az, route in aws_route.firewall_nat :
      az => "${route.route_table_id} ${route.destination_cidr_block} ${route.nat_gateway_id}"
      } == {
      "ca-central-1a" = "rtb-000000000000000fa 0.0.0.0/0 nat-0000000000000000a"
      "ca-central-1b" = "rtb-000000000000000fb 0.0.0.0/0 nat-0000000000000000b"
    }
    error_message = "Inspected traffic must leave through the NAT gateway of the same Availability Zone."
  }
  assert {
    condition = (
      length(aws_route.private_nat) == 0 &&
      length(output.inspection_routing_candidate.direct_nat_azs) == 0 &&
      output.inspection_routing_candidate.status == "ENDPOINT_BOUND_CANDIDATE" &&
      !output.inspection_routing_candidate.activation_permitted
    )
    error_message = "No private subnet may keep a direct NAT route and the plan never grants activation."
  }
}

run "az_without_endpoint_has_no_default_route" {
  command = plan
  module {
    source = "../../../../modules/vpc"
  }
  variables {
    inspection = {
      firewall_subnets = {
        firewall1 = { availability_zone = "ca-central-1a", cidr_block = "10.40.40.0/24" }
        firewall2 = { availability_zone = "ca-central-1b", cidr_block = "10.40.41.0/24" }
      }
      protected_private_azs       = ["ca-central-1a", "ca-central-1b"]
      firewall_endpoint_ids_by_az = { "ca-central-1a" = "vpce-0000000000000000a" }
    }
  }

  assert {
    condition = (
      toset(keys(aws_route.private_firewall)) == toset(["ca-central-1a"]) &&
      length(aws_route.private_nat) == 0 &&
      output.inspection_routing_candidate.status == "BLOCKED_ENDPOINT_PENDING" &&
      join(",", output.inspection_routing_candidate.pending_azs) == "ca-central-1b"
    )
    error_message = "A protected Availability Zone without its endpoint must stay closed, without a NAT fallback."
  }
  assert {
    condition = {
      for route in aws_route_table.public[0].route :
      route.cidr_block => route.vpc_endpoint_id if route.cidr_block != "0.0.0.0/0"
    } == { "10.40.1.0/24" = "vpce-0000000000000000a" }
    error_message = "A closed Availability Zone must not receive a return route."
  }
}

run "endpoint_of_an_unprotected_az_is_refused" {
  command = plan
  module {
    source = "../../../../modules/vpc"
  }
  variables {
    inspection = {
      firewall_subnets = {
        firewall1 = { availability_zone = "ca-central-1a", cidr_block = "10.40.40.0/24" }
        firewall2 = { availability_zone = "ca-central-1b", cidr_block = "10.40.41.0/24" }
      }
      protected_private_azs = ["ca-central-1a", "ca-central-1b"]
      firewall_endpoint_ids_by_az = {
        "ca-central-1a" = "vpce-0000000000000000a"
        "ca-central-1b" = "vpce-0000000000000000b"
        "ca-central-1d" = "vpce-0000000000000000d"
      }
    }
  }
  expect_failures = [var.inspection]
}

run "one_endpoint_for_two_azs_is_refused" {
  command = plan
  module {
    source = "../../../../modules/vpc"
  }
  variables {
    inspection = {
      firewall_subnets = {
        firewall1 = { availability_zone = "ca-central-1a", cidr_block = "10.40.40.0/24" }
        firewall2 = { availability_zone = "ca-central-1b", cidr_block = "10.40.41.0/24" }
      }
      protected_private_azs = ["ca-central-1a", "ca-central-1b"]
      firewall_endpoint_ids_by_az = {
        "ca-central-1a" = "vpce-0000000000000000a"
        "ca-central-1b" = "vpce-0000000000000000a"
      }
    }
  }
  expect_failures = [var.inspection]
}

run "nat_in_another_az_is_refused" {
  command = plan
  module {
    source = "../../../../modules/vpc"
  }
  variables {
    private_routing = {
      mode = "per_az"
      nat = {
        public_subnet_key_by_nat_az = { "ca-central-1a" = "public1" }
        nat_az_by_private_az        = { "ca-central-1a" = "ca-central-1a", "ca-central-1b" = "ca-central-1a" }
      }
    }
  }
  expect_failures = [var.inspection]
}

run "endpoints_without_a_binding_admit_this_account_only" {
  command = plan
  module {
    source = "../../../../modules/vpc"
  }
  variables {
    # Without the image layer binding, whose own rule needs the two registry endpoints.
    gateway_endpoints           = {}
    warehouse_s3_route_table_id = null
    interface_endpoints = {
      services                   = ["logs", "sts"]
      subnet_keys                = ["private1", "private2"]
      ingress_mode               = "scoped"
      source_private_subnet_keys = ["private1"]
      account_perimeter          = true
    }
  }
  assert {
    condition     = jsondecode(aws_vpc_endpoint.interface["logs"].policy).Statement[0].Condition.StringEquals["aws:PrincipalAccount"] == "000000000000" && length(jsondecode(aws_vpc_endpoint.interface["logs"].policy).Statement) == 1
    error_message = "A foreign principal must not use the log endpoint."
  }
  assert {
    condition     = jsondecode(aws_vpc_endpoint.interface["sts"].policy).Statement[1].Action == "sts:AssumeRoleWithWebIdentity" && jsondecode(aws_vpc_endpoint.interface["sts"].policy).Statement[1].Condition.StringEquals["aws:ResourceAccount"] == "000000000000"
    error_message = "Web identity may only lead into roles of this account."
  }
}

run "perimeter_refuses_anonymous_services" {
  command = plan
  module {
    source = "../../../../modules/vpc"
  }
  variables {
    interface_endpoints = {
      services                   = ["logs", "grafana-workspace"]
      subnet_keys                = ["private1", "private2"]
      ingress_mode               = "scoped"
      source_private_subnet_keys = ["private1"]
      account_perimeter          = true
    }
  }
  expect_failures = [var.interface_endpoints]
}

run "endpoints_admit_named_sources_and_roles_only" {
  command = plan
  module {
    source = "../../../../modules/vpc"
  }

  assert {
    condition = (
      length(aws_vpc_security_group_ingress_rule.endpoints_https) == 0 &&
      join(",", [for key, rule in aws_vpc_security_group_ingress_rule.endpoints_https_scoped :
        "${key} ${rule.cidr_ipv4} ${rule.ip_protocol} ${rule.from_port}-${rule.to_port}"
      ]) == "private1 10.40.1.0/24 tcp 443-443"
    )
    error_message = "Interface endpoints must accept HTTPS from the named private subnet only."
  }
  assert {
    condition = (
      aws_vpc_endpoint.gateway["s3"].route_table_ids == toset(["rtb-0000000000000000a", "rtb-0000000000000000b", "rtb-0000000000000000d"]) &&
      join(",", [for statement in jsondecode(aws_vpc_endpoint.gateway["s3"].policy).Statement :
        "${join("+", statement.Action)} ${join("+", statement.Resource)}"
        ]) == join(",", [
        "s3:GetObject arn:aws:s3:::prod-ca-central-1-starport-layer-bucket/*",
        "s3:GetBucketLocation arn:aws:s3:::test-prod-s3-data",
        "s3:ListBucket arn:aws:s3:::test-prod-s3-data",
        "s3:GetObject arn:aws:s3:::test-prod-s3-data/processed/*",
      ])
    )
    error_message = "The S3 gateway must serve both private tables and the warehouse table with the named objects only."
  }
  assert {
    condition = alltrue([
      for statement in jsondecode(aws_vpc_endpoint.gateway["s3"].policy).Statement :
      statement.Condition.ArnEquals["aws:PrincipalArn"] == "arn:aws:iam::000000000000:role/test-prod-role-redshift-copy" &&
      statement.Condition.StringEquals["s3:ResourceAccount"] == "000000000000"
      if !strcontains(statement.Resource[0], "starport-layer-bucket")
    ])
    error_message = "Every data statement must name its role and the bucket account."
  }
  assert {
    condition = alltrue(flatten([
      for service in ["ecr.api", "ecr.dkr"] : [
        for statement in jsondecode(aws_vpc_endpoint.interface[service].policy).Statement :
        statement.Principal.AWS == "arn:aws:iam::000000000000:role/test-prod-role-node" && (
          join(",", statement.Action) == "ecr:GetAuthorizationToken" ? statement.Resource == "*" :
          join(",", statement.Resource) == "arn:aws:ecr:ca-central-1:000000000000:repository/test-prod-ecr-sample-api"
        )
      ]
    ]))
    error_message = "Registry endpoints must accept the node role and the named repository only."
  }
}

run "the_workflow_jobs_reach_their_services" {
  command = plan
  module {
    source = "../../../../modules/vpc"
  }
  variables {
    interface_endpoints = {
      services                   = ["ecr.api", "ecr.dkr", "emr-serverless", "glue", "logs", "redshift-data", "sts"]
      subnet_keys                = ["private1", "private2"]
      ingress_mode               = "scoped"
      source_private_subnet_keys = ["private1"]
    }
  }
  assert {
    condition = alltrue([
      for service in ["emr-serverless", "glue", "redshift-data"] :
      aws_vpc_endpoint.interface[service].service_name == "com.amazonaws.ca-central-1.${service}" && aws_vpc_endpoint.interface[service].private_dns_enabled
    ])
    error_message = "Every service that a workflow job calls has its private endpoint."
  }
}

run "ecr_layers_need_both_registry_endpoints" {
  command = plan
  module {
    source = "../../../../modules/vpc"
  }
  variables {
    interface_endpoints = {
      services                   = ["ecr.api", "logs", "sts"]
      subnet_keys                = ["private1", "private2"]
      ingress_mode               = "scoped"
      source_private_subnet_keys = ["private1"]
    }
  }
  expect_failures = [aws_vpc.this]
}
