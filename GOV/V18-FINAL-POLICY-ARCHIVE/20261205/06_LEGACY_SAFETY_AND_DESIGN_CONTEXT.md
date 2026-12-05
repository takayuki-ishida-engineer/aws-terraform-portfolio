# Legacy safety and design context — retained reference

> Historical technical reference. This does not restore superseded M0–M7, P1/P2, Q3, old completion gates, execution orders, or standing authorizations. Current MASTER POLICY governs all action. No main/evidence PR or merge in either direction.

## Evidence and publication (v16.0 §06)
EB-01–12: public orphan evidence branch, append-only evidence artifacts and index entries, ordinary fast-forward only, no force/delete, no main PR/merge, no workflows. Require exact Owner publication scope, manifest, SHA-256, redistribution inventory, commit-pinned remote byte readback and unchanged main/protection/PR/CI state. Publication and technical acceptance are different. LC01–06: fixed version/commit, applicable license text, copyright, NOTICE, attribution, disclaimer and change indications for redistribution. Internal usage follows actual license/use conditions; do not indiscriminately impose every transitive redistribution requirement on internal use. EP01–04: noreply author/committer readback; never disable privacy. Trust data requires individual publication eligibility. Credentials, real state/plan, private keys, tokens and personal information must not be published. Non-public or missing original availability must be explicitly distinguished; do not fabricate provenance.

## Emulator 14-condition safety contract (v16.0 §19)
This is the original safety boundary for any new demonstration claim, not a current requirement to run more tests.
1. Official emulator fixed version, SHA, signature and publisher.
2. Loopback-only HTTPS, no public port.
3. Emulator-generated credentials and CA only, request authentication, no real AWS profile.
4. Valid CA and hostname verification; never disable TLS verification.
5. Telemetry OFF.
6. Isolated network namespace with no external route, independently evidenced.
7. Independent probe confirms real AWS endpoints unreachable.
8. Local STS synthetic account and generated identity (historical synthetic identity: twelve zeroes).
9. Provider endpoint and allowed account bound to synthetic identity.
10. Disposable root and local state entirely separate from operational roots/state.
11. Saved-plan address and ownership scope verified before apply/destroy.
12. Created IDs and owner identified; pre-existing resources remain unchanged.
13. Independent API/CLI checks for create/update/delete and nonexistence.
14. Independent cleanup of resources, state, backups, credentials, CA, plan, processes, containers and images.
Stop before resource operations if any applicable condition is unknown or fails; on partial failure revalidate synthetic identity/loopback and clean up owned IDs only. Historical isolation design: official emulator, standard runner, network none, read-only, no-new-privileges, tmpfs; publisher verification before isolation and lifecycle after isolation. Separate Owner approval for a new root/scenario or manual real-world activity; no real AWS or new costs authorized. No additional source Required Check simply to advertise a demonstration.

## Retained blockers and source contracts (v16.0 §11)
| ID | Technical purpose; not a new disposition |
|---|---|
| B-01 | AWS-supported MWAA runtime/constraints, CVE/compatibility and isolated DAG tests; no unapproved downgrade or self-host substitute. |
| B-02 | Karpenter chart/CRD exact archives, independent provenance, age, render, writer, license and security. |
| B-03 | Controller OCI index/platform child/config/layer provenance; dynamic images and acmesolver closure. |
| B-04 | Regional feature/ownership, CSPM membership/Config mapping, Security Hub, Investigations, quotas. |
| B-05 | IAM/KMS/SG/NP/DNS/FQDN/retention/route/flow/PKI/replay/restore safety contracts. |
| B-06 | Lenses/Glue/Flink distribution, complete classpath/Java, license, security and compatibility. |
| B-07 | Changed/new tool or artifact trust, security, license, age, compatibility before actual use. |
| B-08 | Historical image-provenance gap; not a fabricated image identity or general stop gate. |
| B-09 | Datadog site/features/FQDN/flow/sampling/SLO. |
| M0-02 | Outer archive authenticity versus fixed internal-source match; do not conflate. |
| V-01/V-02/VL-01 | Current governance, offline and live are distinct. |
Actual disposition is recovered from relevant Git decisions and the current policy. Unknown account/region/principal/flow/artifact inputs remain typed BLOCKED, not invented or silently enabled. Removal from an overall completion condition does not authorize use.

## CORE / VERIFY / TQ provenance and security (v16.0 §§28–31)
- CORE C00–C07/C03a: bounded existing execution closure. Standard runner TCB and explicit public-key anchors; static command/import/subprocess/action/lock/external-data use map; direct/indirect/planned/verification-only/FU-only/unknown distinctions; version/SHA/platform pins; archive and installed binary identity; official signature/registry/lock/publisher checks, TLS and independent anchor trust; official advisory mapping; license/age, compatibility, baseline verification floors, evidence and scoped acceptance. Unknowns/blocking unresolved or missing required original are not PASS.
- VERIFY historical V01–V07: independent trust anchors and two implementations for applicable trust bootstrap, TUF rotation/freshness/rollback protection, Sigstore subject/identity/issuer/transparency/timestamp, positive and negative controls, scanner coverage/freshness/isolation, scoped acceptance. The separate historical V06 scanner qualification is not an overall completion requirement after the v17 transition; underlying HOLD and actual-use gates are retained. No self-bootstrap.
- TQ: version adoption is distinct; official identity, provenance, security, age, compatibility with roots/state/CI, scoped review. Production adoption retains 14-day release age; elapsed age alone never means safe. Fixed accepted versions are not upgraded merely for a new release.
- Security (C04 / §30): KEV or Critical/High with attack prerequisites in actual use is blocking; resolve by FIXED or technically supported scoped NOT_AFFECTED, not blanket waiver. Nonblocking residual risk requires scope/evidence/expiry/authority. Reassess when advisories, KEV/exploitation, fixed release, version, input, closure, trust, external CI use or TQ change. Unknown severity is not low severity. Official OSV/GHSA/Go DB/vendor sources; record limitations and aliases/ranges. A static/symbol/control argument must be scoped; unobserved behavior is not proved impossible. Isolation derives from credential/network/write/process/resource/privilege threats.
- Reuse evidence only for exact equivalent scope, input, lock/tool versions, trust, fixtures, execution and security conditions. No transfer of offline or emulator success to live AWS or another scenario. No weakening of CI floors/negative controls.

## Historical performance facts and design rationale (v16.0 §§18-C/D)
PR #122 same tested tree: PR Safety FULL run 46742494915 elapsed 42:58, jobs 43:12; Terraform offline run 46750474871 elapsed 29:19, jobs 29:14; static PR 46742495087 elapsed 0:28, job 0:23; static main 46756987227 job 0:13. Not a current benchmark or billing claim. Historical design used resource-bounded runtime workers auto <=4, job-local shared provider cache for 22 configurations, unique provider binary, cleanup threshold 20 GiB; full prerequisites, negative/mutation/fixture assertions retained. Runner variance was a hypothesis, not established causation. Avoid duplicating CI/harness optimization; next natural change is the appropriate observation opportunity.

## Historical improvement register (v16.0 §20-A)
REF-A01–06 concerns: synthetic state incident recovery, drift classification without auto-apply, brownfield discovery/import and single ownership, state backend IAM/access audit, multi-environment reuse, interview evidence distinguishing design/offline/emulator/live. These inform current backlog only, not mandatory tasks or authorization to resume.

## Original design sources
See the package provenance JSON, historical v18.1 pages and the already-published GOV-HANDOVER-01-CODEX recovery inventory. The latest policy retains the five technical attachments; no claim that every attachment is identical to an existing separately indexed evidence artifact. No previous PDF or raw review file is republished here.
