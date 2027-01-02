# AWS Terraform & Kubernetes Portfolio

## Project Overview

How do you decide whether an infrastructure change is ready to merge when you cannot deploy it to AWS? This portfolio follows a change from a Terraform input through its dependencies, offline checks and review evidence. It also shows where those checks stop.

**[Architecture diagram](docs/architecture/README.md#read-the-symbols) · [PROD architecture](docs/production.md) · [STG and DEV guide](docs/environment-guide.md) · [Design tables](docs/architecture/README.md) · [Known limitations](docs/known-limitations.md)**

### Implementation scope

The reference is [PR #148](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/pull/148), adopted as [`418f5407`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/418f540774234c9537ca696085c1a0723c119351). The [PROD directory](infra/services/prod/ca-central-1/) contains **26 Terraform roots** in Canada Central. The [DEV directory](infra/services/dev/ca-central-1/) retains 20 roots. These counts describe source directories. They do not measure deployed capacity or operational readiness.

**This is a personal engineering project.** It has no verified live AWS or EKS deployment. Some configurations are inactive, depend on external inputs or exist as design alternatives. The [review summary](docs/known-limitations.md) groups 227 correction items by area: 77 are corrected, one waits for a separate admission, and 149 optional or unnecessary ones stay unchanged. Do not deploy this snapshot as supplied.

## Architecture

The design separates the route a request takes from the controls that configure it. For example, a web ACL applies to a distribution, while an ingress controller maintains target registration. Neither forwards the application request.

```mermaid
flowchart TD
    Client --> CF[CloudFront]
    CF --> REST[Regional REST API]
    REST --> Link[VPC Link V2]
    Link --> LB[Internal NLB]
    LB --> Gateway[Gateway pods]
    Gateway --> App[Application pods]
    Client --> HTTP[HTTP API]
    HTTP --> Function[Lambda]
```

*Target request paths, simplified.* The REST route depends on private integration and certificate behavior that remain unverified. The HTTP API and Lambda follow an independent path. [Follow a request](docs/production.md#follow-a-request-through-the-target-design) or explore the [relationship matrix](docs/architecture/relationships.md).

## Engineering highlights

| Question | Follow the source | Design trade-off |
|---|---|---|
| When can EKS consume a network? | [VPC root](infra/services/prod/ca-central-1/network/main.tf) → [dependency catalog](infra/catalog/dependencies.json) → [platform](infra/services/prod/ca-central-1/platform/main.tf) | Splitting base networking from protected routes makes readiness explicit. Consumers must check more than a VPC ID. |
| Who can reconcile a workload? | [Argo CD delivery](infra/modules/argocd_delivery/main.tf) and [Flux alternative](kubernetes/gitops/flux/kustomizations.template.yaml) | Managed integration depends on admission controls. Flux makes the service account and ordering visible in templates. Each object needs one owner. |
| What can a green build establish? | [PR workflow](.github/workflows/pr-safety-ci.yml) and [evidence ledger](docs/evidence/emulator-runs/index.md) | Targeted checks reduce repeated work. A reviewer still needs the tested revision, selection mode and scope. |
| Who authorizes containment? | [Threat response](docs/threat-response.md) and [security baseline](infra/services/prod/ca-central-1/security-baseline/threat-response.tf) | Separating investigation from execution limits automated action. Live response and recovery remain unproven. |

## Technical stack

Terraform defines AWS resources and integration contracts. Kubernetes manifests and GitOps templates describe workload delivery. Python and Terraform checks run through GitHub Actions. The [technology matrix](docs/architecture/technology.md) identifies alternative and complementary components across 22 capabilities. A listed option does not imply an active integration.

## Repository structure

| Directory | Start here |
|---|---|
| [infra](infra/) | Environment roots, shared modules, stacks and dependency catalogs |
| [kubernetes](kubernetes/) | Workload configuration, GitOps alternatives and image references |
| [scripts/ci](scripts/ci/) | Offline checks, scope selection and evidence controls |
| [docs](docs/) | Technical guides, decision records and historical evidence |

## Selected offline checks

The [CI guide](scripts/ci/README.md) describes the check entry points. The [emulator ledger](docs/evidence/emulator-runs/index.md) lists individual attempts. Contract checks inspect the workflow and its boundaries. A resource lifecycle needs separate evidence for creation, update and deletion.

## Verification results

| Evidence for PR #148 | Recorded result | Boundary |
|---|---|---|
| [PR Safety CI](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/actions/runs/52430047193) | Passed in FULL mode | Configured checks on the candidate tree |
| [Emulator offline contracts](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/actions/runs/52430047195) | Passed | Contract checks on the PR |
| [Post-merge offline contracts](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/actions/runs/52433847389) | Passed | Push to main, without a new FULL or lifecycle run |

The [assessment summary](docs/production.md#ci-and-release-evidence) distinguishes ten rerun checks from 55 carried-forward results. Historical [DEV emulator exercises](docs/step2-emulator-rehearsals.md) apply to the versions they tested. They do not establish a complete lifecycle on this revision.

## My role and use of AI

I set scope, choose design constraints, assess risk and decide what to merge. I perform the squash merge. AI tools helped draft changes and instructions, implement authorized edits, run scoped checks and review changes separately from the author. I do not claim personal authorship of every implementation.

Some intermediate Phase 03 changes proceeded without independent AI review under a limited waiver. For PR #148, a separate AI reviewer found no remaining mandatory changes in the final scoped review. That result does not cover later findings or constitute third-party human approval. [See a concrete case](docs/AI_Assisted_Platform_Engineering.md) where a guard rejected a legitimate evidence update.

<a id="current-limitations"></a>

## Limitations and roadmap

Effective IAM, cluster enforcement, end-to-end TLS, alert delivery, incident response, restore behavior, throughput and costs remain unverified in a live environment. Reassess the [known limitations](docs/known-limitations.md) and affected dependencies before considering operational use. No deployment or release is authorized by this document.

<a id="current-controlling-policy--master-policy-v145"></a>
<a id="current-controlling-policy"></a>
<a id="current-operating-and-completion-policy"></a>
<a id="historical-dev-live-restrictions-not-current-live-is-out-of-scope-under-v145-15"></a>

[Repository guidance](AGENTS.md) · [Historical scope](docs/mvp-release-scope.md) · [Earlier verification evidence](docs/mvp-release-evidence.md) · [Previous README](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/README.md)
