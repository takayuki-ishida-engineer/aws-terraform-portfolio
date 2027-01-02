# Known limitations

This portfolio documents a reference design and offline results. Do not deploy it as supplied. A review of [`418f5407`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/418f540774234c9537ca696085c1a0723c119351) grouped outstanding work into **227 representative items**. The counts measure groups of corrections, not unique vulnerabilities or observed incidents.

The maintenance change of January 2027 corrected the **78 items** that were assessed as necessary. Of the other **149 items**, 144 are optional improvements and 5 need no change. They stay as they are. A corrected item has a change in the source and an offline check. It has no proof from a live environment.

| Area | Items | Corrected | Unchanged | Implication before use |
|---|---:|---:|---:|---|
| Build and promotion | 22 | 5 | 17 | An artifact may lack adequate evidence for promotion. |
| Observability | 21 | 6 | 15 | Alert delivery and input handling need confirmation. |
| Data pipelines | 18 | 8 | 10 | Do not assume complete delivery across service boundaries. |
| Incident response | 16 | 8 | 8 | Containment and safe recovery remain unproven. |
| Kubernetes execution | 16 | 3 | 13 | Check enforcement at workload and controller boundaries. |
| IAM and audit | 16 | 8 | 8 | Review effective permissions and evidence coverage. |
| Approvals and certificates | 15 | 3 | 12 | Confirm approval scope and certificate lifecycle. |
| Checks and provenance | 13 | 2 | 11 | Check registration and provenance of inputs. |
| Kubernetes configuration | 13 | 6 | 7 | Rendered configuration needs independent evidence. |
| Emulator | 12 | 6 | 6 | Preparation and cleanup can affect repeatability. |
| Connectivity | 11 | 3 | 8 | Intended traffic paths may differ from reachable paths. |
| Compute | 11 | 3 | 8 | Build and capacity assumptions require review. |
| Handoffs | 10 | 3 | 7 | Confirm that consumers receive the intended inputs. |
| Database and backup | 9 | 0 | 9 | Restore readiness has not been demonstrated. |
| Evidence history | 8 | 6 | 2 | Review the completeness of recorded results. |
| Plans and local actions | 8 | 3 | 5 | Check the relationship between saved inputs and authorized actions. |
| Signing and outputs | 4 | 1 | 3 | Confirm signer trust and output destinations. |
| Test data | 2 | 2 | 0 | Review isolation of test data. |
| Search indexing | 2 | 2 | 0 | Review the write role and replacement behavior. |
| **Total** | **227** | **78** | **149** | |

The incident-response requirements (06B) remain partially unmet. Activation is prohibited. External integrations still require inputs, including tenant settings and permissions. The incident-response design includes defenses against automated activity. The full prevention, detection, decision, containment and recovery chain remains unverified.

No live deployment or production qualification is claimed. Previous test results are specific to their recorded versions. An [emulator run](evidence/emulator-runs/index.md) counts only for the commit that it names.

The same change moved the vendored PyYAML copy and the dbt image lock to 6.0.5. CVE-2026-142207 covers releases through 6.0.4: a long base-60 integer can exhaust the CPU. Release 6.0.5 limits such integers. Reassess the dependency risk before operational use, because advisories can appear later.
