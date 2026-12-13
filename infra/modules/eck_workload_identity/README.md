# ECK workload identities

Inactive AWS adapter for one selected self-managed cluster per environment.
The platform-addons root keeps the candidate null under M2a. Its provider
region and allowed account IDs remain authoritative. No live verification,
installation, repository registration or state migration is included.

## Inputs and consumers

Supply `expected_scope` (catalog project, environment, aws partition,
ca-central-1 and explicit account), exact `cluster_name` and optional
nonsecret `tags`. The existing selection determines the requirements.
B09 uses the existing renderer and the ECK entry in
`kubernetes/gitops/alternatives/alternatives.candidate.json`. B10 must
independently verify fresh V2 producer receipts, generation, scope and digest.
Neither V1 integrity nor ARN syntax proves ownership. Check identity collisions
across all states, annotations and associations.

- `snapshot` requires the cluster OIDC provider ARN, dedicated bucket ARN,
  encryption mode and an exact scoped key ARN only for `sse_kms`.
  `snapshot_binding` supplies role, issuer, cluster, account scope, namespace,
  ServiceAccount and repository metadata to the ES and snapshot templates.
- Only Elastic Security requires `security_lake_agent` with the subscriber
  role ARN and exact producer ExternalId. This identifier follows the existing
  nonsecret metadata contract. Never supply credentials. The nullable
  `security_lake_agent_binding` exposes the actual role and association,
  scope, cluster, namespace, ServiceAccount and subscriber role.
- `status` remains `NOT_READY`. Neither output establishes access.

## Native snapshots

`<project>-<environment>-role-es-snapshot` trusts only the bound cluster
issuer, STS audience and `elastic/<project>-es-snapshot` subject through
IRSA. No snapshot Pod Identity association. Verify the ECK webhook does not
conflict with explicit environment and projected token settings. Require
read-only 0440 access with fsGroup 1000, actual image UID/GID compatibility,
regional STS, refresh and signer behavior on all master/data nodes.

The existing `s3_artifact_bucket` snapshots producer must supply a dedicated
versioned same-scope bucket. Require ownership, TLS, bucket policy and private
S3/STS routes. Bucket location is separate from prefix-limited listings.
Object access is confined to `elasticsearch/*`. Verify multipart listing,
cleanup and recovery without widening the policy. SSE-S3 requires no key.
Optional approved SSE-KMS restricts Decrypt and GenerateDataKey to regional
S3 and the object context. S3 Bucket Keys use bucket context and are
incompatible. Block pending compatible encryption and key policy approval.

The restricted operator must separately review repository s3 and daily SLM
at 05:30 UTC, 14d DEV/STG or 35d PROD, minimum 5 and maximum 60. Preserve
cluster-wide indices and global state. Review feature states, system-index
protection, SLM privileges, failure monitoring and an isolated restore target.
Snapshots cannot enforce tenant isolation. No live object expiry, implicit
deletion or automatic registration. Review version lifecycle separately.
This role is independent of OpenSearch manual snapshots and EBS recovery.

## Security Lake collector

`<project>-<environment>-role-security-lake-agent` binds only
`elastic/<project>-security-lake-agent` through four EKS request tags with
session tags enabled. It can assume only the selected subscriber role with
the exact ExternalId. It has no direct S3, SQS, KMS or Elasticsearch rights.
The account principal on the existing subscriber needs independent effective
trust and escalation review. Require Owner decision if safe narrowing is
unavailable. Verify SDK container credentials, ExternalId propagation, role
chaining duration, private EKS Auth, STS, SQS and S3 access. No node role,
static credentials or public fallback. Fleet Server, Kibana and the operator
receive no role here.

Require B09–B11 cluster TLS readiness before Fleet configuration, then a
dedicated server policy, verified host/output IDs, private EPR, server
enrollment, subscriber binding and existing collector policy before Agent
enrollment. Preserve the Batch 05/06 writers and Security Lake primary path.
Verify package 2.10.1, exact stream, ECS fields and disjoint complementary
delivery. Registry blockers for CRD ownership, signed images, Stack license,
generated credential custody, network, storage, nonroot operation, isolation,
capacity, restore and B12 test source remain open.

## Source evidence

Terraform >= 1.17.0 and < 2.0.0, AWS provider >= 6.72.0 and < 7.0.0
(root pin 6.72.0). ECK 3.6.0 source and inherited digests are recorded in
the alternatives entry. Stack and operand versions remain unapproved.

- [ECK source](https://github.com/elastic/cloud-on-k8s/tree/v3.6.0)
- [S3 repository](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/s3-repository)
- [Pod Identity association](https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/website/docs/r/eks_pod_identity_association.html.markdown)
- [Security Lake integration](https://www.elastic.co/docs/reference/integrations/amazon_security_lake)
