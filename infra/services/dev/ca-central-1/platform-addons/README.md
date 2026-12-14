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

## Source integration constraints

M2a keeps resource inputs null. B10 must verify producer scope and generation before projecting platform compute_reference_candidate (cluster, node role, SG, core group, requested version, keys and active AZ) and network_v2 (same VPC, private IDs, actual AZ names and IDs, per-AZ NAT). Raw values only assert equality. DEV uses the active AZ. Future STG/PROD pools require same-AZ NAT and separate migration design for the legacy core group. Metadata cannot establish routability or live versions.

Supplemental pools require an explicit release and integer sizes. EKS owns each managed ASG and the existing scaling owner retains desired capacity. Outputs expose group names, ASG names and subnet IDs per AZ. The Pod Identity Agent precedes Karpenter, which provisions EC2 independently and excludes legacy prerequisites. Optional data keys cover EBS and CSI, ops covers the queue. Null retains account EBS defaults and SQS-managed encryption. Key policies and grants remain pending B08F/G/B11. EC2NodeClass volume and renderer bindings remain B09/B10.

## Batch 08F-2 — Workload issuer reference

The optional workload_pki_reference projects BLOCKED security-baseline metadata for the same scope. A null payload cannot bind an issuer. Only the actual subordinate CA ARN may bind AWSPCAClusterIssuer, with a matching compute cluster and configured add-ons. The root stays with CA administration. Dedicated origin-client trust and Istio mesh mTLS remain separate.

M2a remains closed. B10 must authenticate the hierarchy handoff. B10/B11 must independently confirm the cluster, Pod Identity agent, cert-manager/aws-privateca-issuer service account, role and association. The existing issuance grant is restricted to EndEntityCertificate/V1. B11 must check the pinned controller's usage-specific template against that grant and obtain a least-privilege decision for any mismatch. Neither a matching ARN nor a role binding establishes issuance readiness.

## Scoped selection candidate (B09B)

EKS Argo CD requires eks_argocd_capability. Flux owns its own candidate path. Karpenter, native agents and independent AWS service identities retain their existing boundaries. Vault excludes application AWS secret and KMS grants. Database IAM requires the selected db- or cluster- identity and excludes dynamic Vault credentials. ECK shares one cluster across selected logs, SIEM and AI purposes with separate permissions. The Security Lake agent belongs only to Elastic SIEM.

B12 fixtures for both release units must supply independent scope and full selection. Legacy renderer calls cannot emit manifests. Exercise Argo and suspended Flux paths, missing Kustomize, secret exclusivity, explicit DB context and the retained APM gate. B10 owns trusted generation and any approved transition.

The v2 credential catalog fixes placements and keys for one backend. Datadog agent/relay, Dynatrace, New Relic and Splunk Observability follow their respective APM choices. SIEM alone grants no APM credentials. AppDynamics OTIS requires reviewed direct DEV context with explicit UTC time before 2027-04-01T00:00:00Z. OTIG excludes OTIS sync. PagerDuty needs explicit Alertmanager context and pending route ownership. Sumo and SolarWinds have unresolved placements and cannot receive credentials.

The optional technology_selection_reference is compared with independently configured scope. A null reference preserves independent baseline inputs. effective_selection_candidate remains BLOCKED with activation_permitted=false. BOUND_OFFLINE describes input consistency only. V1 digest metadata cannot establish provenance. B10 trusted selection and Q3 activation remain pending.
