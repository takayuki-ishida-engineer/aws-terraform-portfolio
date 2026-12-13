# workload_identity (pre-implementation, local branch)

One application or vendor sync purpose's AWS identity on EKS: IAM role, EKS Pod Identity association,
Secrets Manager read access for the listed application secrets (used by the Secrets
Store CSI AWS provider with `usePodIdentity`) and optional IAM database
authentication. It implements the Architecture 01/02 "Workload Identity binding",
"Secret access binding" and "Master secret ≠ app credential" items.

| Setting | Value | Source |
| --- | --- | --- |
| Role / inline policy | `<prefix>-role-<application>` / `<prefix>-policy-<application>` | Module Fixed |
| Trust | `pods.eks.amazonaws.com`, `sts:AssumeRole` + `sts:TagSession`, bound to the `eks-cluster-arn`, `eks-cluster-name`, `kubernetes-namespace` and `kubernetes-service-account` session tags | Module Fixed |
| Max session | 3600 s | Module Fixed |
| Secret read | `GetSecretValue`, `DescribeSecret` on `secret_arns` (exact ARNs; `rds!` master secrets refused) | Root Override |
| KMS | `kms:Decrypt` per key through regional Secrets Manager with exact `SecretARN` encryption context | Root Override (default none) |
| IAM DB auth | `rds-db:connect` on `dbuser:<resource_id>/<user>`; administrative users refused | Root Override (default off) |
| Association tag name | `<cluster>-pod-identity-<application>` | Module Fixed |

Outputs: `role_arn`, `pod_identity_association_id`, `binding` (non-secret summary).

Application inputs from other units: `cluster_name` from `eks_platform`; `namespace` /
`service_account` are the platform-owned `<project>-app` / `<project>-application`;
`resource_id` from the database root output
`database_iam_auth_resource_id_candidate` (`rds_postgres.iam_auth_resource_id`).

Limits: session tags must stay enabled on the association (the default); the database
user must be created in PostgreSQL and granted `rds_iam` by the database owner, which
Terraform does not do. Runtime token issuance is NOT_VERIFIED in this repository.

## Identity and trust boundaries

The default `application` mode retains the optional database grant. In
`vendor_secret_sync` mode, use `vendor-<purpose>` and the contract namespace
with `<project>-<purpose>-secret-sync`. Supply exactly one full same-scope
secret ARN including its six-character suffix. Database grants and legacy KMS
sets are forbidden. CSI JSON field selection cannot limit IAM reads within a
secret. Each purpose needs a dedicated secret and role.

The prefix must end in the expected environment, the partition must match,
and role and policy names must fit without truncation. At least one permission
is required. Trust requires all four request tags above. Keep session tags
enabled (`disable_session_tags = false`) and the Pod Identity Agent available.
The derived cluster ARN identifies the intended scope only.

## Key authorization and binding metadata

The binding includes `identity_kind`, `cluster_arn`, only the supplied
`secret_kms_bindings` and one `kms_binding_mode`:

- `explicit`: map each customer-encrypted authorized secret ARN to its exact
  same-account, same-Region KMS key ARN. If a legacy set is also supplied it
  must equal the mapped key set. Each key permits only its mapped secrets.
- `legacy_application`: each legacy key covers every listed application secret.
  At least one secret is required. This compatibility mode is **not ready**
  until B09/B10 supplies trusted exact secret-to-key pairs.
- `none`: no customer-key decrypt grant. This cannot establish AWS-managed
  encryption. The vendor root requires an explicit encryption mode and a
  binding only for customer-managed encryption.

Each key requires independent key-policy authorization for the role, directly
or through IAM delegation. Decrypt requires `kms:ViaService` equal to
`secretsmanager.<region>.amazonaws.com` and `kms:EncryptionContext:SecretARN`
equal to one of that key's listed ARNs. SecretVersionId stays unrestricted for
rotation. Resource policies, boundaries, SCPs and actual pod access remain
unverified. The M2a root keeps inputs null. Local collision checks cover only
these two input maps. Trusted selection, ARN provenance, receipts and global
association inventory remain B09/B10 prerequisites.

## References

- [EKS cluster ARN request tag](https://docs.aws.amazon.com/eks/latest/userguide/pod-id-assign-target-role.html)
- [EKS session tags](https://docs.aws.amazon.com/eks/latest/userguide/pod-id-abac.html)
- [Pod Identity role trust](https://docs.aws.amazon.com/eks/latest/userguide/pod-id-role.html)
- [Secrets Manager encryption context](https://docs.aws.amazon.com/secretsmanager/latest/userguide/security-encryption.html)
- [AWS provider 6.72.0 association](https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/website/docs/r/eks_pod_identity_association.html.markdown)
