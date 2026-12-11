# managed_grafana (pre-implementation asset)

Technology Selection "Visualization" ALT (`visualization = "amazon_managed_grafana"`).
Self-managed Grafana (`kubernetes/addons/grafana`) stays the baseline. Local-branch
asset: not reviewed, not run in CI, not wired to any root, not adopted.

| Resource | Name | Notes |
| --- | --- | --- |
| `aws_iam_role.workspace` | `<prefix>-role-grafana` | Trust `grafana.amazonaws.com`, limited by `aws:SourceAccount` and workspace `aws:SourceArn` |
| `aws_iam_role_policy.workspace[0]` | `<prefix>-policy-grafana` | AMP query on listed workspace ARNs; optional Region-bounded CloudWatch read |
| `aws_grafana_workspace.this` | `<prefix>-grafana` | CURRENT_ACCOUNT, CUSTOMER_MANAGED, VPC configuration required, network access only from listed interface endpoints, plugin admin disabled, unified alerting on |

| Input | Category | Value |
| --- | --- | --- |
| `grafana_version` | Root Override (required) | Reviewed major.minor |
| `authentication_providers` | Module Default | `["AWS_SSO"]` (IAM Identity Center is an external prerequisite) |
| `amp_workspace_arns` | Module Default `[]` | Enables the Prometheus data source when set |
| `cloudwatch_read` | Module Default `false` | Enables the CloudWatch data source |
| `vpc_configuration`, `network_access_vpce_ids` | Root Override (required) | Private only |
| `account_access_type`, `permission_type`, public prefix lists | Module Fixed | `CURRENT_ACCOUNT`, `CUSTOMER_MANAGED`, none |

Open items: `grafana` is a new resource-type token; the `grafana-workspace`
interface endpoint is not in the vpc module allowlist; user/group role
assignments (`aws_grafana_role_association`) and Identity Center groups are not
defined; CloudWatch read uses `Resource = "*"` bounded by Region because those
APIs lack resource-level scoping; supported Grafana versions are unverified.
