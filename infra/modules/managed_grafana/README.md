# managed_grafana (pre-implementation asset)

Technology Selection "Visualization" ALT (`visualization = "amazon_managed_grafana"`).
Self-managed Grafana (`kubernetes/addons/grafana`) stays the baseline. The observability root keeps this SOURCE_CANDIDATE_ONLY input null under M2a.

| Resource | Name | Notes |
| --- | --- | --- |
| `aws_iam_role.workspace` | `<prefix>-role-grafana` | Trust `grafana.amazonaws.com`, limited by `aws:SourceAccount` and workspace `aws:SourceArn` |
| `aws_iam_role_policy.workspace[0]` | `<prefix>-policy-grafana` | AMP query on one selected workspace ARN; optional Region-bounded CloudWatch read |
| `aws_grafana_workspace.this` | `<prefix>-grafana` | CURRENT_ACCOUNT, CUSTOMER_MANAGED, VPC configuration required, network access only from listed interface endpoints, plugin admin disabled, unified alerting on |

| Input | Category | Value |
| --- | --- | --- |
| `grafana_version` | Root Override (required) | Explicit 9.4, 10.4, 12.4 or 13.2 per AWS provider 6.72.0. Verify regional support before adoption |
| `authentication_providers` | Module Default | `["AWS_SSO"]` (IAM Identity Center is an external prerequisite) |
| `amp_workspace_arns` | Required | Exactly one same-account, same-region AMP workspace from composition |
| `cloudwatch_read` | Module Default `false` | Required explicit root decision for independent regional read permissions |
| `vpc_configuration`, `network_access_vpce_ids` | Root Override (required) | Private only |
| `account_access_type`, `permission_type`, public prefix lists | Module Fixed | `CURRENT_ACCOUNT`, `CUSTOMER_MANAGED`, none |

## Selection and producer contract

Require the resolved `metrics_storage = amazon_managed_prometheus` and
Prometheus collection. Managed Grafana uses its workspace role. No EKS
query association or RemoteWrite is granted. Managed access to local
Prometheus is blocked pending an approved, implemented authenticated private
TLS route. ADOT-only ingestion remains a separate implementation gap.

The raw `workspace_endpoint`, canonical `workspace_url`, workspace ID and
ARN, role ARN, `query_workspace_arn`, `query_url` and `binding` describe
producer metadata. B09 projects mutually exclusive visualization and storage.
B10 must independently bind V2 scope, digest, generation and all producer
receipts. V1 integrity and matching identifiers cannot establish readiness.

## Network and IAM gates

The same-VPC candidate requires `network_binding` to match the selected
IDs. Require 2–6 private subnets in at least two AZs with 15 free IPv4
addresses each, 1–5 security groups, 1–5 inbound grafana-workspace interface
endpoints and a distinct outbound aps-workspaces endpoint. Require available
state and private DNS. B08–11 network owners must supply missing endpoints
and attest current capacity, routes, security groups, endpoint policies,
operator access, DNS, TLS, ENI service-linked role and required APS data
and control, CloudWatch, STS and SNS paths. No public or NAT fallback.

The service assigns the workspace ID after creating its prerequisite role.
Referencing the workspace ARN in that role would create a cycle. The
account and region bounded `/workspaces/*` trust still covers other
workspaces in that account. B11 needs separately approved post-create
tightening to the independently bound ARN under the same writer.

CloudWatch read remains blocked for activation pending B11 classification
of every action, regional wildcard resource, log-group scope and endpoint.
It provisions no CloudWatch datasource. Workspace encryption mode, key
grants, retention and data protection require approval. No SNS publication,
AMP Alertmanager access, plugin administration or token creation is supplied.

## Access lifecycle

`aws_grafana_role_association.workspace` uses the ADMIN, EDITOR or VIEWER
key in `role_associations` for AWS_SSO only. Empty assignments create
nothing. Require independently verified administrator access, approved
Identity Center instance and principals, effective group overlap review,
least privilege and exclusive assignment ownership. Separate user and group
domains do not establish group membership. Changes require an authorized
transition. SAML or mixed authentication requires external IdP configuration
and an approved role lifecycle. Exclude identity IDs and credentials from
outputs and evidence.

Stage network and AMP before role and workspace. Verify associations,
reachable authentication and datasource access independently before
configuration by `grafana_alerting`. Runtime, availability, cost and
effective access remain unverified.
