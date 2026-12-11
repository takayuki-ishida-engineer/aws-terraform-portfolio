# workload_identity (pre-implementation, local branch)

One application's AWS identity on EKS: IAM role, EKS Pod Identity association,
Secrets Manager read access for the listed application secrets (used by the Secrets
Store CSI AWS provider with `usePodIdentity`) and optional IAM database
authentication. It implements the Architecture 01/02 "Workload Identity binding",
"Secret access binding" and "Master secret ≠ app credential" items.

| Setting | Value | Source |
| --- | --- | --- |
| Role / inline policy | `<prefix>-role-<application>` / `<prefix>-policy-<application>` | Module Fixed |
| Trust | `pods.eks.amazonaws.com`, `sts:AssumeRole` + `sts:TagSession`, bound to the `eks-cluster-name`, `kubernetes-namespace` and `kubernetes-service-account` session tags | Module Fixed |
| Max session | 3600 s | Module Fixed |
| Secret read | `GetSecretValue`, `DescribeSecret` on `secret_arns` (exact ARNs; `rds!` master secrets refused) | Root Override |
| KMS | `kms:Decrypt` on `secret_kms_key_arns` with `kms:ViaService = secretsmanager.<region>.amazonaws.com` | Root Override (default none) |
| IAM DB auth | `rds-db:connect` on `dbuser:<resource_id>/<user>`; administrative users refused | Root Override (default off) |
| Association tag name | `<cluster>-pod-identity-<application>` | Module Fixed |

Outputs: `role_arn`, `pod_identity_association_id`, `binding` (non-secret summary).

Inputs from other units: `cluster_name` from `eks_platform`; `namespace` /
`service_account` are the platform-owned `<project>-app` / `<project>-application`;
`resource_id` from the database root output
`database_iam_auth_resource_id_candidate` (`rds_postgres.iam_auth_resource_id`).

Limits: session tags must stay enabled on the association (the default); the database
user must be created in PostgreSQL and granted `rds_iam` by the database owner, which
Terraform does not do. Runtime token issuance is NOT_VERIFIED in this repository.
