# eks_cluster_addons (pre-implementation asset)

EKS add-ons that the Core `eks_platform` module does not own. Called by the
platform-addons Closed Draft root (input `eks_cluster_addons`, null by default).
Local-branch asset: offline mock tests only; not reviewed, not run against AWS, not
adopted.

| Resource | Name | Notes |
| --- | --- | --- |
| `aws_eks_addon.pod_identity_agent` | `eks-pod-identity-agent` | Always created when the module is called |
| `aws_iam_role.ebs_csi` | `<prefix>-role-ebs-csi` | Only with `ebs_csi_driver`; Pod Identity trust scoped by `aws:SourceAccount` and the cluster `aws:SourceArn` |
| `aws_iam_role_policy_attachment.ebs_csi` | | AWS managed `AmazonEBSCSIDriverPolicyV2` |
| `aws_iam_role_policy.ebs_csi_kms` | `<prefix>-policy-ebs-csi-kms` | Only with `ebs_csi_driver.kms_key_arn` |
| `aws_eks_addon.snapshot_controller` | `snapshot-controller` (pass 8) | Only with `snapshot_controller`; requires `ebs_csi_driver`; no IAM role of its own |
| `aws_eks_addon.ebs_csi` | `aws-ebs-csi-driver` | Pod Identity association for `kube-system/ebs-csi-controller-sa` |

## Effective configuration

| Setting | Value | Category | Reason |
| --- | --- | --- | --- |
| `pod_identity_agent_addon_version` | required, `vX.Y.Z-eksbuild.N` | Required input | No version is invented; the operator reads it from `aws eks describe-addon-versions` for the cluster version |
| `ebs_csi_driver` | `null` | Module Default | Persistent volumes are optional; no unconditional cost |
| `snapshot_controller` | `null` | Module Default | VolumeSnapshot CRDs and controller for `kubernetes/platform-storage/volumesnapshotclass-ebs.template.yaml` (pass 8) |
| `resolve_conflicts_on_create/update` | `NONE` | Module Fixed | Never overwrites a self-managed installation or local edits |
| `preserve` | `false` | Module Fixed | Deleting the add-on removes its objects; no orphaned DaemonSet |
| Configuration values | none | Module Fixed | AWS defaults of the managed add-on |
| KMS key-use statement | `kms:ViaService = ec2.<region>.amazonaws.com` | Module Fixed | Hardening beyond the AWS example: the key is usable only through EC2 (EBS) |

## Evidence and production checks

- AWS EKS User Guide, "Set up the Amazon EKS Pod Identity Agent" and "Use Kubernetes
  volume storage with Amazon EBS" (read 2026-12-11): add-on names, service account,
  managed policy V2, Pod Identity preferred over IRSA, KMS grant statements.
- Production checks: confirm the add-on versions for the cluster version; confirm the
  `kms:ViaService` condition with a real encrypted volume attach and snapshot; the KMS
  key policy must also admit the role or delegate to IAM.
- Cost: add-ons have no charge; EBS volumes are billed by size and type when created.

## Source integration constraints

The EBS CSI role requires the source account, cluster ARN and matching cluster and kube-system/ebs-csi-controller-sa request tags. Only CreateGrant uses GrantIsForAWSResource. ListGrants, RevokeGrant and volume key use require EC2 mediation on the selected data key. Effective actions, conditions and key policy remain unresolved until authorized encrypted attach and snapshot tests.
