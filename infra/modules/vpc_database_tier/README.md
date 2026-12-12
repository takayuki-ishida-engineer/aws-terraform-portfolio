# vpc_database_tier (pre-implementation asset)

Dedicated private database subnets in the existing VPC (Architecture 01 "Private DB
A / B"). Called by the database Closed Draft root (input `database_tier`, null by
default). The Core `vpc` module and network root are unchanged. Local-branch asset:
offline mock tests only.

| Resource | Name |
| --- | --- |
| `aws_subnet.this[<key>]` | `<prefix>-<az letter>-subnet-<key>` |
| `aws_route_table.this` | `<prefix>-rtb-database` |
| `aws_route_table_association.this[<key>]` | |

## Effective configuration

| Setting | Value | Category | Reason |
| --- | --- | --- | --- |
| Subnets | two or more AZs | Required input, validated | RDS / Aurora DB subnet group requirement; Multi-AZ failover |
| CIDRs | canonical, inside `vpc_cidr`, distinct | Required input, validated | Real CIDRs stay in untracked `local.auto.tfvars` |
| Routes | none (implicit local route only) | Module Fixed | No IGW, NAT or firewall egress from the database tier |
| Public IP mapping | off | Module Fixed | |
| Network ACL | default | Module Fixed | Security groups (`database_access`) restrict the port; a stateless NACL needs real traffic review (production check) |

Cost: subnets and route tables have no charge.
