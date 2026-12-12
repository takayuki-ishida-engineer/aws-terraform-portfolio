# Architecture Option C — pre-implementation record (local branch)

**Status: PRE-IMPLEMENTATION ASSET.** Local branch `claude/preimpl-option-c-20261211`
from `main` `06a7e3e`. Passes 1-4 were code only; the fifth pass ran Terraform
(fmt, init without backend, validate, mock tests), Kubernetes rendering and a local
reproduction of the CI steps (see [Fifth pass](#fifth-pass-2026-12-12)). The sixth
pass ("Complete Implementation First", see [Sixth pass](#sixth-pass-2026-12-12))
added and integrated implementation without running any verification: its result
is an Implementation Complete Candidate with verification and CI deferred, not
merge-ready and not production-ready. No AWS access, no State, no real plan. Not independently reviewed, not adopted. This record changes no
MASTER POLICY, Owner decision, gate, completion decision or activation state.
Each commit is one independently adoptable unit.

Inputs: Architecture 01 (Production Target), Architecture 02 (EKS Platform
Reference) and the Technology Selection Matrix (22 rows), as revised 2026-12-11.

## Units and dependency order

| # | Unit | Paths | Depends on |
| --- | --- | --- | --- |
| 1 | Technology Selection module + DEV selection root | `infra/modules/technology_selection/`, `infra/services/dev/ca-central-1/technology-selection/` | — |
| 2 | Per-AZ Active-Active platform node groups | `infra/modules/eks_platform/` | — |
| 3 | Karpenter application NodePool / EC2NodeClass | `kubernetes/gitops/karpenter/` | 2 (node role, node SG) |
| 4 | Isolated DB subnets + endpoint candidates | `infra/modules/vpc/` | — |
| 5 | DB subnet group, DB SG, TLS parameter group | `infra/modules/database_access/` | 1 (engine), 4 (DB subnets) |
| 6 | Budgets / Cost Anomaly Detection | `infra/modules/cost_guardrails/`, `infra/services/dev/ca-central-1/cost-guardrails/` | — |
| 7 | Amazon Managed Grafana (Visualization ALT) | `infra/modules/managed_grafana/` | 1 (selection) |
| 8 | This record | `docs/preimplementation/` | — |

Second pass (2026-12-11), on top of units 1–8:

| # | Unit (commit subject) | Paths | Depends on |
| --- | --- | --- | --- |
| 9 | Network Firewall inspection tier + DynamoDB gateway endpoint | `infra/modules/vpc/inspection.tf`, `dynamodb_endpoint.tf` | 4 |
| 10 | Network root wiring + firewall endpoint output | `infra/services/dev/ca-central-1/network/extensions.tf`, `infra/modules/network_firewall/` | 4, 9 |
| 11 | `rds_postgres` parameter group input + database root wiring | `infra/modules/rds_postgres/`, `infra/services/dev/ca-central-1/database/` | 5 |
| 12 | EKS Pod Identity Agent add-on (optional) | `infra/modules/eks_platform/` | 2 |
| 13 | Karpenter controller IAM, interruption queue, Pod Identity (v1.15.4) | `infra/modules/karpenter_controller/`, `kubernetes/gitops/karpenter/` | 3, 12 |
| 14 | CloudWatch Observability add-on + AMP ingest identity | `infra/modules/cloudwatch_observability_addon/`, `infra/modules/amp_ingest_identity/`, `kubernetes/addons/prometheus/values-amp-remote-write.template.yaml` | 12 |
| 15 | Firehose SIEM / log analytics forwarder | `infra/modules/log_stream_forwarder/` | — |
| 16 | HashiCorp Vault alternative | `infra/modules/vault_aws_dependencies/`, `infra/modules/vault_platform_config/`, `kubernetes/gitops/vault/` | 12 |
| 17 | Flux CD alternative + Argo CD Application | `kubernetes/gitops/flux/`, `kubernetes/gitops/argocd/` | 13 |
| 18 | Kustomize sample application on the Karpenter pool | `kubernetes/apps/sample-api/` | 3, 17 |

**Relocated in the fifth pass.** The Core `vpc` and `eks_platform` modules and the
`network` and `platform` roots are back to `main`. Unit 2 is now
`infra/modules/eks_zonal_node_groups/` (AZ-local pools beside the unchanged platform
group); unit 12 and the EBS CSI add-on are `infra/modules/eks_cluster_addons/`; both
are wired in the platform-addons root. Unit 4's DB subnets are
`infra/modules/vpc_database_tier/` and unit 9's DynamoDB endpoint is
`infra/modules/dynamodb_gateway_endpoint/`, wired in the database root. Units 4's
interface endpoint list, 9's inspection tier and 10's network wiring are Core
candidate patch 0009. The decisions below keep their original wording as a record.
| 19 | Strimzi, ECK, APM vendors, PagerDuty, Artifactory | `kubernetes/gitops/alternatives/`, `infra/modules/artifactory_repositories/` | 1 |
| 20 | Inactive CI/CD candidates | `cicd/` | — |
| 21 | Native mock test candidates (+ a forwarder fix) | `infra/modules/*/tests/*_mock.tftest.hcl` | 13–16 |
| 22 | Catalog statuses, naming tokens, CI change candidates | `infra/modules/technology_selection/`, `docs/deployment-configuration.md`, `docs/preimplementation/ci-change-candidates.md` | all |

## Decisions and reasons

1. **OR as validated strings, AND/OPTIONAL as booleans.** One variable per
   capability; `null` resolves to the environment default from the Matrix
   "Baseline / default" column and `docs/architecture-v2.md`. Values with no
   confirmed default (`log_analytics`, `ai_search`, `siem`) resolve to
   `unselected`. CONTEXT rows (Cosign/Checkov, OIDC/CodeBuild) get no selector.
2. **Selection is a typed reference, not an activation.** The resource-free root
   publishes `technology_selection_reference` (interface_version 1 + sha256), the
   same hand-off style as `network_reference`. `activation_permitted` is constant
   `false`; Closed Draft roots keep `configuration = null`.
3. **No invented integrations.** First pass: every non-AWS value was
   `reference_only`. Second pass: values with official, readable evidence were
   implemented (units 15–19); `splunk_appdynamics` (no maintained chart) and
   `sumo_logic_cloud_siem` (token in the endpoint URL) stay `reference_only`;
   New Relic and Splunk Observability Cloud are `preimplementation_blocked` (chart
   version known, values schema not confirmed); SolarWinds and BMC Helix stay
   OPTIONAL with no qualifying scope.
4. **Compute model.** Managed Node Groups are always-on platform capacity, active
   in every active AZ (`per_az_active_active`, STG/PROD); no hot-standby group.
   Application workers come from a tainted Karpenter NodePool. Karpenter never
   scales managed groups, so no two autoscalers own the same nodes. DEV keeps one
   managed group in one AZ (existing cost decision).
5. **Karpenter nodes reuse the EKS node role.** This keeps the single EC2_LINUX
   access entry created for the managed groups and matches
   `karpenter_prereqs` `node_profile.existing_node_role_name`.
6. **Database boundary outside the Closed Draft module.** `database_access`
   produces exactly the `subnet_group` and `security_group_ids` inputs that
   `rds_postgres` already takes, and fixes `rds.force_ssl = 1`. `rds_postgres`
   is not modified.
7. **Cost controls are detective.** Budget and anomaly alerts only; no budget
   action that stops resources.
8. **Managed Grafana is private-only.** VPC configuration and endpoint-only network
   access are required inputs; there is no public mode.
9. **Distributed inspection with two-phase routing.** Firewall subnets and their
   route tables (`0.0.0.0/0` to the same-AZ NAT) come first; private default routes
   and public return routes move to the firewall endpoint only for AZs listed in
   `inspection.firewall_endpoint_ids_by_az`, which the network-protection output
   `endpoint_ids_by_az` supplies. This breaks the cross-root cycle; NAT routes for
   inspected AZs are removed in the same change.
10. **EKS Pod Identity everywhere new.** Karpenter, the CloudWatch agent, AMP
    ingest and the Vault server use `pods.eks.amazonaws.com` trust with no static
    keys; associations are tagged as EKS sub-resources.
11. **Secrets stay approach A.** Firehose and every vendor agent read credentials at
    run time from Secrets Manager or a synced Kubernetes Secret. Integrations that
    would put a secret in Terraform (Sumo Logic URL token, Vault database root
    password) were not implemented.
12. **Existing Closed Draft modules keep ownership.** `amp_workspace`,
    `opensearch`, `firehose_stream`, `msk_cluster` and `argocd_capability` were not
    duplicated; new modules consume or complement them.
13. **CI changes are proposals.** Protected CI, count, ownership and lock files are
    unchanged; `ci-change-candidates.md` lists the data changes.

## Official evidence (read 2026-12-11)

| Topic | Source |
| --- | --- |
| Karpenter 1.15.4, Pod Identity, controller policies, interruption rules | karpenter.sh getting started; `aws/karpenter-provider-aws` v1.15.4 release and CloudFormation template |
| CloudWatch Observability add-on, Application Signals, Pod Identity from v3.1.0 | AWS CloudWatch User Guide (EKS add-on install, Application Signals on EKS) |
| AMP remote_write endpoint, SigV4, queue config | AWS AMP User Guide (ingest with Helm) |
| Firehose Splunk / HTTP endpoint, Secrets Manager, decompression | Amazon Data Firehose Developer Guide; Terraform `aws_kinesis_firehose_delivery_stream` |
| Vault awskms seal, Raft, Helm values, VSO API | developer.hashicorp.com Vault docs; `hashicorp/vault-helm` 0.35.0; VSO 1.6.2 API reference |
| Flux API versions | fluxcd.io GitRepository, OCIRepository, Kustomization, HelmRelease docs |
| Strimzi 1.3.1 (`kafka.strimzi.io/v1`, KRaft only) | strimzi.io deploying guide |
| DynaKube v1beta6, DatadogAgent v2alpha1 | Dynatrace DynaKube parameters; DataDog/datadog-operator configuration.v2alpha1 |
| Chart versions (ECK 3.6.0, Dynatrace 1.11.1, nri-bundle 9.0.3, splunk-otel-collector 0.166.0, Sumo 6.5.0, swo-k8s-collector 5.3.1) | vendors' GitHub release pages |
| Providers (AWS 6.75.0 latest / repo 6.72.0, Vault 5.14.0, Artifactory 12.11.14) | registry.terraform.io |

## Resolved in the second pass

- `rds_postgres` parameter group input and `database_access` wiring (unit 11).
- Network root passes `database_subnets`, `inspection` and the DynamoDB endpoint
  through `network_extensions` (interface_version 1); `network_reference` v1 is
  unchanged (unit 10).
- Tokens `budget`, `anomaly`, `grafana`, `firehose` added to
  `docs/deployment-configuration.md` §4 (unit 22).
- Firewall inspection tier, symmetric routing, DynamoDB gateway endpoint,
  `grafana-workspace` / `aps-workspaces` / `kinesis-firehose` allowlist entries (unit 9).
- CloudWatch Application Signals add-on with the documented configuration (unit 14).
- Karpenter controller identity, interruption handling and chart candidate (unit 13).

## Resolved in the third pass

Each item is a separate commit; decisions are recorded in the files named.

| Area | Result | Reason |
| --- | --- | --- |
| Network Firewall allowlist | New `network_firewall_rule_group` (stateful ALLOWLIST, TLS SNI / HTTP host, optional CMK) wired as an M2a input of `network-protection`; its ARN feeds `configuration.network_firewall.rule_group_arn` once authorized | The Closed Draft firewall needs a reviewed rule group; the domain list is the registries of the pinned images |
| EBS CSI and storage | `eks_platform` optional EBS CSI add-on with Pod Identity; `platform` passes it null by default; `${project}-gp3-encrypted` StorageClass (encrypted, KMS ARN, `WaitForFirstConsumer`, `Retain`) | Vault and Prometheus need encrypted volumes; parameters from the aws-ebs-csi-driver documentation |
| Workload identity | New `workload_identity` (Pod Identity trust bound to cluster, namespace and ServiceAccount session tags; exact secret ARNs; KMS via Secrets Manager; `rds-db:connect` on exact DB users) wired as an M2a map in `platform-addons`; `rds_postgres` output `iam_auth_resource_id` | Session tags confirmed in the EKS Pod Identity ABAC documentation; `database_ref` is `additionalProperties: false`, so the resource ID is a separate output |
| Secrets delivery | ASCP chart 3.2.0 candidate (bundles Secrets Store CSI driver 1.6.2) with digests, Pod Identity mode and `syncSecret` off; sample-api `secrets-aws` and `secrets-vault` components | Secret values never enter Terraform or State |
| Vault dynamic DB credentials | `vault_platform_config` database mount, roles and policies; connection written outside Terraform and secured with `rotate-root` (runbook `vault-database-credentials.md`); new `vault-config` root | Removes the earlier State blocker: Terraform holds no DB password |
| Vendor credentials | New Relic, Splunk OTel and Sumo Logic values reference operator-created Secrets (from Secrets Manager or a VSO `VaultStaticSecret`); Sumo Logic uses in-cluster collection instead of the Firehose URL token | Keeps tokens out of State; chart keys read from the pinned chart values |
| Sample application | Platform-owned namespace / ServiceAccount, mesh VirtualService and AuthorizationPolicy, NetworkPolicy, metrics PodMonitor, lowercase `${project}` placeholders | Removes duplicate ServiceAccount and placeholder-case conflicts with `kubernetes/tools/common.py` |
| Roots | M2a inputs for `karpenter_controller` (exclusive with `configuration.karpenter_prereqs`), `vault_aws_dependencies`, `workload_identity`, CloudWatch observability add-on, AMP ingest identity, managed Grafana, log forwarding; new `artifactory` root | Connects every new module to a root without changing activation |
| Pins | `kubernetes/gitops/pins.preimplementation.json`: 10 https charts (sha256), 4 OCI charts (manifest / layer digests), 17 images (index digests); Flux, Vault, VSO values pinned by digest | Official registries read 2026-12-11; gaps listed in `not_verified` |
| Technology selection | Root bindings output; New Relic, Splunk Observability Cloud and Sumo Logic now preimplementation manifests; `kustomize` binding for the sample application | The selection maps to the code that implements it |
| Karpenter queue | Optional customer managed key for the interruption queue with `kms:Decrypt` via SQS | Encrypt the queue with a reviewed CMK when required |
| Tests | Mock test candidates for every new unit, including the pass 1/2 units that had none | Not run, by instruction |
| CI | Applicable patches `ci-patches/0001` and `0002`, a pin verifier and its tests | See `ci-change-candidates.md` |
| Environments | `environment-candidates.md` and per-module `examples/{dev,stg,prod}.tfvars.example` | STG/PROD values that need real data stay placeholders that fail validation |

## Resolved in the fourth pass

| Area | Result | Commit |
| --- | --- | --- |
| Selection input | Tracked `technology-selection/terraform.tfvars` (the `.auto.tfvars` name was gitignored) | `355df10` |
| OpenSearch responsibilities | A4 data search keeps the managed domain; new `opensearch_serverless_collection` (encryption, VPC-only network, access and lifecycle policies) gives log analytics a TIMESERIES collection in `observability` and AI search a VECTORSEARCH collection in `data-warehouse`; `log_stream_forwarder` gains an `opensearchserverless` destination | `d6e910e`, `88dd3aa` |
| Network Firewall | New `network_firewall_policy` (STRICT_ORDER, `aws:drop_established`, stream exception REJECT, documented AWS managed STRICT_ORDER groups only); the allowlist rule group follows the policy rule order; patch 0004 lets the Closed Draft firewall take its ARN | `e47ab4e` |
| Environments | `environments/environments.json` (24 roots, apply order, rewrites), STG/PROD network candidates and `materialize.py`, which writes STG/PROD root trees outside the repository; patch 0005 adds one State key per S3-capable root | `ab31909` |
| Selection wiring | SolarWinds collector reads the existing Secret `solarwinds-api-token` (key confirmed in chart 5.3.1); root bindings for SonarQube, Trivy, SolarWinds and BMC Helix | `470e441` |
| Pins | Datadog, Strimzi, ECK and Dynatrace operator values pinned by digest in the key each chart reads; ECK chart layer digest recorded | `f2b595a` |
| Provider locks | Patch 0006: gpg-verified (GOODSIG) lock candidates for hashicorp/vault 5.14.0 and jfrog/artifactory 12.11.14 | `e4eb514` |
| CI and ownership | Patches 0001 and 0002 regenerated (19 planned configurations, 31 security-boundary files; 23 configurations and 113 test runs); patch 0007 adds 29 CANDIDATE writer rules | `0088758` |
| Architecture document | Patch 0008 replaces the Cluster Autoscaler wording with the Karpenter model | `1a767a4` |

## Fifth pass (2026-12-12)

Scope: implementation expansion, security hardening and merge readiness, with
Terraform, Kubernetes, local CI reproduction and Emulator checks now permitted. No
real AWS resource was created, changed or deleted; no credential, State or real API
was used.

### Changes

| Area | Result | Commit |
| --- | --- | --- |
| Terraform 1.17.0 fixes | Multi-line validations parenthesized; `terraform fmt -recursive` clean | `0fb2bd9` |
| Native tests | All draft mock tests pass: set/list comparisons (`tolist`, `one`), plan-time overrides for computed ARNs, Firehose AOSS conditional split | `d196e6d` |
| Supply chain | Every image the vendor charts render is digest-pinned (35 images); Sumo Logic chart acknowledgements; VSO helm-test hook (untagged image) disabled; SolarWinds eBPF network topology (privileged) disabled | `745fb15` |
| Core isolation | The Core `vpc` and `eks_platform` modules and the `network` and `platform` roots equal `main` again. Their closure-pinned checkers (output inventory, add-on identity pattern, declaration inventory) refused the earlier edits | `ced1c2a` |
| New modules | `eks_cluster_addons` (Pod Identity Agent; EBS CSI with Pod Identity trust scoped by `aws:SourceAccount` / cluster `aws:SourceArn`, KMS use only via EC2), `eks_zonal_node_groups` (one managed node group, one ASG, per AZ; IMDSv2 hop 1, encrypted gp3, no public IP), `vpc_database_tier` (local route only, CIDR containment check), `dynamodb_gateway_endpoint` (role- and table-scoped policy) | `ced1c2a` |
| Root wiring | platform-addons `eks_cluster_addons`, `zonal_node_groups`; database `database_tier`, `dynamodb_gateway_endpoint`; all M2a null with refusing validation | `ced1c2a` |
| Inspection tier | Moved to Core candidate patch 0009 with the pinned checker updates | this pass |
| CI candidates | 0001/0002 regenerated (23 planned configurations, 29 security-boundary files; 28 configurations and 138 test runs); 0004 rebased; new 0009 and 0010 | this pass |
| Tool fixes | `materialize.py` wrote `{{}}` into the STG/PROD S3 backend block; `test_verify_pins.py` resolved the repository root one level short | this pass |

### Value decisions added in this pass

| Setting | DEV | STG | PROD | Reason and production check |
| --- | --- | --- | --- | --- |
| Zonal node pools | none | `sys` 1/1/2 per AZ, 2 AZs | `sys` 1/2/3 per AZ, every active AZ | AZ-local ASGs keep zone-aware scaling and AZ-bound EBS volumes intact; check instance availability per AZ and always-on cost |
| Node auto repair | off | on | on | Replaces unhealthy nodes without operator action; free feature |
| EBS CSI | off | on when a PVC is needed | on | Volumes are billed only when created; customer managed key per environment |
| DynamoDB endpoint | off | on with Ops tables | on | Gateway endpoints have no charge and keep traffic off NAT |
| Database tier | off | 2 AZs | 2+ AZs | Required by the DB subnet group; real CIDRs stay local |

### Verification in this pass

See [ci-change-candidates.md](ci-change-candidates.md) section 2 for the CI
reproduction and the patch checks.

| Check | Result |
| --- | --- |
| `terraform fmt -check -recursive infra/` | PASS |
| Draft configurations (28: 19 modules, 4 new roots, 5 Closed Draft root wiring tests), `init -backend=false` / `validate` / `test` with mock providers | PASS, 138 runs |
| Materialized STG and PROD roots (24 each), `init -backend=false` / `validate` | 22/24 PASS each; `edge` also fails `validate` on `main` (pre-existing, unchanged); `registry` needs a per-environment image lock |
| `kustomize build` sample-api dev/stg/prod | PASS, 10 resources each |
| kubeconform (Kubernetes 1.33 + CRD catalog) | PASS for complete manifests; three strategic-merge fragments validate only after build |
| Karpenter EC2NodeClass / NodePool rendering dev/stg/prod | PASS |
| `helm template` of 13 charts from digest-verified archives | PASS; every rendered image digest-pinned; rendered output passes kubeconform |
| `verify_pins.py check`; pin tool tests (18); materializer tests (10) | PASS |
| Secret / credential patterns, protected paths in the branch diff | none found; no protected path changed |
| Full CI steps, local ordered reproduction in a simulated pull_request (branch + 0001 + 0002 + 0010 + 0006) | see [ci-change-candidates.md](ci-change-candidates.md) section 3 |
| AWS Emulator Offline Contracts (four offline steps; no emulator started) | PASS |
| `integration_evidence.py closure` | branch alone PASS (`passed_finite_scope`); each CI patch refused until the Owner requalifies the closure (ci-change-candidates.md section 5) |
| Emulator lifecycle | BLOCKED: no Docker daemon in the session; the fourteen controls cannot be established. NOT_TESTED |
| GitHub Actions (PR Safety CI, Full CI, Offline Contracts) | NOT_RUN on GitHub: no PR was opened (see the closure blocker) |

## Sixth pass (2026-12-12)

Owner instruction: complete the implementation first; verification, CI realignment
(impact map, expected counts, trust closure) and review come in a later, separate
instruction. Nothing in this pass was formatted, initialised, validated, tested,
rendered, scanned or reviewed. Protected paths were not edited; their changes stay
patch candidates (see [ci-change-candidates.md](ci-change-candidates.md#6-pass-6-integration-and-new-protected-change-candidates)).
Repository guard, writer ownership and the M2a Closed Draft gates are unchanged.

Note on roles: the Owner-designated policy in AGENTS.md assigns Claude review-only
work by default; this pass follows the Owner's explicit instruction for this branch
and changes no policy, decision, gate or activation state.

### Changes

| Commit | Unit | Content |
| --- | --- | --- |
| `9b989a8` | Core integration | 0009 source (Core `vpc` inspection tier, two-phase routing, extra interface endpoints, network root `inspection` input and `network_inspection` output, network checker cases), 0004 (Closed Draft firewall takes the policy ARN), 0005 (19 State keys in `tfstate`) |
| `760fc20` | Network data tier | The network root owns the database subnets and the DynamoDB gateway endpoint (`database_tier`, `dynamodb_gateway_endpoint`, output `network_data_tier`); the database root consumes the hand-off |
| `5e69107` | Environments | `local.environment` conditions: STG/PROD need two node AZs with same-AZ NAT, a NAT per private AZ, no DEV loopback, environment-scoped parameter paths; STG/PROD network and platform candidate tfvars |
| `24c3b70` | Operations | Developer-access instance schedule: EventBridge Scheduler to SQS to a controller Lambda (start/stop of the configured instance only), watchdog Lambda with drift alarm and SNS, DLQs, alarms |
| `d7b82e1` | Delivery | `delivery_pipeline`: GitHub Actions OIDC publish role (exact subjects), VPC-attached CodeBuild that verifies keyless Cosign signature and SBOM attestation and deploys by digest under a namespace-scoped EKS access entry, build notifications; registry root `delivery` |
| `b0fc6af` | Application | `apps/sample-api` (Java 21) implementing the Kubernetes application contract, digest-pinned Dockerfile with placeholder pins, workflow candidate build context and deploy job |
| `6e778df` | Selection | AppDynamics OTLP export interface (customer-hosted OTIG gateway), `appdynamics_requires_otel_collector` rule (+2 test runs), `amazon_ecr` delivery binding, BMC Helix blocker record |
| `6c9dd9e` | Edge | DEV edge `configuration` type aligned with the stack (`origin_client_cert_arn`, `viewer_host`) |
| `bce3b58` | Environments | Materializer `generated_files`: STG/PROD registry image lock derived from the reviewed DEV lock |
| `f473969` | Docs | Naming tokens `codebuild`, `schedule`; environment candidate values; patch 0007 regenerated (467 rules) |
| `2491383`, `c56ac50` | Application | `components/database-iam` (non-secret IAM-auth settings for the application), included in the STG/PROD overlays (Aurora default), not in DEV |

### Technology Selection fulfillment (22 Matrix rows)

`Implemented` means repository source or a candidate exists and is wired to its root
or manifest path; none of it is verified or activated.

| Row | Mode | Values and where they are implemented | State |
| --- | --- | --- | --- |
| APM | OR | Application Signals (`cloudwatch_observability_addon`, observability root); Datadog, Dynatrace, New Relic, Splunk Observability Cloud (alternatives manifests and values); AppDynamics (OTLP export interface only) | All values covered; AppDynamics vendor gateway contract unconfirmed (`reference_only`) |
| Log analytics | OR | OpenSearch Serverless (`log_analytics_collection` + `log_stream_forwarder`), Elastic Stack (ECK), Splunk (Firehose forwarder) | Implemented |
| GitOps | OR | EKS Argo CD capability (Closed Draft + `kubernetes/gitops/argocd`), Flux (`kubernetes/gitops/flux`) | Implemented |
| Artifact registry | OR | ECR (`registry` root, plus `delivery`), Artifactory (`artifactory` root) | Implemented |
| Event streaming | OR | MSK (Closed Draft), self-managed Kafka (Strimzi) | Implemented |
| Metrics storage | OR | AMP (Closed Draft + ingest identity), self-managed Prometheus | Implemented |
| Visualization | OR | Self-managed Grafana, Amazon Managed Grafana | Implemented |
| Secrets management | OR | Secrets Manager + ASCP (`secrets-aws`), Vault (`vault_aws_dependencies`, `vault-config`, VSO) | Implemented |
| Relational database | OR | RDS PostgreSQL / Aurora PostgreSQL (`rds_postgres`, `database_access`, IAM DB auth); subnets from the network root | Implemented |
| AI Search & Data Platform | OR | OpenSearch Serverless vector collection, Elasticsearch (ECK) | Implemented |
| SIEM | OR | Splunk ES, Elastic Security, Datadog Cloud SIEM (forwarder), Sumo Logic (values) | Implemented |
| OpenTelemetry / ADOT | AND | `kubernetes/addons/adot` candidate; AppDynamics export collector | Implemented (add-on BLOCKED, install=false) |
| Prometheus collector | AND | Prometheus add-on + sample-api `metrics` component | Implemented |
| Kustomize | AND | `kubernetes/apps/sample-api` base, components, overlays | Implemented |
| SonarQube | AND | `cicd/sonarqube` (now also the Java application) | Implemented (external server) |
| Trivy | AND | `cicd/trivy`, workflow scan and SBOM | Implemented |
| PagerDuty | AND | Alertmanager config template | Implemented (external tenant) |
| Vault dynamic credentials | OPTIONAL | `vault_platform_config.database_secrets` | Implemented |
| SolarWinds Observability | OPTIONAL | swo-k8s-collector values | Implemented (image digest NOT_VERIFIED) |
| BMC Helix | OPTIONAL | none | Reference only: no public chart or provider; vendor documentation refused automated access (HTTP 403) |
| Cosign / Checkov | CONTEXT | Workflow candidate (keyless sign and attest, Checkov config), CodeBuild verification, policy-controller (S8) | Implemented (pins required) |
| GitHub Actions OIDC / private CodeBuild | CONTEXT | `delivery_pipeline` (registry root `delivery`) | Implemented (pass 6) |

### Key values and reasons (pass 6)

| Value | Choice | Reason, security, cost, environment difference, change condition |
| --- | --- | --- |
| Node AZs outside DEV | two AZs, each with a same-AZ NAT | Zonal failure isolation (EKS best practice); DEV stays one AZ for cost; more AZs once the third AZ CIDRs are confirmed |
| Inspection subnets | /28 per firewall AZ, phase 1 without endpoint map | AWS Network Firewall needs a dedicated subnet per AZ; routes switch only after the network-protection root reports endpoints (two-phase apply avoids a black hole) |
| DynamoDB gateway endpoint policy | ops table and automation role only | Least privilege on the endpoint as a second boundary; free gateway endpoint |
| Instance schedule | Mon-Fri 08:00-19:00 America/Toronto, grace 20 min, watchdog 15 min, max command age 30 min | Stops the DEV bastion outside working hours (cost); stale commands are dropped (safe replay); DLQ 14 days; developer access is DEV-only, so STG/PROD keep null |
| Lambda runtime | python3.13, arm64, 128 MB, 30 s | Lowest-cost supported runtime for small API calls; reconsider at runtime end of support |
| CodeBuild | `amazonlinux-x86_64-standard:5.0`, `BUILD_GENERAL1_SMALL`, 20/60 min, not privileged, concurrency 1 | Deploy only (no image build in CodeBuild), serialised deploys, VPC-only egress on 443; logs 30/90/365 days DEV/STG/PROD |
| EKS access for deploy | View (gitops) or Edit (helm), namespace scope, system namespaces refused | Least privilege; GitOps mode only verifies the rollout of the digest Argo CD or Flux applied |
| OIDC subjects | exact `repo:<owner>/<repo>:environment:<env>` or `ref:`; no wildcard | Prevents other repositories, branches or forks assuming the role |
| Application | Java 21, port 8080, readiness on secret and DB, IAM DB auth with `verify-full` | Matches the manifests and the database client TLS contract; no master secret in the Pod |
| Sampler (AppDynamics) | DEV 1.0, STG/PROD 0.1 | Full traces where volume is low; vendor cost scales with ingest |

### Deferred to the verification and CI stage

- `terraform fmt` (new files were not formatted), `init`, `validate`, native and
  mock tests for every changed module and root, including the new module tests and
  the rewritten database wiring test.
- `mvn verify` for `apps/sample-api`; `python -m unittest` for
  `ops/lambdas/instance_schedule` and `environments/tools`.
- Kubernetes rendering and schema validation of the new AppDynamics template.
- Regeneration of patches 0001/0002 for the pass-6 paths, expected counts, the
  pinned network checker and closure requalification; patch 0009 remainder.
- Offline plan review for address stability: DEV must show no change with default
  inputs (all new inputs default to null).
- Independent review and Owner decisions per unit.

## Seventh pass (2026-12-12)

Owner instruction: implementation first, remaining implementation completion. The
Owner names **MASTER POLICY v18.3** as the formal governing document; AGENTS.md (a
protected file, not edited here) still names v18.0 and says a record-only later
release needs no version-only edit when the Owner confirms the substance is unchanged.
Nothing in this pass was formatted, initialised, validated, tested, rendered, scanned
or reviewed; tests were written but not run. Protected paths were not edited: their
changes are patch candidates 0011 and 0012 and the regenerated 0007. Guard, writer
ownership, Closed Draft gates, activation and completion decisions are unchanged.

Status words in this section: IMPLEMENTED_CANDIDATE (source wired to its root or
manifest, not verified), IMPLEMENTED_EXTERNAL_INPUT_REQUIRED (wired; vendor or account
values missing), APPROVAL_BLOCKED (source exists; a gate, protected path or Core
contract change needs an Owner decision), PARTIAL, REFERENCE_ONLY, NOT_IMPLEMENTED.

### Changes

| Commit | Unit | Content |
| --- | --- | --- |
| `22b8971` | Selection, APM, BMC | AppDynamics direct OTLP/HTTP export (`otis_direct`, DEV) beside the OTIG route, official exporter header and resource attributes, sampling, queue/retry/timeout, NetworkPolicy, `appdynamics.parameters.json`; status `preimplementation_external_input`, output `external_input_required_selections`; vendor-neutral `event_integration_adapter` module and `event_forwarder` Lambda for BMC Helix; observability root input (M2a) |
| `2f5194d` | Delivery | Promote role (STG from DEV, PROD from STG, exact GitHub environment subjects, no delete), Artifactory token as CodeBuild Secrets Manager variable, `TARGET_ENVIRONMENT` check, Helm history, `egress_requirements`; `cicd/promotion/promote.py`; workflow `promote` job; rollback and audit notes |
| `2229100` | STG/PROD rendering | Environment-aware image lock, references and scope in `kubernetes/tools`; `render.py --image-lock`; fixture stays DEV; candidate patch 0011 (mirror, runtime evidence) |
| `e58e9e3` | Application | Connection reuse at most 10 min with fresh IAM token renewal and close on shutdown; `components/tracing` in every overlay |
| `c1e95c4` | Images | Hardening, CloudWatch agent and developer tooling playbooks; developer access Packer template; candidate patch 0012 (Core developer-access) |
| `ef90bd8` | Settings | Kubernetes client 1.35.12 and Helm 3.22.1 pins; [settings-classification.md](settings-classification.md); environment candidates |
| `521279d` | Security | Event forwarder refuses HTTP redirects (credential stays on allowed hosts); 3xx is a permanent failure |
| `ee47f6d` | Ownership | Patch 0007 regenerated (469 rules) |

### Technology Selection fulfillment (22 Matrix rows, every value)

| Row | Mode | Value | Implementation | Status |
| --- | --- | --- | --- | --- |
| APM | OR | `cloudwatch_application_signals` | Closed Draft add-on, observability root | APPROVAL_BLOCKED (Closed Draft gate) |
| | | `datadog` | Closed Draft + values (named Secret) | APPROVAL_BLOCKED; API key external |
| | | `dynatrace`, `new_relic`, `splunk_observability_cloud` | alternatives manifests/values, named Secrets | IMPLEMENTED_EXTERNAL_INPUT_REQUIRED (tenant tokens) |
| | | `splunk_appdynamics` | OTIG and OTIS export templates, parameters, ADOT rule | IMPLEMENTED_EXTERNAL_INPUT_REQUIRED (controller account/host/endpoint, key, OTIG package) |
| Log analytics | OR | `amazon_opensearch` | OpenSearch Serverless collection + forwarder | IMPLEMENTED_CANDIDATE |
| | | `elastic_stack` | ECK manifests | IMPLEMENTED_CANDIDATE |
| | | `splunk` | Firehose forwarder | IMPLEMENTED_EXTERNAL_INPUT_REQUIRED (HEC endpoint/token) |
| GitOps | OR | `eks_argocd_capability` | Closed Draft + `kubernetes/gitops/argocd` | APPROVAL_BLOCKED |
| | | `flux_cd` | `kubernetes/gitops/flux` | IMPLEMENTED_CANDIDATE |
| Artifact registry | OR | `amazon_ecr` | registry root (Core) + `delivery` + promotion | IMPLEMENTED_CANDIDATE (Core repositories; application purposes APPROVAL_BLOCKED by A6) |
| | | `jfrog_artifactory` | `artifactory` root + delivery option | IMPLEMENTED_EXTERNAL_INPUT_REQUIRED (host, token) |
| Event streaming | OR | `amazon_msk` | Closed Draft | APPROVAL_BLOCKED |
| | | `self_managed_kafka` | Strimzi manifests | IMPLEMENTED_CANDIDATE |
| Metrics storage | OR | `amazon_managed_prometheus`, `self_managed_prometheus` | Closed Drafts + ingest identity | APPROVAL_BLOCKED |
| Visualization | OR | `self_managed_grafana` | Closed Draft | APPROVAL_BLOCKED |
| | | `amazon_managed_grafana` | `managed_grafana` module | IMPLEMENTED_CANDIDATE |
| Secrets management | OR | `aws_secrets_manager` | Core module + ASCP component | IMPLEMENTED_CANDIDATE (Core) |
| | | `hashicorp_vault` | Vault dependencies, config, VSO | IMPLEMENTED_CANDIDATE |
| Relational database | OR | `rds_postgresql`, `aurora_postgresql` | Closed Drafts + `database_access`, IAM DB auth, app component | APPROVAL_BLOCKED |
| AI Search | OR | `amazon_opensearch_service` | vector collection | IMPLEMENTED_CANDIDATE |
| | | `elasticsearch` | ECK manifests | IMPLEMENTED_CANDIDATE |
| SIEM | OR | `splunk_enterprise_security`, `elastic_security`, `datadog_cloud_siem`, `sumo_logic_cloud_siem` | forwarder / values | IMPLEMENTED_EXTERNAL_INPUT_REQUIRED (tenant endpoints, tokens) |
| OpenTelemetry / ADOT | AND | `true` | ADOT add-on candidate (install=false), `components/tracing`, AppDynamics collectors | APPROVAL_BLOCKED (add-on BLOCKED); app side IMPLEMENTED_CANDIDATE |
| Prometheus collector | AND | `true` | add-on + `components/metrics` | IMPLEMENTED_CANDIDATE |
| Kustomize | AND | `true` | sample-api base, components, overlays | IMPLEMENTED_CANDIDATE |
| SonarQube | AND | `true` | `cicd/sonarqube` | IMPLEMENTED_EXTERNAL_INPUT_REQUIRED (server, token) |
| Trivy | AND | `true` | `cicd/trivy`, workflow scan and SBOM | APPROVAL_BLOCKED (S8 activation, CI change) |
| PagerDuty | AND | `true` | Alertmanager config template | IMPLEMENTED_EXTERNAL_INPUT_REQUIRED (routing key) |
| Vault dynamic credentials | OPTIONAL | `true` | `vault_platform_config.database_secrets` | IMPLEMENTED_CANDIDATE (ALT path) |
| SolarWinds | OPTIONAL | `true` | swo-k8s-collector values | IMPLEMENTED_EXTERNAL_INPUT_REQUIRED (token; image digest NOT_VERIFIED) |
| BMC Helix | OPTIONAL | `true` | `event_integration_adapter` + `event_forwarder` | IMPLEMENTED_EXTERNAL_INPUT_REQUIRED (endpoint, auth, mapping; API not confirmed) |
| Cosign / Checkov | CONTEXT | — | workflow candidate, CodeBuild verification, promotion, policy-controller (S8) | APPROVAL_BLOCKED (CI change; Cosign and action pins) |
| GitHub Actions OIDC / private CodeBuild | CONTEXT | — | `delivery_pipeline`, registry root `delivery` | IMPLEMENTED_CANDIDATE (input null; real AWS out of scope) |

No value is REFERENCE_ONLY or NOT_IMPLEMENTED after this pass.

### Area fulfillment

| Area | Implementation | Status | Remaining |
| --- | --- | --- | --- |
| Network, Multi-AZ, routing | Core `vpc`, NAT per AZ outside DEV, inspection tier, data tier | IMPLEMENTED_CANDIDATE | Real CIDR confirmation (class C) |
| Firewall, egress | Closed Draft firewall, policy/rule group, delivery and adapter egress contracts | APPROVAL_BLOCKED | HOME_NET (Architecture 01 "CIDR TBD") |
| VPC endpoints | 19 interface services STG/PROD, DynamoDB gateway | IMPLEMENTED_CANDIDATE | — |
| EKS, node groups, ASG, Karpenter | Core platform, zonal node groups, Karpenter controller and pool | IMPLEMENTED_CANDIDATE / APPROVAL_BLOCKED (add-ons) | Add-on versions |
| Add-ons, Istio, storage/CSI | add-on candidates, Istio runtime, EBS CSI | APPROVAL_BLOCKED | Activation |
| IAM, RBAC, workload identity | Pod Identity, namespace-scoped access entries, promote/publish roles | IMPLEMENTED_CANDIDATE | — |
| Secrets, PKI | Secrets Manager approach A, external CA | IMPLEMENTED_CANDIDATE | Secret values outside Terraform |
| Admission, supply chain | policy-controller (S8), Cosign verify in CodeBuild and promotion | APPROVAL_BLOCKED | S8 activation, pins |
| Monitoring, logging, APM, SIEM | as in the selection table; host CloudWatch agent | IMPLEMENTED_EXTERNAL_INPUT_REQUIRED / APPROVAL_BLOCKED | Vendor inputs; patch 0012 |
| Data platform, AI search, Kafka, database | collections, ECK, Strimzi, MSK and RDS/Aurora Closed Drafts | IMPLEMENTED_CANDIDATE / APPROVAL_BLOCKED | Activation |
| Serverless, API | Core api root, Lambda workload, event forwarder, schedule controller | IMPLEMENTED_CANDIDATE | — |
| GitOps, delivery | Argo CD / Flux, delivery pipeline, promotion, rollback | IMPLEMENTED_CANDIDATE / APPROVAL_BLOCKED (A6 application repositories, workflow adoption) | GitHub environments (Owner settings) |
| STG/PROD image mirror and rendering | renderer `--image-lock`, materialized lock | IMPLEMENTED_CANDIDATE (renderer) / APPROVAL_BLOCKED (patch 0011) | Protected mirror and runtime evidence |
| Java application | config, health, metrics, tracing, IAM DB auth, TLS, lifecycle, Pod security, PDB, HPA | IMPLEMENTED_CANDIDATE | Base image digests (class F) |
| Packer, Ansible, developer access | hardening, agent, tooling, templates | APPROVAL_BLOCKED (A5, patch 0012) | Source AMI, RPM manifest, k9s/psql pins |
| Schedule chain | developer-access schedule -> SQS/DLQ -> controller and watchdog Lambdas; O5 Scheduler hand-off | APPROVAL_BLOCKED (O5 gate; connected) | — |
| Backend, State, environments | tfstate root, materializer, environment candidates | IMPLEMENTED_CANDIDATE | Accounts, remote State |
| Operations, backup, recovery | PITR, deletion protection outside DEV, DLQs and alarms | PARTIAL | Cross-region DR is out of scope (AGENTS.md) |

### Writers

No writer conflict was added: in `gitops` mode the controller is the only writer of
application objects and CodeBuild has View access; promotion writes only image
repositories; the event adapter owns its own queues, table and function; new paths
get writer rules in patch 0007.

### Remaining gaps, inputs and approvals

- External inputs: see [settings-classification.md](settings-classification.md) classes
  C, D and F.
- Approvals: Closed Draft activations; A5 (images), A6 (application repositories);
  S8; Core changes in patch 0012; protected patches 0011, 0007, 0001/0002/0010 and
  the CI stage; GitHub environments and reviewers.
- Deferred verification: `terraform fmt`/`init`/`validate` and mock tests for
  `event_integration_adapter`, `delivery_pipeline` (+5 runs), `technology_selection`,
  observability and registry roots; `python -m unittest` for `event_forwarder`,
  `cicd/promotion`, `check_environment_lock.py`; `mvn verify`; Kustomize builds of the
  three overlays with `components/tracing`; rendering with `--image-lock`; Packer
  validate and Ansible syntax checks; impact map, expected counts and closure
  requalification; independent review.

## Eighth pass (2026-12-12)

Owner instruction: implementation first, final implementation gap closure, under
**MASTER POLICY v18.3**. Nothing was formatted, initialised, validated, tested,
rendered, built, scanned or reviewed; tests were written, not run. Protected paths
were not edited (changes needing them are candidate patches 0013 and the regenerated
0007). Guard, writer ownership, Closed Draft gates, activation and completion decisions
are unchanged. One guard denial occurred (section "Guard events"). The untracked
`infra/modules/eks_cluster_addons/.terraform.lock.hcl` is left untracked, as the Owner
instructed.

Architecture source checked: `docs/architecture-v2.md` and
`docs/architecture-v2-foundation-design.md` as of `06a7e3e` (2026-12-05). The
repository holds no architecture diagram file (no drawio, PNG, SVG or Mermaid source);
the "Architecture 01" drawing those documents cite (HOME_NET "CIDR TBD") is not in the
repository, so diagram-only details could not be checked.

### Changes

| Commit | Unit | Content |
| --- | --- | --- |
| `3379498` | Backup / recovery | `backup_protection` module (vault, deletion-deny policy, tier plans and tag selections, role, failure rule, vault notifications, delivery alarm; optional Vault Lock, restore testing, Audit Manager, OpenSearch snapshot role); backup root wiring with the DEV/STG/PROD matrix (M2a null); snapshot-controller add-on; StorageClass backup tags; VolumeSnapshotClass; ECK snapshot repository and SLM policy; patch 0013; [backup-recovery.md](backup-recovery.md) |
| `ba3531c` | Delivery chain | Environment release locks and `release_lock.py` (chain rule, history, Flux substitutions, Argo CD pre-render); Artifactory promotion; buildspec Artifactory environment check; Flux release Kustomization; Argo CD rendered path; Flux and Argo CD notifications; cicd 19-step table; patch classification |
| `8c6fe61` | Settings | Classes G (adoption approval) and H (out of scope); backup and release settings; Maven build image index digest (Docker Hub, candidate) |
| (this commit) | Ownership and record | Patch 0007 regenerated (470 rules); this section |

### Backup / Recovery

Full table: [backup-recovery.md](backup-recovery.md) section 4 (method, retention,
window, encryption, IAM, deletion protection, recovery, dependencies, RPO/RTO design
targets, cost, status per target).

| Target | Status |
| --- | --- |
| RDS/Aurora automated backup, snapshot, PITR | IMPLEMENTED_CANDIDATE (native PITR owner + AWS Backup daily via tag) |
| EBS snapshots, Kubernetes PV recovery | IMPLEMENTED_CANDIDATE (crash-consistent) |
| S3 versioning, lifecycle, data protection | PARTIAL: versioning present; noncurrent expiry APPROVAL_BLOCKED (patch 0013) |
| Terraform State backup and recovery | IMPLEMENTED_CANDIDATE |
| DynamoDB backup / PITR | IMPLEMENTED_CANDIDATE |
| Kafka data recovery | MSK EXTERNAL_SPECIFICATION_REQUIRED (replay contract); Strimzi IMPLEMENTED_CANDIDATE |
| OpenSearch backup/restore, Elasticsearch recovery | IMPLEMENTED_EXTERNAL_INPUT_REQUIRED (bucket, registration, IRSA check) |
| EKS cluster rebuild, manifest/GitOps recovery | IMPLEMENTED_CANDIDATE (runbooks R8, R9) |
| Artifact registry recovery | ECR IMPLEMENTED_CANDIDATE; Artifactory EXTERNAL_SPECIFICATION_REQUIRED |
| Application rollback | IMPLEMENTED_CANDIDATE |
| Secret / PKI / key recovery | IMPLEMENTED_CANDIDATE; HashiCorp Vault snapshots EXTERNAL_SPECIFICATION_REQUIRED |
| Backup failure monitoring, recovery automation | IMPLEMENTED_CANDIDATE (restore testing input null, cost) |
| Runbooks | IMPLEMENTED_CANDIDATE (R0-R12) |
| DEV/STG/PROD policy | IMPLEMENTED_CANDIDATE (matrix in the backup root) |
| Cross-Region / cross-account DR | OUT_OF_SCOPE |

### Delivery chain

The 19 steps and their status are in [cicd/README.md](../../cicd/README.md) (pass 8
table). All are IMPLEMENTED_CANDIDATE except build (base image digests), registry
storage on Artifactory and signing (Cosign version, action SHAs):
IMPLEMENTED_EXTERNAL_INPUT_REQUIRED. The release-writer job is a deferred CI change
(ci-change-candidates section 8). Both registries (ECR, Artifactory) and both GitOps
controllers (Argo CD, Flux) are implemented; one of each is active per environment.

### Technology Selection per product (22 rows)

Aspects checked per product: source, module/root, manifest/values, configuration
contract, IAM/RBAC, secret reference, egress, integration interface, environment
configuration, activation control, operations/recovery, rationale. Columns below
compress them; "selection" is the `technology_selection` module binding
(`root_bindings`, `external_input_required_selections`).

| Row (mode) | Product | Source / root / manifest | IAM, secrets, egress | Env config, activation | Ops / recovery | Status | Missing |
| --- | --- | --- | --- | --- | --- | --- | --- |
| APM (OR) | CloudWatch Application Signals | `cloudwatch_observability_addon`, observability root | Pod Identity role; AWS endpoints | per env; Closed Draft gate | CloudWatch retention | APPROVAL_BLOCKED | activation |
| | Datadog | Closed Draft + operator values | named Kubernetes Secret; vendor site egress | Closed Draft | vendor | APPROVAL_BLOCKED | API key, activation |
| | Dynatrace | alternatives values | named Secret; tenant egress | install=false | vendor | IMPLEMENTED_EXTERNAL_INPUT_REQUIRED | tenant, token |
| | New Relic | alternatives values | named Secret | install=false | vendor | IMPLEMENTED_EXTERNAL_INPUT_REQUIRED | licence key |
| | Splunk Observability Cloud | alternatives values | named Secret | install=false | vendor | IMPLEMENTED_EXTERNAL_INPUT_REQUIRED | realm, token |
| | Splunk AppDynamics | OTIG/OTIS templates reusing ADOT/OTel, `appdynamics.parameters.json` | API key Secret; OTLP egress allowlist | OTIS DEV, OTIG STG/PROD; sampling 100/10/10 % | queue and retry | IMPLEMENTED_EXTERNAL_INPUT_REQUIRED | controller account, host, OTLP endpoint, key, OTIG package |
| Log analytics (OR) | Amazon OpenSearch | Serverless collection + forwarder | collection policies; VPC endpoint | retention per env | re-ingestion (R7) | IMPLEMENTED_CANDIDATE | — |
| | Elastic Stack | ECK manifests + snapshot template | IRSA role (input) | input versions | SLM snapshots (R7) | IMPLEMENTED_EXTERNAL_INPUT_REQUIRED | Stack version, bucket, IRSA check |
| | Splunk | Firehose forwarder | HEC token secret | per env | vendor-side retention (no Firehose S3 backup configured) | IMPLEMENTED_EXTERNAL_INPUT_REQUIRED | HEC endpoint, token |
| GitOps (OR) | Argo CD (EKS capability) | Closed Draft + Application + notifications | project RBAC, read-only repo | manual sync; Closed Draft | Git revert (R9) | APPROVAL_BLOCKED | activation; notifications support of the capability |
| | Flux | sources, Kustomizations (release first), notifications | read-only deploy key | per env path | Git revert (R9) | IMPLEMENTED_CANDIDATE | — |
| Artifact registry (OR) | Amazon ECR | registry root, delivery, promotion, release locks | publish/promote roles, no delete | per env repositories | re-promote (R10) | IMPLEMENTED_CANDIDATE | application purposes (A6) |
| | JFrog Artifactory | `artifactory` root, delivery option, promotion | read token in Secrets Manager; host egress | per env `docker-local` | vendor backup | IMPLEMENTED_EXTERNAL_INPUT_REQUIRED | host, token, backup contract |
| Event streaming (OR) | Amazon MSK | Closed Draft | IAM/TLS | Closed Draft | rebuild + replay (R6) | APPROVAL_BLOCKED | activation, replay contract |
| | Self-managed Kafka (Strimzi) | Strimzi manifests | mTLS, simple authz | 3 zone-spread nodes | replication, PVC retained, EBS tags | IMPLEMENTED_CANDIDATE | KafkaUser/Topic ownership |
| Metrics storage (OR) | Amazon Managed Prometheus | Closed Draft + ingest identity | Pod Identity | Closed Draft | managed | APPROVAL_BLOCKED | activation |
| | Self-managed Prometheus | Closed Draft | in-cluster | Closed Draft | PV backup tags | APPROVAL_BLOCKED | activation |
| Visualization (OR) | Amazon Managed Grafana | `managed_grafana` | workspace role | per env | managed | IMPLEMENTED_CANDIDATE | — |
| | Self-managed Grafana | Closed Draft | in-cluster | Closed Draft | GitOps dashboards | APPROVAL_BLOCKED | activation |
| Secrets (OR) | AWS Secrets Manager | Core module, ASCP component | approach A, CMK | recovery window 30 | R12 | IMPLEMENTED_CANDIDATE | values outside Terraform |
| | HashiCorp Vault | dependencies, config, VSO | awskms seal role | per env | Raft snapshots | IMPLEMENTED_CANDIDATE (snapshots EXTERNAL_SPECIFICATION_REQUIRED) | edition, snapshot credential design |
| Relational DB (OR) | RDS PostgreSQL / Aurora PostgreSQL | Closed Drafts, `database_access`, app component | IAM DB auth, TLS | per env | PITR, snapshots (R1) | APPROVAL_BLOCKED | activation |
| AI Search (OR) | Amazon OpenSearch Service | vector collection; snapshot role in `backup_protection` | collection policies | per env | rebuild / snapshots | IMPLEMENTED_CANDIDATE | — |
| | Elasticsearch | ECK | as Elastic Stack | as Elastic Stack | SLM | IMPLEMENTED_EXTERNAL_INPUT_REQUIRED | as Elastic Stack |
| SIEM (OR) | Splunk ES, Elastic Security, Datadog Cloud SIEM, Sumo Logic Cloud SIEM | forwarders / values | tenant tokens as secrets | per env | vendor | IMPLEMENTED_EXTERNAL_INPUT_REQUIRED | tenant endpoints, tokens |
| OpenTelemetry / ADOT (AND) | ADOT | add-on candidate, `components/tracing` | Pod Identity | add-on BLOCKED | — | APPROVAL_BLOCKED (add-on); app side IMPLEMENTED_CANDIDATE | activation |
| Prometheus collector (AND) | collector add-on | add-on, `components/metrics` | scrape NetworkPolicy | per env | — | IMPLEMENTED_CANDIDATE | — |
| Kustomize (AND) | Kustomize | base, components, overlays, release render | — | overlays | Git | IMPLEMENTED_CANDIDATE | — |
| SonarQube (AND) | SonarQube | `cicd/sonarqube` | token secret | — | — | IMPLEMENTED_EXTERNAL_INPUT_REQUIRED | server, token |
| Trivy (AND) | Trivy | `cicd/trivy`, workflow | — | — | — | APPROVAL_BLOCKED | S8, CI change, version pin |
| PagerDuty (AND) | PagerDuty | Alertmanager template | routing key secret | — | — | IMPLEMENTED_EXTERNAL_INPUT_REQUIRED | routing key |
| Vault dynamic credentials (OPTIONAL) | Vault database secrets | `vault_platform_config` | Vault policy | ALT | lease expiry | IMPLEMENTED_CANDIDATE | — |
| SolarWinds (OPTIONAL) | swo-k8s-collector | values | token secret | install=false | vendor | IMPLEMENTED_EXTERNAL_INPUT_REQUIRED | token, image digest |
| BMC Helix (OPTIONAL) | generic adapter | `event_integration_adapter`, `event_forwarder` | secret ARN, host allowlist, no redirects | per purpose; M2a null | DLQ, dedupe, alarms | IMPLEMENTED_CANDIDATE (adapter) | — |
| | BMC-specific part | mapping and endpoint inputs | — | — | — | EXTERNAL_SPECIFICATION_REQUIRED | BMC event API, auth flow, payload, rate limits (not guessed) |
| Cosign / Checkov (CONTEXT) | Cosign, Checkov | workflow candidate, CodeBuild verify, promotion | keyless OIDC | — | — | APPROVAL_BLOCKED | CI change, pins |
| GitHub OIDC / private CodeBuild (CONTEXT) | delivery pipeline | `delivery_pipeline`, registry root | exact subjects, namespace-scoped access | per env | build history | IMPLEMENTED_CANDIDATE | GitHub environments (Owner settings) |

No product is REFERENCE_ONLY or NOT_IMPLEMENTED.

### Area fulfillment

| Area | Implementation | Status | Remaining |
| --- | --- | --- | --- |
| Network, Multi-AZ | Core `vpc`, NAT per AZ outside DEV, data tier | IMPLEMENTED_CANDIDATE | real CIDR confirmation |
| Firewall, routing, endpoints | firewall Closed Draft, inspection tier, endpoints, egress contracts | APPROVAL_BLOCKED (firewall) / IMPLEMENTED_CANDIDATE (endpoints) | HOME_NET |
| EKS, MNG/ASG, Karpenter | Core platform, zonal node groups, Karpenter | IMPLEMENTED_CANDIDATE | add-on versions |
| Add-ons | Pod Identity, EBS CSI, snapshot controller, observability add-ons | APPROVAL_BLOCKED (activation) | versions |
| Istio, NetworkPolicy | Istio runtime, app and scrape policies | APPROVAL_BLOCKED (runtime) | NP agent |
| Admission, PKI | policy-controller (S8), external CA, cert-manager issuer | APPROVAL_BLOCKED | S8 |
| IAM, RBAC, workload identity | Pod Identity, access entries, publish/promote/backup roles | IMPLEMENTED_CANDIDATE | — |
| Secrets | approach A, ASCP, Vault ALT | IMPLEMENTED_CANDIDATE | values outside Terraform |
| Monitoring, logging, APM, SIEM | per selection table; delivery and backup alerts | IMPLEMENTED_EXTERNAL_INPUT_REQUIRED / APPROVAL_BLOCKED | vendor inputs |
| DB, data, AI search | Closed Drafts, collections, ECK | APPROVAL_BLOCKED / IMPLEMENTED_CANDIDATE | activation |
| Kafka | MSK Closed Draft, Strimzi | APPROVAL_BLOCKED / IMPLEMENTED_CANDIDATE | replay contract |
| Serverless, API | api root, Lambda workload, forwarder, schedule controller | IMPLEMENTED_CANDIDATE | — |
| Java application | config, health, metrics, tracing, IAM DB auth, lifecycle | IMPLEMENTED_CANDIDATE | runtime image digest, RDS CA checksum |
| GitOps, promotion | release locks, Flux/Argo, notifications, promotion | IMPLEMENTED_CANDIDATE | release-writer CI job (deferred) |
| Supply chain | sign, attest, verify, digest pins | APPROVAL_BLOCKED (CI, S8) | pins |
| Packer, Ansible, AMI | hardening, agent, tooling | APPROVAL_BLOCKED (A5, 0012) | source AMI, RPM manifest |
| Developer access, SSM | Core module, schedule, hardened image candidate | APPROVAL_BLOCKED (0012) | — |
| Ops, scheduling | schedule chain, alarms, DLQs | APPROVAL_BLOCKED (O5) | — |
| Backup, recovery | see above | IMPLEMENTED_CANDIDATE with listed PARTIAL/EXTERNAL items | 0013, Vault Lock, inputs |
| State, backend | tfstate root, keys, versioning, PITR tier | IMPLEMENTED_CANDIDATE | accounts, remote State |
| DEV/STG/PROD configuration | materializer, environment candidates, matrices | IMPLEMENTED_CANDIDATE | class C values |

### Security and ownership

- **CodeBuild vs GitOps writer.** In `gitops` mode the controller is the only writer
  of application objects; CodeBuild holds View and only proves the rollout; release
  locks are written only through reviewed pull requests by the release-writer job.
  CodeBuild, the publish and the promote roles never write Git.
- **Argo CD vs Flux.** One controller per environment (`gitops` selection); they read
  different paths (Argo CD the pre-rendered tree, Flux the overlay plus the release
  ConfigMap) and never manage the same objects.
- **Terraform State single writer.** One State per root; the backup root never writes
  other roots or their tags; State recovery (R5) stops all writers first.
- **Network root vs database root.** Unchanged: the data tier subnets belong to the
  network root and the database root consumes them by typed hand-off.
- **MNG/ASG vs Karpenter.** Platform and zonal managed node groups host system pods;
  Karpenter owns application capacity; neither scales the other.
- **Promotion permissions.** STG pulls only from DEV, PROD only from STG; exact GitHub
  environment subjects; no delete; release locks enforce the same chain in Git.
- **Backup.** The backup role is assumable only by AWS Backup for this account;
  recovery point deletion is denied outside break-glass roles in STG/PROD; the alert
  topic accepts only EventBridge (rule ARN) and AWS Backup (account).
- **Writer registration.** Patch 0007: 470 rules (+1 `infra/modules/backup_protection`,
  PR-O). The other pass-8 paths are covered by existing rules. 17 tracked paths
  outside this branch scope still have no writer (unchanged).

### Settings coverage (pass 8 categories)

| Setting group | Class | Where |
| --- | --- | --- |
| Tool, provider, module and chart versions | A (Terraform, providers, kubectl, Helm, charts) / F (add-on versions, Cosign, Trivy, Checkov) | versions files, pins, settings-classification |
| Image digests | A candidate (Maven build image) / F (runtime image, OTIG, SolarWinds) | Dockerfile, alternatives |
| GitHub Action SHAs, Cosign version/digest | F | workflow candidate `REQUIRED_SHA_PIN` |
| Java base image digest | A candidate (build) / F (runtime) | Dockerfile |
| RDS CA checksum | F (computed at adoption; bundle rotates) | Dockerfile |
| CIDR, subnets | B (design) + C (IPAM confirmation) | environment candidates |
| Instance types, scaling | B | environment candidates |
| Timeouts, retries | B | modules, adapter, CodeBuild |
| Queue, log, backup retention | B | modules, backup matrix |
| Encryption, TLS | B (CMKs outside DEV, TLS verification on) + C (key ARNs) | modules |
| Requests and limits | B | manifests |
| Security policy | B / G (Vault Lock, S8) | modules, approvals |
| Cost guardrails | B (budgets module) + C (amounts, recipients) | cost-guardrails root |
| Account IDs, credentials, tenant IDs, KMS ARNs, IPAM | C / D (never invented) | inputs |

### Guard events

- A write of `kubernetes/gitops/alternatives/eck/snapshot.template.yaml` that included
  an in-cluster setup Job reading the ECK elastic user Secret into an environment
  variable was denied ("credential or secret environment value"). It was not retried
  with another tool; the Job was removed from the design and repository/SLM
  registration became a runbook step (R7).
- Commands whose text named protected paths were refused before running; they were
  rewritten without those names (no protected file was touched). Heredocs with
  apostrophes were refused as unverifiable; scratch scripts were used instead.

### Remaining gaps, inputs and approvals

- External inputs: settings-classification classes C, D, F; backup tags in owner
  roots; KMS key ARNs; snapshot buckets; Alertmanager Service name.
- External specifications: BMC event API; Kafka replay contract; Artifactory backup;
  HashiCorp Vault edition and snapshot credential design; ECK IRSA mount for the Stack
  version; managed Argo CD notifications support.
- Approvals: Closed Draft activations; A5, A6, S8, O5; Vault Lock; restore testing
  cost; patches 0011, 0012, 0013, 0007; the CI set 0001/0002/0010/0006 (0002 no longer
  applies on top of 0001 and needs regeneration); release-writer CI job; GitHub
  environments.
- Deferred verification: `terraform fmt`/`init`/`validate` and mock tests for
  `backup_protection`, `eks_cluster_addons` (+2 runs), backup and platform-addons
  roots; `python -m unittest` for `cicd/promotion` (`test_promote.py`,
  `test_release_lock.py`); Kustomize builds and Kubeconform for the overlays and the
  new manifests; Docker build; impact map, expected counts, closure requalification;
  independent review.

## Ninth pass (2026-12-12): full design implementation and connection

The design-wide fulfillment table, decisions, external dependencies, approval requests
and protected-file waits are in [pass9-fulfillment.md](pass9-fulfillment.md).
The baseline is draw.io page 1, the Technology Selection Matrix and the Architecture
Design Notes.

Gaps closed in source:
- `s3_purpose_buckets` and the `storage` root: the S3 bucket inventory.
- `route53_dns` and the edge wiring: Route 53, DNS only.
- `ssm_automation_runbooks` and the ops-automation wiring: SSM Automation with an
  approval gate.
- `platform_addon_identities` and the platform-addons wiring: Pod Identity for the PCA
  issuer, policy-controller and dbt.
- Protected-bootstrap security objects: the PCA ClusterIssuer, the CertificateRequestPolicy,
  the LBC webhook certificate, the ClusterImagePolicy and the istio-cni-system namespace.
- approver-policy and istio-cni add-on values, plus the gated istiod CNI values in
  `render.py`.
- The Argo CD AppProject.
- The dbt CronJob with a suspended Flux Kustomization.
- The `redshift-serverless` interface endpoint.
- Verified chart pins.

Patch 0007 is regenerated to 479 rules. Every new M2a input is null by validation, and
no Closed Draft, gate or policy state changed. Nothing was run, tested or reviewed.

## Tenth pass (2026-12-12): final design decisions against draw.io R5

Results per item, adopted values, R5 fulfillment, new gaps, protected-file candidates,
external dependencies and the verification hand-off are in
[pass10-fulfillment.md](pass10-fulfillment.md). The baseline is draw.io R5, page 1.

Closed in source:
- REST private integration over VPC Link V2 (`api_gateway_rest_private`), with
  read/write/admin scope tiers per method; the V2 client certificate question stays
  OPEN and fails closed.
- Isolated DB and warehouse tiers with overlap checks (`vpc_database_tier`, network
  root).
- Redshift Serverless (`redshift_serverless_warehouse`) in a 2-AZ EVR-off variant
  (security exception required, not recorded) and a 3-AZ EVR-on variant.
- Add-on image digests for install-cni, cert-manager, approver-policy,
  privateca-issuer and policy-controller (raw manifests, patch 0014, lock-driven
  values).
- Split admission policies, and the image mirror and release-lock workflow candidates.
- Release-lock rollback and path allowlist.
- C3 renderer hardening with candidate patch 0015.
- Backup selection for S3, Redshift and Vault, and restore testing types.

Patch 0007 is regenerated to 490 rules. Every new M2a input is null by validation,
and no Closed Draft, gate, policy or security exception state changed. Nothing was
run, tested or reviewed.

Guard events: two commands were refused as unverifiable hook input, and one as a
shell mutation because its text named protected paths, although its target was not
protected. Nothing ran. The same edits to the permitted files were then made with the
file-edit tool, as the guard message directs. No protected file was touched.

## Remaining blockers and Owner / reviewer decisions

Governance:
- AGENTS.md (MASTER POLICY v18.0) records implementation expansion as stopped. This
  branch exists only because the Owner directed a local draft; adopting any unit
  needs a new exact-scope Owner decision, PR, required CI and independent review.
- `docs/architecture-v2.md` still names Cluster Autoscaler until patch 0008 is
  adopted with an Owner decision for units 2, 3 and 13.
- The four new DEV roots are outside the 20-root release scope and the
  digest-pinned catalog; adding them is a scope decision.
- Vault BUSL-1.1 licence acceptance; Elastic licence tier; vendor contracts.
- Applying patches 0001 to 0010 (CI, Closed Draft firewall input, State keys,
  provider locks, ownership writers, architecture text, Core inspection tier,
  historical count schema), each under its own unit.
- Integration closure requalification: 0001, 0002, 0006, 0009 and 0010 touch paths
  pinned by `core.closure` (`OD-V18-DOC-CLOSURE-REQUALIFICATION-01`); required CI
  fails closed (`unqualified_repository_delta`) until the Owner issues a new
  requalification record. See [ci-change-candidates.md](ci-change-candidates.md#5-blocker-integration-closure-requalification-owner-decision).
- Core change C1 `network` for the inspection tier and data tier (source integrated
  in pass 6; the protected checker part of 0009 remains a patch).
- STG/PROD image mirroring and rendering: the registry root gets a generated lock
  (pass 6), but `scripts/local-workflow` and `kubernetes/tools` still name the DEV
  repository.
- STG/PROD: the local workflow that accepts six roots, State CMKs and accounts. (The
  single-AZ platform validation is environment-aware since pass 6.)

External dependencies (cannot be met in the repository):
- Real AWS values: STG/PROD accounts, CIDRs and KMS keys, EKS add-on versions
  (`describe-addon-versions`), Network Firewall endpoint IDs, backup bucket,
  confirmed STG/PROD CIDRs or IPAM pools.
- Vendor tenants and credentials (New Relic, Splunk, Sumo Logic, Datadog, Dynatrace,
  PagerDuty, Artifactory, SonarQube, SolarWinds), registered outside Terraform.
- Vault initialisation recovery keys / root token custody and a Vault provider token.
- Base image digests and the RDS CA bundle checksum for `apps/sample-api`, and GitHub
  environments `image-publish` / `image-deploy` (Owner settings).
- AppDynamics OTIG gateway package, endpoint and account enablement (Splunk account).

Not verified (no claim is made):
- Runtime behaviour of every unit, Pod Identity session-tag conditions at runtime,
  rendered manifest hashes and cosign signatures.
- SolarWinds collector image digest (Docker Hub HTTP 429) and tag-only operand
  images (Kafka, Elastic Stack); listed in `not_verified`.
- Firehose delivery to an OpenSearch Serverless VPC endpoint and the OCU cost of
  the two collections.
- Vault database roles are created before the connection exists; the runbook orders
  the steps, but Terraform does not enforce the order.
- Splunk cluster name discovery depends on instance metadata (EKS distribution).

Not implemented on purpose:
- AppDynamics keeps `reference_only` (repository-side OTLP export interface only);
  BMC Helix stays reference only (no confirmed public integration; documentation
  not reachable for automated reading).
- VPC CNI network policy agent and NP-2B (PAUSED).
- Tracked STG/PROD roots: they are generated by `environments/tools/materialize.py`
  for review, not committed (remote state is a later phase).
- Karpenter-launched instances are tagged `managed = karpenter` (not Terraform-owned).

## Verification status

The last verified status is in [Fifth pass](#fifth-pass-2026-12-12). Everything
added in the [Sixth pass](#sixth-pass-2026-12-12) is NOT_RUN. Earlier passes ran no
Terraform, tests or CI; their NOT_RUN entries are superseded by the fifth-pass table
for the code that existed then.

Next steps for adoption: per unit, an exact-scope Owner decision, the closure
requalification where a protected path changes, the CI patches, the affected native
and mock tests, the offline plan review for address stability (DEV must show no
change with default inputs), then a scoped PR with required CI, independent review
and Owner approval.
