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
| Gateway endpoint routes | `gateway_endpoint_ids`, default none | Module Default | Pass 10: the warehouse tier gets the S3 gateway endpoint route for Redshift enhanced VPC routing; prefix-list routes only, still no default route |
| CIDR overlap | `reserved_cidrs`, default none | Module Default, validated | Pass 10: the root passes the VPC's other subnet CIDRs (and the database tier for the warehouse tier); any IPv4 overlap is refused |
| `purpose` | `database` | Module Default | Name token of the route table; `warehouse` for the Redshift tier |
| Public IP mapping | off | Module Fixed | |
| Network ACL | default | Module Fixed | Security groups (`database_access`) restrict the port; a stateless NACL needs real traffic review (production check) |

Cost: subnets and route tables have no charge.
