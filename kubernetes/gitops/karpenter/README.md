# Karpenter application worker pool (pre-implementation asset)

Status: local-branch candidate. Not reviewed, not rendered in CI, not installed.
`m2a-selection.json` stays `BLOCKED` with `install: false`; nothing here changes it.

| File | Purpose |
| --- | --- |
| `values.yaml` | Existing controller placement: the controller runs on Managed Node Group nodes, never on Karpenter nodes. |
| `ec2nodeclass-application.template.json` | `karpenter.k8s.aws/v1` EC2NodeClass: reused EKS node role, pinned AL2023 alias, subnet and security group selected by ID (no discovery tags), IMDSv2 hop limit 1, encrypted gp3 root volume, no public IP. |
| `nodepool-application.template.json` | `karpenter.sh/v1` NodePool for application workers: required taint (`nodepool_taint_required`), on-demand, c/m/r generation > 5, zone-bounded, CPU/memory limits, consolidation and disruption budget. |
| `application-pool.parameters.json` | Per-environment sizing candidates (DEV one zone; STG/PROD two zones) and binding sources. |
| `render_application_pool.py` | Offline renderer to a `v1/List`; validates IDs and fails closed on unresolved placeholders. Not executed in this task. |

Compute model: Managed Node Groups are always-on platform capacity: the Core
`eks_platform` group, plus, for STG/PROD, AZ-local pools with one managed node group
(one ASG) per active AZ (`infra/modules/eks_zonal_node_groups`, platform-addons root
input `zonal_node_groups`). Application Pods tolerate `<project>/application` and land on
Karpenter-provisioned workers. Karpenter does not scale the managed groups.

Open items: controller IAM role and interruption queue remain the Closed Draft in
`infra/modules/karpenter_prereqs`; chart digest, CRD versions and the rendered
manifest hash are not pinned; sizing is a candidate, not approved capacity.
Instances launched by Karpenter carry `managed = karpenter`, because Terraform
does not own them.
