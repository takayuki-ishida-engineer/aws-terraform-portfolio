# amp_ingest_identity (pre-implementation, local branch)

EKS Pod Identity role allowing only `aps:RemoteWrite` on an existing AMP workspace, for Technology Selection
Metrics `amazon_managed_prometheus`. The in-cluster Prometheus forwards with the
overlay `kubernetes/addons/prometheus/values-amp-remote-write.template.yaml`.

| Setting | Value | Source |
| --- | --- | --- |
| Role / inline policy | `<prefix>-role-amp-ingest` / `<prefix>-policy-amp-ingest` | Module Fixed |
| Permission | `aps:RemoteWrite` on that workspace ARN only | Module Fixed |
| `workspace_arn` | required; from the Closed Draft `amp_workspace` module | Root Override (required) |
| `service_accounts` | required map | Root Override (required) |
| remote_write queue | 1000 samples per send, 200 shards, capacity 2500 | Overlay (AWS guide values) |

Outputs: `workspace_arn`, `remote_write_url`, `ingest_role_arn`.

Evidence: AWS AMP User Guide "Set up ingestion from a new Prometheus server using
Helm" and "Ingest Prometheus metrics to the workspace" (read 2026-12-11).

Residual risk: the AWS guide uses IRSA. Pod Identity with the Prometheus SigV4
signer relies on the AWS SDK container credentials provider and is NOT_TESTED. The
AMP workspace log configuration and KMS CMK are not configured (AWS-owned key).
