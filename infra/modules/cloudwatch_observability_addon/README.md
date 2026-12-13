# cloudwatch_observability_addon (pre-implementation, local branch)

The candidate configures the `amazon-cloudwatch-observability` EKS add-on with an EKS Pod Identity
role, for Technology Selection APM `cloudwatch_application_signals` (DEV default)
and Container Insights. DEV preimpl-observability.tf wires this module behind
a null-only M2a gate. No deployment or compatibility is established.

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
- Require separately approved evidence for the exact Kubernetes and add-on
  version and its complete configuration schema.
- The root derives application_signals from the v1 selection_reference APM.
  Only cloudwatch_application_signals requests it. The compatibility boolean
  defaults true and must explicitly match false for external APM. The Terraform
  hash checks internal consistency only. It cannot authorize selection.
- instrumentation_annotations returns keys for caller value "true" when
  requested and an empty map otherwise. Omission cannot establish that AWS
  webhooks or Auto Monitor are disabled. Block external coexistence until
  version-specific exclusion is proven with exclusive instrumentation and
  independent baseline Container Insights and log coverage preserved.
- B09/B10 selection and trusted same-scope V2 binding, activation and testing
  remain blocked. No fallback to native instrumentation.
- Outputs: `addon_arn`, `agent_role_arn`, `instrumentation_annotations`.
