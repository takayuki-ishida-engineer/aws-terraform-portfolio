# sample-api (pre-implementation, local branch)

Kustomize base, selection components and DEV/STG/PROD overlays for the application
tier of Architecture Option C. Application Pods run only on the Karpenter application
NodePool (`kubernetes/gitops/karpenter/`), spread across zones and nodes, scaled by an
HPA, protected by a PodDisruptionBudget during Karpenter consolidation, limited by a
NetworkPolicy and reached only through the existing mutual-TLS Istio gateway. Nothing
is rendered or applied from this branch.

## Ownership

| Object | Owner |
| --- | --- |
| Namespace `${project}-app`, ServiceAccount `${project}-application`, STRICT `PeerAuthentication`, namespace default-deny `AuthorizationPolicy` and `NetworkPolicy` | platform (`kubernetes/platform/istio/application-security.yaml`) |
| Gateway `${project}-ingress/${project}-backend` | platform (`kubernetes/platform/ingress/gateway.template.json`) |
| Deployment, Service, HPA, PDB, allow `NetworkPolicy`, `VirtualService`, workload `AuthorizationPolicy` (all `${project}-sample-api`) | this base |
| AWS identity of `${project}-application` (Pod Identity: secret read, IAM DB auth) | `infra/modules/workload_identity` via the `platform-addons` root |

## Effective settings

| Setting | DEV | STG | PROD |
| --- | --- | --- | --- |
| Replicas / HPA range | 1 / 1-3 | 2 / 2-6 | 3 / 3-12 |
| Zone spread | ScheduleAnyway (single AZ pool) | DoNotSchedule | DoNotSchedule |
| PDB | maxUnavailable 1 | minAvailable 1 | minAvailable 2 |
| Application Signals annotation | `inject-java: "true"` | none | none |
| Secret delivery component | `secrets-aws` | `secrets-aws` | `secrets-aws` |
| Metrics component | `metrics` | `metrics` | `metrics` |
| Database component | none (database null) | `database-iam` | `database-iam` |

Components follow the Technology Selection defaults: `secrets_management =
aws_secrets_manager` selects `components/secrets-aws` (Secrets Store CSI driver with
the AWS provider, Pod Identity, file mount only); `hashicorp_vault` selects
`components/secrets-vault` instead (Vault Secrets Operator Secret `app-config`). Both
mount at `/mnt/secrets`. `prometheus_collector = true` selects `components/metrics`.
`opentelemetry_adot = true` selects `components/tracing` (pass 7, every overlay): Java
agent injection by the OpenTelemetry operator, `service.name` sample-api,
`service.namespace` `${project}-app` and `deployment.environment.name` from the overlay
(`DEPLOYMENT_ENVIRONMENT`). With the AppDynamics route the same attributes name the
AppDynamics application and tier.
`components/database-iam` (pass 6, unverified) passes the non-secret IAM-auth
connection settings (`db_host`, `db_name`, `db_user` placeholders, port 5432,
`ca-central-1`) to the application of [`apps/sample-api`](../../../apps/sample-api/README.md);
an overlay includes it once the database root is applied (not in DEV, whose
database stays null).

## Placeholders

Substituted by Flux `postBuild.substituteFrom` from a reviewed non-secret ConfigMap,
or pre-rendered for Argo CD: `project`, `app_image` (an ECR `@sha256:` digest
reference), `vpc_cidr`, `backend_hostname`, `trust_domain`, `app_secret_arn`,
`prometheus_release`, `prometheus_namespace`. `backend_hostname` and `trust_domain`
are the existing platform runtime inputs.

## Application contract

Container port 8080 (`http`), `/healthz/ready`, `/healthz/live`, Prometheus metrics at
`/metrics` on the same port, a writable `/tmp` only, and the secret file
`/mnt/secrets/app-config`. Database access uses IAM database authentication: the
application requests a token for its database user with the Pod Identity credentials
and connects over TLS with certificate verification (`database_access` client TLS
contract); it never receives the master secret.

## Blockers

- No application image exists yet (`kubernetes/images.lock.json` holds only Istio and
  LBC images). The source that implements the contract above is
  [`apps/sample-api`](../../../apps/sample-api/README.md) (pass 6, never built); its
  digest is registered under the A6 `synthetic-app` purpose once built and signed.
- The NetworkPolicy needs the VPC CNI network policy agent enabled.
- NP-2B stays PAUSED; these allow rules are a candidate for that review, not an
  activation.
- The application secret ARN and database user are environment inputs.
