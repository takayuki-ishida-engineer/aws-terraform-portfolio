# DEV platform-addons draft

This root composes `karpenter_prereqs`, `argocd_capability`. Its input and output contracts are in [main.tf.json](main.tf.json) and [operator-contract.tf.json](operator-contract.tf.json).

| Value | Effective configuration | Source |
|---|---|---|
| Region and scope | DEV, ca-central-1, synthetic committed account | Root override in `terraform.tfvars` |
| State | Local and per-root | Root fixed in `backend.tf` |
| Tool declarations | Terraform 1.17.0 and AWS Provider 6.72.0 | Root fixed in `versions.tf` |
| Resource configuration | Null | Root fixed for the draft in `features.auto.tfvars` and validation |
| Operator contract | Typed optional input; unresolved values require scoped evidence | Root input |

Terraform supplies the default project, environment and managed tags. Child modules supply resource-specific Name and service tags on supported resources.

The root remains an offline candidate. Provider lock adoption, real scope binding and any use requiring the operator workflow remain subject to Q3 and the original gates.

## Pre-implementation drafts (local branch)

`preimpl-identities.tf` and `preimpl-eks-addons.tf` add M2a Closed Draft inputs beside
the main-owned contract. Each defaults to `null`, and validation refuses any other value,
so nothing is created and the activation state is unchanged.

| Input | Module | Effective value | Source |
|---|---|---|---|
| `karpenter_controller` | `karpenter_controller` | Null; when set: Pod Identity role `<prefix>-role-karpenter`, interruption queue `<prefix>-sqs-karpenter` | Root fixed for the draft; Module Defaults |
| `vault_aws_dependencies` | `vault_aws_dependencies` | Null; only with `secrets_management = hashicorp_vault` | Root fixed for the draft |
| `workload_identity` | `workload_identity` | Null; when set: exact secret, KMS and `rds-db:connect` scope per application | Root fixed for the draft |
| `eks_cluster_addons` | `eks_cluster_addons` | Null; when set: `eks-pod-identity-agent` (needed by every Pod Identity input above and by the observability root) and an optional `aws-ebs-csi-driver` with Pod Identity role `<prefix>-role-ebs-csi` | Root fixed for the draft; `ebs_csi_driver` Module Default `null` |
| `zonal_node_groups` | `eks_zonal_node_groups` | Null; when set: one managed node group (one Auto Scaling group) per AZ, named `<prefix>-<az>-ng-<purpose>`, IMDSv2 only, encrypted gp3, existing node role and node security group | Root fixed for the draft; `node_repair` Module Default `false` (STG/PROD set `true`) |

The add-ons and AZ-local pools live here, not in the Core `eks_platform` module, so
that module, its resource addresses and its closure-pinned checker stay unchanged.
