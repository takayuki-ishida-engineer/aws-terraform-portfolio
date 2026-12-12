# Data workloads (pre-implementation, pass 9)

Design page 1, Data Workloads frame: "dbt Job / CronJob (TBD)". `dbt-cronjob.template.yaml`
runs the dbt project in `data/dbt` on EKS as an alternative to the MWAA dbt task
(`data/dags/warehouse_dbt.py`). Exactly one runtime is selected per environment, so the
models never run twice. Nothing here is installed, rendered in CI or verified on a
cluster.

| Item | Value | Reason |
| --- | --- | --- |
| Namespace | `${project}-data` | Rendered by the protected bootstrap: restricted Pod Security, policy-controller scope |
| Identity | ServiceAccount `${project}-dbt`, Pod Identity role `<project>-<env>-role-dbt` | Only `redshift-serverless:GetCredentials` and `GetWorkgroup`; no stored password |
| Connection | `method: iam`, `sslmode: verify-full`, port 5439 | Temporary IAM credentials; TLS with hostname verification |
| Schedule | `${dbt_schedule}` in `Etc/UTC`, `concurrencyPolicy: Forbid` | No overlapping runs; DST-stable |
| Limits | `backoffLimit: 1`, `activeDeadlineSeconds: 3600`, TTL 1 day | Failed runs surface quickly; finished Jobs are cleaned up |
| Pod security | non-root 65532, read-only root, all capabilities dropped, RuntimeDefault seccomp | Restricted profile |
| Network | default deny; DNS, the Pod Identity agent (169.254.170.23:80), and TCP 443/5439 inside `${vpc_cidr}` | Endpoints and the workgroup only |
| Image | `${dbt_image}`, digest only | `data/dbt/m2a-artifact-contract.json` forbids mutable tags |

## Inputs (environment values, never invented)

- `project`, `environment`, `aws_region` and `vpc_cidr`.
- `dbt_image`: digest reference from the private ECR repository.
- `redshift_workgroup_endpoint`, `redshift_database` and `dbt_schema`: from the
  data-warehouse root.
- `dbt_schedule`: a cron expression.

The NetworkPolicy allows HTTPS only inside the VPC. So `GetCredentials` needs the
`redshift-serverless` interface endpoint, which the vpc module accepts from pass 9 on
and which the STG/PROD network candidates include. `sts` and `eks-auth` must be present
too. The NAT path to the public API is deliberately not allowed.

The workgroup ARN goes to `platform_addon_identities` (`platform-addons` root,
`dbt_workgroup_arn`). The Redshift user mapping for the IAM role (`IAMR:<role>`) and its
grants are a Redshift migration (`data/redshift-migrations`).
