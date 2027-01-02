# External dependencies

[Architecture guide](README.md) · [Known limitations](../known-limitations.md)

These entries describe the target design at `418f5407`. They do not establish live connectivity or authorize activation.

| Legacy ID | Source | Destination | Connection or condition | Scope | Related design IDs | Source context at 418f5407 |
| --- | --- | --- | --- | --- | --- | --- |
| R1 | AWS Load Balancer Controller | ELB API | Register or deregister target IPs through the API. The controller is outside the request path. | Target design. Live connectivity unverified. | B112, B113 | infra/modules/private_ingress/iam.tf |
| R2 | TargetGroupBinding | Target group | The ARN identifies the target group. serviceRef selects the gateway service and port. | Target design. Live connectivity unverified. | B112 | kubernetes/platform/ingress/target-group-binding.template.json |
| R3 | Zonal NLB node | Gateway pod IP | TCP 8443 with TLS passthrough. TCP health checks use the traffic port. A healthy target does not establish application readiness. | Target design. Live connectivity unverified. | B110 | infra/modules/private_ingress/main.tf |
| R4 | Karpenter controller | EC2 API | Conditional provisioning. The installation candidate is blocked with install=false. | Target design. Live connectivity unverified. | B142, B143 | kubernetes/gitops/karpenter/m2a-selection.json |
| R5 | Worker runtime | ECR and S3 | Use distinct interface and gateway endpoint paths for registry calls and layers. | Target design. Live connectivity unverified. | ECR-01, ECR-02, ECR-04 | infra/services/prod/ca-central-1/network/variables.tf |
| R6 | Worker kubelet | Private Kubernetes API | HTTPS 443 inside the VPC. The EKS management API is separate. | Target design. Live connectivity unverified. | B120, B121 | infra/catalog/network-flows.json FL-EKS-01 |
| R7 | PCA issuer controller | AWS Private CA | Certificate issuance requires an approved request, an issuer and role permissions. Endpoint availability alone is insufficient. | Target design. Live connectivity unverified. | B080, B148, B284 | infra/services/prod/ca-central-1/network/variables.tf |
| R8 | EBS CSI driver | EC2 / EBS | Provision or attach a volume in the worker AZ. The CSI node component and controller have distinct responsibilities. | Target design. Live connectivity unverified. | B145–B147 | infra/modules/eks_cluster_addons/main.tf |
| R9 | CloudWatch agent / Fluent Bit | CloudWatch | Application metrics, container logs and Kubernetes events have separate producers. | Target design. Live connectivity unverified. | B214 | infra/catalog/network-flows.json FL-OBS-02 |
| R10 | ADOT collector | Selected exporter | The destination depends on the selected profile. PROD AppDynamics exports the OTIG route only. | Target design. Live connectivity unverified. | B215–B217, B225–B228 | infra/services/prod/ca-central-1/technology-selection/main.tf |
| R11 | dbt workload | Redshift Serverless / S3 | The Redshift SQL path uses TCP 5439. A Kubernetes CronJob template and a separately gated MWAA pod operator exist. Direct dbt access to S3 is conditional. | Target design. Live connectivity unverified. | B262–B265 | infra/catalog/app-connections.json |
| R12 | Workload identity | STS or EKS Auth API | IRSA uses STS. Pod Identity uses the node agent and EKS Auth. Verify the service account and selected mode per workload. | Target design. Live connectivity unverified. | B037–B041, B280–B282 | infra/catalog/app-connections.json |
| R13 | Datadog agents | Datadog SaaS | The Datadog APM profile is the PROD default. Agent communication inside the cluster does not prove SaaS delivery. | Target design. Live connectivity unverified. | B224 | infra/catalog/network-flows.json FL-OBS-12 |
| R14 | NLB listener | IP target group | Forward TCP 443 to registered targets on TCP 8443. TLS terminates at the Istio gateway. | Target design. Live connectivity unverified. | B109 | infra/modules/private_ingress/main.tf |
| R15 | IP target group | Gateway pod IP | Target registration is an association. Client packets go from the NLB node to pod IPs. | Target design. Live connectivity unverified. | B110, B111 | kubernetes/platform/ingress/target-group-binding.template.json |
| GitOps Fetch | EKS Argo CD capability | Git repository | Fetch desired state when Argo CD owns the workload. Flux has a separate fetch path. | Target design. Live connectivity unverified. | B149, B151 | infra/modules/argocd_delivery/main.tf |
| GitOps Sync | EKS Argo CD capability | Private Kubernetes API | Reconcile approved objects under scoped access. A workload cannot have two GitOps owners. | Target design. Live connectivity unverified. | B150, B152 | infra/modules/argocd_delivery/main.tf |
