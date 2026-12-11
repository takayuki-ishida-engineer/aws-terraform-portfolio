# database_access (pre-implementation asset)

Database network and TLS boundary for `infra/modules/rds_postgres`, from
Architecture 01 (Private DB A/B, "DB SG: approved app sources", "TLS / TCP 5432").
Local-branch asset: not reviewed, not run in CI, not wired to any root, not adopted.
It creates no database, secret, password or credential.

| Resource | Name | Notes |
| --- | --- | --- |
| `aws_db_subnet_group.this` | `<prefix>-rds-subnets` | Dedicated DB subnets (vpc `database_subnets`), two or more AZs |
| `aws_security_group.database` | `<prefix>-sg-rds` | No egress rule |
| `aws_vpc_security_group_ingress_rule.postgres[purpose]` | `<prefix>-sg-rds-in-<purpose>-postgres` | TCP 5432 from each approved security group only |
| `aws_db_parameter_group.rds[0]` (RDS) or `aws_rds_cluster_parameter_group.aurora[0]` (Aurora) | `<prefix>-rds-params` / `<prefix>-rds-cluster-params` | `rds.force_ssl = 1` (Module Fixed) |

## Effective configuration

| Input | Category | Value |
| --- | --- | --- |
| `engine` | Root Override (required) | `rds_postgresql` (DEV default) or `aurora_postgresql` (STG/PROD default), from the Technology Selection |
| `parameter_group_family` | Root Override (required) | `postgresNN` / `aurora-postgresqlNN`, matched to the engine |
| `approved_source_security_group_ids` | Root Override (required) | 1–10 security groups; no CIDR source |
| `additional_static_parameters` | Module Default `{}` | Cannot override `rds.force_ssl` |
| `rds.force_ssl` | Module Fixed | `1` |

Outputs: `db_subnet_group_name` and `security_group_id` (inputs of
`rds_postgres` `configuration.subnet_group` / `security_group_ids`),
`parameter_group_name`, `client_tls_contract` (`sslmode=verify-full`).

## Open items

- `rds_postgres` has no parameter group input yet; wiring it changes a Closed
  Draft module and needs separate approval.
- Engine major version and family, IAM DB authentication roles, connection
  limits and the application credential path (master secret is not the app
  credential) are undecided.
- Network root hand-off (`network_reference`) does not yet carry DB subnets.
- `rds.force_ssl` needs a reboot to apply on an existing instance.
