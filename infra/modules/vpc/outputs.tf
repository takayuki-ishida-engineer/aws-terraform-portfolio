output "vpc_id" {
  description = "ID of the VPC."
  value       = aws_vpc.this.id
}

output "vpc_cidr" {
  description = "IPv4 network CIDR of the VPC."
  value       = aws_vpc.this.cidr_block
}

output "private_subnet_ids" {
  description = "Private subnet IDs keyed by the caller's stable private_subnets keys."
  value       = { for key, subnet in aws_subnet.private : key => subnet.id }
}

output "public_subnet_ids" {
  description = "Public subnet IDs keyed by stable public_subnets keys, or an empty map."
  value       = { for key, subnet in aws_subnet.public : key => subnet.id }
}

output "private_route_table_id" {
  description = "Legacy shared no-internet table ID; null in opted-in per_az (candidate V1-C01 requires independent acceptance before merge)."
  value       = local.per_az ? null : aws_route_table.private[0].id
}

output "public_route_table_id" {
  description = "ID of the public route table, or null when public_subnets is empty."
  value       = try(aws_route_table.public[0].id, null)
}

output "internet_gateway_id" {
  description = "ID of the Internet Gateway, or null when public_subnets is empty."
  value       = try(aws_internet_gateway.this[0].id, null)
}

output "subnet_azs" {
  description = "Actual private/public subnet AZs keyed like subnet ID outputs."
  value = {
    private = tomap({ for key, subnet in aws_subnet.private : key => subnet.availability_zone })
    public  = tomap({ for key, subnet in aws_subnet.public : key => subnet.availability_zone })
  }
}
output "private_route_table_ids_by_az" {
  description = "Active private table per AZ; legacy mode repeats the shared ID."
  value       = tomap({ for az in local.private_azs : az => local.per_az ? aws_route_table.private_by_az[az].id : aws_route_table.private[0].id })
}
output "private_route_table_ids_by_subnet" {
  description = "Actual selected table per stable private subnet key."
  value       = tomap({ for key, association in aws_route_table_association.private : key => association.route_table_id })
}
output "nat_gateway_ids_by_az" {
  description = "Actual zonal NAT IDs; empty when disabled."
  value       = tomap({ for az, nat in aws_nat_gateway.this : az => nat.id })
}
output "nat_eips_by_az" {
  description = "Actual allocation IDs/public IPs, not secrets or an automatic publication."
  value       = tomap({ for az, eip in aws_eip.nat : az => { allocation_id = eip.id, public_ip = eip.public_ip } })
}
output "endpoint_ids" {
  description = "Actual enabled gateway and interface endpoint IDs keyed by service."
  value = {
    gateway   = tomap({ for service, endpoint in aws_vpc_endpoint.gateway : service => endpoint.id })
    interface = tomap({ for service, endpoint in aws_vpc_endpoint.interface : service => endpoint.id })
  }
}
output "routing_mode" {
  description = "Explicit selected routing layout."
  value       = var.private_routing.mode
}
output "interface_version" {
  description = "Candidate extension interface version; V1-C01 still requires review acceptance before merge."
  value       = 1
}

output "subnet_az_ids" {
  description = "Provider-observed Availability Zone IDs keyed by existing subnet identities."
  value = {
    private = tomap({ for key, subnet in aws_subnet.private : key => subnet.availability_zone_id })
    public  = tomap({ for key, subnet in aws_subnet.public : key => subnet.availability_zone_id })
  }
}

output "endpoint_connection_candidate" {
  description = "Unpublished connection candidate. Inline ownership covers selected private AZ tables and the optional warehouse table. The digest covers submitted JSON only."
  value = {
    interface_version = 1
    vpc_id            = aws_vpc.this.id
    gateway = {
      for service, endpoint in aws_vpc_endpoint.gateway : service => {
        endpoint_id    = endpoint.id
        service_name   = endpoint.service_name
        endpoint_type  = endpoint.vpc_endpoint_type
        state          = endpoint.state
        prefix_list_id = endpoint.prefix_list_id
        configured_private_route_table_ids_by_az = {
          for az in var.gateway_endpoints[service].private_route_table_azs : az => aws_route_table.private_by_az[az].id
        }
        configured_warehouse_route_table_id = var.warehouse_s3_route_table_id
        configured_route_table_ids = sort(tolist(toset(concat(
          [for az in var.gateway_endpoints[service].private_route_table_azs : aws_route_table.private_by_az[az].id],
          var.warehouse_s3_route_table_id == null ? [] : [var.warehouse_s3_route_table_id]
        ))))
        observed_route_table_ids     = sort(tolist(endpoint.route_table_ids))
        policy_mode                  = var.gateway_endpoints[service].structured_policy == null ? "legacy" : "structured"
        configured_policy_sha256     = sha256(local.s3_gateway_policy_json[service])
        ecr_layer_download_requested = var.gateway_endpoints[service].structured_policy == null ? false : var.gateway_endpoints[service].structured_policy.ecr_layer_download
        binding_ids                  = var.gateway_endpoints[service].structured_policy == null ? [] : sort(keys(var.gateway_endpoints[service].structured_policy.bindings))
      }
    }
    interface = {
      for service, endpoint in aws_vpc_endpoint.interface : service => {
        endpoint_id         = endpoint.id
        service_name        = endpoint.service_name
        endpoint_type       = endpoint.vpc_endpoint_type
        state               = endpoint.state
        private_dns_enabled = endpoint.private_dns_enabled
        subnet_ids          = sort(tolist(endpoint.subnet_ids))
        security_group_ids  = sort(tolist(endpoint.security_group_ids))

        policy_mode                           = contains(keys(local.interface_policy_json), service) ? "scoped" : "service_default"
        configured_policy_sha256              = contains(keys(local.interface_policy_json), service) ? sha256(local.interface_policy_json[service]) : null
        binding_ids                           = contains(keys(local.interface_policy_bindings), service) ? sort(keys(local.interface_policy_bindings[service])) : []
        ingress_mode                          = var.interface_endpoints.ingress_mode
        configured_source_private_subnet_keys = sort(tolist(var.interface_endpoints.source_private_subnet_keys))
        configured_source_cidrs               = var.interface_endpoints.ingress_mode == "legacy" ? [var.vpc_cidr] : sort(values(local.interface_source_cidrs))
        network_interface_ids                 = sort(tolist(endpoint.network_interface_ids))
        subnet_az_ids = {
          for key in var.interface_endpoints.subnet_keys : key => aws_subnet.private[key].availability_zone_id
        }
      }
    }
    activation_permitted = false
  }
}

output "subnet_identity_candidate" {
  description = "Unpublished subnet identity candidate; no live free IP or reachability proof."
  value = {
    interface_version = 1
    vpc_id            = aws_vpc.this.id
    private = {
      for key, subnet in aws_subnet.private : key => {
        tier                 = "private"
        subnet_id            = subnet.id
        vpc_id               = subnet.vpc_id
        cidr_block           = subnet.cidr_block
        availability_zone    = subnet.availability_zone
        availability_zone_id = subnet.availability_zone_id
        route_table_id       = aws_route_table_association.private[key].route_table_id
      }
    }
    public = {
      for key, subnet in aws_subnet.public : key => {
        tier                 = "public"
        subnet_id            = subnet.id
        vpc_id               = subnet.vpc_id
        cidr_block           = subnet.cidr_block
        availability_zone    = subnet.availability_zone
        availability_zone_id = subnet.availability_zone_id
        route_table_id       = aws_route_table_association.public[key].route_table_id
      }
    }
    firewall = {
      for key, subnet in aws_subnet.firewall : key => {
        tier                 = "firewall"
        subnet_id            = subnet.id
        vpc_id               = subnet.vpc_id
        cidr_block           = subnet.cidr_block
        availability_zone    = subnet.availability_zone
        availability_zone_id = subnet.availability_zone_id
        route_table_id       = aws_route_table_association.firewall[key].route_table_id
      }
    }
    activation_permitted = false
  }
}
