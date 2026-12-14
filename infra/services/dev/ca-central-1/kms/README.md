# DEV kms draft

This root composes `kms_key`. Its input and output contracts are in [main.tf.json](main.tf.json) and [operator-contract.tf.json](operator-contract.tf.json).

| Value | Effective configuration | Source |
|---|---|---|
| Region and scope | DEV, ca-central-1, synthetic committed account | Root override in `terraform.tfvars` |
| State | Local and per-root | Root fixed in `backend.tf` |
| Tool declarations | Terraform 1.17.0 and AWS Provider 6.72.0 | Root fixed in `versions.tf` |
| Resource configuration | Null | Root fixed for the draft in `features.auto.tfvars` and validation |
| Operator contract | Typed optional input; unresolved values require scoped evidence | Root input |

Terraform supplies the default project, environment and managed tags. Child modules supply resource-specific Name and service tags on supported resources.

The root remains an offline candidate. Provider lock adoption, real scope binding and any use requiring the operator workflow remain subject to Q3 and the original gates.

## Storage delivery policy composition (08B-2)

The root still requires null configuration (M2a). The child accepts only
synthetic account 000000000000 for non-null fixtures. Module Default
`aws_managed` creates no keys. Customer-managed mode requires the external
base policies for exactly logs, data, ops, security, backup and eks-secrets.
The existing key resource remains the sole policy writer.

Optional `configuration.kms_key.storage_delivery` defaults to null.
Its string sets `trail_arns`, `config_source_arns` and `failure_purposes`
default to empty. The object requires customer-managed mode. Only the logs
policy gains statements, and only for configured sources. Empty selections
preserve the supplied policy strings. Composition preserves base entries
and requires a 2012-10-17 statement array with no reserved B08B2 Sids.
The base policy and recovery access still require independent custody review.

CloudTrail key generation binds the exact home trail and its multi-region
trail context. Describe and Bucket Key decrypt require the same source ARN.
Restricted decrypt compatibility remains open. Config binds the account
and regional service pattern. B08F must reconcile the channel, recorder
role, trail, audit readers and organization scope (O-09).

For logs, siem and nr-metrics, deterministic names allow key policy creation
before roles exist. Account delegation requires exact role ARN conditions
and matching IAM. Control reuse of role names. S3 Bucket Keys use the
delivery-failures bucket ARN, so object prefix enforcement remains in S3.
Producer and delivery stream grants require regional Firehose. Regional
CloudWatch Logs crypto binds the exact delivery group. The delivery role
also needs Logs ViaService with a separate context-free DescribeKey.
No operator CreateGrant or secret access is supplied.

Approved scope and selection precede policy composition, key-ref, storage
inventory and policy, storage-ref, then roles and streams. B09/B10 must
reconcile the same approved sources, purposes, aliases, key mode, retention
and producer lineage across these steps. No reverse role dependency or
State read is required. B11 provisioning grants, log context compatibility
and effective permissions remain unresolved. Activation stays blocked.

## Audit delivery metadata

`candidate_resources.kms_key.audit_delivery_key_candidate` exposes the actual
logs key ARN and alias when present and the configured B08B2 CloudTrail and
Config source lists. These lists do not establish effective permissions or
policy readback. The existing six domains, policies and AWS-managed default
are unchanged. B09 must reconcile the CMK-only audit path before activation.

## Batch 08F-3 — Planned S3 use of the data key

The separate service_s3_access candidate defaults to null and rejects activation independently at root and child. Key selection, defaults, administrators, recovery, grants and existing logs delivery remain unchanged. Only the existing data key writer composes selected S3 use. Account delegation requires the exact planned Access role ARN, regional S3 service and expected bucket or object context. No other owner acquires key policy authority.

B10 must match the plan to actual role, bucket, key and approved prefix or version scope, prevent role-name reuse and verify the boundary. Direct storage principals require existing roles. Bucket Keys can reduce encryption context to the bucket ARN, so IAM and storage policies must enforce object restrictions. Candidate digests describe submitted expressions only. Effective policy readback and native service permissions, grants and encryption contexts for logs, databases, streaming, search, MWAA, EKS, backup and service endpoints remain BLOCKED pending separate decisions and B11 evidence.
