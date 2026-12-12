# Pre-implementation (local branch asset): dedicated private database subnets.
#
# Architecture 01 "Private DB A / B": a database tier across AZs with no internet
# default route. Created beside the Core vpc module, in the existing VPC, so the
# Core module's addresses, outputs and closure-pinned checker stay unchanged.
# The route table has no managed routes; AWS supplies only the implicit local route,
# so the tier has no IGW, NAT or firewall egress. Database security groups and the DB
# subnet group belong to infra/modules/database_access.
#
# Not included, by design: a network ACL. Security groups already restrict the
# database port to approved sources (database_access); a stateless NACL would need
# per-engine and replication-path review against real traffic and is left as a
# production check.

locals {
  az_letter = { for subnet in values(var.database_subnets) : subnet.availability_zone => substr(subnet.availability_zone, length(subnet.availability_zone) - 1, 1) }
}

resource "aws_subnet" "this" {
  for_each = var.database_subnets

  vpc_id                          = var.vpc_id
  cidr_block                      = each.value.cidr_block
  availability_zone               = each.value.availability_zone
  map_public_ip_on_launch         = false
  assign_ipv6_address_on_creation = false
  tags                            = merge(var.tags, { Name = "${var.name_prefix}-${local.az_letter[each.value.availability_zone]}-subnet-${each.key}", service = "subnet" })
}

resource "aws_route_table" "this" {
  vpc_id = var.vpc_id
  route  = []
  tags   = merge(var.tags, { Name = "${var.name_prefix}-rtb-${var.purpose}", service = "rtb" })
}

# Pass 10: S3 gateway endpoint routes (prefix-list targets only, never 0.0.0.0/0).
resource "aws_vpc_endpoint_route_table_association" "this" {
  for_each = var.gateway_endpoint_ids

  vpc_endpoint_id = each.value
  route_table_id  = aws_route_table.this.id
}

resource "aws_route_table_association" "this" {
  for_each = var.database_subnets

  subnet_id      = aws_subnet.this[each.key].id
  route_table_id = aws_route_table.this.id
}
