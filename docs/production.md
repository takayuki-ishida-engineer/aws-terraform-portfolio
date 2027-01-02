# PROD architecture and Terraform roots

[Source baseline · 418f5407](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/418f540774234c9537ca696085c1a0723c119351) · AWS · Canada Central (`ca-central-1`)

PROD is the reference configuration for this portfolio. Its 26 Terraform roots separate infrastructure ownership, configuration choices and integration boundaries. The count describes source directories. It says nothing about how many services are running. No AWS deployment, production qualification or live recovery exercise is claimed.

See [known limitations](known-limitations.md) for the corrections made since this source and for the open items, and [the architecture guide](architecture/README.md) for the four design tables.

See the [STG and DEV guide](environment-guide.md) for proposed differences and prerequisites.

## Find the owner of a change

Start in [the PROD root directory](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/418f540774234c9537ca696085c1a0723c119351/infra/services/prod/ca-central-1). Read the root's `main.tf` or `main.tf.json` for the call site, then follow its local source path into [modules](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/418f540774234c9537ca696085c1a0723c119351/infra/modules) or [stacks](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/418f540774234c9537ca696085c1a0723c119351/infra/stacks). A shared module can affect more than one caller. The table groups roots by responsibility, without prescribing an execution order.

| Responsibility | Root directories | What to inspect |
|---|---|---|
| State and storage | `tfstate`, `storage` | State bucket bootstrap and backend eligibility versus purpose-specific S3 buckets and delivery references |
| Identity and keys | `access`, `kms`, `developer-access` | Organization guardrails, IAM account policies, key boundaries and the separate developer access path |
| Network and perimeter | `network`, `network-protection`, `edge` | VPC routing and endpoints, DNS and network firewalls, prepared origin inputs |
| Compute | `platform`, `platform-addons`, `ec2-service` | EKS and node settings, cluster extensions and an EC2 Auto Scaling service |
| APIs | `api`, `serverless-api` | REST and Cognito settings versus serverless artifact and deployment bindings |
| Data and retention | `database`, `data-streaming`, `data-warehouse`, `backup` | PostgreSQL, streaming and warehouse stacks, backup plan inputs |
| Operations | `security-baseline`, `observability`, `ops-automation`, `cost-guardrails` | Security and telemetry stacks, automation and cost controls |
| Artifact and secret integrations | `registry`, `artifactory`, `vault-config` | ECR image inventory, JFrog repositories and OIDC, Vault configuration candidates |
| Selection and external systems | `technology-selection`, `external-services` | Selected capabilities, blockers and provider-specific integration paths |

## Trace a dependency from VPC to EKS

The [dependency catalog](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/infra/catalog/dependencies.json) separates base resources from readiness. Each edge identifies a producer, a consumer and an interface. This distinction matters when two roots exchange information in both directions.

1. **Build the network model.** The `network` root passes the VPC CIDR, private and public subnet maps, per-AZ routing, NAT configuration, inspection settings and endpoint inputs to the VPC module. E001 and E002 expose the base network to the DNS and firewall phases of `network-protection`.
2. **Establish the protected route dependency.** E003 supplies a DNS policy reference to the firewall phase. E004 and E005 carry firewall readiness back toward `network:protected-routes`. E006 also requires the base network. A VPC identifier alone cannot establish that inspection is ready.
3. **Check the platform inputs.** E007 and E008 combine network and route readiness. E009 supplies the resulting network interface to `platform:base`. The platform also has key, identity and backend dependencies (E017, E018 and E075). Its EKS module takes `network_reference`, subnet keys, Kubernetes version, service CIDR, node group settings, namespace access, encryption keys and deletion protection.

These edges express configuration prerequisites. They do not describe packet flow or prove that a firewall inspected traffic. To examine intended connectivity, use [network flows](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/infra/catalog/network-flows.json) alongside the actual routing and policy source.

## State and trust boundaries

The [bootstrap root](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/infra/services/prod/ca-central-1/tfstate/main.tf) lists 19 roots eligible for an optional S3 backend with one state key per root. Its own bootstrap state and six additional roots remain local-only under this contract. Those six are `artifactory`, `cost-guardrails`, `external-services`, `storage`, `technology-selection` and `vault-config`. The checked-in `network/backend.tf` declares a local backend. Eligibility does not establish that state has been migrated.

Keep credentials, state and account-specific inputs separate across environments. The platform exposes distinct inputs for the bootstrap administrator, namespace access and workload or controller permissions boundaries. The API root checks a private integration candidate against scoped inputs, separate certificate roles and a versioned trust store. These checks document the intended separation of duties. They cannot attest to live IAM grants or TLS behavior.

## Read candidate outputs conservatively

- **Images.** `registry` reads `kubernetes/images.lock.json` for image purposes and `kubernetes/image-generations.json` for add-on approvals. A repository declaration does not show that an image was published, signed or rolled out.
- **Application artifacts.** In `serverless-api`, the artifact candidate reports `INPUT_REQUIRED` when the receipt is absent and `BLOCKED` otherwise. Its activation flag remains false. Binding checks cover scope, generation and review evidence.
- **Technology choices.** The selection projection in `technology-selection` explicitly blocks activation. For example, the current AMP binding requires a Prometheus collector. Provider integrations in `external-services` include Datadog, Grafana, Elastic and PagerDuty. A module call alone provides no evidence of a configured tenant, delivered alert or successful external connection.

Use these examples to distinguish a declared resource, a validated input and an observed outcome. Live access, service activation, cost, failover and restore behavior remain unverified for this baseline.

## Follow a request through the target design

The diagram distinguishes a user request from a controller changing configuration. Route 53 answers a DNS query. The client sends HTTPS to CloudFront. The web ACL attaches to the distribution and the viewer certificate authenticates the CloudFront endpoint to the client. Neither adds a forwarding hop.

The regional REST API design sends a private integration through VPC Link V2 to an internal network load balancer. Its TCP 443 listener targets gateway pod IPs on port 8443. A controller maintains target registration through the ELB API. A successful registration alone would not prove that an application can answer requests. In particular, the stage client certificate behavior on this integration remains unverified. Treat viewer TLS, origin authentication and mesh mTLS as separate controls.

The serverless path uses an HTTP API invoking Lambda. It has its own authorization, execution role and artifact requirements. A check of this path says nothing about EKS ingress.

## Kubernetes delivery and telemetry

The reference diagram details one availability zone. The base managed node group spans both zones in one cluster. Separate zonal groups are optional. Namespace boundaries describe responsibility within that cluster. They do not establish separate clusters or accounts.

| Decision | Source to inspect | What still needs evidence |
|---|---|---|
| Use managed Argo CD | [Delivery module](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/infra/modules/argocd_delivery/main.tf) | The module documents broad capability permissions. It requires an admission receipt before use. Confirm restrictions on actual workload namespaces before relying on them. |
| Choose Flux instead | [Kustomization template](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/kubernetes/gitops/flux/kustomizations.template.yaml) | Platform reconciliation precedes node configuration and application reconciliation. Inspect each service account. Never assign both reconcilers the same objects. |
| Pull a private image | [Image lock](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/kubernetes/images.lock.json) | Distinguish registry authorization, manifest access and S3 layer retrieval. A digest alone cannot prove reachability or approval. |
| Route telemetry | [Technology selection](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/418f540774234c9537ca696085c1a0723c119351/infra/services/prod/ca-central-1/technology-selection/) | Follow the selected collector, destination and tenant separately. Check source identity, credentials and alert delivery before claiming monitoring coverage. |

For example, an application trace, a Prometheus metric and a log event can reach different systems. The design separates APM from log analytics and from search used by the data platform. A selected APM profile does not select a log backend. In the technology matrix, OR identifies alternatives, AND groups components that can coexist, OPTIONAL adds a capability and CONTEXT explains an existing decision.

## Who can change the system?

[The evidence ledger guard case](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/docs/AI_Assisted_Platform_Engineering.md) follows a blocked update through a proposed change, regression checks and review. AI assistance can prepare changes and explain failures. A separate reviewer checks the actual diff and the owner decides whether to merge. A failed check returns the affected change for correction. No proposal grants deployment access.

A larger team could reuse the same split with one writer per change, read-only context pinned to a revision and independent comparison against the reviewed output. Identity federation, runner permissions, provider versions and evidence retention still depend on the receiving environment. This is a transfer pattern, not a measured productivity result.

## CI and release evidence

The [source adopted through PR #148](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/pull/148) is the reference for this guide. The squash commit is [`418f5407`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/418f540774234c9537ca696085c1a0723c119351). Its Git tree is `b16f92bbd48fa94ee26e6fc49e15a15d4c0c48ca`. A squash creates a new commit, so the tree identifies the file contents to compare with the tested candidate.

| Recorded result for PR #148 | What it establishes |
|---|---|
| [PR Safety CI, FULL mode](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/actions/runs/52430047193) passed | The pull request passed the full selection of checks for its tested revision. |
| [AWS Emulator offline contracts](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/actions/runs/52430047195) passed | The contract checks ran against the proposed change. They do not exercise a resource lifecycle. |
| [Post-merge run](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/actions/runs/52433847389) passed | The workflow reported success on the adopted change. |

The historical offline assessment covered 65 check IDs. It reused 55 earlier results and reran 10 checks. These figures apply only to the assessed revisions. Subsequent unpublished work is outside this baseline.

### How to read a new pull request

1. Match the base, head and changed paths to the proposed scope. Check the effective branch rules and required checks in GitHub. Workflow files alone cannot prove which protections were active.
2. Inspect the plan in [PR Safety CI](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/.github/workflows/pr-safety-ci.yml). An unmapped path stops selection. A green **IMPACT** result covers selected checks only. A successful **FULL** result on the exact head covers the configured full check set for that revision.
3. If a milestone requires full validation and only IMPACT ran, the owner must authorize and dispatch [Terraform offline CI](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/.github/workflows/terraform-offline-ci.yml) for the same PR branch and head. Check the run attempt, mode and conclusion. Reassess any changed head.
4. The owner squashes only after independent review, resolution of blocking findings and successful required checks. Compare the resulting tree and parent with the reviewed change, then check the applicable push workflows and published files.

The [emulator run ledger](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/docs/evidence/emulator-runs/index.md) records separate exercises. Historical DEV network and API results apply to the revisions and scenarios listed there. A full emulator lifecycle on the reference commit remains unverified. There is no claim of live AWS or EKS operation, recovery time, throughput or operating cost.

## Security response and recovery limits

The [PROD security baseline](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/infra/services/prod/ca-central-1/security-baseline/threat-response.tf) leaves the response path inactive. Its design addresses automated attacks, including agent-driven activity such as ARTEX. The following example describes intended behavior. The portfolio has not demonstrated live alert delivery, containment or recovery.

| Stage | Intended behavior |
|---|---|
| Prevent | Limit access through identity boundaries, network controls and instance metadata protections. These controls have distinct prerequisites. |
| Detect | Route security events to an intake queue. Correlate evidence by subject and avoid treating duplicate observations from one log as independent signals. |
| Decide | A tool name alone prompts investigation. The investigator checks expected administration and source evidence. The decision function cannot change the target. A missing response to a notification never grants permission. |
| Contain | The responder reviews the target and service impact. The design separates decision and execution roles, limits automated actions and requires a record of the prior state. |
| Recover | On a suspected false positive or partial failure, halt further operations, preserve the incident record and involve the service owner. Review the recorded changes and verify recovery before considering reactivation. |

See the [response design and operator responsibilities](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/docs/threat-response.md). Known gaps remain in the response path. The presence of Terraform definitions and offline fixtures does not establish that permissions, notification delivery, false-positive handling or rollback work together in an account. Resolve the outstanding findings and reassess these controls before any deployment.
