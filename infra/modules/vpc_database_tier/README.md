# vpc_database_tier (pre-implementation asset)

Dedicated private database subnets in the existing VPC (Architecture 01 "Private DB
A / B"). Called by the Core network root (input `database_tier`, null by
default; `network/data-tier.tf`), which owns every route table. Local-branch asset:
offline mock tests only.

| Resource | Name |
| --- | --- |
| `aws_subnet.this[<key>]` | `<prefix>-<az letter>-subnet-<key>` |
| `aws_route_table.this` | `<prefix>-rtb-<purpose>` (`database` default, `warehouse` for Redshift) |
| `aws_route_table_association.this[<key>]` | |
| `aws_vpc_endpoint_route_table_association.this[<vpce>]` | |

## Effective configuration

| Setting | Value | Category | Reason |
| --- | --- | --- | --- |
| Subnets | two or more AZs | Required input, validated | RDS / Aurora DB subnet group requirement; Multi-AZ failover |
| CIDRs | canonical, inside `vpc_cidr`, distinct | Required input, validated | Real CIDRs stay in untracked `local.auto.tfvars` |
| Routes | none (implicit local route only) | Module Fixed | No IGW, NAT or firewall egress from the database tier |
| Gateway endpoint routes | `gateway_endpoint_ids`, default none | Module Default | Generic standalone associations only for endpoints without inline ownership. DEV warehouse S3 is managed by the VPC gateway inline. |
| CIDR overlap | `reserved_cidrs`, default none | Module Default, validated | Pass 10: the root passes the VPC's other subnet CIDRs (and the database tier for the warehouse tier); any IPv4 overlap is refused |
| `purpose` | `database` | Module Default | Name token of the route table; `warehouse` for the Redshift tier |
| Public IP mapping | off | Module Fixed | |
| Network ACL | default | Module Fixed | Security groups (`database_access`) restrict the port; a stateless NACL needs real traffic review (production check) |

Cost: subnets and route tables have no charge.

## Gateway association ownership (08A-3)

The generic `aws_vpc_endpoint_route_table_association.this` remains available
to callers whose endpoints have no inline association owner. Never combine
standalone associations with inline route_table_ids on the same endpoint,
even for different tables. The DEV network root leaves gateway_endpoint_ids
empty for both isolated tiers (database default and explicit warehouse empty
set). Only when both warehouse and S3 are selected does the VPC gateway
include the warehouse route table inline. Neither tier has a default route.
Existing standalone State may cause a real detachment during transfer.
Migration remains unresolved pending inventory, Owner approval and rollback
evidence. Other callers are unchanged.

## Isolated tier planning (08A-4)

Pairwise CIDR checks reject duplicates and nesting within each database
or warehouse tier regardless of order or AZ. For example, 10.40.20.0/24
contains 10.40.20.128/25 and cannot coexist with it. Adjacent 10.40.20.0/25
and 10.40.20.128/25 remain subject to the other checks. VPC containment,
cross-tier reserved_cidrs, the two-AZ minimum and generic standalone gateway
association contract remain unchanged.

The root combines configured CIDRs and same-root VPC input with subnet,
AZ and table identities. Services still need supported AZ and measured free
IPv4 evidence for database failover and maintenance or warehouse RPU sizing
and scaling. Enhanced VPC routing requires three supported warehouse AZs
at minimum. No third AZ is allocated here. Previous tests are historical.
