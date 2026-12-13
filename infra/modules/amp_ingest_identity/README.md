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

## Scope and graph

The required `expected_scope` object carries project, environment (dev/stg/prod),
partition (aws), region (ca-central-1) and 12-digit account_id. Bind
`name_prefix` to the project and environment, and `cluster_name` to
`<prefix>-eks`. The composition producer supplies the existing workspace ARN
in that account and region. The association depends on the ingest policy.
The selected Prometheus release must wait for the association and agent.

Each stable DNS-label map key identifies one association. Use unique DNS-label
namespace and ServiceAccount pairs outside default, kube-system, kube-public
and kube-node-lease. Each trust statement binds the cluster ARN and name to
one exact pair through session tags. The Grafana query pair is excluded.
This role grants no query access. The observability root remains null under
M2a and allows only one future binding, `monitoring/<project>-prometheus`,
for AMP with Prometheus selected. Local storage receives no ingest identity.
ADOT-only delivery is blocked pending separate implementation.

## Candidate outputs and adoption

`workspace_arn`, `remote_write_url` and `ingest_role_arn` are strings.
`bindings` maps the original keys to objects with string fields namespace,
service_account, association_id, role_arn, cluster_name and workspace_arn.
These outputs convey metadata only. B09 projects existing selection. B10
must verify independent same-scope V2 selection, producer provenance, target,
association and readiness generation, including global collisions with
Grafana, application, vendor and ADOT identities. The V1 hash checks integrity only.

B11 requires the Pod Identity Agent, effective IAM and session tags, verified
SDK credential chain, private AMP and EKS Auth connectivity, DNS and endpoint
policy without public fallback. Review WAL headroom, bounded retries, shard
capacity, backpressure and drops. Example queue settings cannot guarantee
delivery or outage tolerance. B12 must update test callers for expected_scope.

Evidence: AWS AMP User Guide "Set up ingestion from a new Prometheus server using
Helm" and "Ingest Prometheus metrics to the workspace" (read 2026-12-11).

Residual risk: the AWS guide uses IRSA. Pod Identity with the Prometheus SigV4
signer relies on the AWS SDK container credentials provider and is NOT_TESTED. The
AMP workspace log configuration and KMS CMK are not configured (AWS-owned key).
