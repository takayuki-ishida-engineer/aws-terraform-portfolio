locals {
  public_enabled = length(var.public_subnets) > 0
  subnet_cidrs = concat(
    [for subnet in var.private_subnets : subnet.cidr_block],
    [for subnet in var.public_subnets : subnet.cidr_block],
    [for subnet in try(var.inspection.firewall_subnets, {}) : subnet.cidr_block]
  )
  # Syntax errors belong to variable validation, rather than duplicate preconditions.
  valid_ipv4_cidrs = alltrue([for cidr in concat([var.vpc_cidr], local.subnet_cidrs) : can(cidrnetmask(cidr))])
  # Names follow docs/deployment-configuration.md section 4: <prefix>[-<az>]-<type>[-<purpose>].
  az_letter = { for az in toset(concat([for subnet in var.private_subnets : subnet.availability_zone], [for subnet in var.public_subnets : subnet.availability_zone], [for subnet in try(var.inspection.firewall_subnets, {}) : subnet.availability_zone])) : az => substr(az, length(az) - 1, 1) }
}

resource "aws_vpc" "this" {
  cidr_block                       = var.vpc_cidr
  enable_dns_support               = true
  enable_dns_hostnames             = true
  assign_generated_ipv6_cidr_block = false
  tags                             = merge(var.tags, { Name = "${var.name_prefix}-vpc", service = "vpc" })

  lifecycle {
    precondition {
      condition     = local.per_az || (var.private_routing.nat == null && length(var.gateway_endpoints) == 0 && var.interface_endpoints == null && var.inspection == null)
      error_message = "NAT/endpoints require explicit per_az routing; legacy_shared must remain unchanged."
    }
    precondition {
      condition = var.interface_endpoints == null || try(
        length(setsubtract(var.interface_endpoints.subnet_keys, keys(var.private_subnets))) == 0 &&
        length(distinct([for key in var.interface_endpoints.subnet_keys : var.private_subnets[key].availability_zone])) == length(var.interface_endpoints.subnet_keys),
        false
      )
      error_message = "Interface endpoint subnet_keys must name existing private subnets, at most one per Availability Zone."
    }
    precondition {
      condition     = !local.per_az || var.expected_scope != null
      error_message = "per_az requires expected_scope; root must also restrict the provider account and Region."
    }
    precondition {
      condition     = !local.per_az || try(alltrue([for subnet in concat(values(var.private_subnets), values(var.public_subnets), values(try(var.inspection.firewall_subnets, {}))) : can(regex("^${var.expected_scope.region}[a-z]$", subnet.availability_zone))]), false)
      error_message = "Every opted-in subnet AZ must match the explicit expected Region; enabled zones still require external verification."
    }
    precondition {
      condition = (alltrue([for az, key in local.nat_subnet_keys : try(
        contains(local.private_azs, az) && var.public_subnets[key].availability_zone == az, false)]) &&
      length(distinct(values(local.nat_subnet_keys))) == length(local.nat_subnet_keys))
      error_message = "Each NAT AZ must be a private AZ with one distinct, existing same-AZ public subnet; this also requires the public IGW path."
    }
    precondition {
      condition = (alltrue([for az, target in local.private_nat_azs : contains(local.private_azs, az) && contains(keys(local.nat_subnet_keys), target)]) &&
      toset(values(local.private_nat_azs)) == toset(keys(local.nat_subnet_keys)))
      error_message = "NAT routes must map existing private AZs to declared NAT AZs with no unused gateways or missing targets."
    }
    precondition {
      condition     = alltrue([for endpoint in var.gateway_endpoints : try(length(setsubtract(endpoint.private_route_table_azs, local.private_azs)) == 0, false)])
      error_message = "Gateway endpoints may associate only explicitly selected existing private AZ tables."
    }
    precondition {
      condition = alltrue([for endpoint in var.gateway_endpoints : endpoint == null ? false : endpoint.policy_json != null ? try(alltrue([
        for statement in jsondecode(endpoint.policy_json).Statement : alltrue([
          for principal in try(tolist(statement.Condition.ArnEquals["aws:PrincipalArn"]), [statement.Condition.ArnEquals["aws:PrincipalArn"]]) : split(":", principal)[4] == var.expected_scope.account_id
        ])
      ]), false) : true])
      error_message = "Endpoint principal ARN conditions must belong to the explicit expected account; cross-account policy needs separate review."
    }
    precondition {
      condition = alltrue([for endpoint in var.gateway_endpoints : try(
        endpoint.structured_policy == null ? true : (
          local.per_az && var.expected_scope.partition == "aws" &&
          var.expected_scope.region == "ca-central-1" &&
          can(regex("^[0-9]{12}$", var.expected_scope.account_id)) &&
          alltrue([for b in endpoint.structured_policy.bindings :
            split(":", b.role_arn)[4] == var.expected_scope.account_id &&
            b.bucket_owner_account == var.expected_scope.account_id &&
            b.bucket_region == var.expected_scope.region
          ])
        ), false
      )])
      error_message = "Structured gateways require per_az routing and explicit aws/ca-central-1 scope with matching role account, bucket owner and Region."
    }
    precondition {
      condition = alltrue([for endpoint in var.gateway_endpoints : try(
        endpoint.structured_policy == null ? true : endpoint.structured_policy.ecr_layer_download ? (
          contains(var.interface_endpoints.services, "ecr.api") &&
          contains(var.interface_endpoints.services, "ecr.dkr") &&
          length(setsubtract(endpoint.private_route_table_azs, toset([
            for key in var.interface_endpoints.subnet_keys : var.private_subnets[key].availability_zone
          ]))) == 0
        ) : true, false
      )])
      error_message = "ECR layer download requires both ECR API and DKR interface endpoints with private subnet coverage in every selected gateway AZ."
    }
    precondition {
      condition = var.interface_endpoints == null ? true : try(
        var.interface_endpoints.ingress_mode != "scoped" ? true : (
          length(setsubtract(var.interface_endpoints.source_private_subnet_keys, keys(var.private_subnets))) == 0 &&
          length(distinct([for key in var.interface_endpoints.source_private_subnet_keys : var.private_subnets[key].cidr_block])) == length(var.interface_endpoints.source_private_subnet_keys)
        ), false
      )
      error_message = "Scoped HTTPS sources must identify existing private subnets with distinct CIDRs."
    }
    precondition {
      condition = var.interface_endpoints == null ? true : try(
        var.interface_endpoints.ingress_mode == "legacy" && length(var.interface_endpoints.policy_bindings) == 0 ? true : (
          local.per_az && var.expected_scope.partition == "aws" && var.expected_scope.region == "ca-central-1" &&
          can(regex("^[0-9]{12}$", var.expected_scope.account_id)) &&
          alltrue([for bindings in var.interface_endpoints.policy_bindings : alltrue([
            for b in bindings :
            startswith(b.role_arn, "arn:${var.expected_scope.partition}:iam::${var.expected_scope.account_id}:role/") &&
            alltrue([for arn in b.resource_arns :
              split(":", arn)[1] == var.expected_scope.partition &&
              split(":", arn)[3] == var.expected_scope.region &&
              split(":", arn)[4] == var.expected_scope.account_id
            ])
          ])])
        ), false
      )
      error_message = "Scoped ingress and interface policies require per_az aws/ca-central-1 scope with same-account roles and regional resources."
    }
    postcondition {
      condition     = !local.per_az || try(startswith(self.arn, "arn:${var.expected_scope.partition}:ec2:${var.expected_scope.region}:${var.expected_scope.account_id}:vpc/") && endswith(self.arn, "/${self.id}"), false)
      error_message = "Actual VPC ARN/ID must match expected account, Region and partition; caller metadata is not authentication."
    }
    precondition {
      # Project each subnet address onto the VPC prefix and compare network bases.
      condition = !local.valid_ipv4_cidrs || try(alltrue([
        for cidr in local.subnet_cidrs :
        tonumber(split("/", cidr)[1]) >= tonumber(split("/", var.vpc_cidr)[1]) &&
        cidrhost("${split("/", cidr)[0]}/${split("/", var.vpc_cidr)[1]}", 0) == cidrhost(var.vpc_cidr, 0)
      ]), false)
      error_message = "Every subnet CIDR must be fully contained within vpc_cidr."
    }

    precondition {
      # Two CIDRs overlap iff their network bases match at the shorter prefix.
      condition = !local.valid_ipv4_cidrs || try(alltrue(flatten([
        for i, first in local.subnet_cidrs : [
          for j, second in local.subnet_cidrs : i >= j ||
          cidrhost("${split("/", first)[0]}/${min(tonumber(split("/", first)[1]), tonumber(split("/", second)[1]))}", 0) !=
          cidrhost("${split("/", second)[0]}/${min(tonumber(split("/", first)[1]), tonumber(split("/", second)[1]))}", 0)
        ]
      ])), false)
      error_message = "Subnet CIDRs must not overlap, including across private and public maps."
    }
  }
}

resource "aws_subnet" "private" {
  for_each = var.private_subnets

  vpc_id                          = aws_vpc.this.id
  cidr_block                      = each.value.cidr_block
  availability_zone               = each.value.availability_zone
  map_public_ip_on_launch         = false
  assign_ipv6_address_on_creation = false
  tags                            = merge(var.tags, { Name = "${var.name_prefix}-${local.az_letter[each.value.availability_zone]}-subnet-${each.key}", service = "subnet" })
}

resource "aws_subnet" "public" {
  for_each = var.public_subnets

  vpc_id                          = aws_vpc.this.id
  cidr_block                      = each.value.cidr_block
  availability_zone               = each.value.availability_zone
  map_public_ip_on_launch         = false
  assign_ipv6_address_on_creation = false
  tags                            = merge(var.tags, { Name = "${var.name_prefix}-${local.az_letter[each.value.availability_zone]}-subnet-${each.key}", service = "subnet" })
}

resource "aws_internet_gateway" "this" {
  count = local.public_enabled ? 1 : 0

  vpc_id = aws_vpc.this.id
  tags   = merge(var.tags, { Name = "${var.name_prefix}-igw", service = "igw" })
}

# Shared no-internet private table, only in legacy_shared routing. per_az uses
# one table per AZ (routing.tf) and creates no unassociated shared table (F8).
resource "aws_route_table" "private" {
  count = local.per_az ? 0 : 1

  vpc_id = aws_vpc.this.id
  route  = []
  tags   = merge(var.tags, { Name = "${var.name_prefix}-rtb-private", service = "rtb" })
}

moved {
  from = aws_route_table.private
  to   = aws_route_table.private[0]
}

resource "aws_route_table" "public" {
  count = local.public_enabled ? 1 : 0

  vpc_id = aws_vpc.this.id
  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.this[0].id
  }
  # The public route table owns its entire inline set. The default and the
  # specific symmetric-return routes cannot have different Terraform writers.
  dynamic "route" {
    for_each = local.inspection_return
    content {
      cidr_block      = route.value.cidr
      vpc_endpoint_id = route.value.endpoint
    }
  }
  tags = merge(var.tags, { Name = "${var.name_prefix}-rtb-public", service = "rtb" })
}

resource "aws_route_table_association" "private" {
  for_each = var.private_subnets

  subnet_id      = aws_subnet.private[each.key].id
  route_table_id = local.per_az ? aws_route_table.private_by_az[var.private_subnets[each.key].availability_zone].id : aws_route_table.private[0].id

  depends_on = [aws_route.private_nat, aws_vpc_endpoint.gateway]
}

resource "aws_route_table_association" "public" {
  for_each = var.public_subnets

  subnet_id      = aws_subnet.public[each.key].id
  route_table_id = aws_route_table.public[0].id
}
