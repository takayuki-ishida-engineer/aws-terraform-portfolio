# Cross contracts, typed input boundaries and design references

> **Historical reference only. Not an executable policy, Writer approval, current security acceptance, or permission to reopen work.** The latest MASTER POLICY governs current decisions. Git main is the source-of-truth for current implementation; this evidence branch must never be merged with main in either direction.

Source: `AWS_Terraform_Portfolio_MASTER_POLICY_20261205_v18_1.pdf`, v18.1 pp. 38–49 = historical v18.0 pp. 27–38; 20 cross contracts, 32 inputs, fixed design and unresolved delta.

Public-safe extracted text snapshot, not a byte-identical PDF, signed original, or layout-preserving transcription. Page order and identifiers are retained; extraction line breaks/control characters and irrelevant local-time labels are normalized. Statements such as “current”, “approved”, “required” or future dates below describe the historical source date, not a new authorization.

## Source page 38

```text
SECTION 22
20 Cross Contracts — 完成共有契約
X01–04はINT-00より前。X05–20は該当FU使用前・LAND・ACCの原Gateを保持する。以下は設計のcurrent
contract/verificationであり、Technical StatusはGit Decisionから取得する。
ID / Area Current contract / Verification
X01 Capability / Profile Capability selection separate from actual mode; require typed flags, dependency
closure and explicit activation; reject missing consumer producer; preserve desired
flags when blocked. All eight profiles, legacy zero-diff, no silent resource disable.
Canada R1–R4 Investigations held; US R5/R6 conditional; minimal/serverless-only
retain false.
Verification: positive 8 profile selections, negative missing producer/strict
dependency/unknown region/unapproved disable; independent Profile/DAG result,
no live claim
Gate: INT-00
X02 DB / state DEV rds, STG/PROD aurora provisioned; preserve 7 roots, state keys and 6 moved
blocks. Change engine only by migration with backup/restore, not moved across
resource types. PITR native vs AWS Backup ownership separate; no destroy/
replacement without approved migration.
Verification: mock plan address comparison, reject engine-changing moved /
delete / replace / implicit default; restore and data integrity witnesses separately
Gate: INT-00
X03 Shared account
ownership
For each account feature require mode create/existing/disabled, scope/region/
account identity and exactly one writer. existing read-only; disabled no resource or
implicit teardown; no org creation. CSPM vs unified Security Hub vs Security Lake
distinct. Config recorder ownership explicit, global region scope explicit.
Verification: positive create/read-only/disabled and negative mutation of existing,
wrong account, multiple writers; Security Lake org trail prerequisite and Config
ownership matrix
Gate: INT-00
X04 Encryption / retention Per resource encryption/delivery/retention/key owner typed matrix. tfstate SSE-S3
native lockfile 90d; legacy ECR AES256; ALB SSE-S3; Security Lake D-04-EX01 only;
strict CMK where supported; no downgrade or auto-reencrypt. Retain old keys for
data, snapshots, events. KMS deletion wait 30d design only; approval/audit no TTL;
DEV CW 30d and raw/audit 400d; DB 7/14/35 PITR, snapshots 30/90/365 and DDB35
as approved candidate design. Exact identities/conditions before FU, undefined
capability blocks.
Verification: positive explicit algorithm/domain and exception; negative missing
consumer, arbitrary exception, deletion/disable/key loss, cross-scope grant,
unknown retention; reviewed matrix and non-destructive mock plan
Gate: INT-00
EFFECTIVE 2026-12-01
MASTER POLICY | Operational & Design Contract 48 / 71
AWS TERRAFORM PORTFOLIO / MASTER POLICY v16.0
v17.0 / DESIGN REFERENCE ONLY | Original v16.0 page 48 / 71
Technical design retained. Legacy execution / verification gates superseded by v17.0 sections 01-09.
MASTER POLICY v17.0 | Appendix B / Original design excerpt 28 / 39
```

## Source page 39

```text
ID / Area Current contract / Verification
X05 Firewall bootstrap Use routed NFW; base -> firewall ready -> routes activate -> workload enable.
Separate desired from applied phase. No default direct NAT for protected workload
during activation; symmetric per-AZ return route; lock route/association writes to
deployment principal, including retag/bypass paths. Existing DEV false path
preserves 16-resource rehearsal. If phase separation cannot preserve ownership,
stop for decision.
Verification: Original linked contract/test and independent positive/negative
evidence; no E1/E2 replacement of mandatory witness.
Gate: affected FU before use / LAND / ACC as original
X06–X10
ID / Area Current contract / Verification
X06 Effective flow Flow catalog source/destination identity, port, AZ, route, SG, policy, DNS, auth,
readiness. External public OAuth/DD/Git hosting routes require narrow approved
path; VPC endpoint policies only for supported endpoint types. No managed Argo
endpoint policy assumed. Karpenter pre-created profile and node SG.
Verification: Original linked contract/test and independent positive/negative
evidence; no E1/E2 replacement of mandatory witness.
Gate: affected FU before use / LAND / ACC as original
X07 PKI ownership / flags Keep 20 roots: security-baseline owns PCA and certificate infrastructure; ops-automation owns common operational interfaces, with certificate workflow/SSM
lifecycle assigned explicitly to security-baseline (no second writer). api reads typed
approved ARN; origin mTLS depends on edge+pki+valid imported certificate;
automation depends on mTLS. P0-02 auto export stages material only in approved
secure store, k8s_certs sole cluster Secret writer; operator delivery remains. No
plaintext in Terraform.
Verification: Original linked contract/test and independent positive/negative
evidence; no E1/E2 replacement of mandatory witness.
Gate: affected FU before use / LAND / ACC as original
X08 P0-03 state
transaction
Rotation ID stable, Attempt ID per new key/CSR, idempotency token bound to
attempt. Reconcile orphan public cert fingerprint, ownership, actual use; never
delete on tag alone. Desired SSM ARN version pinned and valid, stage sole Terraform
writer, dual pins before switch. Separate versioned successor transition contract
referencing old receipt/UID/cluster/hashes, old FORMAT1 remains untouched. No
np1->np2b migration or Live authorization implied. Verify actual API->gateway
route, observed cert identity, not a direct Lambda probe alone; failure rolls back or
stops, no retirement without verification.
Verification: Original linked contract/test and independent positive/negative
evidence; no E1/E2 replacement of mandatory witness.
Gate: affected FU before use / LAND / ACC as original
X09 NP-2B / NP-3 np1-v5 exact existing schema, hashes, 62/9/17/45. np2b-v6 independent 67/9/17/50.
Desired profiles can request standard enforcement only with np2b; actual enable
remains separately authorized, DEV false. Never auto-inject runtime_contract into
legacy hash input. No existing receipt migration.
Verification: Original linked contract/test and independent positive/negative
evidence; no E1/E2 replacement of mandatory witness.
Gate: affected FU before use / LAND / ACC as original
EFFECTIVE 2026-12-01
MASTER POLICY | Operational & Design Contract 49 / 71
AWS TERRAFORM PORTFOLIO / MASTER POLICY v16.0
v17.0 / DESIGN REFERENCE ONLY | Original v16.0 page 49 / 71
Technical design retained. Legacy execution / verification gates superseded by v17.0 sections 01-09.
MASTER POLICY v17.0 | Appendix B / Original design excerpt 29 / 39
```

## Source page 40

```text
ID / Area Current contract / Verification
X10 Application
connectivity
Do not quietly extend np2b inventory or claim application E2E. Add separately
versioned scoped application integration contract (route writer, VirtualService,
AuthZ, SG/NP, DB/IRSA identity); fixture tests and documented live limitation. If not
approved, keep existing deny and mark integration scope blocked; do not count
connected app as complete.
Verification: Original linked contract/test and independent positive/negative
evidence; no E1/E2 replacement of mandatory witness.
Gate: affected FU before use / LAND / ACC as original
X11–X15
ID / Area Current contract / Verification
X11 Argo / bootstrap /
authority
Primary Argo namespace trusted; automatic policy full Secrets/AppProjects access is
residual boundary; RBAC cannot subtract access. Admission protects mutations
only, reads require authorization. Prefer scoped custom RBAC as supported, no
broad extra access. Explicit sourceNamespaces/repos/dest, pre-rendered versioned
artifacts, cluster bootstrap exact GVK ownership, no overlap/force conflicts/prune of
runtime. Stop if effective grants cannot be bounded.
Verification: Original linked contract/test and independent positive/negative
evidence; no E1/E2 replacement of mandatory witness.
Gate: affected FU before use / LAND / ACC as original
X12 Controller exception /
storage
Only dedicated namespaces with explicitly approved PSA relaxation, VAP and RBAC
enforce exact workload template, generated Pod, SA and digest, volumes/paths/
modes. Check CREATE/UPDATE/subresources and controller identities, not label
alone. Separate Lease/CRD/webhook field ownership. Persistent workloads require
approved CSI/storage or clearly defined ephemeral limitations; do not claim
durability when ephemeral. Metrics Server APIService TLS trust independent of
optional PCA (approved external bootstrap if needed).
Verification: Original linked contract/test and independent positive/negative
evidence; no E1/E2 replacement of mandatory witness.
Gate: affected FU before use / LAND / ACC as original
X13 Telemetry ownership Correct v0.1 response ambiguity: both keep shared collectors; DD logs/system/
process/cluster metrics disabled as applicable; DD APM/SLO, X-Ray only Native.
Signal-level source/collector/storage/alert owner. No Application Signals, Windows,
duplicated ksm, unnecessary node exporter. Alert suppression/replay no mutation.
Verification: Original linked contract/test and independent positive/negative
evidence; no E1/E2 replacement of mandatory witness.
Gate: affected FU before use / LAND / ACC as original
X14 Automation /
exception
Strict supports but does not automatically activate exposure remediation. Standard
SFN, SSM result check, conditional base-table read/write, lease and reconciliation,
bounded S3 pointers. Git release exceptions separate from runtime operational
exceptions; critical release block. Append-only audit without TTL.
Verification: Original linked contract/test and independent positive/negative
evidence; no E1/E2 replacement of mandatory witness.
Gate: affected FU before use / LAND / ACC as original
EFFECTIVE 2026-12-01
MASTER POLICY | Operational & Design Contract 50 / 71
AWS TERRAFORM PORTFOLIO / MASTER POLICY v16.0
v17.0 / DESIGN REFERENCE ONLY | Original v16.0 page 50 / 71
Technical design retained. Legacy execution / verification gates superseded by v17.0 sections 01-09.
MASTER POLICY v17.0 | Appendix B / Original design excerpt 30 / 39
```

## Source page 41

```text
ID / Area Current contract / Verification
X15 Data contract Separate Airflow and dbt image/deps; MWAA execution IAM principal dedicated
access entry + scoped groups/RBAC where supported; no broad edit, restrict Pod/SA
and namespace. Route-specific Connect/Flink/Firehose, explicit serialization, S3
notification single writer, Redshift SQL and LF owner. Unverified Airflow managed
patch release blocker; no silent downgrade/fallback.
Verification: Original linked contract/test and independent positive/negative
evidence; no E1/E2 replacement of mandatory witness.
Gate: affected FU before use / LAND / ACC as original
X16–X20
ID / Area Current contract / Verification
X16 Artifact / ECR
generations
Preserve legacy v1 lock/validator; additional catalog for new images/charts,
deterministic registry union without altering 3 addresses. Explicit active/rollback/
referrer sets; verify image and signature artifacts separately, no cleanup of required
generations. AWS managed agent separate restricted exception; offline synthetic
provenance not real release identity.
Verification: Original linked contract/test and independent positive/negative
evidence; no E1/E2 replacement of mandatory witness.
Gate: affected FU before use / LAND / ACC as original
X17 Local workflow Shared typed Root catalog, isolation before console, local-only offline backend and
no credentials/network, expected bucket owner and protected bucket deletion
guard, unique plan/lock/hash tied to approved account/backend/root/source,
atomic managed JSON with no duplicate tfvars. Keep old 7 inputs and emulator
adapter; explicit execution approval for modifications.
Verification: Original linked contract/test and independent positive/negative
evidence; no E1/E2 replacement of mandatory witness.
Gate: affected FU before use / LAND / ACC as original
X18 CI / ownership Protected CI base owns schema/generator and legacy 38 counts; FU fragments only,
deterministic aggregate, no reductions. INT-00 owns typed contracts and assign
exclusive paths. Runtime files incl common.py RT-01 main only; image inventory
extension separate, common guard changes dedicated approved scope; no
weakening required main check.
Verification: Original linked contract/test and independent positive/negative
evidence; no E1/E2 replacement of mandatory witness.
Gate: affected FU before use / LAND / ACC as original
X19 Merge / proof / ledger queue:max within bounded capacity and per-scope grouping, no absolute no-cancel
promise; require run/attempt/HEAD/base/tree and all shards. Serial premerge base
and tree, postmerge parent/tree; same trusted base protection. PROOF tests wrong
checks/bypass, operational approval. Keep 18 records immutable; exact scenario/
operation summary and harvest; no fabricated ACC self evidence.
Verification: Original linked contract/test and independent positive/negative
evidence; no E1/E2 replacement of mandatory witness.
Gate: affected FU before use / LAND / ACC as original
overlapping owner. Physical grouping: see §§08/18; exact FULL and offline
contracts and independent acceptance retained. No
EFFECTIVE 2026-12-01
MASTER POLICY | Operational & Design Contract 51 / 71
AWS TERRAFORM PORTFOLIO / MASTER POLICY v16.0
v17.0 / DESIGN REFERENCE ONLY | Original v16.0 page 51 / 71
Technical design retained. Legacy execution / verification gates superseded by v17.0 sections 01-09.
MASTER POLICY v17.0 | Appendix B / Original design excerpt 31 / 39
```

## Source page 42

```text
ID / Area Current contract / Verification
X20 Acceptance and
fallbacks
No substitute for approved service or acceptance by E1/E2. Mark blockers
separately; never PASS by missing evidence or unapproved disabling. Source/
Offline/limited Emulator separate; actual AWS/cluster/credentials/cost prohibited.
M1 and OD-HO-06 remain separate gates under current policy.
Verification: Original linked contract/test and independent positive/negative
evidence; no E1/E2 replacement of mandatory witness.
Gate: affected FU before use / LAND / ACC as original
EFFECTIVE 2026-12-01
MASTER POLICY | Operational & Design Contract 52 / 71
AWS TERRAFORM PORTFOLIO / MASTER POLICY v16.0
v17.0 / DESIGN REFERENCE ONLY | Original v16.0 page 52 / 71
Technical design retained. Legacy execution / verification gates superseded by v17.0 sections 01-09.
MASTER POLICY v17.0 | Appendix B / Original design excerpt 32 / 39
```

## Source page 43

```text
SECTION 23
32 Typed Root Input Boundaries
入力のClass、Owner/FU、Gate、条件と必要Evidenceを保持する。候補値やFixture defaultはDeploy default
ではない。明示入力なしの有効化、無断置換・fallbackは禁止。
Root / Field Class / FU / Condition / Gate
kms / key_administrator_principal_arns PREPLAN_DESIGN / S1
Exact principal policy; operator-specific ARNs at plan time; no
wildcard admin
Gate: INT-00 X04; S1 pre-implementation
Evidence: B-05 key policy matrix
kms / deletion_window_days PREPLAN_DESIGN / S1
30d; no delete permission or actual scheduling implied
Gate: M0 approved design; INT-00 X04; S1
Evidence: B-05 retention matrix
access / identity_center.instance_arn TYPED_OPERATOR_PARAMETER / Owner
Operator value and independent identity evidence; no implicit existing
resource change
Gate: M0 typed contract; before affected plan/activation
Evidence: Identity Center instance evidence
access /
permission_boundary_statements
PREPLAN_DESIGN / S2
Protected boundary and trust model at INT-00; exact actions/
resources/conditions before S2
Gate: INT-00 X01/X03; S2 pre-implementation
Evidence: B-05 action/resource/condition matrix
security-baseline /
securityhub_standards
PREPLAN_EVIDENCE / S4
FSBP/CIS candidates; exact membership and Config mapping; no
automatic waiver
Gate: S4 pre-implementation; INT-00 X03 shared ownership
Evidence: B-04 per-region control catalog
security-baseline /
pca_subjects_and_validity
PREPLAN_DESIGN / S6
Approved validity, exact issuer/subject/template/ownership, no early
certificate generation
Gate: INT-00 review; S6 pre-implementation
Evidence: none (design value)
network-protection /
dns_firewall_domain_lists
PREPLAN_DESIGN / S7
Exact per-feature FQDN/CNAME and resolver boundary before
dependent protected route; no fallback
Gate: INT-00 X01/X04 shared invariant; S7 pre-implementation;
dependent route readiness
Evidence: B-05 flow catalog, B-09 Datadog FQDN
EFFECTIVE 2026-12-01
MASTER POLICY | Operational & Design Contract 53 / 71
AWS TERRAFORM PORTFOLIO / MASTER POLICY v16.0
v17.0 / DESIGN REFERENCE ONLY | Original v16.0 page 53 / 71
Technical design retained. Legacy execution / verification gates superseded by v17.0 sections 01-09.
MASTER POLICY v17.0 | Appendix B / Original design excerpt 33 / 39
```

## Source page 44

```text
Root / Field Class / FU / Condition / Gate
network-protection /
nfw_stateful_domain_rules
PREPLAN_DESIGN / S7
Exact same-domain SNI/IP, AZ and symmetric route; no bypass
Gate: INT-00 shared invariant; S7 pre-implementation; X05 activation
approval
Evidence: B-05 flow catalog, B-09
Root / Field Class / FU / Condition / Gate
network-protection / firewall_logging PREPLAN_DESIGN / S7
FLOW/ALERT split approved; exact destination/key/retention before
implementation
Gate: INT-00 X04; S7 pre-implementation
Evidence: B-05 retention/KMS matrix
edge / custom_domain TYPED_OPERATOR_PARAMETER / Owner
Operator value and independent identity evidence; no implicit existing
resource change
Gate: M0 typed contract; before affected plan/activation
Evidence: domain ownership evidence
edge / viewer_certificate_arn TYPED_OPERATOR_PARAMETER / Owner
Operator value and independent identity evidence; no implicit existing
resource change
Gate: M0 typed contract; before affected plan/activation
Evidence: issued public certificate
database / instance_class TYPED_CAPACITY_PARAMETER / C5
No deployment default; explicit selected value, capability/quota/
compatibility evidence; fixture only defaults
Gate: M0 typed contract; INT-00 where original gate requires; before
affected plan/activation
Evidence: B-04 regional availability and quota
database /
performance_insights_retention_days
TYPED_CAPACITY_PARAMETER / C5
No deployment default; explicit selected value, capability/quota/
compatibility evidence; fixture only defaults
Gate: M0 typed contract; INT-00 where original gate requires; before
affected plan/activation
Evidence: none (design value)
observability / investigations PREPLAN_EVIDENCE / O2
Canada R1-R4 fail closed; desired flag retained; no implicit E3
Gate: O2 pre-implementation for selected region; PV-13 before
affected profile readiness/INT-00 review; M6 witness
Evidence: B-04 region evidence
observability / datadog_site_and_fqdn PREPLAN_EVIDENCE / O1
Site/feature exact config and flows before use; no automatic fallback
Gate: O1/S7/C1 before affected implementation/route activation;
PV-06
Evidence: B-09 effective configuration
EFFECTIVE 2026-12-01
MASTER POLICY | Operational & Design Contract 54 / 71
AWS TERRAFORM PORTFOLIO / MASTER POLICY v16.0
v17.0 / DESIGN REFERENCE ONLY | Original v16.0 page 54 / 71
Technical design retained. Legacy execution / verification gates superseded by v17.0 sections 01-09.
MASTER POLICY v17.0 | Appendix B / Original design excerpt 34 / 39
```

## Source page 45

```text
Root / Field Class / FU / Condition / Gate
ops-automation / runbook_iam PREPLAN_DESIGN / O4
Exact operation policy and runbook cap/reconciliation; RB07 zero
witness unchanged
Gate: O4 pre-implementation; INT-00 shared authority
Evidence: B-05
Root / Field Class / FU / Condition / Gate
ops-automation /
approval_max_ttl_seconds
PREPLAN_DESIGN / O4
900 seconds; anchored trusted policy and boundary tests
Gate: M0 approved design; INT-00 review; O4
Evidence: none (policy value)
backup / retention_matrix PREPLAN_DESIGN / O6
Approved candidates and native/Backup ownership; exact per-resource retention before use
Gate: INT-00 X04; O6 pre-implementation
Evidence: B-05
data-streaming / msk_kafka_version PREPLAN_EVIDENCE / A1
Exact supported API token/mode and regional evidence
Gate: A1 pre-implementation
Evidence: B-06 connector compatibility
data-streaming /
broker_instance_type_and_count
TYPED_CAPACITY_PARAMETER / A1
No deployment default; explicit selected value, capability/quota/
compatibility evidence; fixture only defaults
Gate: M0 typed contract; INT-00 where original gate requires; before
affected plan/activation
Evidence: B-04 quota
data-streaming / connector_artifact PREPLAN_EVIDENCE / A1
Plugin artifact and compatibility/CVE/license lock
Gate: A1 pre-implementation
Evidence: B-06
data-streaming /
flink_runtime_and_connector
PREPLAN_EVIDENCE / A1
Managed runtime token, secure compatible actual closure; no silent
upgrade
Gate: A1 pre-implementation
Evidence: B-06
data-warehouse / mwaa_version EXTERNAL_RELEASE_BLOCKER / A3
Vendor-supported secure release and compatibility; no waiver or
substitute
Gate: A3 affected MWAA implementation/use/deployment; M6/M7
affected acceptance HOLD
Evidence: B-01: AWS-supported patched MWAA runtime and its
constraints file
EFFECTIVE 2026-12-01
MASTER POLICY | Operational & Design Contract 55 / 71
AWS TERRAFORM PORTFOLIO / MASTER POLICY v16.0
v17.0 / DESIGN REFERENCE ONLY | Original v16.0 page 55 / 71
Technical design retained. Legacy execution / verification gates superseded by v17.0 sections 01-09.
MASTER POLICY v17.0 | Appendix B / Original design excerpt 35 / 39
```

## Source page 46

```text
Root / Field Class / FU / Condition / Gate
data-warehouse /
mwaa_environment_class
TYPED_CAPACITY_PARAMETER / A3
No deployment default; explicit selected value, capability/quota/
compatibility evidence; fixture only defaults
Gate: M0 typed contract; INT-00 where original gate requires; before
affected plan/activation
Evidence: B-01, B-04
Root / Field Class / FU / Condition / Gate
data-warehouse /
redshift_base_capacity
TYPED_CAPACITY_PARAMETER / A2
No deployment default; explicit selected value, capability/quota/
compatibility evidence; fixture only defaults
Gate: M0 typed contract; INT-00 where original gate requires; before
affected plan/activation
Evidence: none (design value)
data-warehouse / emr_release PREPLAN_EVIDENCE / A3
Exact release/region/runtime and lock
Gate: A3 pre-implementation
Evidence: B-04, B-07
data-warehouse / dbt_image_digest PREPLAN_EVIDENCE / A6
Published image: raw digest before use; self-built: base and deps
pinned before build, output digest after build
Gate: A6 pre-implementation input lock; generated output before use
Evidence: B-07
platform-addons /
chart_versions_and_digests
PREPLAN_EVIDENCE / C2/O1/S6/S8
Raw published chart, CRD, image closure and verified dependency/
privilege inventory; all 21 image candidates retained
Gate: C2/O1/S6/S8 before respective artifact-dependent
implementation/render
Evidence: B-02, B-03, B-07
platform-addons /
protected_bootstrap_bundle_sha256
POST_IMPLEMENTATION_WITNESS / C3
Measured final bundle digest, not invented preplan value
Gate: C3 after implementation; before dependent activation/
acceptance
Evidence: render of fixed artifacts
platform-addons /
identity_center_mapping
TYPED_OPERATOR_PARAMETER / Owner
Operator value and independent identity evidence; no implicit existing
resource change
Gate: M0 typed contract; before affected plan/activation
Evidence: Identity Center instance
ec2-service / ami_id TYPED_OPERATOR_PARAMETER / A5
Operator value and independent identity evidence; no implicit existing
resource change
Gate: M0 typed contract; before affected plan/activation
Evidence: B-07 Packer/Ansible archives
EFFECTIVE 2026-12-01
MASTER POLICY | Operational & Design Contract 56 / 71
AWS TERRAFORM PORTFOLIO / MASTER POLICY v16.0
v17.0 / DESIGN REFERENCE ONLY | Original v16.0 page 56 / 71
Technical design retained. Legacy execution / verification gates superseded by v17.0 sections 01-09.
MASTER POLICY v17.0 | Appendix B / Original design excerpt 36 / 39
```

## Source page 47

```text
Root / Field Class / FU / Condition / Gate
ec2-service / instance_type TYPED_CAPACITY_PARAMETER / A5
No deployment default; explicit selected value, capability/quota/
compatibility evidence; fixture only defaults
Gate: M0 typed contract; INT-00 where original gate requires; before
affected plan/activation
Evidence: none (design value)
EFFECTIVE 2026-12-01
MASTER POLICY | Operational & Design Contract 57 / 71
AWS TERRAFORM PORTFOLIO / MASTER POLICY v16.0
v17.0 / DESIGN REFERENCE ONLY | Original v16.0 page 57 / 71
Technical design retained. Legacy execution / verification gates superseded by v17.0 sections 01-09.
MASTER POLICY v17.0 | Appendix B / Original design excerpt 37 / 39
```

## Source page 48

```text
SECTION 24
固定設計・原本・変更管理
本PDFを現行の規範正本とし、Gitに保管した固定設計原本・実装・Evidenceを併用する。旧Policyや特定の会
話は不要。設計原本・詳細Delta・検証記録はEvidence Branchに一元保管し、既存原本を再格納・PDFへ複製
しない。設計のSchema/legacy互換識別子は技術契約として保持し、現行権限は本文が統括する。
内包付録 使用目的
01_Portfolio_Design_Specification.json 全Schema、20 Root/33 Interface/37 Phase/92 Edge/66
Predicate/8 Profile、I/O、運用・SQL・Runtime、Writer候補、
詳細Blocker/候補Matrix。
02_Implementation_Task_Contracts.json 正式DAG、26 PR/Task Packet、27 FU Packet、legacy work、
Exact Writer候補、Test・Acceptance・Stop・Evidence、初期
Slice。
03_Witness_Traceability.json 全120 Witnessの逐語原文・明確化・解決条件・FU/Test/Gate・
14 Package・Gap/OD/R10対応。
04_Detailed_Domain_Design.html 完全なサービス/除外Matrix、Architecture、Telemetry、Root/
Ownership、PKI、Data/Operations/Runbook、再利用・
Runtime・例外設計。
ANNEX_MANIFEST.json 内包付録のファイル名・Size・SHA-256と設計規模。
PDFの添付ファイル（Attachments）を標準PDF Readerで取り出して使用する。許可された環境でのみ抽出
し、Manifestを照合する。Agentが添付を読めない場合は、Ownerが正規の方法で取り出した必要ファイルのみ
共有する。拒否/予期しないAskを迂回する目的で別手段へ移らない。
内包付録01〜04は現行の設計仕様・実装契約・Traceability・詳細表であり、固定原本そのものの複製ではな
い。原本の確認はGitを優先する。差分・原本Hash・公開可否・真正性の制約はEvidence/Decisionで管理し、
PDFに転記しない。
Git参照の固定入口
AGENTS.md、CLAUDE.md、README.md、docs/portfolio-verification-policy.md、docs/step3/**、docs/
deployment-configuration.md、docs/step1-audit-report.md、docs/dev-runbook.md、docs/k8s-runtime-apply-destroy-design.md、scripts/local-workflow/README.md、kubernetes/platform-bootstrap/
README.md、docs/v7-rest-private-integration-feasibility.md、docs/np2-network-policy-flow-contract.md、docs/step2-emulator-rehearsals.md、docs/evidence/emulator-runs/**、scripts/ci/
README.md、impact_map.json、tests/expected-counts.json、Workflows、Runtime Contract Registry。存
在・現行実装をGitで確認。
Scope/完成条件、Architecture、IAM/Secret/TLS/State、Emulator、安全/CI/Protection、役割・費用・Agent
運用、設計/必須受入条件の変更時にPDF改訂。日々の実測結果・SHA/PR/Run/件数はGitを正とし改訂しない。
EFFECTIVE 2026-12-01
MASTER POLICY | Operational & Design Contract 60 / 71
AWS TERRAFORM PORTFOLIO / MASTER POLICY v16.0
v17.0 / DESIGN REFERENCE ONLY | Original v16.0 page 60 / 71
Technical design retained. Legacy execution / verification gates superseded by v17.0 sections 01-09.
MASTER POLICY v17.0 | Appendix B / Original design excerpt 38 / 39
```

## Source page 49

```text
SECTION 25
追加設計Delta・未確定入力の扱い
設計対象 条件
Regional Capability CSPMと統合Security Hubを分離。Control Membership、Config ownership、
Region/AZ/Quota、Investigationsのdesired/effectiveを型付き確認。Canada
fail-closed維持。
Encryption / Retention resource/key/domain/consumer、例外、retention/backup/restore、single
writer、非破壊、承認済み候補期間、旧データ/Key保持。
PKI / Rotation issuer/subject/template、数値SSM version、ARN、旧Receipt、Successor
Journal、lease/fence、reconcile、rollback/retire。
Flow / Route / Grant exact principal/action/resource/condition、source/destination、SG/NP/
FQDN/port、AZ/endpoint policy、Network Firewallの段階有効化。
INT-00 / X01–04 共有Context/Schema/Catalog、Profile/DAG、Owner/Mode/State/Key
binding。GUARD唯一Writer。Typed inputの欠落はBLOCKED。
原本参照：evidence/EVIDENCE_INDEX.jsonのartifact_id「GOV-HANDOVER-01-CODEX」から登録されたZIPを
取得し、originals/内のRevision6_Final_Contracts.jsonおよびREV6_*設計原本をMANIFEST.json・
SHA256SUMSで照合する。必要な後続設計DecisionもIndexから探索する。Git内原本を再取得・再生成する必
PDFには原本の所在・優先順位・利用規則だけを残す。A01等の公開制約やM0-02の真正性・受入状態は
Gitの対象別Decisionで判断し、設計原本が格納されていることだけで別Gateを解除しない。
EFFECTIVE 2026-12-01
MASTER POLICY | Operational & Design Contract 61 / 71
AWS TERRAFORM PORTFOLIO / MASTER POLICY v16.0
B04/B05・X01〜04・INT-00の詳細設計DeltaはEvidence Branchの固定原本から取得し、本文の規範と併用する。候
補Matrixは公式Provider/Feature/Region/Quota/Policy確定ではない。厳密行・安全条件は正式採用/実使用前に成
立。Draftは未知入力をBLOCKEDとし、構築・統合を継続。
要はない。厳密行不足は正式TaskをHOLD。§03のDraftでは型付きBLOCKEDで統合継続。
v17.0 / DESIGN REFERENCE ONLY | Original v16.0 page 61 / 71
Technical design retained. Legacy execution / verification gates superseded by v17.0 sections 01-09.
MASTER POLICY v17.0 | Appendix B / Original design excerpt 39 / 39
```
