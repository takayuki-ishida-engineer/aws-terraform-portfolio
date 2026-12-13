# AMP query identity for self-managed Grafana

This inactive candidate binds one EKS ServiceAccount to one AMP workspace.
The observability root pins Terraform 1.17.0 and AWS provider 6.72.0. Its
M2a input stays null. No live operations or runtime verification are included.

## Selection and binding

Only self-managed Grafana with Amazon Managed Service for Prometheus needs
this identity. Local Prometheus uses its reviewed in-cluster endpoint.
Amazon Managed Grafana uses its own identity. Neither path falls back to this role.

- `expected_scope` supplies project, environment, partition, region and account ID.
  The root restricts the provider account. The metadata alone cannot authenticate it.
- `cluster_name` is `<project>-<environment>-eks`. Bind `namespace` to
  `monitoring` and `service_account` to `<project>-grafana`.
- `workspace_arn` comes from the same root's AMP producer. Optional `tags`
  cannot override the fixed Name or service tags.
- `query_role_arn`, `association_id`, `workspace_arn` and `query_url` identify
  the query target. `binding` adds cluster ARN, cluster name, namespace and
  ServiceAccount. Establish readiness separately.

The policy permits queries, series, labels and metric metadata on the selected
workspace. Ingestion and RemoteWrite belong to `amp_ingest_identity`.
SNS notifications need separate authorization. No secret access, static keys,
IRSA fallback or role chaining is provided.

## Adoption gates

B09 must project existing Selection. B10 must verify same-scope V2 receipts
and association uniqueness across states. Bind the workspace before the identity,
then the Grafana release. Wait for runtime readiness before Terraform
`grafana_alerting` configures the datasource and SLO resources.

Verify provider identity, effective role policies, Pod Identity Agent availability,
all four session tags and node metadata isolation. AWS admin file delivery needs
a separately scoped solution. Never create a second association for this tuple
or combine permissions without explicit approval.

Grafana chart 14.6.1 and app 13.3.2 are source candidates. Require an approved
private image with a pinned signed AMP plugin. Use default authentication,
the scope region and the exact query URL. Verify plugin compatibility and
credentials independently. No automatic plugin downloads or fallback.

## References

- [AMP service authorization](https://docs.aws.amazon.com/service-authorization/latest/reference/list_amp.html)
- [Standalone Grafana queries](https://docs.aws.amazon.com/prometheus/latest/userguide/AMP-onboard-query-standalone-grafana.html)
- [AMP plugin configuration](https://grafana.com/docs/plugins/grafana-amazonprometheus-datasource/latest/configure/)
- [AWS provider 6.72.0 association](https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/website/docs/r/eks_pod_identity_association.html.markdown,)
