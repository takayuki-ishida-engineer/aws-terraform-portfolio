# sample-api (pre-implementation, local branch)

Kustomize base and DEV/STG/PROD overlays for the application tier of Architecture
Option C: application Pods run only on the Karpenter application NodePool
(`kubernetes/gitops/karpenter/`), spread across zones and nodes, scaled by an HPA,
protected by a PodDisruptionBudget during Karpenter consolidation, and limited by a
NetworkPolicy. Nothing is rendered or applied from this branch.

| Setting | DEV | STG | PROD |
| --- | --- | --- | --- |
| Replicas / HPA range | 1 / 1-3 | 2 / 2-6 | 3 / 3-12 |
| Zone spread | ScheduleAnyway (single AZ pool) | DoNotSchedule | DoNotSchedule |
| PDB | maxUnavailable 1 | minAvailable 1 | minAvailable 2 |
| Application Signals annotation | `inject-java: "true"` | none | none |

Placeholders (substituted by Flux `postBuild.substituteFrom`, or pre-rendered for
Argo CD): `PROJECT`, `APP_IMAGE` (an ECR `@sha256:` digest reference),
`INGRESS_NAMESPACE`, `VPC_CIDR`.

Blockers: no application image exists in the repository (`kubernetes/images.lock.json`
holds only Istio and LBC images); the container port 8080 and the `/healthz/ready`
and `/healthz/live` paths are a contract the application must implement; the NetworkPolicy
needs the VPC CNI network policy agent enabled; the gateway-to-application route is
not wired to the existing NP-2B ingress design, which stays PAUSED.
