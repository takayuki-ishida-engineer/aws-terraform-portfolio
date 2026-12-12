# cloudwatch_observability_addon (pre-implementation, local branch)

Installs the `amazon-cloudwatch-observability` EKS add-on with an EKS Pod Identity
role, for Technology Selection APM `cloudwatch_application_signals` (DEV default)
and Container Insights. Not wired into a root; nothing here was planned or applied.

| Setting | Value | Source |
| --- | --- | --- |
| `addon_name` | `amazon-cloudwatch-observability` | Module Fixed |
| Pod Identity service account | `cloudwatch-agent` (namespace `amazon-cloudwatch`, add-on managed) | Module Fixed |
| Role name | `<prefix>-role-cloudwatch-agent` | Module Fixed |
| Managed policies | `CloudWatchAgentServerPolicy`; `AWSXRayWriteOnlyAccess` when `application_signals` | Module Fixed |
| `addon_version` | required, `vX.Y.Z-eksbuild.N`, at least v3.1.0 | Root Override (required) |
| `application_signals` | `true` | Module Default |
| `enhanced_container_insights` | `true` | Module Default |
| `agent_resources` | `null` (add-on defaults) | Module Default |
| Conflict resolution | `NONE` on create and update | Module Fixed |

`configuration_values` is the documented JSON:
`agent.config.logs.metrics_collected.{application_signals, kubernetes.enhanced_container_insights}`
and `agent.config.traces.traces_collected.application_signals`.

Evidence (AWS documentation, read 2026-12-11): "Install the CloudWatch agent with
the Amazon CloudWatch Observability EKS add-on or the Helm chart"; "Enable
Application Signals on Amazon EKS"; Terraform `aws_eks_addon`
`pod_identity_association`.

Dependencies and residual risk:
- Requires the Pod Identity Agent add-on (`infra/modules/eks_cluster_addons`, platform-addons root input `eks_cluster_addons`).
- The exact add-on version per Kubernetes version comes from
  `aws eks describe-addon-versions`, which is a real AWS call and was not made.
- Auto-instrumentation needs the workload annotations from output
  `instrumentation_annotations`. `manager.applicationSignals.autoMonitor` is not used
  because its schema was not confirmed from a primary source.
- Outputs: `addon_arn`, `agent_role_arn`, `instrumentation_annotations`.
