locals {
  s3_gateway_structured = {
    for service, endpoint in var.gateway_endpoints : service => endpoint.structured_policy
    if try(endpoint.policy_json == null && endpoint.structured_policy != null, false)
  }

  # Encode whole statements before combining their different condition shapes.
  s3_gateway_statements = {
    for service, policy in local.s3_gateway_structured : service => concat(
      policy.ecr_layer_download ? [jsonencode({
        Sid       = "AllowEcrImageLayerDownload"
        Effect    = "Allow"
        Principal = "*"
        Action    = ["s3:GetObject"]
        Resource  = ["arn:aws:s3:::prod-ca-central-1-starport-layer-bucket/*"]
      })] : [],
      flatten([
        # Map iteration orders bindings lexically by key.
        for id, binding in policy.bindings : concat(
          length(binding.bucket_actions) > 0 ? [jsonencode({
            Effect    = "Allow"
            Principal = "*"
            Action    = sort(tolist(binding.bucket_actions))
            Resource  = [binding.bucket_arn]
            Condition = {
              ArnEquals    = { "aws:PrincipalArn" = binding.role_arn }
              StringEquals = { "s3:ResourceAccount" = binding.bucket_owner_account }
            }
          })] : [],
          length(binding.list_actions) > 0 ? [jsonencode({
            Effect    = "Allow"
            Principal = "*"
            Action    = sort(tolist(binding.list_actions))
            Resource  = [binding.bucket_arn]
            Condition = {
              ArnEquals    = { "aws:PrincipalArn" = binding.role_arn }
              StringEquals = { "s3:ResourceAccount" = binding.bucket_owner_account }
              StringLike   = { "s3:prefix" = ["${binding.object_prefix}*"] }
            }
          })] : [],
          [jsonencode({
            Effect    = "Allow"
            Principal = "*"
            Action    = sort(tolist(binding.object_actions))
            Resource  = ["${binding.bucket_arn}/${binding.object_prefix}*"]
            Condition = {
              ArnEquals    = { "aws:PrincipalArn" = binding.role_arn }
              StringEquals = { "s3:ResourceAccount" = binding.bucket_owner_account }
            }
          })]
        )
      ])
    )
  }

  s3_gateway_policy_json = merge(
    { for service, endpoint in var.gateway_endpoints : service => endpoint.policy_json if try(endpoint.policy_json != null, false) },
    { for service, statements in local.s3_gateway_statements :
      service => "{\"Version\":\"2012-10-17\",\"Statement\":[${join(",", statements)}]}"
    }
  )
}

resource "aws_vpc_endpoint" "gateway" {
  for_each          = local.per_az ? var.gateway_endpoints : {}
  vpc_id            = aws_vpc.this.id
  vpc_endpoint_type = "Gateway"
  service_name      = "com.amazonaws.${try(var.expected_scope.region, "")}.s3"
  policy            = local.s3_gateway_policy_json[each.key]
  # The gateway owns the complete configured association set.
  route_table_ids = toset(concat(
    [for az in sort(tolist(each.value.private_route_table_azs)) : aws_route_table.private_by_az[az].id if contains(local.private_azs, az)],
    var.warehouse_s3_route_table_id == null ? [] : [var.warehouse_s3_route_table_id]
  ))
  # Every endpoint gets a purpose once more than one endpoint exists (section 4).
  tags = merge(var.tags, { Name = local.endpoint_count > 1 ? "${var.name_prefix}-vpce-${each.key}" : "${var.name_prefix}-vpce", service = "vpce" })

  lifecycle {
    precondition {
      condition = var.warehouse_s3_route_table_id == null ? true : !contains(concat(
        [for table in aws_route_table.private_by_az : table.id],
        [for table in aws_route_table.public : table.id],
        [for table in aws_route_table.firewall_by_az : table.id]
      ), var.warehouse_s3_route_table_id)
      error_message = "The warehouse must supply its own route table distinct from private, public and firewall tables."
    }
    precondition {
      condition = each.value.structured_policy == null ? true : try(
        length(local.s3_gateway_statements[each.key]) > 0 &&
        length(local.s3_gateway_policy_json[each.key]) > 0 &&
        length(local.s3_gateway_policy_json[each.key]) <= 20480, false
      )
      error_message = "The generated S3 gateway policy must contain statements and fit within 20,480 characters."
    }
  }
}

locals {
  interface_services        = local.per_az && var.interface_endpoints != null ? var.interface_endpoints.services : toset([])
  endpoint_count            = length(var.gateway_endpoints) + length(local.interface_services)
  interface_policy_bindings = var.interface_endpoints == null ? {} : var.interface_endpoints.policy_bindings
  interface_source_cidrs = length(local.interface_services) > 0 && try(var.interface_endpoints.ingress_mode == "scoped", false) ? {
    for key in var.interface_endpoints.source_private_subnet_keys : key => var.private_subnets[key].cidr_block
    if contains(keys(var.private_subnets), key)
  } : {}

  # Map iteration orders binding IDs lexically. Only token issuance is unscoped by resource.
  interface_policy_statements = {
    for service, bindings in local.interface_policy_bindings : service => flatten([
      for id, binding in bindings : concat(
        contains(["ecr.api", "ecr.dkr"], service) && contains(binding.actions, "ecr:GetAuthorizationToken") ? [jsonencode({
          Effect    = "Allow"
          Principal = { AWS = binding.role_arn }
          Action    = ["ecr:GetAuthorizationToken"]
          Resource  = "*"
        })] : [],
        [jsonencode({
          Effect    = "Allow"
          Principal = { AWS = binding.role_arn }
          Action    = sort(tolist(setsubtract(binding.actions, ["ecr:GetAuthorizationToken"])))
          Resource  = sort(tolist(binding.resource_arns))
        })]
      )
    ])
  }
  # Without an own binding, an endpoint admits only principals of this account. A foreign
  # access key therefore cannot carry data out through the private AWS API path. Only the
  # web identity call has no principal account; it is limited to roles of this account.
  endpoint_account = try(var.expected_scope.account_id, "")
  interface_perimeter_statements = {
    for service in local.interface_services : service => [
      for s in jsondecode(templatefile("${path.module}/policies/endpoint-perimeter.json.tftpl", { account = local.endpoint_account })) :
      jsonencode(s) if s.Sid != "WebIdentityIntoThisAccount" || service == "sts"
    ] if try(var.interface_endpoints.account_perimeter, false) && !contains(keys(local.interface_policy_statements), service)
  }
  interface_policy_json = {
    for service, statements in merge(local.interface_perimeter_statements, local.interface_policy_statements) :
    service => "{\"Version\":\"2012-10-17\",\"Statement\":[${join(",", statements)}]}"
  }
}

# Interface endpoints let private workloads (for example EKS nodes) reach AWS
# APIs without leaving the VPC (finding F16). HTTPS sources follow the ingress mode.
# Retain the original group description to avoid replacement.
resource "aws_security_group" "endpoints" {
  count = length(local.interface_services) > 0 ? 1 : 0

  name        = "${var.name_prefix}-sg-vpce"
  description = "Interface VPC endpoints: HTTPS from the VPC CIDR only"
  vpc_id      = aws_vpc.this.id
  tags        = merge(var.tags, { Name = "${var.name_prefix}-sg-vpce", service = "sg" })
}

resource "aws_vpc_security_group_ingress_rule" "endpoints_https" {
  count = length(local.interface_services) > 0 && try(var.interface_endpoints.ingress_mode == "legacy", false) ? 1 : 0

  security_group_id = aws_security_group.endpoints[0].id
  cidr_ipv4         = var.vpc_cidr
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
  tags              = merge(var.tags, { Name = "${var.name_prefix}-sg-vpce-in-vpc-https", service = "sg" })
}

resource "aws_vpc_security_group_ingress_rule" "endpoints_https_scoped" {
  for_each = local.interface_source_cidrs

  security_group_id = aws_security_group.endpoints[0].id
  cidr_ipv4         = each.value
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
  tags              = merge(var.tags, { Name = "${var.name_prefix}-sg-vpce-in-${each.key}-https", service = "sg" })
}

resource "aws_vpc_endpoint" "interface" {
  for_each = local.interface_services

  vpc_id              = aws_vpc.this.id
  vpc_endpoint_type   = "Interface"
  service_name        = "com.amazonaws.${try(var.expected_scope.region, "")}.${each.key}"
  subnet_ids          = [for key in sort(tolist(var.interface_endpoints.subnet_keys)) : aws_subnet.private[key].id]
  security_group_ids  = [aws_security_group.endpoints[0].id]
  private_dns_enabled = true
  policy              = contains(keys(local.interface_policy_json), each.key) ? local.interface_policy_json[each.key] : null
  tags                = merge(var.tags, { Name = "${var.name_prefix}-vpce-${replace(each.key, ".", "-")}", service = "vpce" })

  lifecycle {
    precondition {
      condition = contains(keys(local.interface_policy_json), each.key) ? (
        length(merge(local.interface_perimeter_statements, local.interface_policy_statements)[each.key]) > 0 &&
        length(local.interface_policy_json[each.key]) > 0 &&
        length(local.interface_policy_json[each.key]) <= 20480
      ) : true
      error_message = "Configured interface policies must contain statements and fit within 20,480 characters."
    }
  }
}
