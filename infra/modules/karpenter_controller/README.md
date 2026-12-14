# karpenter_controller (pre-implementation asset)

AWS prerequisites of the Karpenter controller, translated statement by statement
from the official **Karpenter v1.15.4** CloudFormation template
(`website/content/en/preview/getting-started/getting-started-with-karpenter/cloudformation.yaml`
at tag `v1.15.4`). Local-branch asset: not reviewed, not run, not adopted.

| Resource | Name | Source in the template |
| --- | --- | --- |
| `aws_iam_policy.controller["node-lifecycle"]` | `<prefix>-policy-karpenter-node-lifecycle` | KarpenterControllerNodeLifecyclePolicy (6 statements) |
| `aws_iam_policy.controller["iam-integration"]` | `…-iam-integration` | KarpenterControllerIAMIntegrationPolicy (4) — PassRole limited to the existing node role |
| `aws_iam_policy.controller["eks-integration"]` | `…-eks-integration` | KarpenterControllerEKSIntegrationPolicy (1) |
| `aws_iam_policy.controller["interruption"]` | `…-interruption` | KarpenterControllerInterruptionPolicy (1) |
| `aws_iam_policy.controller["resource-discovery"]` | `…-resource-discovery` | KarpenterControllerResourceDiscoveryPolicy (5) |
| `aws_iam_policy.controller["zonal-shift"]` | `…-zonal-shift` | KarpenterControllerZonalShiftPolicy (1), only with `enable_zonal_shift` |
| `aws_sqs_queue.interruption` | `<prefix>-sqs-karpenter` | KarpenterInterruptionQueue: retention 300 s, SQS-managed SSE, or the customer managed key `queue_kms_key_arn` (Module Default `null`; its key policy must admit `events.amazonaws.com`; the controller then gets `kms:Decrypt` via SQS only) |
| `aws_sqs_queue_policy.interruption` | | EventBridge/SQS SendMessage + DenyHTTP |
| `aws_cloudwatch_event_rule.interruption[*]` | `<prefix>-rule-karpenter-<purpose>` | Scheduled change, Spot interruption, Rebalance, Instance state change, Capacity reservation interruption |
| `aws_iam_role.controller` + `aws_eks_pod_identity_association.controller` | `<prefix>-role-karpenter` | Pod Identity for `kube-system/karpenter` (managed-node-group guide) |

Deviations, with reasons:
- No KarpenterNodeRole: Karpenter nodes reuse the EKS node role
  (`node_role_arn`), which already has the managed node groups' EC2_LINUX access
  entry; `iam:PassRole` is limited to that role.
- Queue name `<prefix>-sqs-karpenter` instead of the cluster name (naming rule);
  pass it to `settings.interruptionQueue`.

Prerequisites: the Pod Identity Agent add-on (`infra/modules/eks_cluster_addons`,
platform-addons root input `eks_cluster_addons`). Helm: `kubernetes/gitops/karpenter/chart.candidate.json` and
`values-controller.template.yaml`. Supersedes, as a candidate, the Closed Draft
`infra/modules/karpenter_prereqs`, which stays unchanged.

Blocker: the EC2NodeClass `role` field makes Karpenter create instance profiles,
covered by the iam-integration statements; the chart digest is not pinned.

## Source integration constraints

Only the five configured EventBridge rule ARNs may send to the interruption queue under its service grant. Outputs include the exact queue ARN and platform node role. Pod Identity requires matching account, cluster ARN, namespace and service account tags. Verify service context, routing and SSE-SQS support before activation. For an ops CMK the key owner must authorize EventBridge GenerateDataKey and Decrypt in the actual SQS context and controller Decrypt via SQS (B08F/G/B11).
