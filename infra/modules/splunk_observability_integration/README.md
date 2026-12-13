# splunk_observability_integration (pre-implementation, pass 11)

This module holds Splunk Observability Cloud's side of `apm = splunk_observability_cloud`.
The collector is `kubernetes/gitops/alternatives/apm/splunk-otel-values.template.yaml`.

| Resource | Purpose |
| --- | --- |
| `signalfx_aws_external_integration` | Issues the Splunk AWS principal and the external ID |
| `module.role` | `<project>-<env>-role-splunkobs`, trusted with that principal and external ID. Its actions are the portfolio-relevant subset of the documented policy |
| `signalfx_aws_integration` | Regions, poll rate, namespace sync rules and the large-volume check |
| `signalfx_detector` × 4 | Error percentage and p90 latency (APM), container restarts and failed dbt Job pods |

## Effective configuration

| Setting | Value | Source | Reason |
| --- | --- | --- | --- |
| Poll rate | 300 s (inactive metrics 1200 s) | Module Default / Module Fixed | Matches basic CloudWatch resolution and keeps cost low |
| AWS usage import | off | Module Fixed | Cost Optimizer is not in scope |
| Large-volume check | on | Module Fixed | Protects the org's data limits |
| Namespaces | ALB, NLB, API Gateway, RDS, DynamoDB, Lambda, Kafka, NAT Gateway | Module Default | Only services the portfolio runs |
| Error % warning / critical | 2 / 5 over 10 min | Module Default | Portfolio SLO candidate |
| p90 warning / critical | 0.5 s / 1 s over 10 min | Module Default | Splunk APM publishes p90/p99 duration MetricSets, so p90 replaces p95 here |
| Detector max delay | 60 s | Module Fixed | Tolerates late data points without missing alerts |

External inputs:
- the org access token (`SFX_AUTH_TOKEN`) and the realm API URL in the operator
  environment;
- notification targets, configured in Splunk Observability Cloud.

NOT_VERIFIED:
- the MetricSet and Kubernetes metric names (`service.request.count`,
  `service.request.duration.ns.p90`, `k8s.container.restarts`, `k8s.job.failed_pods`)
  against the deployed collector version.

## AWS connection ordering

The external integration supplies the principal and external ID before role
creation. The final AWS integration depends on the complete role module,
including its read and explicit-deny policies. Terraform ordering alone
cannot guarantee IAM propagation or vendor access. The vendor principal,
realm session token and metric coverage require the approved vendor contract.
Runtime access remains NOT_VERIFIED.
