# Pre-implementation (local branch asset): protected egress through AWS Network
# Firewall (Architecture 01 "Protected: app -> firewall -> same-AZ NAT", "Dedicated
# inspection subnet", "Symmetric; no protected bypass", "NAT B required if same-AZ").
#
# Distributed inspection pattern per AZ (AWS Network Firewall deployment model
# "NAT gateway behind the firewall"):
#   protected private table : 0.0.0.0/0 -> firewall endpoint in the same AZ
#   firewall subnet table   : 0.0.0.0/0 -> NAT gateway in the same AZ
#   public table            : <protected private subnet CIDR> -> firewall endpoint in
#                             that subnet's AZ (return path, keeps flows symmetric)
#
# Two phases because the firewall belongs to the network-protection root:
#   1. Requested AZs lose their direct NAT defaults even before endpoints exist.
#   2. Only endpoint-bound AZs receive inspection defaults and symmetric returns.
# Withdrawal leaves the requested AZ without an internet default.
# Omitting inspection (default null) keeps every existing address and route.

variable "inspection" {
  description = "Optional Network Firewall inspection tier: one firewall subnet per AZ, the private AZs whose egress is protected, and (phase 2) the firewall endpoint ID per protected AZ."
  type = object({
    firewall_subnets = map(object({
      cidr_block        = string
      availability_zone = string
    }))
    protected_private_azs       = set(string)
    firewall_endpoint_ids_by_az = optional(map(string), {})
  })
  default = null

  validation {
    condition = var.inspection == null || try(
      length(var.inspection.firewall_subnets) > 0 &&
      alltrue([for key, subnet in var.inspection.firewall_subnets : trimspace(key) != "" &&
        cidrnetmask(subnet.cidr_block) != "" && tonumber(split("/", subnet.cidr_block)[1]) >= 16 && tonumber(split("/", subnet.cidr_block)[1]) <= 28 &&
      cidrhost(subnet.cidr_block, 0) == split("/", subnet.cidr_block)[0] && can(regex("^[a-z]{2}(-[a-z0-9]+)+-[0-9]+[a-z]$", subnet.availability_zone))]) &&
      length(distinct([for subnet in values(var.inspection.firewall_subnets) : subnet.availability_zone])) == length(var.inspection.firewall_subnets),
    false)
    error_message = "inspection.firewall_subnets needs nonblank keys, canonical IPv4 /16-/28 CIDRs and exactly one subnet per Availability Zone."
  }

  validation {
    condition = var.inspection == null || try(
      length(var.inspection.protected_private_azs) > 0 &&
      length(setsubtract(var.inspection.protected_private_azs, toset([for subnet in values(var.inspection.firewall_subnets) : subnet.availability_zone]))) == 0 &&
      length(setsubtract(var.inspection.protected_private_azs, toset([for subnet in values(var.private_subnets) : subnet.availability_zone]))) == 0,
    false)
    error_message = "Every protected private AZ must have private subnets and a firewall subnet in the same AZ."
  }

  validation {
    # Same-AZ NAT is mandatory for a protected AZ: no cross-AZ inspection or egress.
    condition = var.inspection == null || try(alltrue([for az in var.inspection.protected_private_azs :
      var.private_routing.mode == "per_az" && var.private_routing.nat.nat_az_by_private_az[az] == az &&
      contains(keys(var.private_routing.nat.public_subnet_key_by_nat_az), az)
    ]), false)
    error_message = "Each protected AZ needs per_az routing and its own NAT gateway in the same AZ (NAT B required for protected egress in B)."
  }

  validation {
    condition = var.inspection == null || try(
      length(setsubtract(toset(keys(var.inspection.firewall_endpoint_ids_by_az)), var.inspection.protected_private_azs)) == 0 &&
      alltrue([for id in values(var.inspection.firewall_endpoint_ids_by_az) : can(regex("^vpce-([0-9a-f]{8}|[0-9a-f]{17})$", id))]),
    false)
    error_message = "firewall_endpoint_ids_by_az keys must be protected AZs and values Network Firewall endpoint IDs (vpce-...)."
  }

  validation {
    condition     = var.inspection == null || try(length(setintersection(toset(keys(var.inspection.firewall_subnets)), setunion(toset(keys(var.private_subnets)), toset(keys(var.public_subnets))))) == 0, false)
    error_message = "Firewall subnet keys must differ from private and public subnet keys."
  }

  validation {
    condition = var.inspection == null ? true : try(
      length(distinct(values(var.inspection.firewall_endpoint_ids_by_az))) == length(var.inspection.firewall_endpoint_ids_by_az), false
    )
    error_message = "Each bound inspection AZ requires a distinct firewall endpoint ID."
  }
}

locals {
  inspection_protected_azs = var.inspection == null ? toset([]) : var.inspection.protected_private_azs
  inspection_pending_azs   = setsubtract(local.inspection_protected_azs, toset(keys(local.inspection_active)))
  firewall_subnets   = var.inspection == null ? {} : var.inspection.firewall_subnets
  firewall_azs       = toset([for subnet in values(local.firewall_subnets) : subnet.availability_zone])
  firewall_key_by_az = { for key, subnet in local.firewall_subnets : subnet.availability_zone => key }
  # Phase 2 only: protected AZs whose firewall endpoint is known.
  inspection_active = var.inspection == null ? {} : { for az, id in var.inspection.firewall_endpoint_ids_by_az : az => id if contains(var.inspection.protected_private_azs, az) }
  # Return routes for every private subnet in an active protected AZ.
  inspection_return = { for key, subnet in var.private_subnets : key => { cidr = subnet.cidr_block, endpoint = local.inspection_active[subnet.availability_zone] } if contains(keys(local.inspection_active), subnet.availability_zone) }
}

resource "aws_subnet" "firewall" {
  for_each = local.firewall_subnets

  vpc_id                          = aws_vpc.this.id
  cidr_block                      = each.value.cidr_block
  availability_zone               = each.value.availability_zone
  map_public_ip_on_launch         = false
  assign_ipv6_address_on_creation = false
  tags                            = merge(var.tags, { Name = "${var.name_prefix}-${local.az_letter[each.value.availability_zone]}-subnet-${each.key}", service = "subnet" })
}

resource "aws_route_table" "firewall_by_az" {
  for_each = local.firewall_azs

  vpc_id = aws_vpc.this.id
  tags   = merge(var.tags, { Name = "${var.name_prefix}-${substr(each.key, length(each.key) - 1, 1)}-rtb-firewall", service = "rtb" })
}

resource "aws_route_table_association" "firewall" {
  for_each = local.firewall_subnets

  subnet_id      = aws_subnet.firewall[each.key].id
  route_table_id = aws_route_table.firewall_by_az[each.value.availability_zone].id
}

# Inspected traffic leaves through the NAT gateway of the same AZ.
resource "aws_route" "firewall_nat" {
  for_each = { for az in local.firewall_azs : az => az if contains(keys(local.nat_public_subnets), az) }

  route_table_id         = aws_route_table.firewall_by_az[each.key].id
  destination_cidr_block = "0.0.0.0/0"
  nat_gateway_id         = aws_nat_gateway.this[each.key].id
}

# Protected private default route: only endpoint-bound AZs receive a default.
resource "aws_route" "private_firewall" {
  for_each = local.inspection_active

  route_table_id         = aws_route_table.private_by_az[each.key].id
  destination_cidr_block = "0.0.0.0/0"
  vpc_endpoint_id        = each.value
}

# Symmetric return: NAT replies to a protected subnet go back through the firewall
# endpoint of that subnet's AZ.
resource "aws_route" "public_return" {
  for_each = local.inspection_return

  route_table_id         = aws_route_table.public[0].id
  destination_cidr_block = each.value.cidr
  vpc_endpoint_id        = each.value.endpoint
}

output "firewall_subnet_ids_by_az" {
  description = "Firewall (inspection) subnet ID per AZ, for the network_firewall subnet mapping."
  value       = { for az, key in local.firewall_key_by_az : az => aws_subnet.firewall[key].id }
}

output "inspection_active_azs" {
  description = "Protected AZs whose private default route points at the firewall endpoint."
  value       = sort(keys(local.inspection_active))
}

output "inspection_routing_candidate" {
  description = "Configured inspection topology and route intent; not live firewall or route readiness."
  value = {
    vpc_id                    = aws_vpc.this.id
    protected_private_azs     = sort(tolist(local.inspection_protected_azs))
    endpoint_bound_azs        = sort(keys(local.inspection_active))
    pending_azs               = sort(tolist(local.inspection_pending_azs))
    endpoint_ids_by_az        = local.inspection_active
    firewall_subnet_ids_by_az = { for az, key in local.firewall_key_by_az : az => aws_subnet.firewall[key].id }
    protected_private_subnets = {
      for key, subnet in var.private_subnets : key => {
        subnet_id = aws_subnet.private[key].id
        cidr_block = subnet.cidr_block
        availability_zone = subnet.availability_zone
      } if contains(local.inspection_protected_azs, subnet.availability_zone)
    }
    direct_nat_azs = sort(keys(local.nat_routes))
    status = var.inspection == null ? "NOT_SELECTED" : length(local.inspection_pending_azs) > 0 ? "BLOCKED_ENDPOINT_PENDING" : "ENDPOINT_BOUND_CANDIDATE"
    activation_permitted = false
  }
}
