# eks_zonal_node_groups (pre-implementation asset)

AZ-local EKS managed node groups: one managed node group, and therefore one Auto
Scaling group, per Availability Zone. Called by the platform-addons Closed Draft root
(input `zonal_node_groups`, null by default). Local-branch asset: offline mock tests
only; not reviewed, not run against AWS, not adopted.

Architecture 02 "Managed Node Group / AZ-local ASG". The Core `eks_platform` group
stays unchanged. Application workers are provisioned by Karpenter; these pools are for
always-on system or stateful capacity.

| Resource | Name |
| --- | --- |
| `aws_launch_template.this` | `<prefix>-lt-<purpose>-*` |
| `aws_eks_node_group.this[<az>]` | `<prefix>-<az letter>-ng-<purpose>` |

## Effective configuration

| Setting | Value | Category | Reason |
| --- | --- | --- | --- |
| Groups | one per key of `subnet_ids_by_az` | Required input | Each ASG stays in one AZ: zone-aware scaling and EBS volumes bound to one AZ (EKS Best Practices, cluster autoscaling) |
| Sizing | same `min/desired/max` per AZ | Required input | Losing one AZ leaves the others at full capacity |
| `node_pool.ami_type` | `AL2023_x86_64_STANDARD` | Module Default | Matches the platform group; Bottlerocket allowed |
| `node_pool.capacity_type` | `ON_DEMAND` | Module Default | Always-on capacity; `SPOT` allowed for DEV |
| `node_pool.disk_size_gib` | `50` | Module Default | Room for images and logs; 20-1000 allowed |
| `node_repair` | `false` | Module Default | DEV; STG/PROD set `true` |
| IMDS | v2 only, hop limit 1 | Module Fixed | Pods cannot reach node credentials through IMDS |
| Public IP | none | Module Fixed | Private subnets only |
| Root volume | encrypted gp3, optional `ebs_kms_key_arn` | Module Fixed / Default `null` | Encryption at rest is always on |
| Security group | existing `node_security_group_id` | Required input | Reuses the hardened platform node rules; no new ingress |
| `desired_size` drift | ignored | Module Fixed | Run-time resizing by an operator or autoscaler is not reverted |
| Label `topology.portfolio/node-pool` | `<purpose>` | Module Fixed | Lets workloads select or avoid the pool |

Per-environment candidates: DEV none (the platform group is enough); STG `sys` with
1/1/2 per AZ in two AZs; PROD `sys` with 1/2/3 per AZ in every active AZ and
`node_repair = true`. Values are candidates until the Owner sizes them.

Production checks: instance type availability per AZ, the release version, the node
role access entry (already present for the platform group), and the cost of always-on
capacity in each AZ.

## Source integration constraints

Each supplemental pool requires integer minimum, desired and maximum sizes and an explicit AMI release. Platform role, SG and requested version combine with network private subnets. Provider outputs report node group names, ASG names and subnet IDs by AZ without proving placement or capacity. EKS owns the ASG and the existing scaling owner controls desired size. The legacy core group remains separate pending STG/PROD migration design.
