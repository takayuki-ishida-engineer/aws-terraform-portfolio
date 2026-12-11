# Pre-implementation (local branch asset): dedicated private DB subnets.
# Architecture 01 "Private DB A / B": a DB subnet group across AZs with no internet
# default route. The module-owned database route table has no managed routes; AWS
# supplies only the implicit local route. Database security groups and the DB
# subnet group belong to infra/modules/database_access, not to the VPC module.

variable "database_subnets" {
  description = "Optional dedicated database subnets keyed by stable identity (for example db1, db2). Empty (default) creates nothing. When set, at least two AZs are required for an RDS / Aurora DB subnet group, and the subnets share one route table without any internet or NAT route."
  type = map(object({
    cidr_block        = string
    availability_zone = string
  }))
  default  = {}
  nullable = false

  validation {
    condition = alltrue([for key, subnet in var.database_subnets : trimspace(key) != "" && try(
      cidrnetmask(subnet.cidr_block) != "" &&
      tonumber(split("/", subnet.cidr_block)[1]) >= 16 &&
      tonumber(split("/", subnet.cidr_block)[1]) <= 28 &&
      cidrhost(subnet.cidr_block, 0) == split("/", subnet.cidr_block)[0],
    false) && can(regex("^[a-z]{2}(-[a-z0-9]+)+-[0-9]+[a-z]$", subnet.availability_zone))])
    error_message = "Every database subnet needs a nonblank key, a canonical IPv4 /16-/28 CIDR and an Availability Zone name."
  }

  validation {
    condition     = length(var.database_subnets) == 0 || length(distinct([for subnet in values(var.database_subnets) : subnet.availability_zone])) >= 2
    error_message = "Database subnets must span at least two Availability Zones (DB subnet group requirement)."
  }

  validation {
    condition     = length(setintersection(toset(keys(var.database_subnets)), setunion(toset(keys(var.private_subnets)), toset(keys(var.public_subnets))))) == 0
    error_message = "Database subnet keys must differ from private and public subnet keys, because the key is the Name purpose."
  }
}

resource "aws_subnet" "database" {
  for_each = var.database_subnets

  vpc_id                          = aws_vpc.this.id
  cidr_block                      = each.value.cidr_block
  availability_zone               = each.value.availability_zone
  map_public_ip_on_launch         = false
  assign_ipv6_address_on_creation = false
  tags                            = merge(var.tags, { Name = "${var.name_prefix}-${local.az_letter[each.value.availability_zone]}-subnet-${each.key}", service = "subnet" })
}

# No routes beyond the implicit local route: no IGW, NAT or firewall default route.
resource "aws_route_table" "database" {
  count = length(var.database_subnets) > 0 ? 1 : 0

  vpc_id = aws_vpc.this.id
  route  = []
  tags   = merge(var.tags, { Name = "${var.name_prefix}-rtb-database", service = "rtb" })
}

resource "aws_route_table_association" "database" {
  for_each = var.database_subnets

  subnet_id      = aws_subnet.database[each.key].id
  route_table_id = aws_route_table.database[0].id
}

output "database_subnet_ids" {
  description = "Dedicated database subnet IDs by key (empty when database_subnets is empty)."
  value       = { for key, subnet in aws_subnet.database : key => subnet.id }
}

output "database_subnet_azs" {
  description = "Availability Zone of each dedicated database subnet."
  value       = { for key, subnet in aws_subnet.database : key => subnet.availability_zone }
}

output "database_route_table_id" {
  description = "Route table of the database subnets (no internet route), or null."
  value       = try(aws_route_table.database[0].id, null)
}
