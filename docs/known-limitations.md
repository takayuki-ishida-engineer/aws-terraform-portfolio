# Known limitations at `418f5407`

This portfolio documents a reference design and historical offline results. Do not deploy it as supplied. The review grouped outstanding work into **227 representative items**. The counts measure groups of corrections, not unique vulnerabilities or observed incidents. Neither proposed change set (59 and 168 items) is included in this baseline.

| Area | Items | Implication before use |
|---|---:|---|
| Build and promotion | 22 | An artifact may lack adequate evidence for promotion. |
| Observability | 21 | Alert delivery and input handling need confirmation. |
| Data pipelines | 18 | Do not assume complete delivery across service boundaries. |
| Incident response | 16 | Containment and safe recovery remain unproven. |
| Kubernetes execution | 16 | Check enforcement at workload and controller boundaries. |
| IAM and audit | 16 | Review effective permissions and evidence coverage. |
| Approvals and certificates | 15 | Confirm approval scope and certificate lifecycle. |
| Checks and provenance | 13 | Check registration and provenance of inputs. |
| Kubernetes configuration | 13 | Rendered configuration needs independent evidence. |
| Emulator | 12 | Preparation and cleanup can affect repeatability. |
| Connectivity | 11 | Intended traffic paths may differ from reachable paths. |
| Compute | 11 | Build and capacity assumptions require review. |
| Handoffs | 10 | Confirm that consumers receive the intended inputs. |
| Database and backup | 9 | Restore readiness has not been demonstrated. |
| Evidence history | 8 | Review the completeness of recorded results. |
| Plans and local actions | 8 | Check the relationship between saved inputs and authorized actions. |
| Signing and outputs | 4 | Confirm signer trust and output destinations. |
| Test data | 2 | Review isolation of test data. |
| Search indexing | 2 | Review the write role and replacement behavior. |

The incident-response requirements (06B) remain partially unmet. Activation is prohibited. External integrations still require inputs, including tenant settings and permissions. The incident-response requirements (06B) remain partially unmet. Activation is prohibited. External integrations still require inputs, including tenant settings and permissions. The incident-response design includes defenses against automated activity. The full prevention, detection, decision, containment and recovery chain remains unverified. No current-baseline emulator lifecycle, live deployment or production qualification is claimed. Previous test results are specific to their recorded versions. Reassess dependency risk, including PyYAML, and resolve applicable findings before operational use.
