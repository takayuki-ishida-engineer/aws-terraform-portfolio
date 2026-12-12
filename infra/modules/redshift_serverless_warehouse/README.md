# redshift_serverless_warehouse (pre-implementation asset, pass 10)

Parameterized Redshift Serverless warehouse (R5 "Redshift Serverless"). Called by the
data-warehouse root (`preimpl-redshift-warehouse.tf`, input `redshift_warehouse`,
null by default). It replaces the fixture-gated Closed Draft
`modules/redshift_serverless` as the activation path; the root check
`redshift_single_activation_path` refuses both at once. Local-branch asset: the
mock test candidate under `tests/` has not been run.

| Resource | Name |
| --- | --- |
| `aws_redshiftserverless_namespace.this` | `<prefix>-redshift-ns` |
| `aws_redshiftserverless_workgroup.this` | `<prefix>-redshift-wg` |
| `aws_redshiftserverless_usage_limit.compute` | (no name) |
| `aws_security_group.this` and rules | `<prefix>-sg-redshift`, rules `<prefix>-sg-redshift-<in or out>-<peer>-<flow>` |
| `aws_iam_role.this` / `aws_iam_role_policy.data_access` | `<prefix>-role-redshift` / `<prefix>-policy-redshift-data` |

## Topologies

| | Two AZ (`enhanced_vpc_routing = false`) | Three AZ (`enhanced_vpc_routing = true`) |
| --- | --- | --- |
| Subnets | at least 2, in 2 supported AZ IDs | at least 3, in 3 or more supported AZ IDs |
| Free IPs per subnet | 3 (any RPU); `/28` or larger | by base RPU: 4-64 RPU `/27`, 128 `/26`, 256 `/25`, 512 `/24`, 1024 `/23` |
| COPY/UNLOAD path | AWS network, outside the VPC | VPC: S3 gateway endpoint (egress 443 to the prefix list) |
| Security exception | `REDSHIFT-EVR-OFF-2AZ`, approval `NOT_RECORDED` | none |
| Candidate use | DEV (R5 reference, cost) | STG / PROD |

Source: AWS "Considerations when using Amazon Redshift Serverless", checked
2026-12-12. EKS and the application stay on two AZs in both topologies; only the
warehouse subnets add a third AZ.

## Effective configuration

| Setting | Value | Category | Reason |
| --- | --- | --- | --- |
| `publicly_accessible` | false | Module Fixed | Private SQL only |
| Port | 5439 | Module Fixed | Default Redshift port; only approved client SGs may reach it |
| `require_ssl` | true | Module Fixed | TLS on every connection. Clients use `sslmode=verify-full` with the Amazon Redshift CA bundle (CA and host name verification); that client setting belongs to the dbt / application configuration |
| `enable_user_activity_logging` | true | Module Fixed | Feeds the `useractivitylog` export |
| `log_exports` | connectionlog, useractivitylog, userlog | Module Fixed | Audit trail in CloudWatch Logs |
| Admin password | `manage_admin_password = true`, secret encrypted with `admin_secret_kms_key_arn` | Module Fixed | Secrets Manager approach A: Redshift creates the secret; the value never enters Terraform. No `*_wo` |
| Namespace encryption | `namespace_kms_key_arn` (CMK) | Required input | No AWS owned key |
| IAM role | trust `redshift` and `redshift-serverless` with `aws:SourceAccount`; S3 read on named buckets, write only under `write_prefix`, KMS through S3 only | Module Fixed shape, inputs for buckets and keys | Least privilege; bucket policies must name `bucket_policy_principal` |
| Egress | none without EVR; S3 prefix list 443 (and the interface endpoint SG) with EVR | Module Fixed | Responses to inbound SQL are stateful; data paths only where EVR needs them |
| Base / max RPU | root matrix: dev 8/32, stg 8/64, prod 16/128 | Root Override | See the root comment |
| Usage limit | root matrix: dev 150, stg 400 (deactivate), prod 3000 (emit-metric) RPU-hours per month | Root Override | Cost cap; prod alerts instead of stopping reports |
| `max_query_execution_time` | root matrix: 1800 s / 1800 s / 3600 s | Root Override (module default 3600) | Stops runaway queries |
| Backup tag | `backup = standard` | Root Override (module default `standard`) | `backup_protection` selection; the native recovery points (24 h) stay on |

## Open items

- The provider 6.72 documentation still says `subnet_ids` needs three subnets in three
  AZs. The AWS service guide allows two without EVR. The two-AZ variant is
  NOT_VERIFIED until an emulator or real plan shows the provider accepts it.
- The supported Redshift Serverless AZ IDs are not published per Region; the operator
  reads them in the console and supplies `supported_az_ids`.
- The KMS key policies of the namespace and secret keys (Redshift service use, AWS
  Backup copy) belong to the `kms` root; this module does not change them.
- The two-AZ exception needs a formal approval outside this repository asset.
