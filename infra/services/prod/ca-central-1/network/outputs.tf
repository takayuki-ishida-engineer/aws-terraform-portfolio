output "network" {
  description = "Candidate minimal network interface; not automatically published and not proof of actual account authorization. No state/secret exposure."
  value       = local.network_v1
}

locals {
  network_v1 = {
    interface_version                 = module.network.interface_version
    scope                             = { environment = local.environment, region = local.region, partition = "aws", account_id = var.aws_account_id }
    vpc_id                            = module.network.vpc_id
    vpc_cidr                          = module.network.vpc_cidr
    private_subnet_ids                = module.network.private_subnet_ids
    public_subnet_ids                 = module.network.public_subnet_ids
    subnet_azs                        = module.network.subnet_azs
    private_route_table_id            = module.network.private_route_table_id
    private_route_table_ids_by_az     = module.network.private_route_table_ids_by_az
    private_route_table_ids_by_subnet = module.network.private_route_table_ids_by_subnet
    public_route_table_id             = module.network.public_route_table_id
    internet_gateway_id               = module.network.internet_gateway_id
    nat_gateway_ids_by_az             = module.network.nat_gateway_ids_by_az
    nat_eips_by_az                    = module.network.nat_eips_by_az
    endpoint_ids                      = module.network.endpoint_ids
    routing_mode                      = module.network.routing_mode
  }
}

output "network_v2" {
  description = "Additive projection from the same VPC resources. Availability Zone IDs come from the provider."
  value = merge(local.network_v1, {
    interface_version = 2
    scope             = module.context.scope
    subnet_az_ids     = module.network.subnet_az_ids
  })
}

output "network_endpoint_connection_candidate" {
  description = "Scoped endpoint candidate only. No publication, reachability assertion or activation approval."
  value = {
    scope                = module.context.scope
    connection           = module.network.endpoint_connection_candidate
    activation_permitted = false
  }
}

locals {
  # Preserve the entire caller key, including any embedded slashes.
  subnet_capacity_config = merge(
    {
      for key, subnet in var.private_subnets : "private/${key}" => {
        tier                         = "private"
        subnet_key                   = key
        configured_cidr_block        = subnet.cidr_block
        configured_availability_zone = subnet.availability_zone
      }
    },
    {
      for key, subnet in var.public_subnets : "public/${key}" => {
        tier                         = "public"
        subnet_key                   = key
        configured_cidr_block        = subnet.cidr_block
        configured_availability_zone = subnet.availability_zone
      }
    },
    {
      for key, subnet in(var.inspection == null ? {} : var.inspection.firewall_subnets) : "firewall/${key}" => {
        tier                         = "firewall"
        subnet_key                   = key
        configured_cidr_block        = subnet.cidr_block
        configured_availability_zone = subnet.availability_zone
      }
    },
    {
      for key, subnet in(var.database_tier == null ? {} : var.database_tier) : "database/${key}" => {
        tier                         = "database"
        subnet_key                   = key
        configured_cidr_block        = subnet.cidr_block
        configured_availability_zone = subnet.availability_zone
      }
    },
    {
      for key, subnet in(var.warehouse_tier == null ? {} : var.warehouse_tier) : "warehouse/${key}" => {
        tier                         = "warehouse"
        subnet_key                   = key
        configured_cidr_block        = subnet.cidr_block
        configured_availability_zone = subnet.availability_zone
      }
    },
  )

  # This calculation depends only on configuration, never on provider IDs.
  subnet_capacity_baseline = {
    for key, config in local.subnet_capacity_config : key => {
      configured_cidr_block        = config.configured_cidr_block
      configured_availability_zone = config.configured_availability_zone
      total_ipv4                   = pow(2, 32 - tonumber(split("/", config.configured_cidr_block)[1]))
      aws_reserved_ipv4            = 5
      configured_interface_endpoint_ipv4 = config.tier == "private" && var.interface_endpoints != null ? (
        contains(var.interface_endpoints.subnet_keys, config.subnet_key) ? length(var.interface_endpoints.services) : 0
      ) : 0
      configured_nat_primary_ipv4 = config.tier == "public" ? length([
        for az, subnet_key in var.nat.public_subnet_key_by_nat_az : az if subnet_key == config.subnet_key
      ]) : 0
      planned_firewall_endpoint_ipv4 = config.tier == "firewall" ? 1 : 0
    }
  }

  subnet_capacity_budgets = {
    for key in keys(local.subnet_capacity_config) : key => (
      var.subnet_capacity_plan == null ? null : lookup(var.subnet_capacity_plan, key, null)
    )
  }

  subnet_capacity_limits = {
    for key, base in local.subnet_capacity_baseline : key => merge(base, {
      usable_ipv4_ceiling = base.total_ipv4 - base.aws_reserved_ipv4
      network_baseline_ipv4 = sum([
        base.configured_interface_endpoint_ipv4,
        base.configured_nat_primary_ipv4,
        base.planned_firewall_endpoint_ipv4
      ])
      planned_non_network_peak_ipv4 = local.subnet_capacity_budgets[key] == null ? null : local.subnet_capacity_budgets[key].planned_non_network_peak_ipv4
      required_free_ipv4            = local.subnet_capacity_budgets[key] == null ? null : local.subnet_capacity_budgets[key].required_free_ipv4
    })
  }

  subnet_capacity_remaining = {
    for key, limits in local.subnet_capacity_limits : key => (
      limits.planned_non_network_peak_ipv4 == null ? null :
      limits.usable_ipv4_ceiling - limits.network_baseline_ipv4 - limits.planned_non_network_peak_ipv4
    )
  }

  subnet_capacity_calculated = {
    for key, limits in local.subnet_capacity_limits : key => merge(limits, {
      planned_remaining_ipv4 = local.subnet_capacity_remaining[key]
      planning_status = (
        limits.network_baseline_ipv4 > limits.usable_ipv4_ceiling ? "insufficient" :
        var.subnet_capacity_plan == null ? "unassessed" :
        local.subnet_capacity_remaining[key] == null || limits.required_free_ipv4 == null ? "missing_budget" :
        local.subnet_capacity_remaining[key] < limits.required_free_ipv4 || local.subnet_capacity_remaining[key] < 0 ? "insufficient" :
        "within_static_ceiling"
      )
    })
  }

  subnet_capacity_identity = merge(
    {
      for key, subnet in module.network.subnet_identity_candidate.private : "private/${key}" => merge(subnet, {
        subnet_key    = key
        cidr_source   = "resource_attribute"
        vpc_id_source = "resource_attribute"
      })
    },
    {
      for key, subnet in module.network.subnet_identity_candidate.public : "public/${key}" => merge(subnet, {
        subnet_key    = key
        cidr_source   = "resource_attribute"
        vpc_id_source = "resource_attribute"
      })
    },
    {
      for key, subnet in module.network.subnet_identity_candidate.firewall : "firewall/${key}" => merge(subnet, {
        subnet_key    = key
        cidr_source   = "resource_attribute"
        vpc_id_source = "resource_attribute"
      })
    },
    {
      for key, subnet in(var.database_tier == null ? {} : var.database_tier) : "database/${key}" => {
        tier                 = "database"
        subnet_key           = key
        subnet_id            = module.vpc_database_tier["this"].database_subnet_ids[key]
        vpc_id               = module.network.vpc_id
        cidr_block           = subnet.cidr_block
        cidr_source          = "configured"
        vpc_id_source        = "configured_same_root"
        availability_zone    = module.vpc_database_tier["this"].database_subnet_azs[key]
        availability_zone_id = module.vpc_database_tier["this"].database_subnet_az_ids[key]
        route_table_id       = module.vpc_database_tier["this"].route_table_id
      }
    },
    {
      for key, subnet in(var.warehouse_tier == null ? {} : var.warehouse_tier) : "warehouse/${key}" => {
        tier                 = "warehouse"
        subnet_key           = key
        subnet_id            = module.vpc_warehouse_tier["this"].database_subnet_ids[key]
        vpc_id               = module.network.vpc_id
        cidr_block           = subnet.cidr_block
        cidr_source          = "configured"
        vpc_id_source        = "configured_same_root"
        availability_zone    = module.vpc_warehouse_tier["this"].database_subnet_azs[key]
        availability_zone_id = module.vpc_warehouse_tier["this"].database_subnet_az_ids[key]
        route_table_id       = module.vpc_warehouse_tier["this"].route_table_id
      }
    },
  )
}

output "network_subnet_capacity_candidate" {
  description = "Unpublished five-tier subnet identities and static IPv4 budgets. Live capacity and placement require independent evidence."
  value = {
    interface_version      = 1
    scope                  = module.context.scope
    vpc_id                 = module.network.vpc_id
    vpc_cidr               = module.network.vpc_cidr
    active_workload_az     = var.active_workload_az
    routing_mode           = module.network.routing_mode
    nat_az_by_private_az   = var.nat.nat_az_by_private_az
    protected_private_azs  = var.inspection == null ? [] : sort(tolist(var.inspection.protected_private_azs))
    capacity_plan_supplied = var.subnet_capacity_plan != null
    subnets = {
      for key, record in local.subnet_capacity_identity : key => merge(
        record, local.subnet_capacity_calculated[key], { observed_available_ipv4 = null }
      )
    }
    activation_permitted = false
  }

  precondition {
    condition     = var.subnet_capacity_plan == null ? true : toset(keys(var.subnet_capacity_plan)) == toset(keys(local.subnet_capacity_config))
    error_message = "A supplied capacity plan must cover every configured tier/key exactly once with no extra keys."
  }

  precondition {
    condition = alltrue([
      for record in local.subnet_capacity_calculated :
      record.network_baseline_ipv4 <= record.usable_ipv4_ceiling &&
      (var.subnet_capacity_plan == null || record.planning_status == "within_static_ceiling")
    ])
    error_message = "Each subnet must fit its network baseline and, when a plan is supplied, its explicit peak and free IPv4 reserve within the usable ceiling."
  }

  precondition {
    condition = try(
      toset(keys(local.subnet_capacity_identity)) == toset(keys(local.subnet_capacity_config)) &&
      length(distinct([for record in local.subnet_capacity_identity : record.subnet_id])) == length(local.subnet_capacity_identity) &&
      alltrue([for key, record in local.subnet_capacity_identity :
        record.tier == local.subnet_capacity_config[key].tier &&
        record.subnet_key == local.subnet_capacity_config[key].subnet_key &&
        record.cidr_block == local.subnet_capacity_config[key].configured_cidr_block &&
        record.availability_zone == local.subnet_capacity_config[key].configured_availability_zone &&
        record.vpc_id == module.network.vpc_id &&
        can(regex("^subnet-([0-9a-f]{8}|[0-9a-f]{17})$", record.subnet_id)) &&
        can(regex("^rtb-([0-9a-f]{8}|[0-9a-f]{17})$", record.route_table_id)) &&
        can(regex("^[a-z]{3,5}[0-9]+-az[1-9][0-9]*$", record.availability_zone_id)) &&
        alltrue([for other in local.subnet_capacity_identity :
          (record.availability_zone == other.availability_zone) == (record.availability_zone_id == other.availability_zone_id)
        ])
      ]), false
    )
    error_message = "Subnet identities must match the configured tiers, keys, CIDRs, AZs and VPC, with unique subnet IDs, valid route table IDs and a one-to-one AZ name to AZ ID mapping."
  }
}

locals {
  prod_octets = {
    private  = [1, 2], public = [10, 11], firewall = [40, 41],
    database = [20, 21], warehouse = [30, 31, 32]
  }
  prod_budget = {
    private  = [160, 48], public = [16, 32], firewall = [0, 32],
    database = [32, 64], warehouse = [64, 128]
  }
  prod_tiers = {
    for tier, octets in local.prod_octets :
    tier => [for k in sort(keys(local.subnet_capacity_config)) : k
    if local.subnet_capacity_config[k].tier == tier]
  }
}

output "prod_link_placement_candidate" {
  value = {
    scope                = module.context.scope
    status               = "BLOCKED"
    activation_permitted = false
    subnets = try({ for key in local.prod_tiers.private :
      local.subnet_capacity_identity[key].availability_zone_id =>
    local.subnet_capacity_identity[key].subnet_id }, {})
  }
  precondition {
    condition = try(
      var.vpc_cidr == "10.40.0.0/16" &&
      local.subnet_capacity_identity["private/private1"].availability_zone == var.active_workload_az &&
      alltrue([for tier, ks in local.prod_tiers :
        length(ks) == length(local.prod_octets[tier]) &&
        length(distinct([for k in ks : local.subnet_capacity_identity[k].availability_zone_id])) == length(ks) &&
        alltrue([for i, k in ks :
          local.subnet_capacity_config[k].configured_cidr_block == cidrsubnet(var.vpc_cidr, 8, local.prod_octets[tier][i]) &&
          (i >= 2 || local.subnet_capacity_identity[k].availability_zone_id == format("cac1-az%d", i + 1)) &&
          var.subnet_capacity_plan[k].planned_non_network_peak_ipv4 == local.prod_budget[tier][0] &&
          var.subnet_capacity_plan[k].required_free_ipv4 >= local.prod_budget[tier][1]
        ])
    ]), false)
    error_message = "PROD placement or capacity budget differs from the reviewed layout."
  }
}
