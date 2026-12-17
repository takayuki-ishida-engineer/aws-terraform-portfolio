# Batch 11B-3 | FINAL v1.0 | Codex implementation order

2026-12-15 Toronto · Owner approved · Phase 02 SOURCE ONLY · DEV ca-central-1

## 0. Execute this order once

Implement every independently coherent, authorized source correction in this packet in the specified repository. The Owner approved all proposed Batch 11B-3 decisions and the bounded implementation, including one normal commit and push if changes qualify. Do not return a plan in place of the work. This is a final implementation order with explicit local blockers. It does not certify Batch completion, authenticate an external party or authorize production activity.

**Precedence.** Effective repository controls and the Phase 02 restrictions remain binding. Within that boundary §0 controls the rest of this file. Part I supplies the updated baseline, changes, and acceptance. Apply H and G corrections over earlier technical notes, F over the earlier Decoder notes and C over the historical single-stream design. Part II contains the unmodified 11B-2 predecessor for retained requirements only. Never execute its old preflight target, commit, push or old batch as a separate run. The only target is §1 of Part I. Historical HOLD, pending approval, previous path exclusions, research assignments, no-issuance labels and earlier 180-second decisions in the references are superseded by this order for the approved purposes. Technical gaps remain local blockers. No separate attachments are required for the two specifications.

### 0.1 Authority and limits

- Use all 20 rows of Part II §5 and all 15 findings of Part I §5. Internal work first, then R01–R03, then final I08 reconciliation. Keep already satisfied work intact. Approval covers the 64 existing Appendix A paths and the four existing paths in Part I §2 for their listed purposes only. Maximum 68 distinct existing mode-100644 paths. No minimum. Enforce the actual owner, scoped writer, protected directory, shared-file and branch restrictions. Do not edit governance to obtain access.
- Extend the purpose of scripts/local-workflow/handoff.py only to include the I07 read-only comparison in C.6 and F5 alongside I05. Retain GUARD-01 and CI-INT enforcement. Authorize the Flux passthrough, JFrog fallback removal and paired Datadog changes in G1. No alternate writer. A guard denial blocks the affected change and its inseparable dependents.
- Retain the eight D4 decisions and OD-03 through OD-06. OD-01 adopts 185 seconds for the dedicated Helix events queue only, 180 seconds for all other callers, with the existing 30-second timeout and 5-second batch window. Use var.helix_route != null ? 185 : 180 at the events queue and preserve the H6 deletion-protection discriminator. Update aligned projections, validations and comparisons in the same coherent change. No queue replacement, redrive, activation or scope extension.
- OD-02 approves tightening the existing GitHub publisher trust only. Keep exact aud and sub. Add StringEquals for token.actions.githubusercontent.com:repository_id and token.actions.githubusercontent.com:ref only together, using the independently bound immutable repository ID as a decimal string and exact approved full publisher ref for each authorized subject. Keep subject/ref pairs separate if needed. Never substitute the portfolio checkout branch for the publisher ref. No guesses, wildcard, optional IfExists, broadening, new input path or lockout. If these values are unavailable to the admitted producer or its comparator, leave trust intact and report the exact missing binding. AWS reference: https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_iam-condition-keys.html
- Approve the C.1 analyst role change as the sole exception to the previous no-expansion rule for Elastic data access. Only in the selected external security branch, restrict the existing role to the seven exact C.1 namespace-qualified names and existing read and view_index_metadata privileges. No wildcard, cross-namespace, logs/AI, other role, AWS IAM or access to real data. Preserve internal behavior. Rule-specific stream lists remain narrower. Require producer, consumer, comparison and ownership consistency before admitting this change.
- Approve I07-F19 class semantics as described in C.5 including LIVE for genuine observations only. Approve the isolated single qualified Decoder design in F1–F4 and dependency review for the stated candidate. Qualification is still required before dependency use. No install, import, new worker file, dependency upgrade, unit creation or sandbox launch in this invocation. No synthetic evidence as LIVE, self-approval, fabricated digests or approvals consumed. A hostile-decoder independence claim requires a separate genuine witness.
- C01 is the mandatory preflight. Apply static C02/C03 checks only to the extent needed for path authority and existing wiring. Use C06 only for already supplied, authorized nonsecret inputs. Do not run C04/C05, carry out additional public research, choose a vendor API, contact tenants, or request decisions in this run. Missing host, artifact, version-specific schema or independent authority blocks only work requiring that evidence. Approval does not supply those facts.

### 0.2 Execution and stop rules

1. Read Part I §§1–5 and Appendix A, Part II §§3–6, and the relevant technical sections. Verify local and remote baseline before any edit. No clone, fetch, branch creation, checkout switch, reset, worktree repair or API commit substitute. If the checkout, remote agreement or mandatory global controls cannot be established, stop with HARD_STOP_INCOMPLETE and the specific failed prerequisite.
2. Apply the Part II §6 algorithm. Prioritize G1's digest fix, Flux and JFrog changes, H6 lifecycle and queue changes, and all other independently supported work. Evaluate each producer, consumer, validation and call site as one unit where coupled. Where G/H describe conditional vendor behavior, bind it only to the corresponding supported contract. Do not assume a tenant runs the reference release. Preserve all mandatory residual work in the ledger.
3. For a missing local prerequisite, record the affected unit, file and symbol, exact dependency and impact. Continue independent work and revisit dependents when their prerequisites become available. Do not add permanent refusal stubs, silently drop a requirement, widen access or declare a positive result without evidence. Do not run tests, linters, syntax checks, Terraform, AWS, SaaS, builds or CI. Manual source review only.
4. Follow Part I §8 exactly once. Stage only actual admitted changes. No PR. No post-push operations. Report in Japanese using the Part I §8 statuses, with all 20 units, 15 findings, actual paths and owner counts, local blockers, commit and push outcome if applicable, and unverified runtime scope. No Batch 12 transition.

## Part I — Current Batch 11B-3 contracts

## 1. Fixed baseline and preflight

- Repository: `takayuki-ishida-engineer/aws-terraform-portfolio`
- Branch: `claude/preimpl-option-c-20261211`
- HEAD: `3851c3f6b6ff63f216780f6247ea702ced2748ae`
- Tree: `63817dc7e3d137c30e07fa72f5b61cb860ebc150`
- Parent: `06cb09bad899ce0fa31724871c188374aa75203a`
- Remote ref/tree re-read on 2026-12-15; recursive tree not truncated. Previous commit: 47 modified existing paths, +4200/-287. Counts are not a validation result.
- Observed catalog counts: 140 edges, 71 predicates, 55 descriptors, 53 ordinary schemas, 113 source rows. Do not redo migration or force counts; preserve semantic compatibility. Retain 26-root architecture; actual owner count remains to be checked, not inferred.
- Before edits, perform predecessor §3 preflight at the NEW fixed baseline: clean tracked/index/untracked worktree; exact local branch/HEAD/tree/parent; origin fetch/push repository; matching remote branch via permitted `git ls-remote --exit-code origin refs/heads/claude/preimpl-option-c-20261211`; exact allowed paths and modes; AGENTS, owner rules, protected controls, active workflows, branch trigger and open-PR metadata. If baseline or global controls cannot be established, stop. No fetch unless separately authorized. If local branch is absent, no branch creation without express authorization; no pull/reset/stash/rebase/merge/cherry-pick/force push. Do not discard work.
- Fixed `AGENTS.md` blob `f5fda22fc8c78bddb453b86b1359dde360608e56`; `infra/catalog/ownership.json` blob `6699e321f6fa61de519726fad7dc782f547cbba2`. Read, do not edit. Active workflow blobs: predecessor §8. Confirm them against this HEAD and effective branch triggers before any writes/push.

## 2. Approved scope

Core scope: same 64 paths as predecessor §4, refreshed pins in Appendix A; no automatic inheritance of write permission. All paths mode 100644. Preserve each predecessor work gate, writer owner/FU, protected rule, and shared external-services limitation. No requirement to touch all listed files. Other paths read-only. CI-INT/GUARD-01 require effective controls permitting the narrow requested treatment; no bypass. Maximum 31 matched writer paths (29 ordinary, CI-INT, GUARD-01) and 33 unmatched per predecessor; re-evaluate actual matching before writing; report actual counts. An unmatched rule is not unqualified authority.

### Previously approved design decisions (D4; do not request again)

Original transcript lines 1189–1214 explicitly record the Owner's blanket approval of the eight design decisions below. Approval does not imply API compatibility, completed acquisition, actual runtime capability, or new write authority.

| Original ID | Approved direction |
|---|---|
| O-B11B3-D1-01 | Exact alarm-bound SNS CMK permissions and archive-specific crypto actions |
| O-B11B3-D1-02 | Strict typed independent evidence selecting a single supported SQS/Pipes condition contract; no guessed or broad alternative |
| O-B11B3-D1-03 | Enable deletion protection on the dedicated Helix lifecycle table in DEV |
| O-B11B3-D2-01 | Existing isolated host for independent reader/approval |
| O-B11B3-D2-02 | Vendor-specific writer identity and effective exclusive change boundary |
| O-B11B3-D2-03 | Authenticated Helix runtime authority acquisition |
| O-B11B3-D2-04 | Independent Datadog EventBridge notification readback |
| O-B11B3-D2-05 | Trusted runner integration with existing CI/CD callers |

§0.1 resolves Owner decisions. Existing verification controls remain in force.

The following four additional existing paths are approved for the specified purposes under §0.1.

| Path | Current blob | Needed delta | disposition |
|---|---|---|---|
| `scripts/platform-bootstrap/render_flux_tenancy.py` | `09b2aa2d056b8c92134718e2a7cad006760e74fb` | programmatic `evidence_documents` passthrough | Approved for listed purpose subject to effective controls |
| `cicd/github-actions/scripts/oidc.sh` | `06d585016716deb83f34e949a4763613c2f87a3b` | refuse unproven JWT subject-to-username fallback; retain transport and guards | Approved for listed purpose subject to effective controls |
| `infra/modules/datadog_config/main.tf` | `c2a1e43d639aeec26dec8360a8f314ddee99375a` | use `each.value.enabled` for existing detection resource, preserving legacy default and native disabled candidate | Approved for listed purpose subject to effective controls |
| `infra/modules/datadog_config/variables.tf` | `c8c3ec16ef1791cd046594329e17a5cbdc310bd5` | `enabled = optional(bool, true)` in existing security_rules object; preserve current validations and legacy semantics | Approved for listed purpose subject to effective controls |

Maximum 68 paths. No indirect workaround for a guard denial. Reconcile effective writer counts at preflight.


## 3. Nonnegotiable execution rules

Retain predecessor §3/§6/§8/§9 and technical appendices except explicit baseline updates here. Source-only: read admitted current source and the frozen, supplied exact implementation contracts, reason manually, edit only authorized coherent units, minimal Git identity/status/path/mode inspection, one normal commit and push if expressly authorized. No tests or test edits/discovery/execution, import/execute repository code, syntax check, lint, format, `git diff --check`, Terraform fmt/init/validate/test/plan/apply/output/provider schema, Helm/Kustomize/render/build/publish, live AWS/EKS/SaaS reads/writes, credentials/tokens, state/backend, authority activation, approval consumption, actual infrastructure, generated outputs, package upgrades, active workflow changes or CI triggers. No post-push verification. Preserve Q3/M2a, DEV-only, Kustomize=false behavior, disabled candidate workflows, disabled Rules/Pipes/Schedules/Maintenance/Event Source Mapping, private pull, least privilege, no replacement/deletion, all existing 13 unrelated OPEN CMK consumers. No raw credentials in logs/files/receipts/prompt. Offline comparison status is not execution permission.

## 4. Finite worklist (all 20 original work units)

This worklist is a reconciliation ledger, not permission to execute. The original 20 formal top-level work units are preserved. The original post-11B-2 report used 22 execution subunits (I05-B split into A01/A02/A03): 5 IMPLEMENTED_SOURCE, 16 PARTIAL_COHERENT, 1 BLOCKED_EXTERNAL_CONTRACT (17 remaining). Preserve I01/I02/I04-A as already implemented except narrowly necessary corrective integration or a concrete new defect. Do not reset them to unimplemented or repeat catalog migration. Each unit: inspect actual fixed-source paths and applicable predecessor details; mark already-satisfied subrequirements with line anchors; implement only coherent admitted remaining parts after final instruction and authorization. Revisit dependents when prerequisites become eligible. Unknown runtime values may be accepted as strict independent typed input; missing acquisition/semantic contracts are source gaps, not just future values. Do not replace a required positive comparison path with a permanent refusal and declare completion. No generic new evidence format that bypasses independent authority. For every unresolved public contract, ChatGPT must establish the exact version-specific official contract before finalizing. Codex must not research, select an API, infer schema, or make a new design decision. Unresolved units are explicitly held, with their missing contract, owner and independent dependency impact. Prior review assertions are leads, not verification. Only sources actually retrieved or independently supported by the controlling specification may establish an implementation claim.

### U01 — I01-A/I01-B/I02-A/I02-B (profile, telemetry, dependency)

- Catalog counts and v1/v2 schemas already exist; E136–E140 must not be duplicated. Check actual semantic predicates, descriptors, source rows, profile version dispatch and O1/O2 E065 duplicate identity. Preserve v1 history and no v1 bypass; validate closed profile and raw/canonical inventory with actual independently anchored generation.
- `scripts/ci/draft_interface_binding.py` `_bind_bundle` around 4387–4491: `anchor` starts as context digest then is reassigned to edge/profile selector (E100/E101 etc.) and passed to `bind_root(context_digest=...)`. Separate immutable `context_anchor` and `prerequisite_anchor`; all raw context comparisons use original digest. Retain exact existing profile selection/approval/evidence, flat companions, size limits and same-edge repeat rules. Do not add recursive orchestrator. Verify all active edges/companions and E033/E035 six-domain identity, not ops alone.
- Complete E065/E067/ E066 actual producer/consumer evidence, log owner union, composite primary metric/suppressor/signal, dedicated alarm SNS iff selected, distinct ops fault sink; never fabricate ARNs. Read current observability/ops root/stack/module outputs. E136–140 exact existing interfaces only. Preserve all prior T01–03 requirements.

### U02 — I03-A/I03-B (CMK inventory, eventing)

- Maintain six-domain single writer and 14 core purpose registry; derive inventory from actual selection/resource configuration, include selected extra consumers or block only affected lane. Existing 13 unrelated OPEN unchanged. Exact purpose-level resource associations and independently anchored raw/canonical inventory. `draft_interface_binding.py` `_notification_inventory`, `_notification_keys` around 1498–1590 and 3516–3619: compose base plus all selected purpose grants/statements at DOMAIN level; compare full key policy once per domain, reject extra/duplicate Sid, then per-purpose effective principal/association/conditions/grant. Do not compare entire shared key policy to each individual-purpose subset.
- `infra/modules/kms_key/main.tf.json` notification bus/archive: use existing actual `aws_cloudwatch_event_bus`/archive contract; separate DescribeKey without encryption-context constraint, classic bus crypto GenerateDataKey/Decrypt with exact bus context and SourceArn, archive GenerateDataKey/Decrypt/ReEncrypt* with source bus context as official example. Explicitly separate provisioning caller permissions from service use, ensure no new broad principal. AWS also documents distinct EventBridge `event-busv2` ARN and branch-key model; do not import v2 conditions/operations into classic Terraform resource or silently migrate. Pin the exact existing provider/resource contract in ChatGPT before admission; no Codex research. No blanket CMK claim for AWS-service event payloads on classic bus.
- D1-F01–F06 original correction register and D1-01/D1-02/D1-03 approvals are restored in Appendix B. SNS CloudWatch Alarm exact approved ARN/source account and producer policy; do not generalize EventBridge-to-SNS restrictions. SQS per-producer/consumer Key and Queue policies; source/DLQ independent key history and no revoke/delete. DynamoDB service-managed grants: full inventory then classify by table/account, exact documented constraint and operation set, reject uncovered grants; no Terraform duplicate grants or automatic revoke. Step Functions provisioner/execution/readback distinct, exact stateMachine ARN context; do not add kms:ViaService to execution role merely by analogy or edit externally owned ops_readback role. Scheduler uses IAM/key policy, not grants. Pipes remains STOPPED; D1-02 authorizes the design of a single independently attested context key, not both keys or a guessed key. The precise authenticated selection/acquisition and policy generation contract is retained in Appendix B and must be completed before implementation. Security Lake internal ETL grants vs subscriber data role distinct; no blanket vendor grants. Include additional selected purposes and keep disabled flags. Missing exact typed contract is an explicit hold, not a request to Codex to research.

### U03/U04 — I03-C/I03-D/I04-A/I04-B (Helix, delivery, route)

- Existing two disabled rules, PutEvents role, SQS and distinct transport/processing DLQs, disabled mapping; maintain and complete E138/139/140 exact effective policy, queue, route/secret bindings, no loop. E118 is PagerDuty, not Helix. Preserve Event Adapter vs Alertmanager and VPC vs managed-service routes. Apply OD-01 under §0.1.
- `event_integration_adapter/main.tf` DEV deletion protection currently conditional on non-DEV; enable for Helix Native only pursuant to prior D1 decision; do not change generic/PagerDuty retention. Keep durable watermark without TTL, existing table and PK/SK, strong read/conditional write, generation/accepted ID identity, 3-state semantics, no replay or unknown-result retry. Preserve generic and PagerDuty compatibility.
- `forwarder.py` PATCH success parsing around 585–595: previous review identified `failedEventIDs` versus `failedEventIds` as a possible case mismatch. ChatGPT must pin the selected release and response schema before this delta is admitted; reject contradictions/nonempty failure list under that contract, no guessed schema. Keep API key Mutation, independent read-only JWT LOGIN/msearch, fixed origin, TLS, redirect/proxy rejection, bounded strict JSON. No unconditional resend if POST/PATCH outcome unknown. Readback after accepted ID only; reconcile CLAIMED/ACCEPTED with unique actual generation and state continuity, require independent baseline and visibility. Unknown, zero without complete absence, multiple, incomplete results remain blocked/quarantined.
- Runtime authority: handler accesses nonstandard `context.helix_route_authority`; no established production injection/acquisition. Do not remove guard or implement fixture authority, self-issued receipt or Workstation journal in Lambda. Complete only independently coherent comparison code; actual trusted acquisition requires approved owner, reader, current route, revocation and generation binding. Separate runtime authorization from configuration one-shot mutation.
- Check all selected O-23 routes independently (see §5); exact host/tenant, actual subnet/SG/Firewall endpoint/AZ, forward and reverse path, IPv4/IPv6, no direct NAT bypass. No actual network changes or new ownership.

### U05/U06 — I05-A/I05-B (trusted host and writers)

- `handoff.py` shared `_JournalHost`/`_claim_approved_operation`/`TrustedVendorOperationHost` already exist; preserve single global ap-/op- namespace, TTL 1–900 s, same directory, lock/markers/fsync/readback, ambiguous quarantine, no retry/rollback/replay. Local locks do not prove remote writer exclusion or rollback protection. Exact 13 mutation purposes in `_VENDOR_ACTIONS` (6 Sonar, 4 AppD, 1 Sumo, 2 DD). No new DELETE/UPDATE/enable/Unpause, arbitrary executor or Helix runtime in this allowlist.
- Before credential acquisition or **any authenticated request** (OAuth/read/token included), bind exact vendor/tenant/origin/target/operation/principal and fresh independent read capability. Recheck before sending and on token renewal; no ambient fallback, no proxy/redirect. Read permission does not consume mutation approval. Fix only coherent contract within host and all participating clients; no fake independent callable by type/class/hash. Existing one-shot claim and exact request preimage retained. No credentials in evidence. Distinguish candidate writer read from independent postcondition, owner and full visibility. NOOP consumes nothing; unknown result requires independent reconciliation and fresh authorization, no retry.
- Sonar: protect nonbuilt-in/nondefault owned quality gate; complete all project assignments and visibility, not just target project list or 404. Fixed API version/edition/permissions before mutation; one pending operation only.
- AppDynamics: Controller APIs only, fixed tenant origin before token exchange, exact app/resource ID, disabled payload, complete update payload and detail readback. Rate/token constraints, no OTIS/OTIG fallback, prior cutoff preserved. Unpinned exact vendor contracts are held for ChatGPT, not generic Beta API or Codex research.
- Sumo complementary: existing hosted raw CloudTrail polling only; `paused=true`, no update/unpause, exact role/prefix/parser/disjoint E112. Create result ID must be independently read with approved collector/ID; compare actual detail; no URL/secret evidence. Not native R02. Complete independently supported readback acquisition boundary; if external authority missing keep open.
- DD: existing single-stage context and separate approvals retained. Stage 1 no secret client; Stage 2 exact owned READY subscriber, independent absence, target role and PassRole, AWSCURRENT exact ARN/version, approved site and header, no automatic retry; `total_max_attempts=1`. GetSubscriber only provides endpoint/identity etc., not full notification config. DescribeApiDestination/Connection, rule/target readback and Cloud Control GetResource are candidates, not proven association or secret-version proof. Keep `NOTIFICATION_CREATED_UNVERIFIED` until independent effective config/target role/secret-use evidence. No create/delete probes.

### U07 — I06-A (pre-build)

- ECR actual owner `infra/modules/delivery_pipeline/main.tf` role/policy publish, outputs and registry/delivery.tf. Do not recreate. Preserve selected app repo exact ARNs, mirror separation, registry-login resource `*` only where AWS requires. Existing selected-app publish role has BatchGetBuilds, not StartBuild; no widening. Current aud/sub exact trust remains; independent GitHub repository/checkout/tree/workflow/environment protection, policy semantics and effective permissions required. OD-02 is governed by §0.1. AWS supports additional GitHub claim keys but support is not permission to modify.
- `_build_security` compare actual policy/trust and all referenced typed documents: environment protection, repository ID, effective permission, boundary/session restrictions, repo config and transport; raw hashes alone insufficient. E104 and E093 iff JFrog. No E135, future artifact, cluster, pull creds or E056 in pre-build. JFrog existing group repo-wide `**` not per-app; exact provider/audience/mapping/permission/token scope, no invented username fallback, no new CLI/tool. OIDC helper admitted under §2; do not mark acquisition complete.

### U08/U09 — I06-B/I06-C (post-artifact, bootstrap, callers)

- Preserve existing `_proof`, `_artifact_security`, `_bootstrap_security`, `_current_phases`, `_operation_bundle`, v4 same exact raw bundle call to `bind_security_runtime`; v2/v3 historical comparison cannot substitute current proof. Verify independent security digest, identity, purpose set, disjoint references, actual selected phase/companion closure. Propagate security-specific blockers, not just profile/bundle. Fix shared U01 bug once. E056 retained mirror only; E135 JFrog post-artifact only, exact side-specific digest; ECR no E135. Selected credential, tenant, namespace and other purpose evidence must be complete without unrelated unselected paths.
- Artifact evidence: actual immutable digest/manifest raw bytes, source generation and signed provenance, independently authenticated verifier, signature/attestation subject/issuer/identity, actual predicate type and vulnerability policy evaluation. Signed attestation alone is not a passing policy. Existing CycloneDX/vuln receipts need actual verifier/policy/result semantics, no fabricated VERIFIED or future output. No actual sign/scan/build. Compare correct exact application repo, not E056 mirror.
- Promotion source/target exact side already implemented; maintain separate observation/evidence/approval. STG/PROD remain blocked. Pre-copy target authority vs post-copy artifact existence is an unresolved future sequencing contract, do not change existing subjects or claim a new target artifact exists before copy.
- Flux independent bootstrap (E102/E056/E057), no image/app/E135/pull credential, exact actual cluster/namespace/RBAC/RoleBinding/SA/policy/controller flag/mirror ownership and content, not spec hashes alone. `render_flux_tenancy.py` missing evidence_documents parameter: approved under §2. Do not bypass via comparator relaxation. Argo AppProject exact source/destination/resource controls, existing E058 and namespace. Release-lock, rollback, render, APM callers consume exact current observations through existing guard only. Inspect existing caller wiring; no arbitrary CLI file/env token or self-generated authority.
- Candidate workflow and CodeBuild remain inactive; source-only compare cannot authorize credential issuance or execution. StartBuild overrides are separate threat boundary; preserve selected-app no-start, no direct Helm. No workflow activation or role/policy expansion. Independent runner/readback acquisition missing is a blocker, not satisfied by a closed guard.

### U10 — I07-A (Elastic) — corrected, superseding the v1 single-stream description

- Existing fixed package 2.10.1, source version 2.0 / OCSF 1.1.0, Fleet SQS role/namespace, class clauses, disabled native rules and rule metadata are retained. **The existing `event`-only dataset/index, primary-required account test, and v1 mapping comparator are not sufficient.** Official fixed upstream routing was re-read in this reconciliation. Use the finite seven-dataset inventory and exact class/dataset pairs; preserve all existing rule names/description/tags/risk/interval and disabled state. Details, v2 evidence/asset/host contracts and original findings are in Appendix C. Do not retain v1 as the positive proof for the new configuration. E113 remains v1 transport only. No raw fallback or actor-as-recipient.
- Complete coherent Terraform producer/consumer and comparison changes in the six admitted paths only when their exact contract is frozen; preserve legacy single-stream output meaning, existing rule IDs and ILM address. For full I07, the authenticated three-stage reader, versioned Fleet baseline, typed v2 comparison and protected host connection are necessary; no dummy reader, no fabricated evidence, no new generic service. The approved D4 direction is not approval of LIVE evidence policy changes or PyArrow dependency. Hold unresolved portions with precise blockers.

### U11 — R01/R02/R03 (native residual, after internal pass)

- R01 Splunk Cloud Federated Analytics + ES: native supported Security Lake connector and exact edition/region/owner/API create/read, query subscriber/Lake Formation/RAM lifecycle only if exact supported contract, native detection mapping recipient/actor/operation and rule/finding disabled state. Existing Splunk-to-Splunk federated provider resources and raw saved searches are not native Lake/ES; no relabel or guessed provider attributes. Preserve separate HEC/log path. Block exact missing contract, no new writer.
- R02 Sumo hosted dedicated Security Lake source + native CSE: independent formal source create/read schema, pinned parser/mapping hint, actual OCSF normalization and native CSE rule/readback, recipient independent of actor. The carried-forward AWS API sequencing is CreateSubscriber, roleArn, dedicated vendor source, securely acquired endpoint, then CreateSubscriberNotification; exact vendor-specific JSON and authority remain held; no placeholder, generic C2C guess, secret endpoint in state/log, or raw CloudTrail substitute. Complementary paused source separate and disjoint E112. No source enabling.
- R03 DD native S3 Security Lake inbound dataset/fields and native SIEM rule syntax/readback pinned provider; actual data access role + Notification association separate. No Elastic E113/SQS substitution, no outbound OCSF pipeline inference, no APM agent/relay in SIEM-only. Existing subscriber/notification steps kept independent. Missing exact vendor source/schema/readback => local EXTERNAL_CONTRACT_REQUIRED, no fake normalized query. Restore R03-F03: existing `datadog_config` hardcodes enabled=true; two extra files in §2 are needed for the compatibility-preserving optional enabled property. Admit only with explicit scope and exact upstream caller mapping. Preserve all native requirements even if blocked.

### U12 — I08 integration

Complete all eligible coherent units; re-evaluate dependent units until no further eligible work remains; do not repeat unchanged external blockers. Report every 20 unit dispositions and historical 15 findings, exact source locations/changed paths/owner counts, specific blocked invariant, missing evidence/path/decision, dependency impact, scope and no activation. Static inspection is not a passed test. Do not claim overall Batch11B closure if native or any required source gap remains. No Batch12 transition or write to documentation.

## 5. Coverage ledger (mandatory)

| Historical finding | units |
|---|---|
| B11B-T01 | I01, I02-A |
| B11B-T02 | I02-A/B, I03-C |
| B11B-T03 | I02-A, I03-A/B/C |
| B11B-V01 | R01 |
| B11B-V02 | I07-A |
| B11B-V03 | I05-B, R02 |
| B11B-V04 | I05-B, R03 |
| B11B-V05 | I03-C/D, I04-A/B |
| B11B-V06 | I03-D, I05-A |
| B11B-A01 | I05-A/B |
| B11B-A02 | I05-A/B |
| B11B-A03 | I05-A/B |
| B11B-C01 | I01-B, I06-B |
| B11B-C02 | I06-A/B |
| B11B-C03 | I06-C |

All selected route lanes: Datadog Agent/OTLP relay/SIEM; Dynatrace; New Relic Kubernetes/AWS Metric Stream; Splunk Observability/HEC/native ES; AppDynamics OTIS/OTIG; Elastic logs/security/AI; Sumo native/complementary; SolarWinds; PagerDuty adapter/Alertmanager; Helix; JFrog publisher/pull/CodeBuild. Per actual selection and owner, preserve or complete exact credential/route/transport evidence. All were not individually freshly audited during this review; retain unconfirmed routes as explicit holds, do not claim blanket pass. Historical D1-F01–F06 crosswalk is now recovered from original transcript and retained in Appendix B. The I07 findings explicitly labeled F04–F22 are mapped in Appendix C; the first three technical issues are described without inventing missing IDs.

## 6. External contract register (do not conflate with runtime values)

| ID | minimum missing contract/evidence | owner boundary |
|---|---|---|
| X01 | independently authenticated approval, observation, read/credential and remote exclusive capability, durable journal rollback protection | security/host owner |
| X02 | Helix actual runtime authority, read-only visibility, tenant/baseline and reconciliation | security/BMC owner |
| X03 | effective IAM, CMK, grants, complete inventory and route readback | AWS resource owner |
| X04 | exact Pipes encryption context and action/condition | AWS official/version-specific evidence |
| X05 | Splunk native connector/edition/writer/readback and ES normalization | Splunk owner/vendor |
| X06 | Sumo native dedicated schema/mapper/ownership/readback | Sumo owner/vendor |
| X07 | DD inbound normalization/native SIEM and notification association/secret use | DD/AWS owner |
| X08 | actual Elastic recipient/management/field and pipeline evidence | Elastic/AWS owner |
| X09 | JFrog token username/entitlement and independent publisher evidence | JFrog owner |
| X10 | authenticated CI runner/verifier/artifact/bootstrap acquisition | CI/security owner |

No live acquisition during Phase02. Exact known public supported contract can enable independent SOURCE work; missing external implementation contract stays explicit. Do not hide source gaps under a generic future evidence label.

## 7. Prior review reference register (not a blanket re-verification)

The URLs below are carried from v1.0. They are not proof that every linked document or pinned API was re-read during handover reconciliation. The old transcript itself retracts some unsupported citations (lines 4306–4308). Use actual retrieved source and the frozen predecessor, not historic citation labels or unverified claim text. Independently re-read during this handover: Elastic fixed upstream routing_rules.yml, default.yml and manifest.yml, and current repository datadog_config files/ownership entries. See Appendix C.

- Classic EventBridge bus: https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-encryption-event-bus-cmkey.html ; archive https://docs.aws.amazon.com/eventbridge/latest/userguide/encryption-archives.html ; distinct bus v2 https://docs.aws.amazon.com/us_en/eventbridge/latest/userguide/eb-custom-bus-encryption.html ; Pipes https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-encryption-pipes-cmkey.html (conflicting context strings, no selection by guess).
- Lambda SQS https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-configure.html (visibility recommendation, actual mandatory timeout constraint distinct).
- DynamoDB grants https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/encryption.usagenotes.html ; SFN https://docs.aws.amazon.com/step-functions/latest/dg/encryption-at-rest.html .
- BMC Helix event management endpoints 26.2: https://docs.helixops.ai/bin/IT-Operations-Management/Operations-Management/BMC-Helix-Operations-Management/bhom262/Policy-event-data-and-metric-data-management-endpoints-in-the-REST-API/Event-management-endpoints-in-the-REST-API/ ; prior 25.4 failure field example: https://docs.helixops.ai/bin/IT-Operations-Management/Operations-Management/BMC-Helix-Operations-Management/bhom254/Policy-event-data-and-metric-data-management-endpoints-in-the-REST-API/Event-management-endpoints-in-the-REST-API/ . Exact selected tenant/release contract still required.
- GetSubscriber https://docs.aws.amazon.com/security-lake/latest/APIReference/API_GetSubscriber.html (not a full notification readback).
- OCSF source https://docs.aws.amazon.com/security-lake/latest/userguide/cloudtrail-event-logs.html ; v2 https://docs.aws.amazon.com/security-lake/latest/userguide/subscriber-query-examples2.html ; recipient vs actor https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-event-reference-record-contents.html ; pinned Elastic pipeline https://github.com/elastic/integrations/blob/b2bb9e0617a52d0ec2e171d6d375fd2c9bed1018/packages/amazon_security_lake/data_stream/event/elasticsearch/ingest_pipeline/default.yml .
- AWS IAM OIDC https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_iam-condition-keys.html ; JFrog official CLI username https://docs.jfrog.com/integrations/docs/jf-exchange-oidc-token (not proof of REST JWT fallback, no adoption authorized).
- Sigstore https://docs.sigstore.dev/cosign/verifying/attestation/ (predicate policy distinct from signature).
- All other predecessor references and pinned provider constraints remain required. For any unverified specific API/permission/schema, obtain exact authoritative public reference using permitted read-only facility or record blocker. No speculative schema or claims that a prior conversation citation was rechecked.

## 8. Source acceptance and one authorized commit/push

Source acceptance by manual inspection, not tests: correct context anchor with cross-root prerequisites; exact profile/companion; full domain policy and no extra grants; no mismatched resource or identity; Helix three-state continuity, correct PATCH schema, no blind resend, independent runtime authority; no credential sent to unapproved origin; same approval/op cannot recur; NOOP no consumption; all writers independent readback; no endpoint-only notification success; pre-build no future artifact; post-artifact exact raw dependency and actual artifact/provenance/predicate proof; no historical bypass, source/target reuse, or missing blocker; Flux no app digest; exact RBAC and current proof; no actor substitution, mixed mapping, unsupported native or raw substitute; no selected lane omitted; no activation, replacement or privilege expansion. These are required conditions, NOT executed test results. Record independently coherent supported units rather than asserting an untested success.

Use predecessor continue-on-local-blocker algorithm. Global stop on baseline mismatch, actual repository-wide or commit/push guard refusal, inability to establish global preconditions. Per-file authority denial before editing is local NOT_AUTHORIZED. Revisit blocked units only when real prerequisite changes. Exhaust all eligible work before committing; no checkpoint-only commit. Stage individually `git add -- <exact-path>` only for actual admitted modified existing mode-100644 paths, no wildcard/directory or `git add .`/`-A`. Actual total <=68 including the §2 delta; existing PR <=300 files; no PR creation. Do not change effective controls. If zero eligible changes, no commit/push. If approved, normal single commit and push using predecessor exact temporary identity (no persistent config):

```sh
GIT_AUTHOR_NAME="Takayuki Ishida" GIT_COMMITTER_NAME="Takayuki Ishida" GIT_AUTHOR_EMAIL="353623640+takayuki-ishida-engineer@users.noreply.github.com" GIT_COMMITTER_EMAIL="353623640+takayuki-ishida-engineer@users.noreply.github.com" git commit -m "Implement Batch 11B-3 remaining source contracts"
git push origin refs/heads/claude/preimpl-option-c-20261211:refs/heads/claude/preimpl-option-c-20261211
```

Normal successful push ends invocation immediately. No post-push query, CI or further work. On commit/push failure report actual state/error, do not bypass or repair by further mutation. Report `PUSHED_COMPLETE_SOURCE` ONLY if every mandatory source contract is truly implemented with all required source acceptance (runtime not verified); otherwise `PUSHED_PARTIAL_SOURCE_EXHAUSTED`, `NO_CHANGES_EXHAUSTED`, or `HARD_STOP_INCOMPLETE` as appropriate. Separate implementation, external contracts and runtime verification. Report exact new commit SHA/author/committer if created, actual push result, rights closure, all 20 work units, all 15 findings, actual changed path and matched-owner counts, exact unresolved source/authority/contract/decision, no tests or live operations. No claim of Batch11B closure with residual requirements. No Batch12 start.

## Appendix A — exact core existing-file ceiling (baseline updated)

All listed paths are mode 100644. Owner/work gate from predecessor §4, not a new grant. Blob pins from the fixed remote tree. Verify locally before edits. No unlisted path.

| Path | Current blob | Owner | Gate |
|---|---|---|---|
| cicd/appdynamics/configure_controller.py | 8827481e64b6432de3ebcceba69513b725e9e3ef | — | I05 |
| cicd/github-actions/image-supply-chain.workflow-candidate.yml | 15f270522ebb27e7dd34b2c700007d106fb608a0 | — | I06 |
| cicd/github-actions/release-lock.workflow-candidate.yml | 60ff329b36e2981687aa0724d7add6f13494e26f | — | I06 |
| cicd/promotion/promote.py | 94bf41a0fa14aed2a7754241502f6dc6f9971134 | — | I06 |
| cicd/promotion/release_lock.py | 9baea56fb78e3694808d2df3b5172d620105a170 | — | I06 |
| cicd/promotion/selection_contract.py | 4d682b8476a7cfa345d0b88571ea971b847e5e01 | — | I06 |
| cicd/security-lake/configure_datadog_subscriber.py | 51775348d340177a822cd12aee2ed8ffcfba85ee | — | I05 |
| cicd/sonarqube/configure_project.py | c69165d37943126296a352d5a6e3674ceca6506d | — | I05 |
| cicd/sumologic/configure_source.py | cb52503f57e6854b5fbaaf0c8232d740624ec6d5 | — | I05 |
| infra/catalog/alerts.d/O1.json | ea9d5855764380067d481d98b9cf3e9ccc885973 | PR-O/O1 | I01 |
| infra/catalog/alerts.d/O2.json | 6cd01d80480d00cc0b235fb0e3ff0e225e3c67ce | PR-O/O2 | I01 |
| infra/catalog/capabilities.json | c68b3ce049ca273c931c3a2edd0dc677d2be1590 | INT | I01 |
| infra/catalog/dependencies.json | 5ead0cb4374a5d46083f4a4efb60b4f4bdf69072 | INT | I01 |
| infra/catalog/interfaces/contracts.json | 5f38760998952b373f42203e9913be0371cf1a4e | INT | I01 |
| infra/catalog/profiles/contracts.json | 5114ee4814bd319986ae0600bc93563539e2656f | INT | I01 |
| infra/modules/amp_workspace/main.tf.json | 72336d8af0c7765e4e17cb4e377329e2e92fcf18 | PR-O/O1 | I03 |
| infra/modules/datadog_integration/main.tf | 0b544e884d5404a2ee568ca1fb0d9cbf499fadef | — | R03 |
| infra/modules/datadog_integration/outputs.tf | 91ea88d6cdfc92aefb59d8ab22b17a881b3e959c | — | R03 |
| infra/modules/datadog_integration/variables.tf | 49cb75aa01b3020dd8210c08f21fba1ae9112d5e | — | R03 |
| infra/modules/delivery_pipeline/buildspec-deploy.yml | 6940ad4dbbb5c36a51513503eb1c51dd095fbabd | — | I06 |
| infra/modules/delivery_pipeline/main.tf | 4be0e2dbed743b858ccec118333dec09ff0686ef | — | I06 |
| infra/modules/elastic_security_lake_fleet/main.tf | 8ef80cb1805117dd061fe36b813c426b99c163c7 | — | I07 |
| infra/modules/elastic_security_lake_fleet/outputs.tf | 9978494925c9f7e729a84c08b52fdadac51644ce | — | I07 |
| infra/modules/elastic_security_lake_fleet/variables.tf | fc3e405bc224c07863155b3513783b347c43ff96 | — | I07 |
| infra/modules/elastic_stack_config/main.tf | 0823a75211aa2a6c294c8cd6cdd9b647fca77da4 | — | I07 |
| infra/modules/elastic_stack_config/outputs.tf | 5e9bb6582f1aac9e5f4a8a0491c87bc92c275d2a | — | I07 |
| infra/modules/elastic_stack_config/variables.tf | e17ab3c6309db354ae6ecce9891fca0d97857387 | — | I07 |
| infra/modules/event_integration_adapter/main.tf | 0427508223145f8963a57e6a252063edc822adab | — | I03/I04 |
| infra/modules/event_integration_adapter/outputs.tf | f4a8f080b8c32603135440b5a892a9443ee84ddf | — | I02/I03 |
| infra/modules/event_integration_adapter/variables.tf | 8b510ba669f45f7f576eabf70622d8789b4aac03 | — | I03/I04 |
| infra/modules/eventing/main.tf.json | fcf4538f758d0bb0d416ace176696792168bf37a | PR-O/O7 | I03 |
| infra/modules/kms_key/main.tf.json | b84102cf4b63d4e6c1b97385f9ede68a2bfd34d0 | PR-S/S1 | I03 |
| infra/modules/log_detection/main.tf.json | e70acd0574bae776c742a77aae0b95e90f1479fe | PR-O/O2 | I03 |
| infra/modules/managed_grafana/main.tf | 3746109ad1ba826c4a5d5151a1ed5dcead9d5892 | — | I03 |
| infra/modules/managed_grafana/variables.tf | a355a68037754596fb2a1b49d7b3660f5338e22d | — | I03 |
| infra/modules/observability_alarms/main.tf.json | ef5fb20f5cace8746215d86f5200eaeaa897232f | PR-O/O2 | I02 |
| infra/modules/ops_automation/main.tf.json | baa48f1bb532eadfde6871eb526238e544499555 | PR-O/O4 | I03 |
| infra/modules/splunk_platform_config/main.tf | ab12a9cacc3208a9e73b34cb84cc28d231047951 | — | R01 |
| infra/modules/splunk_platform_config/outputs.tf | ecc227a78e64e8f1224185d79b95b1249e29c9c8 | — | R01 |
| infra/modules/splunk_platform_config/variables.tf | c312d2b7b77df40cfa67e26987c22847042bd527 | — | R01 |
| infra/modules/ssm_operations/main.tf.json | a77881f6d175c20119940610af6c3890a4ca753b | PR-O/O5 | I03 |
| infra/modules/sumologic_config/main.tf | 077f239341b6f3697c1a4fc6e52dc547d0cddfe7 | — | R02 |
| infra/modules/sumologic_config/outputs.tf | c52495cab9536850bf4658bb8622ec2e53cd22d1 | — | R02 |
| infra/modules/sumologic_config/variables.tf | 983d36a9382203fe877fa3907b0ca84a80678611 | — | R02 |
| infra/modules/synthetics_canary/main.tf.json | 6660d9f4e3ccaeef4f9ec8bb4afa42b33f808ec1 | PR-O/O2 | I03 |
| infra/services/dev/ca-central-1/access/service-identities.tf | 4d97200aa600a9b13759804aa77219b038d0ee47 | PR-S/S2 | I03 |
| infra/services/dev/ca-central-1/access/service-permissions.tf | 667c872a64d3760c6f60530cea1a4f1704f67fea | PR-S/S2 | I03 |
| infra/services/dev/ca-central-1/artifactory/main.tf | 2be9103aa505749fa8bdf5cafe0e87b4e9ba07db | — | I06 |
| infra/services/dev/ca-central-1/external-services/main.tf | d2898b2d6238d7371c1f3e0fe81ceff8ec75ce0d | — | I07/R01/R02/R03 |
| infra/services/dev/ca-central-1/kms/main.tf.json | cb6e17de619abe03761e944402b2dc8cd97122ff | PR-S/S1 | I03 |
| infra/services/dev/ca-central-1/observability/main.tf.json | 5878446e2ceceb3823f3f0232eb740dcdb421d7f | PR-O/O1 | I01/I02 |
| infra/services/dev/ca-central-1/observability/preimpl-event-integration.tf | 4a9241e6d8e2c590a5acc846951e0eea8f6d46aa | PR-O/O1 | I02/I03/I04 |
| infra/services/dev/ca-central-1/observability/preimpl-observability.tf | 7747d8c39bd5c93e2ec007188f67b6962ce54983 | PR-O/O1 | I03 |
| infra/services/dev/ca-central-1/observability/technology-selection-input.tf | d57f1ca27f9a14773b4cca05eb15e0aa9265d50a | PR-O/O1 | I01/I02 |
| infra/services/dev/ca-central-1/ops-automation/main.tf.json | 99861b20a05b8cc271001b3906129a033c4ce630 | PR-O/O4 | I01/I02 |
| infra/services/dev/ca-central-1/ops-automation/operations-boundary.tf | 77bf68ef084fea52bc4e811545128af2f8110164 | PR-O/O4 | I02/I03 |
| infra/services/dev/ca-central-1/ops-automation/technology-selection-input.tf | 4253c3514a71a5b2950d620e2f53d6dd2774c9d3 | PR-O/O4 | I01 |
| infra/services/dev/ca-central-1/registry/delivery.tf | d81aaa2fc5434cfc8fed8af81f0cfb923fefce08 | PR-A/A6 | I06 |
| infra/stacks/observability/main.tf.json | 8a2f39cc0cc60d720cd9f8def3c4e2c3e67e3f7d | PR-O/O1 | I02/I03 |
| infra/stacks/ops-automation/main.tf.json | d26cccaee393d801555504bc87ced6d412cc5daa | PR-O/O4 | I02/I03 |
| ops/lambdas/event_forwarder/forwarder.py | a38440329bd8ae4766eabc075915edf6db575804 | PR-O/O4 | I04 |
| scripts/ci/draft_interface_binding.py | fca78fde1777083b6256143d31f582e425fec3da | CI-INT | I01/I02/I03/I06/I07 |
| scripts/local-workflow/handoff.py | 226cbc245d6d586e6e4c18da24b200b6c3a0c129 | GUARD-01 | I05 |
| scripts/platform-bootstrap/render_workloads.py | e0eb77d2a49327e5fc1db996c05d9067c9aeb558 | PR-C/C3 | I06 |


## Appendix B — Original D1/D2 contracts recovered from handover

Provenance: original conversation lines 352–927 and 1189–1214. These are the adopted design decisions and their recorded technical specifications; they are not live evidence. No automatic authorization to edit external roles, acquire credentials, or operate resources.

| Finding | Exact correction | Owner/gate |
|---|---|---|
| D1-F01 | Aggregate all selected purpose statements per six-domain CMK before full policy comparison; base policy, deny/storage statements and unique Sid preserved; E033/E035 compare full policy and generation, not individual purpose subset | I03-A/B, U01/U02 |
| D1-F02 | ListGrants all pages; classify complete inventory by key/table/account/principal, compare constraints/operations and provenance; don't drop other-table/unknown grants | I03-A/B |
| D1-F03 | Dedicated Helix lifecycle table deletion_protection_enabled=true even DEV; do not weaken binder or generic adapter behavior | I03-C/I04-B, D1-03 |
| D1-F04 | Standard Step Functions execution role expected exact key ARN and stateMachineArn context, Decrypt/GenerateDataKey; no ViaService by analogy; external ops_readback role is not a write target | I03-B |
| D1-F05 | Exact selected additional resource inventory (AMP, Grafana, anomaly detector, synthetics env/artifact, CloudWatch add-on downstream, log stream forwarder, OpenSearch Serverless, adapter queue/table/log/credential, Pipes, Scheduler, SSM/maintenance); no blanket purpose omission or unknown generic allowance | I03-A/B/D |
| D1-F06 | Separate Classic EventBridge bus and archive; archive additionally ReEncrypt*, DescribeKey independently, source bus ARN context; do not mix event-busv2 | I03-B, D1-01 |

### D1-01 exact recorded SNS candidate (approved direction)

`Sid=B11BNotificationAlarmTopicCrypto`, `Effect=Allow`, `Principal.Service=cloudwatch.amazonaws.com`, `Action=[kms:Decrypt,kms:GenerateDataKey*]`, `Resource=*` within its own CMK policy. `Condition.StringEquals.aws:SourceAccount` exact scope account; `Condition.ArnEquals.aws:SourceArn` exact reviewed alarm ARN list. `obs.alarm-topic` only primary composite alarm; `ops.notification-topic` only admitted fault alarm set. Maintain separate SNS resource policy. No wildcard alarms or unconstrained crypto. Reconcile actual policy/base SID and domain ownership once; no redundant new principal.

### D1-02 SQS/Pipes selection (approved direction; exact acquisition still held)

- SQS resource policies: events queue dispatch rule, transport DLQ forward+dispatch rules, processing DLQ only redrive from events queue, exact Lambda consumer. EventBridge crypto operations Decrypt/GenerateDataKey only under admitted condition; rule ARN propagation to KMS is NOT established by queue policy alone. Neither unconditional crypto nor account-wide substitute is admitted. Independently prove exact request context, policy and principal before declaring valid.
- Pipes: only `aws:pipes:arn` or `aws:pipe:arn` is a candidate due to contradictory official text; one independently evidenced and approved key only, exact pipe ARN value, existing `ops_event_pipe` role, `kms:GenerateDataKey`/`kms:Decrypt`, separate `kms:DescribeKey`. KMS request observation plus independent owner approval; absent evidence BLOCKED, STOPPED always. No dual-key OR or wildcard. Exact typed acquisition, source projection and approval schema must be completed by ChatGPT; no speculative write.
- DynamoDB documented candidate grant: regional `dynamodb.ca-central-1.amazonaws.com` grantee and retiring principal, `EncryptionContextSubset` for `aws:dynamodb:tableName` and `aws:dynamodb:subscriberId`, actual key; operations `Decrypt, DescribeKey, Encrypt, GenerateDataKey, ReEncryptFrom, ReEncryptTo, RetireGrant`. This is a documented pattern, not proof of all internal grants. Require independently approved additional patterns or reject; classify before comparison.
- Step Functions execution permission expectation: `Sid=AllowOpsReadbackWorkflowCrypto`, `Action=[kms:Decrypt,kms:GenerateDataKey]`, `Resource=actual ops key ARN`, `StringEquals.kms:EncryptionContext:aws:states:stateMachineArn=actual readback state machine ARN`. No automatic modification of external role. Distinguish provisioner and readback.
- Additional purpose details retained: anomaly detector context `kms:EncryptionContext:aws-crypto-ec:aws:logs:arn`, separate synthetics Lambda environment and S3 artifact; AMP `aws:aps:arn`, Grafana/OSS service grants, Scheduler role/provisioner separation; exact remaining resource association/Grant/owner contracts not yet frozen.

### D2 approved authority boundaries (not a new service)

Five logical roles: independent reader, verifier, approval authority, exclusive writer, existing execution client. Reuse existing isolated host, Journal, binder and guarded clients. Reader and verifier cannot self-issue authority. Local flock/re-read are not remote exclusive writer proof; use product-supported conditional/fenced operation when available or reviewed existing dedicated writer plus managed exclusion. No new distributed lock or authority service. Helix runtime authority is distinct from configuration operation approval.

Recorded acquisition candidates (do not grant all to the runtime role): STS GetCallerIdentity; Lambda GetFunctionConfiguration/ListEventSourceMappings/GetEventSourceMapping; events DescribeRule/ListTargetsByRule; sqs GetQueueAttributes; dynamodb DescribeTable/DescribeTimeToLive; secretsmanager DescribeSecret/GetSecretValue (actual secret only approved client memory); cloudwatch DescribeAlarms. Independent AWS reader: iam GetRole/ListRolePolicies/GetRolePolicy/ListAttachedRolePolicies/GetPolicy/GetPolicyVersion/SimulatePrincipalPolicy and KMS DescribeKey/GetKeyPolicy/ListGrants/GetKeyRotationStatus. Simulation alone not proof of effective policy, SCP/resource/session/context. Actual authenticated provider and runtime boundary still missing. No additional IAM permissions or live acquisition authorized.

D2-04: exact Datadog subscriber -> service-managed rule/target -> API destination -> connection -> nonsecret secret metadata. Read candidates GetSubscriber, ListRuleNamesByTarget/ListTargetsByRule, DescribeApiDestination, DescribeConnection, DescribeSecret. Association and credential version binding remain unproved; do not retrieve secret to compare. `NOTIFICATION_CREATED_UNVERIFIED` until complete independent readback. D2-05: GitHub OIDC identity claim set issuer/audience/sub/repository_id/repository_owner_id/sha/workflow_ref/job_workflow_ref (reusable only)/run_id/run_attempt; actual token identity and trusted runner proof distinct from run metadata. Immutable subject format only if confirmed for actual repo; no dual-format broad trust. Apply §0.1 for OD-02.

## Appendix C — Elastic I07-A original design restored; exact implementation held where not frozen

Provenance: original transcript 1316–4468; confirmed during this handover against fixed Elastic upstream commit `b2bb9e0617a52d0ec2e171d6d375fd2c9bed1018`:
- https://github.com/elastic/integrations/blob/b2bb9e0617a52d0ec2e171d6d375fd2c9bed1018/packages/amazon_security_lake/data_stream/event/routing_rules.yml
- https://github.com/elastic/integrations/blob/b2bb9e0617a52d0ec2e171d6d375fd2c9bed1018/packages/amazon_security_lake/data_stream/event/elasticsearch/ingest_pipeline/default.yml
- https://github.com/elastic/integrations/blob/b2bb9e0617a52d0ec2e171d6d375fd2c9bed1018/packages/amazon_security_lake/manifest.yml
The retrieved manifest establishes package 2.10.1, `^8.16.5 || ^9.0.0` Kibana compatibility and basic integration subscription; not actual installed stack, full SIEM entitlement or artifact qualification. The fixed routing file explicitly routes category_uid '1'–'6' to system_activity, findings, iam, network_activity, discovery, application_activity respectively, preserving source namespace first and `default` fallback second. The fixed default pipeline copies `ocsf.cloud.account.uid` to `cloud.account.id` and `ocsf.metadata.uid` to `event.id`; it does not establish upstream recipient semantics. All other carried-forward API details below are historical design/reference inputs, not fresh independently reverified facts; the original transcript expressly withdrew unsupported citations. No fresh official source is claimed for withdrawn PyArrow values.

### C.1 Terraform and KQL contract

Seven finite datasets (`amazon_security_lake.` prefix): `event`, `application_activity`, `iam`, `system_activity`, `findings`, `network_activity`, `discovery`. Scope namespace existing project-dev hyphen-to-underscore conversion. Exact data stream `logs-<dataset>-<namespace>`, no `logs-*`, no default namespace acceptance. Root index set = event, iam, application_activity; tamper and KMS = event, application_activity. Deterministic class/dataset pair predicates: root 3001/3002 only event or iam; root 6003 only event or application_activity; other rules 6003 only event or application_activity. Retain existing CloudTrail/AWS/Management, region, namespace, non-pipeline_error, root actor and not ConsoleLogin, original operation/service predicates, severity and all existing metadata. KQL account expression from the prior design:

```text
(cloud.account.id:"ACCOUNT" or ocsf.unmapped.recipientAccountId:"ACCOUNT")
and (not cloud.account.id:* or cloud.account.id:"ACCOUNT")
and (not ocsf.unmapped.recipientAccountId:* or ocsf.unmapped.recipientAccountId:"ACCOUNT")
```

Exact scalar 12-digit recipient, reject arrays (including repeated same value), malformed/null-as-substitute/conflicting fields. Primary-only requires independent recipient meaning; fallback-only allowed when independently proven; no actor substitute. Field caps alone cannot prove single-valued semantics or flattened subkey capability; combine parent mapping, observed field, exact queryability and independent population-wide scalar mapping. KQL is necessary but not sufficient. Preserve exact query generation order in Terraform and v2 binder; final exact serialized expression must be frozen in ChatGPT, not chosen by Codex.

Maintain existing `elasticstack_elasticsearch_index_template_ilm_attachment.security_external[0]`; candidate new `security_external_routed["application_activity"|"discovery"|"findings"|"iam"|"network_activity"|"system_activity"]`, same security ILM, only @custom index.lifecycle.name through existing provider v0.17.0, retain other settings, no duplicate writer or replace. Prove environment-specific cluster and no other namespace/owner conflict. Actual backing index ILM/readback distinct from intended template. Existing ECK resolver `security_data_stream` remains ingestion meaning. Security analyst exact selected seven streams, separate logs/AI. Preserve legacy single-stream output; add compatible typed finite outputs in `elastic_security_lake_fleet/outputs.tf`, `elastic_stack_config/{variables,main,outputs}.tf`, `external-services/main.tf`, `draft_interface_binding.py`. Preserve Terraform resource ID vs Kibana id vs rule_id and space; no rule recreation.

### C.2 Mapping and read-only acquisition

Three-stage independent correlation: original CloudTrail event -> actual Security Lake S3/Parquet OCSF record -> actual Elastic indexed record. E113 transport/Fleet/subscriber separately. Original event ID only, never sharedEventID substitution. LookupEvents by EventId (MaxResults 50, all pages, management category omitted, 90-day service window, rate 2/s per account/region). Glue GetTable actual cloud_trail_mgmt_2_0 location (not invented prefix); scoped ListObjectsV2, GetObject/GetObjectVersion with ExpectedBucketOwner, version or ETag If-Match, content length and SHA-256, do not treat ETag as digest. SSE-KMS actual key, approved read-only decrypt and S3 context/bucket-key mode; do not reuse subscriber consumer role or consume SQS. No new Athena/Spark/Lambda. Decode only required OCSF fields, record object/row-group/row index and provenance; no raw request/response or secret in evidence. Original vs projected record digest distinct. Reject missing required identity, duplicates, partial retrieval or ambiguous event. Exact 3 stream search: POST /<exact-list>/_search?allow_partial_search_results=false, size=2, track_total_hits=true, timeout=15s, term event.id; require exactly one complete hit with correct backing index UUID and namespace; zero unobserved, multiple ambiguous, timeout or shard failure blocked. Source population/coverage separately reviewed; do not fabricate negative/cross-account samples where subscriber isolation prevents their occurrence. Do not relax original coverage without decision; later synthetic tests are not live evidence.

Recorded read APIs: Fleet package GET /api/fleet/epm/packages/amazon_security_lake/2.10.1, package policy GET /api/fleet/package_policies/{id}?format=legacy, agent policy, actual compiled agent revision, GET /_ingest/pipeline/{id}, GET /_data_stream/{name}, GET /{index}/_mapping, POST /{index}/_field_caps, GET /api/detection_engine/rules?id={id} in exact Kibana space, GET /_ilm/policy/{policy}, GET /{index}/_ilm/explain. GET index/component template and index settings flat_settings=false, authenticated full inventory, no template simulation with manage_index_templates/manage granted merely for readback. Reader AWS STS and Elastic _security/_authenticate plus effective privileges; dedicated approved temporary credentials and exact tenant/Origin/TLS, no admin or writer fallback. Fleet global/space capabilities, actual stack version, identity, role/API key issuance and authoritative acquisition remain holds. No read API invocation now.

### C.3 Evidence v2 schemas (historical exact field sets; resolve remaining cross-schema conflicts before finalizing)

Mapping kind `elastic-cloudtrail-mapping-observation-v2`, detection subject `elastic-security-detection-offline-v2`, E113 v1 unchanged; no fallback to old v1 for current proof. Original lines 1736–1778 describe mapping top-level. Later lines 2684–2885 and 2917–3089 supersede inline sample documents with batch references. Retain raw/canonical identity and 4 MB per document / 64 MB bundle / 128 evidence refs / max 256 samples. No global cap expansion. Batch records independently anchored by lane/session/acquisition principal; same raw digest expected vs observed is allowed only distinct independent references, not same acquisition. Strict record IDs from canonical content excluding own ID, shared Lake object only, unused/duplicate/missing records refused. No caller-supplied identity proof. The following field sets are transcribed from the original for continuity; validate version dispatch, exact nested types and document ownership before final instruction.

```text
CloudTrailRecordV2 {
    record_id: sha256
    acquisition_id: string
    observed_at: utc_timestamp
    original_event_sha256: sha256
    lookup_event_id: string
    event_version: string
    event_id: string
    event_time: utc_timestamp
    recipient_account_id: account_id | null
    actor_account_id: account_id | null
    actor_type: string
    event_category: string | null
    event_name: string
    event_source: string
    aws_region: string
}
```

```text
LakeObjectV2 {
    record_id: sha256
    acquisition_id: string
    observed_at: utc_timestamp
    bucket_arn: string
    bucket_owner_account_id: account_id
    object_key: string
    version_id: string | null
    etag: string
    content_length: integer
    last_modified: utc_timestamp
    object_sha256: sha256
    source_name: string
    source_version: string
    catalog_id: account_id
    database_name: string
    table_name: string
    table_location: string
    encryption_algorithm: string
    kms_key_arn: string | null
    bucket_key_enabled: boolean | null
    parquet_schema_sha256: sha256
    row_group_count: integer
    row_count: integer
}
```

```text
LakeRecordV2 {
    record_id: sha256
    object_record_id: sha256
    row_group_index: integer
    row_index: integer
    source_record_sha256: sha256
    event_id: string
    schema_version: string
    product_name: string
    product_vendor: string
    product_feature: string | null
    class_uid: string
    category_uid: string
    cloud_account_id: account_id | null
    unmapped_recipient_account_id: account_id | null
    actor_account_id: account_id | null
    actor_type: string | null
    operation: string | null
    service_name: string | null
    region: string
}
```

```text
IndexedRecordV2 {
    record_id: sha256
    acquisition_id: string
    observed_at: utc_timestamp
    cluster_uuid: string
    data_stream_name: string
    backing_index_name: string
    backing_index_uuid: string
    document_id: string
    source_record_sha256: sha256
    event_id: string
    event_kind: string | null
    dataset: string
    namespace: string
    source_schema_version: string
    product_name: string
    product_vendor: string
    product_feature: string | null
    class_uid: string
    category_uid: string
    cloud_account_id: account_id | null
    unmapped_recipient_account_id: account_id | null
    actor_account_id: account_id | null
    actor_type: string | null
    operation: string | null
    service_name: string | null
    region: string
}
```

```text
MappingSampleV2 {
    sample_id: sha256
    cloudtrail_record_id: sha256
    lake_object_record_id: sha256
    lake_record_id: sha256
    indexed_record_id: sha256
}
```

```text
IndexTemplateRecordV2 {
    template_name
    index_patterns[]
    priority
    version
    composed_of[]
    ignore_missing_component_templates[]
    data_stream_document
    settings_sha256
    mappings_sha256
    aliases_sha256
    metadata_sha256
}
```

```text
ComponentTemplateRecordV2 {
    component_name
    version
    settings_sha256
    mappings_sha256
    aliases_sha256
    lifecycle_sha256
    metadata_sha256
}
```

```text
DetectionRuleRecordV2 {
    record_id
    acquisition_id
    observed_at

    terraform_resource_id
    kibana_resource_id
    rule_id
    space_id
    rule_owner_sha256
    revision

    name
    description
    type
    language
    enabled
    index[]
    query_sha256

    interval
    from
    to
    max_signals
    severity
    risk_score
    version
    author[]
    tags[]

    filters
    exceptions_list
    actions
    response_actions
    risk_score_mapping
    severity_mapping
    data_view_id
    saved_id
    alert_suppression
    timestamp_override
    timestamp_override_fallback_disabled
    rule_name_override
    building_block_type
    output_index
    immutable
    rule_source
}
```

```text
ExpectedAssetBaselineV2 {
    schema_version
    kind
    stack_identity
    package_identity
    generator_configuration
    reference_environment_identity
    source_commit
    source_tree
    generated_at

    pipeline_records[]
    index_template_records[]
    component_template_records[]
    shared_asset_records[]

    baseline_manifest_sha256
}
```

```text
ExpectedAssetRecordV2 {
    asset_type
    asset_id
    ownership
    document_sha256
    document
}
```

```text
ElasticEvidenceBatchManifestV2 {
    schema_version: 2
    kind
    lane
    scope
    acquisition_id
    acquisition_environment_id
    reader_principal_id
    observed_at
    records[]
}
```

```text
ElasticEvidenceRecordV2 {
    record_id
    record_kind
    asset_id
    raw_sha256
    canonical_sha256
    raw_byte_length
}
```

```text
ElasticDetectionSubjectV2 {
    kind: "elastic-security-detection-offline-v2"

    scope
    consumer_commit
    consumer_tree
    bundle_sha256
    selection_payload_sha256
    profile_binding_sha256
    lake_binding_sha256

    expected_asset_manifest_sha256
    observed_asset_manifest_sha256
    cloudtrail_manifest_sha256
    lake_object_manifest_sha256
    lake_record_manifest_sha256
    indexed_record_manifest_sha256
    reader_authority_manifest_sha256
    coverage_review_manifest_sha256
    detection_rule_manifest_sha256

    mapping_raw_sha256
    mapping_sha256
    detection_raw_sha256
    detection_sha256
}
```

```text
ElasticObservationRequestV2 {
    purpose: "elastic-security-detection-offline-v2"
    scope
    root_phases
    consumer_commit
    consumer_tree
}
```

```text
ElasticHostObservationV2 {
    bundle_observation
    now
    detection_bytes
    mapping_bytes
    evidence_manifests
    evidence_documents
    approval_ref
    evidence_refs
}
```

### C.4 Configuration and installed asset comparison

Configuration batch records tenant/package/agent_policy/integration_policy/pipeline/index_template/component_template/stream_lifecycle/detection_rule, common record_id/acquisition_id/observed_at. Package id/version/source/status/verification status & key/installed ES and Kibana assets id+type/manifest & install digest. Agent policy id/name/namespace/revision/fleet server host/output/monitoring/package policies. Integration policy id/name/namespace/revision/enabled/package/policy_ids (not deprecated single policy_id)/output/input/stream/queue/role/external_id digest/region/default_region/collect_s3_logs/visibility_timeout/API timeout/workers/batch size/parallel flag/preserve flags/tags/parser/overrides. Existing Fleet input aws-s3/event, collect_s3_logs=false, visibility 300s, API timeout 120s, workers=2, decoding_batch_size=1, parallel=false, preserve_original=false, preserve_duplicate_custom_fields=true. Verify actual compiled policy and applied revision, not declared config alone. Redacted fields require independent nonsecret authority proof, not empty values.

Historical fixed-version investigation (not reverified in this reconciliation): Kibana v8.19.0 generation names `logs-amazon_security_lake.<dataset>-2.10.1` and event child suffix from fixed file names; 22 package pipelines + six generated routed defaults = 28 package-related pipelines (not entire installed inventory). Metadata fleet/managed/package name; actual pipeline refs rewritten, custom references `global@custom`, `logs@custom`, `logs-amazon_security_lake.integration@custom`, `logs-amazon_security_lake.<dataset>@custom` in sequence; independently prove absence or compare all reachable custom assets; reject unresolved/cyclic/unknown dynamic refs. `reroute` may terminate earlier pipeline, no blanket final-processor proof. Templates `logs-amazon_security_lake.<dataset>`, pattern `logs-amazon_security_lake.<dataset>-*`, priority 200; expected ordered components `logs@mappings`, `logs@settings`, `<template>@package`, `logs@custom`, `<template>@custom`, `ecs@mappings`, `.fleet_globals-1`, optional `.fleet_agent_id_verification-1` iff effective configuration. Actual shadowing templates inventory, priorities, mapping, dynamic templates, runtime fields, aliases, components/settings; no writer addition or priority workaround. Missing stream is observed absence, not successful mapping.

Do not independently reimplement Fleet generator or derive expected baseline from actual target. Later separately authorized isolated reference environment uses qualified exact Stack/Package official Installer with verified artifact/signature/key/identity/settings; no force, prerelease, ignoreUnverified, ignoreMappingUpdateErrors or ignore_constraints. Baseline and observed independently collected, package archive digest distinct from Git commit; actual install and expected asset generation prohibited in Phase02. Compare full docs, not hashes alone. ILM @custom difference restricted to approved index.lifecycle.name only; otherwise exact asset content, order and ownership. Backing index actual ILM policy/managed state/delete phase/retention and error state independently compared. Rule v2: exact metadata/identity/revision/query/index/disabled; no additional filters/exceptions/actions/response actions/risk-severity mappings, data view/saved query/alert suppression/timestamp override, name override/building block. Optional-field handling exact pinned API (not null/empty coercion); output_index empty, immutable=false, rule_source internal, version=1 (old version-specific candidate); actual runtime alert max separate from max_signals=100. No API repair writer.

### C.5 Asset comparator and evidence authority

Dedicated helpers candidate `_elastic_asset_decode`, `_elastic_asset_digest`, `_elastic_asset_inventory`, `_elastic_asset_compare`, `_elastic_asset_baseline`, `_elastic_mapping_v2` in existing binder. Preserve global _strict/digest/_sec_limits/_storage_refs. Old design proposes asset-specific strict UTF-8 JSON with duplicate keys rejected, type-tagged integers/decimal lexemes (100 vs 100.0 unequal, true vs 1 unequal, null vs missing unequal), NaN/Infinity rejected, sort only object keys, never reorder arrays/processor/script, compare full projected documents and raw/canonical digests. Candidate asset limits: 4,000,000 B per document, 64,000,000 B total, nesting 64, 250,000 nodes, 16,384 per container, 262,144 UTF-8 bytes per string, number token 128 chars, existing refs 128. No truncation, hash-only fallback, log raw/custom secrets or execute script. Exact asset-limit compatibility and admission require final design. Evidence lanes expected_asset, observed_asset, cloudtrail, lake_object, lake_record, indexed_record, reader_authority, coverage_review, detection_rule; raw docs supplied separately from manifest. Context freshness max 30 min, retrieved_at <= context.now <= now, expiry > now, approved/verified, no authority rollback. Operation authorization TTL 900s separate, no consumption. Expected baseline may be older if independently qualified and currently valid. Rebind same bundle and E113, exact scope/profile/selection/generation, independently anchored refs, distinct provenance, no self-referential approval hash.

I07-F19 approved v2 classes: SOURCE for upstream, LIVE for actual deployed observation, EMULATOR for synthetic, OFFLINE for independent comparison/review; precise classification of isolated real reference baseline must be confirmed under Master Policy. Existing v1 OFFLINE acceptance cannot simply relabel LIVE or expand common policy. v2-only classification approved within existing controls. Actual `_anchored` self-hash is not authenticated provenance. No v2->v1 fallback. No fabricated evidence.

### C.6 Existing host and decoder holds

Original I07-F21/F22 selected `TrustedHandoffHost.compare_elastic_detection(*,root_phases,expected_scope)` read-only entry, distinct from `_dependent_prepare` materialization. Existing host busy/private dir/environment/scope checks, actual current Git identity, authenticated reader, anchored context/freshness/revocation/refs/size, fixed binder v2, post-read authority/generation/Git recheck, finally end session. No Journal claim, authorization consumption, Terraform input mutation or receipt self-issuance. Exact response and request schemas above; API client/authenticated provider connection is still a SOURCE/CONNECTION GAP. `run.py`, `preflight.py`, ownership and AGENTS remain read-only. Do not call missing reader a future runtime value only.

PyArrow 26.0.1 / CPython 3.12 Linux x86-64 was an unqualified historical candidate, not selected approved dependency. Original final handover explicitly withdrew unverified wheel SHA-256, release date, CVE claims (lines 4451–4452). Do not copy pin/hash/release/asset IDs as confirmed; no wheel install, lockfile addition, code import, dependency upgrade, new process or execution authorization. Need actual artifact, signature, hashes, SBOM/license/NOTICE/native library/ABI and complete advisory/KEV review plus approved dependency boundary. Candidate decoder strategy: isolated networkless credential-free bounded process, only necessary columns, row-group/batch 1024, reject unknown type/schema, checksum validation where supported, no Parquet KMS/extension loading, candidate object 64 MiB/256 row groups/1M rows/60s/1 GiB caps (not official limits or approved). Exact API and dependency must be frozen by ChatGPT before implementation; no fallback to PySpark/Athena or SQS consumption.

### C.7 Finding crosswalk and disposition

| Historical issue | Restored contract |
|---|---|
| Unlabeled initial issues | Dataset routing, recipient semantics, multi-stream ILM/Rule scope; do not invent original F01–F03 identifiers absent from supplied text |
| I07-F04 | Terraform id vs Kibana id vs rule_id/space |
| I07-F05 | Reader/template privilege conflict; no management privilege merely for simulation |
| I07-F06 | Fleet Space visibility and effective reader scope |
| I07-F07 | 128-ref/256-sample conflict, batch manifest + documents |
| I07-F08 | S3 SSE-KMS exact key/context/bucket-key mode |
| I07-F09 | scalar account vs multi-valued KQL; population proof |
| I07-F10 | package version not installed asset proof |
| I07-F11 | Fleet generated pipelines, refs, routing |
| I07-F12 | template vs backing-index retention |
| I07-F13 | rule query hash insufficient for effective config |
| I07-F14 | provider omitted/empty arrays, pinned Kibana update/readback |
| I07-F15 | configured vs effective alert limits |
| I07-F16 | template shadowing and ordered components |
| I07-F17 | asset-specific strict typed comparison, existing common limits |
| I07-F18 | equal content digest vs independent expected/observed references |
| I07-F19 | v2 classification approved, independent provenance required |
| I07-F20 | context digest not authority authentication |
| I07-F21 | separate read-only Host entry, no materialization |
| I07-F22 | actual authenticated provider not callback identity |

Open: actual Stack build and artifact qualification; Parquet dependency and exact source placement; authenticated reader/authority/coverage (including negative cases and scalar recipient); exact expected/observed schemas and Evidence Class approval; protected writes; independent baseline generation in later phase. Fixed routing and current source conflict established, but I07-A not SOURCE_COMPLETE. Carry forward all valid original design; do not revert to single-stream or mark completed based on candidate KQL.

## Appendix D — Native residual details recovered from handover

R03-F01/F02: AWS OCSF 1.1.0 Parquet vs actual Datadog native intake vs outbound pipelines vs SQL detection OCSF dataset are distinct. Keep log_detection, do not switch SQL or infer @ocsf.* from other product. Exact native inbound source identity, fields for event/product/vendor/management/class/actor/operation/service/region/recipient and group-by unconfirmed. R03-F03 actual `datadog_config/main.tf:116` enabled=true and `variables.tf:84–110` rule type confirmed against fixed repository. Proposed minimal change `enabled = optional(bool,true)` and `enabled = each.value.enabled`; legacy behavior unchanged, native caller explicit false, no separate resource writer. Require complete caller integration under §2. Pinned provider v4.33.0 candidate existing engine: events count logs, threshold events > 0, 300/3600/86400 s windows, no severity downgrade; native fields/group-by not confirmed. Read candidates POST /api/v1/logs-queries/list (logs_read_data), GET /api/v1/logs/config/pipelines (logs_read_config); neither alone establishes private inbound transformation. D2-04 separate notification contract.

R02: confirmed order as retained above; hosted dedicated C2C source, role ARN, external ID `<SumoDeployment>:<SumoAccountId>` from approved identity, endpoint secret; no placeholder/terraform-state secret. Old fixed catalog `SumoLogic/cloud-siem-content-catalog` commit `a0fe5fe202c60673f26c430f7ec12e63890eb828`, tree `d0e6351c8ccd522b45ace25c3e54e3c03544693b`, parser `/Parsers/System/OCSF/OCSF`. Raw CloudTrail mapper accountId=userIdentity.accountId (actor), Security Hub OCSF mapper cloud.account.uid/action=activity_name not sufficient; CloudTrail native recipient/operation independent, exact native Mapping Hint, prevent duplicate mappings, CSE rules disabled. Existing provider v3.5.1 `sumologic_cse_log_mapping` retained, no mapping writer. Preserve R02-B01 dedicated Create/Read source JSON, B02 parser/hint, B03 exact native mapping/recipient, B04 disjoint complementary and owner, B05 authenticated reader/writer/endpoint supply. No guessed C2C schema or source re-label.

R01: old fixed provider v1.6.4 federated resources concern Splunk-to-Splunk, not AWS Lake FA; native supported create/read owner/edition/ES mapping still held. Old official workflow noted federated provider/index same session and potential indexer restart; no assumption of single create or auto-run, no new adapter/writer authorization. Preserve separate HEC/legacy logs and all native requirements.

## Appendix E — Authority

§0 controls this invocation. Complete all independently eligible work. No document-only change to the repository.

## Appendix F — I07-A consolidated disposition, 2026-12-15

Apply the F1–F5 comparison requirements with §0.1 qualification limits. Proposed local bounds are project choices, not vendor guarantees.

### F1. Provenance and completeness

1. Host checks the pinned session per C.6. It obtains the C.3 request identity itself. The independent Reader owns the AWS session and Elastic read credential. The Decoder receives neither credential, the approval object, a URL, a filesystem path, nor any authority callback. Keep the AWS reader, Elastic reader, independent approval and all writers separate. A callback, a digest or a self-reported role name cannot establish authority.
2. Bind the approved account, region, source, table location, time window, sample IDs and acquisition generation before listing. Exhaust ListObjectsV2 using the returned continuation tokens for the exact approved prefixes. Reject a repeated token, invalid page, truncated page without a next token, duplicate key or an out-of-scope result. ListObjectsV2 does not supply VersionId. For each listed key use HeadObject with ExpectedBucketOwner and IfMatch against the listed ETag. Match size, last modification and ETag. GetObject with ExpectedBucketOwner and IfMatch, adding VersionId only for an actual immutable version. For an absent or literal null version use the current conditional read only where the approved scope allows mutable inputs. Never retry a failed versioned read as current. Specific versions require s3:GetObjectVersion. Preserve existing IAM restrictions.
3. Require a complete 200 response, expected metadata including version, exact KMS identity and bucket-key mode, positive length at most 67,108,864 bytes and exactly that many bytes through EOF. Reject partial content, changes, excess bytes, insufficient rights and all retrieval errors. Reader computes SHA-256 over the actual bytes. Never use ETag as the digest. Retain the object only in bounded volatile storage. Reconcile listing and current object identities again after collection. Discard the acquisition on drift. Two matching listings do not prove an atomic snapshot or the absence of late arrivals. An independently anchored population boundary is required for population claims.
4. Scan every scoped object to completion, including objects with no hits. Do not stop at the first match. Across the entire approved population each requested CloudTrail eventID must match exactly one metadata.uid and exactly one Elastic event.id. No repeated physical coordinates or substituted sharedEventID. One object can contribute several distinct rows. Cross-check the original recipientAccountId separately from userIdentity.accountId. The projection must agree with C.1 and the approved source-specific mapping. Disagreement, array-valued accounts, absent required identity or unverified semantics block proof. No inference from the actor, bucket owner or subscriber.
5. Reader validates transport, coordinates, projection and cross-source agreement. These checks detect malformed output and inconsistent claims. They cannot prove faithful decoding against a compromised Decoder. A repeat run of the same binary, checksum, row count, or signature over self-asserted results provides no independent semantic witness. Positive acceptance requires either an explicitly approved qualified Decoder inside the trusted computing base for semantics, or independently authenticated reference results covering the same objects, positions, expected projections and complete match sets. The latter requires an existing authorized source. No second service, decoder or new authority is introduced here. The recommended disposition is qualification of the single Decoder with isolation for damage containment. Until that trust decision is accepted and evidenced, withhold positive v2 proof. If independent verification against a malicious decoder is mandatory, only the independent evidence route qualifies.

### F2. Isolated worker profile for review

Use one short-lived worker per object. Candidate Linux system-manager profile on an existing independently controlled host with cgroup v2. An approved supervisor must own the fixed launch configuration and observe effective settings, process exit and cleanup. No general system-manager or privileged launch capability for the Reader. No new service installation, unit creation or repository path is authorized. If the existing host cannot supply this boundary, keep the connection blocked.

- Require a verified, immutable minimal RootDirectory with the interpreter, approved worker and qualified runtime only. Use a separate unprivileged identity, ProtectSystem=strict, ProtectHome=yes, PrivateDevices=yes, PrivateNetwork=yes, NoNewPrivileges=yes, empty CapabilityBoundingSet and AmbientCapabilities, RestrictNamespaces=yes, ProtectControlGroups=yes and LimitCORE=0. Exclude host mounts, credentials, host process information, writable persistent storage, logging sockets and other IPC endpoints. Restrict to native syscall architecture and deny socket creation and io_uring entry points by syscall policy. PrivateNetwork alone leaves loopback. No inherited sockets or activation descriptors.
- Fixed absolute executable and worker, isolated CPython 3.12 with -I -B, no shell, no user-supplied argv, clean environment with single-thread math libraries. Use only dedicated anonymous stdin/stdout pipes and stderr directed to /dev/null. No raw errors or input in logs. close_fds=True applies to a Python launcher, and the supervisor must independently enforce the final descriptor set.
- Type=exec, MemoryMax=1073741824, MemorySwapMax=0, TasksMax=16, RuntimeMaxSec=60s, KillMode=control-group, SendSIGKILL=yes. Separately enforce a monotonic 60 s deadline from launch request through successful EOF and exit. On any failure stop the entire unit, reap it and verify an empty cgroup before reuse. A timeout is a failure even if cleanup later succeeds. No unsandboxed fallback. These caps require later compatibility validation, including native thread initialization.

### F3. Internal pipe contract and parser

Local IPC only. No new persisted evidence class. All frames use a four-byte unsigned big-endian payload length, then exactly that many bytes. No compression, pickle, shell interpolation or temporary files.

- Input has two frames. First a strict UTF-8 JSON object with exactly v (integer 2) and event_ids (1–256 unique, validated original strings, sorted, 65,536 bytes maximum for this frame). Second the exact F1 bytes, followed by EOF. No other input.
- Output is one strict UTF-8 JSON frame of 1–4,000,000 bytes followed by EOF and zero exit. Exact keys are v (integer 2), object_sha256, parquet_schema_sha256, group_rows and matches. group_rows is an ordered array of 1–256 nonnegative integers totaling 1–1,000,000. matches is ordered by zero-based (row_group_index,row_index within group), at most one entry per requested ID within this object. A second occurrence must terminate with failure. Each entry has exactly the C.3 LakeRecordV2 fields except record_id, object_record_id and source_record_sha256, which the worker must never supply. Reject out-of-range coordinates, unknown IDs, duplicate JSON keys, unexpected keys, nonfinite values, wrong types including boolean integers, invalid UTF-8, trailing bytes and incomplete frames. Reject nesting deeper than eight containers before constructing objects.
- Reader uses nonblocking pipes and selectors.DefaultSelector for concurrent bounded reads/writes. Reject oversized declared lengths before allocation. Never buffer unbounded communicate() output. Require full input consumption by protocol, both EOF conditions, success, matching byte hash, approved schema fingerprint and matching anchored group counts where supplied. Discard all partial evidence on failure. Reader derives object identity and record IDs with the controlling canonical digest excluding the record's own ID. The raw object digest and a digest over selected fields are different. A full original-row digest cannot be recovered from a projection. Do not silently relabel the projection as source_record_sha256. Its exact preimage and the schema fingerprint encoding must be harmonized with the independent producer before issuance.
- Raw object limit is independent of evidence limits. Enforce 4,000,000 bytes per evidence document, 64,000,000 bytes for the complete bundle including v2 inputs, 128 evidence refs and 256 samples. Use existing batch manifests. No truncation or new per-object external refs to evade bounds.

### F4. Candidate PyArrow 26.0.1 API

Use pyarrow.BufferReader over the verified input with pyarrow.parquet.ParquetFile. Explicit options are memory_map=False, pre_buffer=False, decryption_properties=None, page_checksum_verification=True, arrow_extensions_enabled=False, thrift_string_size_limit=4000000, thrift_container_size_limit=1000000 and schema_depth_limit=32. No custom extension registration, filesystem discovery, remote sidecar files or Parquet KMS client. Reject encrypted Parquet and external column chunks. S3 SSE-KMS is handled independently. Page verification applies only where checksums exist.

Before reading rows compare the physical schema, nested paths, logical types, nullability and group counts with the approved source profile. Reject ambiguous dotted names, duplicated fields, unexpected selected descendants or unsupported representations. The logical projection is:

    metadata.uid, metadata.version, metadata.product.name,
    metadata.product.vendor_name, metadata.product.feature.name,
    class_uid, category_uid, cloud.account.uid, cloud.region,
    actor.user.account.uid, actor.user.type, api.operation,
    api.service.name, unmapped

Column prefixes may expand. In particular unmapped may be a container. Admit only an independently verified representation, extract only recipientAccountId and never emit the container. Do not assume a physical encoding from a KQL field. The actual Glue/Parquet profile remains required.

For each group g in ascending order use iter_batches(batch_size=1024, row_groups=[g], columns=approved_paths, use_threads=False, use_pandas_metadata=False). Immediately call batch.validate(full=True) before accessing values. Compare actual projected schema with the approved expansion. Advance offsets by actual batch.num_rows, including nonmatches. Verify group totals against metadata.row_group(g).num_rows and the overall total against metadata.num_rows. Reject exceptions, count discrepancies and incomplete iteration. No predicate pushdown or sampling within an object.

### F5. Host and Binder integration

Fixed handoff.py blob 226cbc245d6d586e6e4c18da24b200b6c3a0c129 and draft_interface_binding.py blob fca78fde1777083b6256143d31f582e425fec3da. At lines 5173–5185 the current Binder accepts neither evidence_manifests nor evidence_documents. It only establishes the existing transport prerequisite at that point.

Use C.6 compare_elastic_detection and C.3 request/response. For the proposed v2 branch extend bind_elastic_detection with keyword-only evidence_manifests and evidence_documents, both absent for historical v1 callers, both required for v2. Host passes expected_scope and root_phases from the checked session, maps bundle_observation to observation and passes the other seven response fields by name. Require v2 purpose and both v2 subjects before binding. Reject mixed versions and missing fields without retry. Verify every referenced document, lane, digest, independent authority, expiry, revocation and generation before returning. Recheck host identity and Git after binding and always end the session. No authorization consumption or materialization. Only SECURITY_BOUND_OFFLINE with activation_permitted=false can result from success. A failed prerequisite invalidates the complete comparison.

### F6. Artifact and issuance register

PyPI lists pyarrow-26.0.1-cp312-cp312-manylinux_2_28_x86_64.whl, CPython 3.12, x86-64, glibc 2.28+, uploaded 2026-11-03, Trusted Publishing reported No. Published expected SHA-256:

    c718bf97a92a6dea97fd1062c3b9f9e2e83cb9cc926e752289fa4ffff41738f9

This is registry metadata only. Apache source-release signatures do not authenticate this wheel. No local wheel digest, signature/provenance validation, SBOM, native dependency inventory, license/NOTICE review, target ABI verification or exhaustive advisory/KEV disposition is claimed. No installation, import, dependency pin or runtime approval.

| Required closure | Evidence or decision required before issuance |
|---|---|
| Distribution | Independently acquire exact bytes, verify digest and provenance under approved policy, inspect all bundled libraries, SBOM, notices, ABI and relevant advisories. Reject substitution. |
| Trusted execution | Confirm existing host supports the effective F2 profile, precise launcher and worker placement. Require protected-purpose and dependency approval. No generic launcher. |
| Semantics | Resolve F1 trust basis, anchored population, physical mapping, digest preimages and approved recipient coverage. No positive result from synthetic samples. |
| Reader | Bind actual authenticated provider and session lifecycle, distinct independent approval and v2 LIVE class. A typed callback alone is insufficient. |
| Elastic | Supply actual Stack version, installed assets and independent qualified baseline. Preserve C.4–C.7 holds and version-specific checks. |
| Remaining Batch | Sections 2–6 and Appendix E remain controlling for non-Decoder work, native integrations and path authority. No inferred closure or Batch 12 transition. |

Future acceptance, only when separately permitted, must cover a complete positive three-stage match, a shared object with distinct rows, late duplicate in the last group, missing or changed object, false group totals, forged self-consistent output without a trust basis, malformed IPC, unavailable isolation, resource exhaustion, revoked approval and v1 downgrade. Every negative case must suppress positive binding, discard partial output and end the session. No tests were run.

### F7. Primary references

- [S3 ListObjectsV2](https://docs.aws.amazon.com/AmazonS3/latest/API/API_ListObjectsV2.html), [HeadObject](https://docs.aws.amazon.com/AmazonS3/latest/API/API_HeadObject.html), [GetObject](https://docs.aws.amazon.com/AmazonS3/latest/API/API_GetObject.html), [CloudTrail identities](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-event-reference-record-contents.html)
- [Arrow C++ security](https://arrow.apache.org/docs/cpp/security.html), [ParquetFile](https://arrow.apache.org/docs/python/generated/pyarrow.parquet.ParquetFile.html), [RecordBatch](https://arrow.apache.org/docs/python/generated/pyarrow.RecordBatch.html), [PyPI release files](https://pypi.org/project/pyarrow/26.0.1/#files), [Apache release](https://arrow.apache.org/install/)
- [Python subprocess](https://docs.python.org/3.12/library/subprocess.html), [selectors](https://docs.python.org/3.12/library/selectors.html), [systemd execution](https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html), [resource controls](https://www.freedesktop.org/software/systemd/man/latest/systemd.resource-control.html), [termination](https://www.freedesktop.org/software/systemd/man/latest/systemd.kill.html), [service deadlines](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html), [Linux cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html)

## Appendix G — Research disposition and Codex environment handoff, 2026-12-15

Apply these corrections at the fixed baseline within §0.1.

### G1. Findings that need no further investigation at the fixed baseline

| Unit | Verified finding | Exact treatment after scope approval |
|---|---|---|
| U01 | scripts/ci/draft_interface_binding.py, lines 4397–4398, 4453, 4485–4489. The prerequisites loop overwrites the digest with an edge selector. This affects the current bind_root call and can affect subsequent roots. | Assign context_anchor once from obs["context_digest"]. Pass it unchanged to _anchored, _source_profile and bind_root(context_digest=context_anchor). Use prerequisite_anchor only inside the extras loop for the normal selector, E033/E034 → E100, E035/E036/E066 → E101 under the existing notification condition, and the equality check. Preserve the separate anchors set. Empty, single and multiple prerequisites must all leave the original digest intact across roots. Preserve disagreement rejection. |
| U08/U09 | scripts/platform-bootstrap/render_flux_tenancy.py lines 59–60 and 76–77 omit the evidence argument. cicd/promotion/selection_contract.py lines 933–937 and 999–1006 accept it and block current proof when missing. | Under §2 permission, add keyword-only evidence_documents=None to render and pass evidence_documents=evidence_documents unchanged to sc.require_trusted_selection. No CLI input, implicit file lookup, reconstructed evidence, change to historical versions or relaxation of the missing-evidence block. Supplying authenticated documents to this caller remains X10. |
| U03/U04 | ops/lambdas/event_forwarder/forwarder.py lines 451–471, 589–595. CLOSE uses a single event ID. Official Helix 26.2 single-event PATCH examples spell the success field successfullEventIds and the failure field failedEventIDs. 25.4 also shows failedEventIDs. Code checks failedEventIds. | For the 26.2 candidate keep HTTP 200 and require the exact project success shape below. Do not use the bulk-update response. Field spelling is resolved. Tenant release, runtime authority and read visibility remain X02. |
| U07–U09 | cicd/github-actions/scripts/oidc.sh lines 68–77 fall back to a decoded token subject. JFrog's CLI documents username output. The REST example extracts access_token and does not establish a universal subject-to-username mapping. | Under §2 permission, reject absent, null, non-string, blank or unverified username before exporting credentials. Require independently approved identity for the exact provider and mapping. No subject fallback, token logging or CLI addition. X09 retains the actual mapping and entitlement check. |
| U11 R03 | infra/modules/datadog_config/main.tf lines 111–116 hardcode enabled=true. variables.tf lines 84–110 lack the field. Provider v4.33.0 documents a boolean defaulting to true. Terraform substitutes a non-null optional default even for explicit null. | Preserve §2 proposed changes only as a pair. Require the native producer to set literal false and preserve it across every intermediate object conversion. Require the selected native rule's final value to be false before admitting the caller. Omission and null both enable the legacy default. Never infer disabled from an absent value. Native query and write scope remain held. |

Helix single-event acceptance policy for the reviewed candidate is deliberately narrower than a general vendor guarantee. Require strict JSON with exactly responseTimeStamp (positive integer, excluding boolean), statusCode (string "200"), statusMsg (string "OK") and successfullEventIds (one-element list containing only the exact accepted ID). Reject any failure field, alternate spelling, extra field, contradictory response or malformed value. A rejected or ambiguous response after dispatch is not proof of non-delivery. Preserve the claim, suppress automatic resend and reconcile through the established independent read path. A validated response alone never proves CLOSED. The existing code also checks statusCode, so the spelling defect alone does not turn a documented 400 response into success.

### G2. What public read APIs can establish

**X03/X04.** AWS shows a plural form in its Pipes encryption-context discussion and a singular form in the same page's key policy. Do not copy the IAM condition prefix into a raw CloudTrail key. For independently supplied existing KMS records, require successful kms.amazonaws.com GenerateDataKey and Decrypt observations with distinct event IDs, the approved account, region, key ARN, execution-role issuer, time window and requestParameters.encryptionContext. Require the same single raw key on both operations, exactly one of the two Appendix B candidates, and the identical expected pipe ARN. Reject errors, absent fields, unrelated principals, conflicting generations, extra keys and evidence from log delivery. Match DescribeKey separately. Approval must bind the exact observations and selected pair. Existing observations may be unavailable for a stopped pipe. No start, traffic generation, wildcard, dual acceptance or speculative policy. This determines comparison criteria, not the authenticated acquisition or approval channel.

**X07.** GetSubscriber establishes subscriber metadata. For supplied independently scoped readbacks, join the exact managed rule ARN and event pattern, exhaustive ListTargetsByRule target ARN and role, DescribeApiDestination endpoint/method/ConnectionArn, then DescribeConnection identity, authorization type, ApiKeyName and SecretArn. DescribeSecret VersionIdsToStages shows labels. It does not prove the value used or even that a labeled version contains a value. Treat the connection-managed secret and publisher's source secret as distinct identities. Require independent subscriber-to-rule and source-version-to-credential binding. No secret fetch to fill this gap. Retain NOTIFICATION_CREATED_UNVERIFIED if either link is absent.

### G3. Separate Codex environment investigation record

These entries are for a dedicated evidence-gathering pass if needed. They are not additional implementation tasks. The current workspace contains review files, not the target checkout. Reuse G1 and Appendix A at matching blobs. Do not repeat public research or redesign the solution. Do not run project code, tests, package managers, Terraform, cloud or vendor operations. Record only nonsecret facts. An unavailable checkout or artifact is an unavailable input, not a failed implementation.

| ID and scope | Where to check and what to return | Disposition |
|---|---|---|
| C01, all units | Actual implementation checkout. Apply §1 preflight. Return branch, commit, tree, parent, worktree and remote agreement, applicable instructions and controls, PR/workflow trigger impact. | Mandatory freshness check at execution. A mismatch stops writes. No repair or branch change. |
| C02, U01–U12 | At the matching tree reconcile proposed paths with actual owner rules, protected purposes, exact modes and blobs. Trace selected sources to readers and callers, including the Flux caller, Datadog native rule conversions, CI-INT, GUARD-01 and all four §2 exclusions. Return per-path purpose, owner, controls, evidence lines, necessary change or read-only status, counts and any missing caller. | Static source investigation before issuance. No implicit 64/68-path grant. No test discovery. |
| C03, U05–U10 | Locate existing authenticated Reader, independent approval, launcher, credential and runner injection points in admitted source. Trace the actual caller to the authority and cleanup boundary. Include the origin of helix_route_authority. Return exact file, symbol, blob and line spans or a bounded statement of missing wiring. | A declared interface or callback is insufficient. Report missing capability to the owner. No new service. |
| C04, U10 | Only on the actual designated worker host, using approved inventory evidence, compare F2 with the effective supervisor, runtime identity, root image, architecture, libc, CPython ABI, isolation, resource controls, descriptors and cleanup. Record per-control observed value and evidence origin. | A generic Codex container cannot certify the deployment host. No process launch, privilege change, unit creation or runtime probe under this draft. |
| C05, U10 | Only in a separately authorized artifact-review environment with the exact wheel and independent provenance materials. Return filename, measured length and SHA-256, origin/signature verdict, dependency and license inventory, ABI compatibility, advisory/KEV assessment date and unresolved exceptions against F6. | Outside current source-only execution. No installation or import. Registry metadata or a matching hash alone cannot qualify the wheel. |
| C06, U02–U11 | Inspect only supplied approved nonsecret schemas, manifests, pinned lock data and baseline records. Associate each with its producer, consumer, version, environment and independent owner. Record missing or conflicting data for X01–X10. | Never infer deployed versions from constraints, sample records or local tooling. No live collection. |

Return one row per check with ID, scope, observed fact, immutable source locator, status (VERIFIED, MISMATCH, UNAVAILABLE or OUT_OF_SCOPE), remaining dependency and impacted units. No repository report file. Only C01 and required preflight checks remain in the eventual implementation run. All other material source questions must be resolved or explicitly dispositioned before issuance.

### G4. Remaining decisions and issuance

| Register | Evidence or decision that a checkout cannot supply by itself |
|---|---|
| X01, X10 | Independent authenticated authority, rollback protection and verifier/runner trust. CI and bootstrap evidence must originate from approved producers. |
| X02 | Actual Helix tenant release, visibility, runtime injection and reconciliation authority. The public spelling question is closed. |
| X03, X04 | Effective inventory, grants, route and exact key-use evidence under G2, plus independent approval. |
| X05, X06, X07 | Supported native integration contracts and actual edition, mapping and ownership for Splunk, Sumo and Datadog. G2 narrows notification verification only. Preserve the Appendix D residuals. |
| X08 and F6 | Elastic deployment baseline, recipient semantics, physical schema, independent population, original-row digest preimage, approved trust basis, worker qualification and LIVE evidence decision. |
| X09 | Independently bound JFrog identity and entitlements. |
| Scope | Approved under §0.1 within effective controls. |

Retain every open source gap in the report. Frozen runtime inputs and missing technical contracts are separate dispositions.

### G5. Evidence locators

All repository line numbers in G1 use the §1 commit and the corresponding Appendix A or §2 blobs. The following primary sources supplement §7.

- [Helix 26.2 single-event PATCH](https://docs.helixops.ai/bin/IT-Operations-Management/Operations-Management/BMC-Helix-Operations-Management/bhom262/Policy-event-data-and-metric-data-management-endpoints-in-the-REST-API/Event-management-endpoints-in-the-REST-API/) and [25.4](https://docs.helixops.ai/bin/IT-Operations-Management/Operations-Management/BMC-Helix-Operations-Management/bhom254/Policy-event-data-and-metric-data-management-endpoints-in-the-REST-API/Event-management-endpoints-in-the-REST-API/)
- [JFrog REST integration example](https://docs.jfrog.com/administration/docs/openid-connect-integration) and [CLI output](https://docs.jfrog.com/integrations/docs/jf-exchange-oidc-token)
- [Datadog provider v4.33.0](https://github.com/DataDog/terraform-provider-datadog/blob/v4.33.0/docs/resources/security_monitoring_rule.md) documentation blob 09489f3d89b6c4da6c3963027b33421fec0d8a26 and [Terraform optional attributes](https://developer.hashicorp.com/terraform/language/expressions/type-constraints)
- [Pipes encryption context and key policy](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-encryption-pipes-cmkey.html), [KMS GenerateDataKey](https://docs.aws.amazon.com/kms/latest/developerguide/ct-generatedatakey.html), [KMS Decrypt](https://docs.aws.amazon.com/kms/latest/developerguide/ct-decrypt.html)
- [GetSubscriber](https://docs.aws.amazon.com/security-lake/latest/APIReference/API_GetSubscriber.html), [DescribeRule](https://docs.aws.amazon.com/eventbridge/latest/APIReference/API_DescribeRule.html), [ListTargetsByRule](https://docs.aws.amazon.com/eventbridge/latest/APIReference/API_ListTargetsByRule.html), [DescribeApiDestination](https://docs.aws.amazon.com/eventbridge/latest/APIReference/API_DescribeApiDestination.html), [DescribeConnection](https://docs.aws.amazon.com/eventbridge/latest/APIReference/API_DescribeConnection.html), [DescribeSecret](https://docs.aws.amazon.com/secretsmanager/latest/apireference/API_DescribeSecret.html)

## Appendix H — Public contracts and fixed-source corrections, 2026-12-15

Scope is limited to public documentation and source at the §1 commit. C01–C06 remain unchanged and were excluded from this review. H1–H7 settle the specific questions below. They carry no new permission to write, activate, grant access or select a tenant version. A documented product workflow does not establish a supported automation API. Apply these constraints together with the predecessor, §3 and Appendix G.

### H1. R01 / X05 — Splunk Cloud Platform 10.7

The 10.7 Federated Analytics wizard separates two subscriber purposes. Keep both represented in the design. Do not translate the wizard into unattended API calls. The reference is version-specific and does not assert which edition is installed.

| Purpose | AWS input | Independent comparison |
|---|---|---|
| Recent data ingestion for scheduled detection | Dedicated S3 subscriber, SQS notification required by Splunk, maximum ten sources | Match the ingestion-specific Splunk account and external ID, exact source set, subscriber role ARN and subscription endpoint. Bind these to the same provider and its category-filtered local data lake indexes. |
| Remote federated search for hunting | Separate LAKEFORMATION subscriber, maximum ten sources | Use the search-specific external ID, different from ingestion. Match resource share ARN and name, including the external ID suffix, and same-region Glue database and tables. Splunk handles share acceptance and cross-account table sharing in this flow. Do not add a RAM acceptance writer. |

Both require the region of the Splunk deployment to match the selected lake or its rollup region. For this DEV scope require ca-central-1. Limit query access to one subscriber for the AWS account pair. No reuse of an already bound query subscriber for another provider. Reject duplicate provider names ignoring case. The documented workflow requires token authentication and admin_all_objects, provider and indexes in one session, and triggers an indexer restart. Do not obtain that capability, initiate setup or assume automated retries are safe.

At infra/modules/splunk_platform_config/main.tf:54 the existing splunk_saved_searches resource supplies no evidence of this configuration. A search over a remote dataset cannot alone satisfy the scheduled ES detection requirement. Keep separate proofs for ES content, normalized fields, identity and disabled status. No selected-edition supported create/read API or independent ES mapping has been established.

Sources — [provider setup](https://help.splunk.com/en/splunk-cloud-platform/search/federated-search/10.7/ingest-and-search-amazon-security-lake-datasets/begin-defining-an-amazon-security-lake-federated-provider), [ingestion](https://help.splunk.com/en/splunk-cloud-platform/search/federated-search/10.7/ingest-and-search-amazon-security-lake-datasets/create-the-amazon-security-lake-subscriber-for-data-ingestion), [search](https://help.splunk.com/en/splunk-cloud-platform/search/federated-search/10.7/ingest-and-search-amazon-security-lake-datasets/create-the-amazon-security-lake-subscriber-for-federated-search-access), [use cases](https://help.splunk.com/en/splunk-cloud-platform/search/federated-search/10.7/ingest-and-search-amazon-security-lake-datasets/about-federated-analytics), [AWS subscriber fields](https://docs.aws.amazon.com/security-lake/latest/APIReference/API_SubscriberResource.html).

### H2. R02 / X06 and I05-B — Sumo Logic

Native acquisition order is fixed. CreateSubscriber with S3 access for approved sources, verify subscriber identity and roleArn, supply that role ARN to the dedicated Amazon Security Lake source on the approved hosted collector, obtain the actual generated endpoint via approved secret handling, then CreateSubscriberNotification for that subscriber. AWS separates notification creation from subscriber creation, so the illustrative console placeholder in the Sumo guide is unnecessary. The Sumo external ID is deployment:account ID with no added whitespace. The role ARN is distinct from an IAM role's internal identifier. Do not apply the generic Polling schema to this native source. The guide's UI fields do not establish the dedicated API JSON, parser selection or CSE field mapping. Those items stay held.

The complementary paused CloudTrail source has a different defect. In cicd/sumologic/configure_source.py:158–165 detail is permitted only for an already configured owned_source_id. Lines 242–253 pass a newly returned number to after_readback without the existing detail branch. For this complementary operation only:

1. Preserve the verified collector and pre-create ID/name set. Validate a single returned fresh ID against that set. Never mutate configured ownership or accept a replacement base URL.
2. Bind the independent reader to the approved tenant, collector, claim and returned ID. Read GET /api/v1/collectors/{collectorId}/sources/{sourceId} using those identifiers only. No caller-supplied path, download mode or write credential reuse.
3. Require exact source.id, name, Polling type and paused=true. Compare every independently readable nonsecret desired setting, including approved path, role and disjoint scope. A redacted mandatory field requires independent evidence. Do not substitute the create response. Read absence, conflict, missing visibility or mismatch after dispatch leaves the claim unresolved. Never resend create, update or unpause.
4. Only complete independent readback can close the operation. Preserve the existing owned-source comparison for subsequent calls. This defines the readback target and acceptance condition, without claiming the authority exists.

Sources — [Sumo dedicated source](https://www.sumologic.com/help/docs/send-data/hosted-collectors/amazon-aws/amazon-security-lake-source/), [Source API](https://www.sumologic.com/help/docs/api/collector-management/source-api/), [AWS two-step creation](https://docs.aws.amazon.com/security-lake/latest/userguide/create-subscriber-data-access.html).

### H3. R03 / X07 — Datadog intake

Datadog documents S3 data access through the existing Datadog integration role. Its subscriber role is not the actual reader. The EventBridge API destination role is a separate invocation identity. Compare all three by function. Retain existing narrow object and CMK constraints and do not copy the guide's wildcard policy. Never derive a proof of the effective object prefix from the source enum alone.

- infra/modules/datadog_integration/main.tf:37–43 constructs candidate prefixes. Compare them against independently anchored actual object locations, account, region and selected sources before acceptance. Line 111 excludes the legacy rules when security_lake is present. Preserve this exclusion.
- cicd/security-lake/configure_datadog_subscriber.py:369–392 already uses the site-specific host, /api/intake/aws/securitylake, DD-API-KEY and POST. Keep the existing site allowlist. POST is the existing project choice under the AWS HTTPS contract. Require exact targetRoleArn. AWS returns subscriberEndpoint on success. An endpoint match yields NOTIFICATION_CREATED_UNVERIFIED only, per G2.
- The official Logs Explorer link uses source:amazon-security-lake. Use it as a discovery filter only. Explorer column suggestions do not establish a complete management-event population, recipient identity, field cardinality, enabled indexes or grouping. Do not manufacture a native SIEM rule from these suggestions. Keep native log_detection and G1's explicit false requirement. The field transformation and definitive notification binding remain unresolved.

Sources — [Datadog intake](https://docs.datadoghq.com/integrations/amazon-security-lake/?lang_pref=en), [AWS HTTPS fields](https://docs.aws.amazon.com/security-lake/latest/APIReference/API_HttpsNotificationConfiguration.html), [AWS response](https://docs.aws.amazon.com/security-lake/latest/APIReference/API_CreateSubscriberNotification.html).

### H4. I05-B — SonarQube quality-gate visibility

cicd/sonarqube/configure_project.py:266–301 restricts api/projects/search to desired project keys. Equality of returned count and page total therefore cannot prove that no other project uses this gate. In SonarSource's reviewed SearchAction the service filters by project visibility before calculating the total. Supplying query also overrides the selected-membership filter.

For a matching Server contract use GET api/qualitygates/search with gateName, selected=selected, page starting at 1 and pageSize=100. Do not reuse the p/ps parameter names from other endpoints. Omit query entirely. Require valid stable paging, unique keys, selected=true and exhaustive pages. Compare all assignments to the independent complete inventory and ownership allowlist. No unrelated assignment may be affected. Reconcile the per-project GET api/qualitygates/get_by_project response separately. Confirm isBuiltIn=false and isDefault=false from show before editing an existing gate. Reject missing flags, unproven visibility, ambiguous absence or drift. A default association must not be treated as explicitly selected. Do not grant more permissions or treat an HTTP 404 as proof of absence.

The reviewed upstream blobs identify implementation behavior, not a deployed version. [SearchAction](https://github.com/SonarSource/sonarqube/blob/master/server/sonar-webserver-webapi/src/main/java/org/sonar/server/qualitygate/ws/SearchAction.java) 390738d822c38b9c9e0c0ec46a492f697d5eeffd, GetByProjectAction d974219487246a368c217caf4ebf3b82fa73adac, ShowAction ed79061854d57b6d19064b90ad9237c12f0ec8bd and QualityGatesWsParameters 619196423c41b836caa7a35500ef99689cb54a35. ProjectQgateAssociationQuery blob aaacf08559955d018a6164c1d9758d62ace084b4 defines the membership values. Matching Server version, edition, permissions and complete visibility remain prerequisites.

### H5. I05-B — AppDynamics Controller SaaS 25.11.0

cicd/appdynamics/configure_controller.py:299–310 and 371–399 already distinguish collection POST from ID-specific PUT and read detail after mutation. Retain the controller path /controller/alerting/rest/v1/applications/{applicationId}/{health-rules|policies}/{id} for detail. A collection entry proves identity only. For an owned policy update, retrieve detail, establish complete approved writable content and omit events.anomalyEvents only when null or an empty array. Never erase populated events, send server-owned fields blindly or silently drop unknown configuration. If the proposed full payload would remove unrelated settings, block the update. Preserve enabled=false and verify details independently. Do not use the configuration-only or bulk enable endpoints.

For the documented health-rule PUT endpoint enforce the vendor ceiling of 100 requests per minute. The existing per-process one-second interval cannot prove an aggregate rate across clients. Preserve origin checks, independent read authority, one approved mutation and no automatic retry on unknown outcome. The reference does not establish the tenant version, entitlement or complete accepted request schema for every rule.

Sources — [policy update](https://help.splunk.com/en/appdynamics-saas/extend-splunk-appdynamics/25.11.0/extend-splunk-appdynamics/splunk-appdynamics-apis/alert-and-respond-api/policy-api), [health-rule update](https://help.splunk.com/en/appdynamics-saas/extend-splunk-appdynamics/25.11.0/extend-splunk-appdynamics/splunk-appdynamics-apis/alert-and-respond-api/health-rule-api).

### H6. I03/I04 — Queue timing and lifecycle

infra/modules/event_integration_adapter/main.tf:41,186,292–293 sets 180 s visibility, 30 s function timeout, batch size 10 and a 5 s batching window. The function timeout fits the queue visibility requirement. AWS recommends 6 × 30 + 5 = 185 s. Apply §0.1 OD-01 to close the Helix gap. Preserve the legacy default. For the separately approved Helix-only deletion-protection correction at line 148, the expression is var.expected_scope.environment != "dev" || var.helix_route != null under the existing Helix discriminator used at lines 65 and 200. Preserve unrelated DEV behavior, non-DEV protection, the existing table address and watermark semantics. No activation.

Source — [AWS Lambda SQS configuration](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-configure.html).

### H7. I07 — Elastic provider boundary

For elastic/elasticstack v0.17.0 the attachment takes index_template and lifecycle_name. Require the chosen external template to compose its matching @custom component with no competing owner. Keep the existing event attachment address, manage only index.lifecycle.name for each approved routed template and preserve unrelated component settings. Do not infer a backing-index change from the template. Verify effective ILM separately.

In infra/modules/elastic_stack_config/main.tf the analyst role and detection rule currently consume the same single stream at lines 154–161 and 164–181. Separate the C.1 seven-stream inventory from each rule's two- or three-stream target list. Preserve exact namespaces, per-rule dataset/class predicates, for_each keys and disabled external rules. The seven-stream analyst design increases the data readable under the current role. It conflicts with the §8 prohibition on privilege expansion unless specifically covered by effective authority. §0.1 resolves this specific exception. Never silently widen permissions or count the existing one-stream role as complete.

The provider documents index as a list and rule_id as generated if omitted. The fixed rule block omits rule_id and space_id. Preserve the generated identity and default-space behavior. Do not assign the Terraform key as a new rule_id or treat the provider's internal id as the Kibana object ID. Keep max_signals=100 as configured, with effective limits assessed independently.

Sources — [attachment schema](https://github.com/elastic/terraform-provider-elasticstack/blob/v0.17.0/docs/resources/elasticsearch_index_template_ilm_attachment.md) blob 1d35cfd88247ce1c56803ae7e7b60570653e89b7 and [rule schema](https://github.com/elastic/terraform-provider-elasticstack/blob/v0.17.0/docs/resources/kibana_security_detection_rule.md) blob 55ef3b89a1c3d54f8cabc17e8dbccd3b23f765b8.

### H8. Disposition

Use §0.2. Technical gaps prevent completion of their dependent units until supported. Continue independent work.


## Part II — Retained technical reference only · 11B-2 v1.0

Original SHA-256 c7bed3caf35526ce5f9552ecf57286de051948c110480435fedc66d0e36c3be4. The unchanged original starts at the next heading and runs through EOF. Only §0 and Part I authorize the current invocation.

# Batch 11B-2 — Exhaustive remaining source implementation (Internal + Native-Residual)

Version 1.0 | 2026-12-15 (Toronto) | Master Policy Phase 02 — SOURCE ONLY | Fixed post-11B-1 execution contract

**Deliverable class:** bounded source implementation attempt with exhaustive remaining-scope disposition. This version freezes the start baseline, exact maximum write boundary, execution algorithm, retained design decisions and acceptance. It is not a certification that all source contracts, independent authority, external schema, or runtime evidence have been resolved. A partial, coherent push is permitted by the newly approved sequencing rule; it is NOT Batch 11B closure. Do not confuse issuing an implementation instruction with completing its implementation.

## 1. Objective and authority

The Owner explicitly changed the implementation sequence: Batch 11B-1 was the independently fixed six-file subset; Batch 11B-2 shall address **every outstanding Batch 11B requirement**, including I01–I08 and Native-Residual R01–R03. Do not stop the entire batch on the first local technical blocker. Implement every coherent, safe, authorized unit that can be implemented; reassess dependent units until no additional eligible work remains. The target is completion in this single Codex invocation, not an artificial split into more design batches. Additional phase(s) are justified only by genuinely remaining blockers. Never claim the target is guaranteed.

The Owner's submission of this instruction for execution authorizes the exact existing-file scope in §4 and necessary changes within the described work units, normal staging, one normal commit and push on the exact branch, subject to existing controls. No other write authority is conferred by prior design material. Limited decision identifiers for this invocation: O-02 / O-13-B11B-2-01. These are proposed limited invocation identifiers, not a prior recorded permission grant. Preserve the previous rights closure. Implementation-level choices needed to fulfill the approved contracts are delegated; do not ask for redundant approvals for such choices. Decisions that would change approved scope, requirements, security, owner, pinned dependency, runtime authority, cost, deployment or acceptance remain outside this authorization. Document the concrete need and continue other independent units. Do not reopen D1–D6, D2-A, D3-A/B, or the selected architecture without material incompatibility.

Master Policy v19.1, R5 acceptance, AWS First / Multi-Cloud Ready, DEV scope, existing 26-root boundary, resource ownership, and all activation/verification constraints remain controlling. The implementation order in this document supersedes earlier design-only NO-GO labels, the separate-push prohibition, and the need to finish all design contracts before writing. It does NOT supersede semantic design restrictions, original completion requirements or any independent security/ownership evidence requirement. Internal source work remains first; only then consider all Native-Residual requirements. An independent Native-Residual unit can proceed in this invocation after the Internal pass if its own prerequisites are complete and its use does not rely on an unresolved Internal contract. Otherwise mark it dependency-blocked; do not transfer Internal work into Native-Residual or to Batch 12. No actual provisioning or activation.

## 2. Independently confirmed 11B-1 result and fixed baseline

Repository `takayuki-ishida-engineer/aws-terraform-portfolio`; branch `claude/preimpl-option-c-20261211`.

- Required local and remote HEAD: `06cb09bad899ce0fa31724871c188374aa75203a`.
- Required Git tree: `d6633aacf8a7fc8de76e0b36db465a13d233bca9`.
- Required single parent: `a2ec3b1fa00cf34e34a8ff909c24fb2301bbc731` (B11A complete).
- Ownership catalog `infra/catalog/ownership.json` blob: `6699e321f6fa61de519726fad7dc782f547cbba2`.
- `AGENTS.md` blob: `f5fda22fc8c78bddb453b86b1359dde360608e56`.

The GitHub branch ref, commit details/patch and both complete non-truncated trees were independently retrieved on 2026-12-15. The two trees contain 1,674 blobs each; the only blob differences are six modified existing files, all mode 100644. No added/deleted/renamed/mode-changed file. Commit message `Implement Batch 11B-1 confirmed independent source fixes`; author and committer are the exact identity specified in §8. Commit stats: 22 additions / 1 deletion. Commit is unsigned; no signed-commit verification is claimed or substituted. No open PR for the target branch at retrieval. Active workflow blobs and Ownership/AGENTS unchanged. This is remote source evidence, not confirmation of the Codex local state or effective branch permission and not a claim of test/CI execution or runtime correctness.

| 11B-1 completed path | Actual new blob | Preserve |
|---|---|---|
| `cicd/promotion/selection_contract.py` | `2f554b9c7a141365930628c3522bc79288e2e235` | promotion-target uses target_ref |
| `cicd/sonarqube/configure_project.py` | `c755bcb7bd796b334f7130e7632e13f7a47023fd` | explicit ProxyHandler({}) |
| `infra/modules/delivery_pipeline/main.tf` | `4be0e2dbed743b858ccec118333dec09ff0686ef` | exact application-repository GetDownloadUrlForLayer |
| `infra/modules/observability_alarms/main.tf.json` | `d1debee8d33644412cbbf7c408ad1a93a4e6e64b` | actual composite_alarm_arn output |
| `infra/services/dev/ca-central-1/serverless-api/outputs.tf` | `dac6f65bcf8cfc0027f782eaa2bbfcbe9b52202d` | actual owner output passthrough |
| `infra/stacks/serverless-api/outputs.tf` | `4cde2095223820428c07cbccfab9de9f7c3f95a2` | two sorted actual owner log ARN outputs |

The first four may be edited only for additional, explicitly scoped residual work. The two serverless output files are now read-only. Do not repeat L01–L05, revert them or discard B11A changes. Do not infer closure of a wider interface from these six changes.

## 3. Mandatory Phase 02 restrictions and source evidence rules

Apply the same narrow time-limited governance exception as B11A / B11B-1: `AGENTS.md` verification requirements are deferred under Master Policy v19.1 §03 to separately authorized verification phases. All effective repository protections, hooks, guards and ownership restrictions remain in force. This instruction permits normal source work and one normal commit/push on the named preimplementation branch only, no PR, only under the Owner's execution authorization. Any applicable effective guard refusal is final for the attempted operation; no bypass, no change to ownership or protection settings, no alternate commit/push mechanism, no use of a second branch. A known per-file authority restriction discovered BEFORE editing that file is a local `NOT_AUTHORIZED` work-unit blocker; do not attempt that file, and continue unrelated authorized units. An actual repository-wide or commit/push guard refusal is a global stop. Exact path listing is not proof that protected writes will be permitted by effective controls.

Allowed: source and pinned reference reading, authorized fixed repository metadata queries, manual reasoning over existing code, necessary editing of admitted files, minimal Git identity/status/path/mode inspection and normal stage/commit/push. Public official documentary evidence may be consulted only for a concrete unresolved contract, using an available authorized read-only facility; do not probe live tenants or infer capability from public examples. Existing Source contracts, not speculative API calls, determine admission. No broad repeated research of already pinned attributes. No running repository source or generated code.

Prohibited: tests (including test source edits/discovery/execution), import/execute of repository code, syntax checks, `py_compile`, lint, formatting, static checkers, `git diff --check`, Terraform including fmt/init/validate/test/plan/apply/output/provider schema, Helm, Kustomize, render/build/publish, CI trigger/run, real AWS/EKS/SaaS reads/writes, credentials/token acquisition, state/backend access, actual infrastructure changes, provisioner/authority host activation, approval consumption, package/provider/tool upgrades, new/deleted/renamed files, mode changes, generated outputs, active workflow changes, post-push verification. No tests added now; B12A/B12B remain separate. No credentials or raw secrets in files, receipts, outputs, log/diagnostic or prompts. Existing activation flags and refuse paths are never disabled. `READY_OFFLINE`, `PROFILE_BOUND_OFFLINE`, `BUNDLE_BOUND_OFFLINE`, `SECURITY_BOUND_OFFLINE` are comparison states, not runtime authority. Retain M2a null gates, Q3, DEV-only compare, Kustomize=false and inactive workflow candidates. No fixed fixture or fabricated evidence accepted as actual. No implementation claims from passing static checks: none are permitted.

Preflight before writes: establish actual clean tracked/index/untracked worktree, correct local branch, exact origin fetch and push repository, actual local HEAD/tree/parent and matching remote ref via `git ls-remote --exit-code origin refs/heads/claude/preimpl-option-c-20261211`. Confirm exact §2 and §4 blobs/modes; protected rules and unchanged `AGENTS.md`; active workflows/branch trigger and open-PR metadata. Use authorized GitHub metadata if needed. If unable to establish required baseline, stop globally, not guess. No fetch unless separately authorized exact ref/SHA; no pull, reset, stash, rebase, merge, cherry-pick, force push or direct main change. If the local branch is absent and the exact commit is already local and the worktree clean, `git switch --no-track -c claude/preimpl-option-c-20261211 06cb09bad899ce0fa31724871c188374aa75203a` is permitted. If the branch already exists at another commit, stop. Do not discard or overwrite unrelated work.

## 4. Exact maximum write boundary and per-path authority

The following is an **allowlist ceiling**, not a required changed-file count. All paths are existing, fixed mode 100644; only changes directly needed by §5 and the applicable technical appendices are permitted. No directory wildcard. No new, deleted, renamed or mode-changed path. All earlier review-only paths stay read-only unless expressly named below. The scope is 64 exact existing paths (48 residual Internal candidates from I08 including four Phase 1 paths, three named Elastic I07 paths previously read-only, three additional Elastic I07 input/output files, one release-lock candidate workflow and nine exact native module files). Native files are admitted only for their specific gate and independently supported native contract. The shared `external-services/main.tf` is limited to its I07/R01–R03 integration. No need to edit a file solely because listed. If a necessary file is not on this list, classify the coherent unit as `NOT_AUTHORIZED` with exact missing path, requested delta, owner and dependency impact. Continue all other work. No silent scope expansion or ownership edits.

**Writer interpretation:** all named ordinary owner/FU matches below are integration/EXCLUSIVE except `CI-INT` (`scripts/ci/draft_interface_binding.py`: main/EXCLUSIVE) and `GUARD-01` (`scripts/local-workflow/handoff.py`: main/EXCLUSIVE_MAIN_ONLY). For those two exact protected files, the Owner's execution submission requests the same narrowly scoped preimplementation branch treatment as in 11A, subject to actual effective controls. It is not a bypass and cannot alter ownership. The latter two are indispensable to specific integration work only if the source contract requires them. Do not edit `preflight.py`, `run.py` or `AGENTS.md`. If an effective rule does not permit the requested protected edit, do not edit it; classify the dependent work unit and continue other admitted work. A dash denotes no matching writer rule, not unqualified authority.

The 65-row I08 inventory was matched against the prior tree, and the actual complete new tree differs only in the six verified Phase 1 blobs. New listed native/release/Elastic files were matched against the current tree and ownership rules. The maximum is 31 paths with matching writer rules (29 integration, one CI-INT, one GUARD-01) and 33 paths without a matching rule. The actual changed-file and protected counts must be reported after implementation, not assumed from the maximum.

| Exact existing path | Base blob at 11B-1 pushed HEAD | Mode | Writer owner/FU | Work gate |
|---|---|---|---|---|
| `cicd/appdynamics/configure_controller.py` | `f817828fe324294da0bf8f714f1a170d13c690b5` | `100644` | — | I05 |
| `cicd/github-actions/image-supply-chain.workflow-candidate.yml` | `15f270522ebb27e7dd34b2c700007d106fb608a0` | `100644` | — | I06 |
| `cicd/github-actions/release-lock.workflow-candidate.yml` | `60ff329b36e2981687aa0724d7add6f13494e26f` | `100644` | — | I06 |
| `cicd/promotion/promote.py` | `3d8dcdac5f3df406e3f46d9850319c2c9e5300ec` | `100644` | — | I06 |
| `cicd/promotion/release_lock.py` | `88bf4124799b648a19fe24cb63d358f4e4956989` | `100644` | — | I06 |
| `cicd/promotion/selection_contract.py` | `2f554b9c7a141365930628c3522bc79288e2e235` | `100644` | — | I06 |
| `cicd/security-lake/configure_datadog_subscriber.py` | `faad241014437e0b2ff6e3724106354de681584e` | `100644` | — | I05 |
| `cicd/sonarqube/configure_project.py` | `c755bcb7bd796b334f7130e7632e13f7a47023fd` | `100644` | — | I05 |
| `cicd/sumologic/configure_source.py` | `b8f89bb7695445d520d9666caf0d64664ef5686e` | `100644` | — | I05 |
| `infra/catalog/alerts.d/O1.json` | `4fbee109c81e28d726231cc3e6e4474ca592d8b1` | `100644` | PR-O/O1 | I01 |
| `infra/catalog/alerts.d/O2.json` | `f0e669b1b42ae95999943d22df72af2efff2b1be` | `100644` | PR-O/O2 | I01 |
| `infra/catalog/capabilities.json` | `c68b3ce049ca273c931c3a2edd0dc677d2be1590` | `100644` | INT | I01 |
| `infra/catalog/dependencies.json` | `fb0676ce47da772253da56d2b05ccf9b41b50d66` | `100644` | INT | I01 |
| `infra/catalog/interfaces/contracts.json` | `f467a5caf871c0be07c472ee8d94b48ab25cbeb9` | `100644` | INT | I01 |
| `infra/catalog/profiles/contracts.json` | `158a6125fa4ce84e1d40470f767177a78084f8e3` | `100644` | INT | I01 |
| `infra/modules/amp_workspace/main.tf.json` | `72336d8af0c7765e4e17cb4e377329e2e92fcf18` | `100644` | PR-O/O1 | I03 |
| `infra/modules/datadog_integration/main.tf` | `f8df002d0d5a1c6dff5ac0a5144c35ae75dd29f2` | `100644` | — | R03 |
| `infra/modules/datadog_integration/outputs.tf` | `d8eedbf9de25e4d43824cdb94fc638095650ed8c` | `100644` | — | R03 |
| `infra/modules/datadog_integration/variables.tf` | `707cd22e85f215c362840771a15467c998f0e34d` | `100644` | — | R03 |
| `infra/modules/delivery_pipeline/buildspec-deploy.yml` | `239c2b8a3d02e1c93048d7e912b47efc0e9afc5c` | `100644` | — | I06 |
| `infra/modules/delivery_pipeline/main.tf` | `4be0e2dbed743b858ccec118333dec09ff0686ef` | `100644` | — | I06 |
| `infra/modules/elastic_security_lake_fleet/main.tf` | `8ef80cb1805117dd061fe36b813c426b99c163c7` | `100644` | — | I07 |
| `infra/modules/elastic_security_lake_fleet/outputs.tf` | `66f4ba54b43b7ce1301fbe7eab43d2b888eb6cf7` | `100644` | — | I07 |
| `infra/modules/elastic_security_lake_fleet/variables.tf` | `fc3e405bc224c07863155b3513783b347c43ff96` | `100644` | — | I07 |
| `infra/modules/elastic_stack_config/main.tf` | `3affe5a008f98417d60ba25ab1a5b9d55799e4a8` | `100644` | — | I07 |
| `infra/modules/elastic_stack_config/outputs.tf` | `eff795a1dacb3d86455c0fdbf135d5ef8ca78d07` | `100644` | — | I07 |
| `infra/modules/elastic_stack_config/variables.tf` | `e17ab3c6309db354ae6ecce9891fca0d97857387` | `100644` | — | I07 |
| `infra/modules/event_integration_adapter/main.tf` | `dab95e4cdcb8e6eadb13d4c807173770bbcb9fd9` | `100644` | — | I03/I04 |
| `infra/modules/event_integration_adapter/outputs.tf` | `bfe12c0688921f769108beea4a4557fdbbdee8fb` | `100644` | — | I02/I03 |
| `infra/modules/event_integration_adapter/variables.tf` | `6c3c77f75cfb937a6e3542e03ede91031f8a3086` | `100644` | — | I03/I04 |
| `infra/modules/eventing/main.tf.json` | `c026fa1111642cd2534205e1944b99f2e4fc2f5b` | `100644` | PR-O/O7 | I03 |
| `infra/modules/kms_key/main.tf.json` | `ff19b9a07f1aeb637ef589f3d153413581736527` | `100644` | PR-S/S1 | I03 |
| `infra/modules/log_detection/main.tf.json` | `e70acd0574bae776c742a77aae0b95e90f1479fe` | `100644` | PR-O/O2 | I03 |
| `infra/modules/managed_grafana/main.tf` | `11e52cb1e12473a8905714df4b4bd6f142f3388c` | `100644` | — | I03 |
| `infra/modules/managed_grafana/variables.tf` | `f2e8e182892734adf0667dff959c225e8746c972` | `100644` | — | I03 |
| `infra/modules/observability_alarms/main.tf.json` | `d1debee8d33644412cbbf7c408ad1a93a4e6e64b` | `100644` | PR-O/O2 | I02 |
| `infra/modules/ops_automation/main.tf.json` | `30f6c049221fbd2cd8b612476318a8acca02b19d` | `100644` | PR-O/O4 | I03 |
| `infra/modules/splunk_platform_config/main.tf` | `ab12a9cacc3208a9e73b34cb84cc28d231047951` | `100644` | — | R01 |
| `infra/modules/splunk_platform_config/outputs.tf` | `ecc227a78e64e8f1224185d79b95b1249e29c9c8` | `100644` | — | R01 |
| `infra/modules/splunk_platform_config/variables.tf` | `c312d2b7b77df40cfa67e26987c22847042bd527` | `100644` | — | R01 |
| `infra/modules/ssm_operations/main.tf.json` | `9c41b560256e69b60bc2aa74eafccc068de9eac5` | `100644` | PR-O/O5 | I03 |
| `infra/modules/sumologic_config/main.tf` | `077f239341b6f3697c1a4fc6e52dc547d0cddfe7` | `100644` | — | R02 |
| `infra/modules/sumologic_config/outputs.tf` | `c52495cab9536850bf4658bb8622ec2e53cd22d1` | `100644` | — | R02 |
| `infra/modules/sumologic_config/variables.tf` | `983d36a9382203fe877fa3907b0ca84a80678611` | `100644` | — | R02 |
| `infra/modules/synthetics_canary/main.tf.json` | `6660d9f4e3ccaeef4f9ec8bb4afa42b33f808ec1` | `100644` | PR-O/O2 | I03 |
| `infra/services/dev/ca-central-1/access/service-identities.tf` | `f74634282417c528eae7a3e65cd280e983e13aa2` | `100644` | PR-S/S2 | I03 |
| `infra/services/dev/ca-central-1/access/service-permissions.tf` | `11741c3121e8bdfb2e771a3b0f6bdcf27ffbe7d5` | `100644` | PR-S/S2 | I03 |
| `infra/services/dev/ca-central-1/artifactory/main.tf` | `d31d85de05e61ae17f27ae9d9ff0e68493ced86a` | `100644` | — | I06 |
| `infra/services/dev/ca-central-1/external-services/main.tf` | `fa17ec541eac579a0a6d845013f29a29929b8cdf` | `100644` | — | I07/R01/R02/R03 |
| `infra/services/dev/ca-central-1/kms/main.tf.json` | `f1615fb77e5109df1425b6b22c9f6c277953283f` | `100644` | PR-S/S1 | I03 |
| `infra/services/dev/ca-central-1/observability/main.tf.json` | `769af06143dd56bdfadcd1b8d0ec0b3c874335fe` | `100644` | PR-O/O1 | I01/I02 |
| `infra/services/dev/ca-central-1/observability/preimpl-event-integration.tf` | `b73cdd17dc3f481483fe1b3014c81fd4da4d3e46` | `100644` | PR-O/O1 | I02/I03/I04 |
| `infra/services/dev/ca-central-1/observability/preimpl-observability.tf` | `210b5c460f8b372de5d13e8ed4822b0d7e380743` | `100644` | PR-O/O1 | I03 |
| `infra/services/dev/ca-central-1/observability/technology-selection-input.tf` | `127ecfd5faed3343ba28eac0d5f0aa39ce3df2a0` | `100644` | PR-O/O1 | I01/I02 |
| `infra/services/dev/ca-central-1/ops-automation/main.tf.json` | `c20f59a0b0122388b70dd1eb8b7a21c8f4a72732` | `100644` | PR-O/O4 | I01/I02 |
| `infra/services/dev/ca-central-1/ops-automation/operations-boundary.tf` | `8ddede52983a1c233ede02f21ab8c872bac4756b` | `100644` | PR-O/O4 | I02/I03 |
| `infra/services/dev/ca-central-1/ops-automation/technology-selection-input.tf` | `4253c3514a71a5b2950d620e2f53d6dd2774c9d3` | `100644` | PR-O/O4 | I01 |
| `infra/services/dev/ca-central-1/registry/delivery.tf` | `09673992fb4568c500ab5452d19b8f454a8c5d15` | `100644` | PR-A/A6 | I06 |
| `infra/stacks/observability/main.tf.json` | `5e180b3bd409c38caa7a6f8ad6b04759ef2b7670` | `100644` | PR-O/O1 | I02/I03 |
| `infra/stacks/ops-automation/main.tf.json` | `87122b4d6a78f63cfb0f14584583c2938430b3e1` | `100644` | PR-O/O4 | I02/I03 |
| `ops/lambdas/event_forwarder/forwarder.py` | `1bc3796447ded7f282a62fe787ebbcaccba16435` | `100644` | PR-O/O4 | I04 |
| `scripts/ci/draft_interface_binding.py` | `3e6136e8c7f364ee79079263feca990fd9b3efb2` | `100644` | CI-INT | I01/I02/I03/I06/I07 |
| `scripts/local-workflow/handoff.py` | `f46ac53b017afff4a2d010d437c7dc0c434f89b4` | `100644` | GUARD-01 | I05 |
| `scripts/platform-bootstrap/render_workloads.py` | `1576da12497a30ff36a94f3532c4aec3d3345ebe` | `100644` | PR-C/C3 | I06 |

### 4.1 Explicit read-only references

The following I08 references remain read-only. The table is not the limit of permissible read-only source inspection. All paths not in §4 are read-only; in particular historical tests/fixtures, provider/lock files, root catalog, ownership, active workflows, B11A credential resolver, `.github/workflows`, B12 instructions and all documents are excluded. Never modify a source path to force a passing count or create an unsupported path.

| Read-only reference path | Base blob |
|---|---|
| `cicd/github-actions/scripts/build-image.sh` | `28920b41b11c647dbd00b26cafafa1721b060ea0` |
| `cicd/github-actions/scripts/oidc.sh` | `06d585016716deb83f34e949a4763613c2f87a3b` |
| `infra/modules/delivery_pipeline/outputs.tf` | `ed3e8c56a9640d65de930c4edb23c7e59f0ce166` |
| `infra/modules/jfrog_platform_oidc/outputs.tf` | `27ce6601ce4b5c90b7acbc4de2fdd67fb4792c41` |
| `infra/modules/log_stream_forwarder/main.tf` | `2a8f9d4727165657b1f06afe38f6d44121986293` |
| `infra/modules/opensearch_serverless_collection/main.tf` | `5afc08f1caa2190f5c0c47c2641b1616ae0690bc` |
| `infra/services/dev/ca-central-1/network-protection/network-firewall-rule-group.tf` | `8a81feec58f1ab33984d0f6a1a6348076d7d7718` |
| `infra/services/dev/ca-central-1/observability/preimpl-log-analytics.tf` | `6a48a0b0a47c10ea0fed0108f80bbcdd56028a87` |
| `infra/services/dev/ca-central-1/platform/outputs.tf` | `7e49c04cf05bc0334eb1a1cd1bf1230b1b398325` |
| `infra/services/dev/ca-central-1/registry/outputs.tf` | `e9573000969e91008c507a08725aa4fa3ebc505c` |
| `infra/services/dev/ca-central-1/serverless-api/outputs.tf` | `dac6f65bcf8cfc0027f782eaa2bbfcbe9b52202d` |
| `infra/stacks/serverless-api/outputs.tf` | `4cde2095223820428c07cbccfab9de9f7c3f95a2` |
| `scripts/local-workflow/preflight.py` | `26575f77b29fb49f62b9d285d7ca3931fad9eba6` |
| `scripts/local-workflow/run.py` | `c1a67780ab315f12fb8088d14e14e0aa59486a4f` |

Additional conditional scope is limited as follows: Elastic I07 main/variables/outputs files may implement only exact E113/Fleet identity, mapping comparison transport, typed candidate rule enablement guard (remain disabled) and actual rule output projection if necessary; do not change package 2.10.1, Fleet parser or ingestion topology merely to accommodate a guessed mapping. The release-lock candidate is limited to existing operation/observation handoff wiring, no activation. Native main/variables/outputs may only implement the existing selected native route with version-specific supported contract and necessary typed owner/metadata/guard; no provider upgrades, arbitrary endpoint, generic fallback or new component. Any unsupported native API requiring a new writer/adapter/path remains open with exact request and evidence. No invented schema or placeholder success.

## 5. Exhaustive work inventory, ordering and source acceptance

Use the following work units, each with a concrete source acceptance condition. First enumerate every row, including subrequirements in the appendices, with actual affected path(s), dependency set, required public/independent evidence, and intended coherent implementation unit. This is a working ledger in the response/working reasoning, **not** a new repository file. Include the entire inventory even if one unit is blocked. Verify actual source state by reading. If an item already satisfies the required contract, record `ALREADY_SATISFIED` and exact source evidence; do not rewrite it. A group with inseparable schema/producer/consumer changes must be completed coherently or remain uncommitted. Source implementation may include independent building blocks behind existing closed activation guards; record them accurately as progress, not full gate closure.

| Work unit | Required source and ordering | Source acceptance (not executed tests) |
|---|---|---|
| I01-A | Current profile/graph/version Catalog and compiler; Appendix A, B | Closed v2 profile plus independent raw/canonical inventory, 5 extra edges, exact predicates/descriptors/source rows and consistent O1/O2 duplicate E065; preserve v1 history. No partially migrated catalog. Proposed full counts 26 roots/140 edges/71 predicates/55 descriptors/53 ordinary payload schemas/113 source rows; retain 135/66/50/48/108 if migration is held. These are design counts, never fabricated actual measurements. |
| I01-B | All existing profile, storage, security, delivery, egress, dependency, bundle, release caller branches; A/B | Exact version dispatch, bound profile bytes/approval/evidence and selection digest; new required fields only where applicable, no v1 bypass of notification paths, no weakening of unrelated lanes. |
| I02-A | Telemetry actual output/projection/signal configuration and current E065/E067/E136–140; A/B/C | Actual platform/serverless log owner union, exact registered cloudwatch.composite.primary metric/composite/suppressor binding, E066 retained; never synthesize ARN or accept null/fixture as actual. Dedicated alarm topic iff SNS route; distinct ops fault sink. Keep action/activation guards. |
| I02-B | Flat dependency/companion/readback join with I01 and I03 | Current E065 and Helix graph contracts, exact independently anchored generation, selected prerequisite set, same-edge repeat identity and other-edge reference separation. Same root phase order does not establish whole-root apply; retain Q3. No recursive binder/second orchestrator or expanded global size limits. |
| I03-A | Resource inventory, six-domain key policy, actual selected resources; C/F | Exact inventory derivation by actual configuration and selected lanes, raw/canonical identities and per-purpose evidence, not caller claims. Core purposes plus additional selected resources covered or affected lane explicitly blocked. Existing 13 unrelated OPEN consumers remain unchanged; never treat 14-purpose core as proof of full coverage. Existing CMK/fixture/default/replacement boundaries maintained. |
| I03-B | Existing Ops Eventing/Archive, state machine, tables, optional pipes/schedules; A/C/F | Supported configured CMK where required, actual per-resource association, no false proof from bus or topic key, exact KMS policy and grant authority. Preserve E066 workflow/map-to-array and table schema, disabled pipe/schedule/maintenance, no automatic replacement. Disputed/unsupported crypto contract blocks its selected dependent lane only. |
| I03-C | Access purpose ops_helix_bus_forward, exact transport/adapter queue policy and failure separation; B/C/D | Existing single role/policy owner, exact approved boundary/trust, target PutEvents only; existing queues, two disabled rules, separate transport/processing DLQs, no feedback loop. E138/E139 actual resources, mapping disabled, explicit second secret metadata and minimal permissions. |
| I03-D | E140 and other selected O-23 per-purpose routes; A/B/C/D/G | Separate Helix from E118 PagerDuty, same selected scope, exact route/readback, no direct NAT bypass. Keep VPC vs service-managed route distinction, no fabricated tenant/namespace or generic route proof. Preserve E114–E117 and B11A credential lane semantics. |
| I04-A | Forwarder transport and normalization; A/D/E | Helix direct EventBridge source separated from generic/SNS/PagerDuty; exact expected origin, queue/alarm/account/region/state and UTC, strict JSON, no proxy/redirect, TLS and response bounds, separate exact mutation/read credentials, no ambient fallback. Generic and PagerDuty existing compatible contracts preserved; safe dedupe/retry/unknown-result semantics applied where supported. |
| I04-B | Helix durable lifecycle, independent readback, effective Security Binding; A/C/D/E | Existing table PK/SK, no TTL on watermark, strong read and conditional PutItem, no blind retry, unique accepted ID, generation-specific correlation, read-only JWT/tenant proof, close actual reconciled ID, three state continuity incl INSUFFICIENT_DATA watermark-only. Require baseline and missing/different transition reconciliation, no fabricated event/tenant/role. Separate runtime route authorization from configuration mutation approval. |
| I05-A | Shared private claim primitive and typed hosts; A/D/E | Existing single durable journal and global ap-/op- namespace, existing Handoff public API unchanged; exact one operation/purpose subject and independent fresh raw record, TTL 1–900, one-shot durable consumption, pre-dispatch recheck. No generic executor/callback self-authority or second journal. If actual trusted capability contract unavailable, preserve fail-closed and implement only coherent independent parts. |
| I05-B | SonarQube, AppDynamics, Sumo complementary and Datadog subscriber stage integration; D/E/G | Exact admitted action table; current owner and independent postcondition, no NOOP consume or retry unknown, sanitized bounded transport. Sonar shared gate protected; AppD token/limit recheck and OTIS cutoff / OTIG no fallback; Sumo paused complementary only/disjoint E112; Datadog one stage context and separate stage/credential binding, exact subscriber/notification readback. No real calls. |
| I06-A | Pre-build identity and exact ECR/JFrog Publisher evidence; A/D/E | Build compares E104 and E093 iff JFrog; no E135/future image/cluster requirement. Existing publisher role and exact repo scope, GitHub issuer/aud/sub/approved workflow/environment, independent effective permissions; ECR mirror unchanged, JFrog group repo-wide scope not per-app fabricated. No permission increase beyond specific approved contracts. |
| I06-B | Post-artifact and bootstrap comparator and actual callers; A/D/E/G | v4 selected-purpose Security Runtime compare uses exact same raw dependency bundle, independent verifier/identity/observation; v2/v3 historical compare remains valid but not bypass. E135 only post-artifact JFrog, E056 retained; per-operation closure incl render, release-record/rollback/Flux/Argo/APM, credentials and namespaces. Flux tenancy independent bootstrap with no app digest. Promotion target/source separate, STG/PROD remains blocked. |
| I06-C | Inactive image/release-lock candidate workflow, CodeBuild, promotion/release_lock and renderer integration | Use existing guard and actual validated observation inputs; no future output dependency or arbitrary manifest/path/token. No generated assets, new workflow activation, new registry/OIDC writer, or IAM widening. Preserve B11A private pull, credential separation, Kustomize=false. |
| I07-A | Elastic existing E113/Fleet and detection comparator; A/D/G | Fixed package 2.10.1; independently scoped actual management-source, dataset/namespace, pipeline/account/region, owner/role/subscriber/readback. Root usage 6003/3001/3002 excluding ConsoleLogin; tamper and KMS 6003 only; exact installed field mapping incl recipient/management evidence, no actor-as-recipient substitution. Existing Logs/Security/AI independence; exact query/metadata, disabled rules or existing effective M2a guard. Do not claim proof from KQL text. |
| I08 | Source integration/scope/remaining acceptance | Actual coherent implemented units, exact changed existing path count, owner count and unresolved inventory. No claims of full closure with missing source; no Batch12 transition. |
| R01 | Splunk Cloud Federated Analytics + Enterprise Security; G | Exact supported edition, native Lake connector create/read/owner contract, native ES detection and mapping with reviewed pinned mechanism. Existing log HEC/index separate. No raw saved-search relabel or new connector provisioner without authority. |
| R02 | Sumo hosted Security Lake source + native CSE; G | Exact supported dedicated source config/ownership/readback, native CSE mapping, disabled candidate rule state; complementary raw source remains separate and independently disjoint. No generic C2C schema assumption, plaintext secret/state, or guessed placement. |
| R03 | Datadog native S3 Security Lake inbound mapping and SIEM rules; G | Exact approved normalized dataset/fields and native rule syntax/readback for pinned provider; existing subscriber stages remain separate, no Elastic SQS/E113 substitute, no APM agent/relay in SIEM-only. No outbound-pipeline mapping substitute. |

Cross-cutting retained obligations: all 15 historic B11B finding IDs T01–T03, V01–V06, A01–A03, C01–C03 from Appendix G §2 must map to at least one ledger unit. No omitted selected route: Datadog Agent and OTLP relay, Dynatrace, New Relic Kubernetes and AWS Metric Stream separately, Splunk Observability vs ES/HEC, AppDynamics OTIS/OTIG, Elastic log/security/AI, Sumo native/complementary, SolarWinds, PagerDuty, Helix, JFrog app/pull/CodeBuild. For each preserve existing valid behavior or implement exact admitted proof and identify specific unsupported source. A new route/selector/domain must not be introduced just to bypass an open contract. Required outcome is not “all source remains BLOCKED”; support positive compare paths when the independent typed proof is supplied, while runtime activation stays closed. A specific unresolved external contract may remain fail-closed, accurately reported.

## 6. Continue-on-local-blocker algorithm (mandatory)

Do NOT merely return a plan. Begin actual source implementation after preflight. Do NOT terminate the whole run on a local technical issue. Do NOT claim success based on only the six prior changes, a document update, placeholder validator or a permanently refusing stub.

1. Build complete finite unit ledger from §5 and appendices. Resolve dependencies and group all cross-file schema/producer/consumer changes into coherent atomic units; subunits are allowed if genuinely independent and preserve compatibility/guards. Separate mandatory requirements from incidental optional improvements. No unrelated cleanup.
2. For each Internal unit in dependency order, read the actual current source and relevant exact reference. If already satisfied, record the location and reason. Otherwise implement the entire coherent supported unit within §4, using existing names/owners/architecture. Ordinary coding choices do not require a new user decision. If an independent missing input is a future runtime value, implement strict acquisition/comparison/refusal contract without acquiring the value now. Source design gaps are not runtime values.
3. For a local blocker, record the exact failing invariant, source path/function, authoritative basis, missing contract/authority, affected unit(s), and the minimum new evidence or scope needed. Do not introduce incomplete references, incompatible catalog or resource schemas, guessed permissions or fake READY. Preserve existing fail-closed behavior. Leave the blocked unit unchanged or retain only a separately coherent independently useful source improvement; explicitly record progress and unresolved requirement. Do not erase unrelated changes. Continue all other eligible units. Do not exit simply because one gate is open.
4. After the Internal pass, assess all three Native-Residual units, including independent supported source/guard improvements and the approved native ingestion contract. Perform all eligible independent work; retain original Internal-before-Native dependencies. Unsupported connector or mapping contract is a local `SOURCE_GAP`/`EXTERNAL_CONTRACT_REQUIRED`, not permission to substitute raw CloudTrail or leave the requirement unexamined. Continue the other native units. Do not claim native completion because a rule type exists.
5. Revisit all previously blocked/dependent units when another unit supplies its prerequisite. Repeat a bounded worklist pass until no unit changes from blocked to eligible and every admitted eligible unit is implemented or already satisfied. No fixed arbitrary pass count that leaves work unfinished; no endless attempts at the same unchanged blocker. No additional generic design artifacts. A genuinely new public contract may resolve a blocker if it is obtained through permitted read-only evidence, is version-specific and fits §4; otherwise record it once.
6. Before staging, perform **source reasoning and minimal Git scope inspection only** (no test, source execution, validation, syntax check or linter). Account for every original requirement and each subunit. Require zero `ELIGIBLE_NOT_ATTEMPTED` units. If a unit is still eligible, implement it and repeat. For every unfinished unit identify one actual blocker (or a specific dependency on a blocked unit) with evidence and why no further authorized work can proceed. An inability to implement one unit is not a whole-run stop unless it violates the hard global conditions below. Partial improvements must be coherent, preserve existing behavior and all closed guards; no broken imports, incomplete cross-file references, widened permissions or non-atomic migration group. If a coherent staging set cannot be produced, report that actual hard stop rather than commit inconsistent source.

Status vocabulary for each unit: `IMPLEMENTED_SOURCE` (complete required source contract, no execution/verification claim); `ALREADY_SATISFIED`; `PARTIAL_COHERENT` (implemented independent subset, list exact residual); `BLOCKED_SOURCE_GAP`; `BLOCKED_EXTERNAL_CONTRACT`; `BLOCKED_OWNER_DECISION`; `NOT_AUTHORIZED`; `DEPENDENCY_BLOCKED` (explicit prerequisite); `RUNTIME_NOT_VERIFIED` is a separate runtime-evidence status, not a way to hide a missing source requirement. `ELIGIBLE_NOT_ATTEMPTED` may appear only during work, never in a normal exhaustion report. An actual platform/resource limit or global safety stop may interrupt the run; then list incomplete inventory, do not mislabel exhaustion. If no safe change is possible, do not create an empty commit; provide a full exhaustion/blocker report. No artificial 11B-3 merely to defer an eligible unit.

**Global immediate stops:** unexpected HEAD/tree/branch/origin/ownership/AGENTS/worktree state; actual repository-wide authorization or guard refusal; scope violation or unrelated changes in staging; unsafe inability to isolate a coherent change set; active trigger/PR/protection conflict; inability to satisfy preflight; failed normal commit or push; any request to violate Phase 02. These are not local design blockers and cannot be circumvented. Preserve current actual state and report it. If a per-file restriction is known before editing, isolate it under `NOT_AUTHORIZED`; do not try to bypass. Do not issue a new approval, modify protection, force push, reset, or silently discard source to recover. Never continue with another branch/remote after failed push.

## 7. Important specific known open contracts (do not fake closure)

These are evidence-limited issues carried into implementation, not blanket reasons to skip their entire gate:

- I03: CloudWatch -> SNS and EventBridge -> SQS/DLQ restrictive KMS request condition proof; Pipes contradictory encryption-context spelling; AMP crypto `aws:aps:arn` documentary spelling resolved, but full grant/provisioning authority not established; DynamoDB actual table-specific grant constraints and separate provisioner/consumer; other selected CMK consumers require typed proof. Existing strict shared-key contract remains; no unconditional principal, context fallback or broad grant. Treat bus encryption of AWS service events accurately (AWS-owned); no claim that configured bus CMK encrypts every AWS-origin event. Do not weaken existing mandatory acceptance.
- I04: actual tenant/role visibility, initial alarm baseline, delivery completeness and effective route/credential ownership. Three-state continuity improves deterministic source handling, but a missing event or unknown vendor mutation remains reconciliation-required. No automatic TTL reclaim, replay, old incident adoption or simulated readback. Implement exact read-only protocol if supported without real credentials; missing actual values alone need not block such source.
- I05: authenticated independent per-client reader and exclusive writer/lease mechanism, approved role/credential path and exact Datadog effective notification settings beyond endpoint. A local flock/typed callback/hash-shaped field cannot prove remote exclusivity. Keep existing refusing paths closed when authority is absent. No generic host or new signing service. Do not substitute a manually accepted assertion or actual live acquisition in this phase.
- I06: independently trusted runner/verifier and current policy/repo/cluster/credential evidence path. Do not inject a READY result or a digest-only placeholder. Existing supported comparison/caller source can proceed without actual artifact or deployment credentials. No live sign, build, token, external API, state or CI operation.
- I07: installed Elastic package field mapping semantics for recipient account and Management events, complete independent sample/tenant evidence. Keep query candidate and no activation; reject actor-account fallback. Do not treat public mapping text as actual tenant evidence. Any source contract requiring new unapproved data path is a real blocker.
- R01–R03: native Splunk FA+ES writable supported connector/edition/schema, Sumo hosted Security Lake source + CSE normalization, Datadog actual inbound Lake normalized fields and native rule readback. Preserve unresolved source gaps, not generic raw/log substitutions or manual-only scope reduction. Use verified supported public version contract if newly obtainable; if absent, no guessed API, unsupported attribute or new writer. Record exact missing artifact and accountable owner. Native source completion remains mandatory for whole Batch 11B closure.

## 8. Normal commit, push and termination

After the exhaustion criterion and all global safety gates are satisfied, stage only the actual coherent modified paths from §4, explicitly and individually (`git add -- <exact-path>`; no `git add .` or `git add -A`). Require nonzero existing modified paths only, all mode 100644; no new/deleted/renamed/mode-changed/unrelated path, no changed read-only path; actual total must be <=64 and existing PR limit <=300 files (no PR creation). Use only minimal staged name/status/path/mode inspection; no `git diff --check`, code execution or validation. A coherent partial push is authorized under the changed sequencing, but cannot imply whole-batch closure. Do not commit just to create a checkpoint before the finite worklist is exhausted. One commit/push maximum. Use exact temporary identity:

```sh
GIT_AUTHOR_NAME="Takayuki Ishida" GIT_COMMITTER_NAME="Takayuki Ishida" GIT_AUTHOR_EMAIL="353623640+takayuki-ishida-engineer@users.noreply.github.com" GIT_COMMITTER_EMAIL="353623640+takayuki-ishida-engineer@users.noreply.github.com" git commit -m "Implement Batch 11B-2 remaining source contracts"
git push origin refs/heads/claude/preimpl-option-c-20261211:refs/heads/claude/preimpl-option-c-20261211
```

No persistent git config. A normal successful push ends this invocation immediately; report the known commit SHA and actual push result, close limited rights, no post-push query or subsequent work. If commit/push fails, report actual state and error without bypass; no further mutation to repair. If no changes remain safe, report no commit/push with exact disposition. Do not start 11B-3 or B12 in this invocation.

Expected unchanged active workflow blobs inherited from verified current tree (no changes/trigger):

- `.github/workflows/aws-emulator-contracts.yml` `3581fa19f29f3b53465f99fd27e1d5bed4759803`
- `.github/workflows/aws-emulator-rehearsal.yml` `c9f800326a0ca3a093e0deb8067fc986cc1aa613`
- `.github/workflows/aws-emulator-verification.yml` `dc2c95a5405e1962897d8127270f28cfddc36ae8`
- `.github/workflows/integration-full-ci.yml` `0ad43e569a4266a1b2929d65e997a138529546ac`
- `.github/workflows/integration-premerge.yml` `3fbdcb00c7854d3607018efe7745af510d4696cb`
- `.github/workflows/pr-safety-ci.yml` `71677711b8a381a36f3dd028344d664d0e5775c0`
- `.github/workflows/terraform-offline-ci.yml` `a004af98fa07362c4fa8d89e5cebb15ef0b50df0`

## 9. Mandatory final report and completion rule

Return one concise but complete report in the following order, using actual source/commit results, not a proposed future plan:

1. Invocation outcome: `PUSHED_COMPLETE_SOURCE`, `PUSHED_PARTIAL_SOURCE_EXHAUSTED`, `NO_CHANGES_EXHAUSTED`, or `HARD_STOP_INCOMPLETE`. Record preflight identity (HEAD/tree/branch), exact commit SHA/author/committer when created, push result, whether limited rights closed. No post-push verification.
2. Work-unit ledger covering all §5 rows, all original T/V/A/C findings and each native lane, including coherent subunits. For each: exact source files/functions, disposition, completed changes, remaining requirement, dependency, concrete evidence or reason; use status vocabulary §6. Include explicit `eligible unattempted count: 0` only if true; explain the final worklist pass and why no blocked unit can now become eligible. If hard stopped, report not-exhausted units. A partially complete gate is not marked closed.
3. Actual changed file inventory with exact paths, mode, writer owner/FU and scope rationale. Existing modified count, actual protected/writer-rule count (separate ordinary integration, CI-INT and GUARD-01), no-match count, additions/deletions/renames/mode changes. Record actual catalog migration status/counts as known from source edits, clearly label any counts not independently verified (no execution). Do not assert expected counts as tested.
4. Explicit preservation of B11A and B11B-1, Phase 02 restrictions, M2a/Q3/guard/verification restrictions, DEV, six KMS domains, existing roles/resource identities and no unauthorized activation. State prohibited operations not performed only if true. No test/CI/validation success assertion.
5. Whole Batch 11B status: `SOURCE_COMPLETE` only when all original I01–I08 and R01–R03 source acceptance requirements are fully implemented/already satisfied, exact scope and normal push complete, limited authorization closed, and no required source/authority contract is omitted. Actual live data/provisioning/verification may remain separately deferred ONLY when full source acquisition/validation/guard contracts are implemented. Otherwise `SOURCE_INCOMPLETE` with every residual item, minimum evidence/action, accountable owner, exact dependency and path, and what would require 11B-3. Do not label a persistent refusal or unsupported vendor contract complete. No B12 until independently reviewed whole-batch source completion under retained criteria. B12 test source and later verification remain separately authorized, not performed here.

## 10. Technical appendix use and precedence

This file embeds the applicable existing technical design sections to make a single Codex handoff. The appendices are evidence/implementation contracts, not separate instructions or permission grants. Their historic baseline hashes refer to pre-11B-1 and must never replace §2. Their historic NO-GO, separate-push prohibition, design-only labels and sequencing/next-step statements are superseded only for the bounded implementation attempt defined here. Existing source-level blockers and acceptance remain binding; no fabricated completion. They are reproduced from the named original records with headings retained for cross-reference; do not edit the records in the repository or create duplicates. Primary current choices: Appendix B overrides R6's older notation; C supersedes earlier resource/readback details and fixes rule names `-rule-helix-forward` / `-rule-helix-dispatch`; D supersedes older two-state Helix filters and lifecycle refinements; F supersedes only the AMP context spelling and clarifies DynamoDB grant semantics. E supplies earlier detailed supported API/authority contracts where not superseded. G preserves original complete remaining requirement/native/O-23 scope and acceptance. Do not use a historical narrower subset or counts to reject current design. If a material conflict not resolved by these precedence rules prevents safe implementation, classify only the affected unit and continue; do not make up an API or weaken a requirement. Read only the relevant appendix for the current unit, not multiple superseded drafts. Use actual current source to resolve mechanical naming and compatibility details. No repetition of prior generic research.


---

# Appendix A — Integrated detailed design (R6)

Source: `Portfolio_Codex_Preimplementation_Confirmed_Fixes_Batch11B_20261214_Internal_Consolidated_Closure_Register_R6.md` | Original SHA-256 `f7eb07bfb659caa024358e3813aaa83cce46ac9fce17c16998ad803297d26874`. Selected technical sections retained; §10 controls.

## 2. Controlling decisions and conflict resolution

| Subject | Final direction for the remaining detailed source work |
|---|---|
| D1 | Existing table; conditional claims; immutable delivery identity distinct from lifecycle generation; no unknown-result resend. |
| D2/D2-A | Dedicated observability SNS uses existing ops CMK when selected; no change to six domains or DEV AWS-managed default. E065 current `telemetry-ref-v2` version 2 and historical `telemetry-ref` version 1 stay distinct. E067 remains `signal-ref` v1. |
| D3/D3-A/D3-B | API-key POST/PATCH plus separate read-only JWT identity; existing Ops bus, Adapter and table; E140 separate from E118. Real tenant values and rights remain external prerequisites. |
| D4 | Elastic fixed Package 2.10.1 remains Internal; Splunk ES / Sumo native / Datadog native mapping remain Native-Residual. Existing complementary Sumo and Datadog subscriber API work remains Internal. |
| D5 | One shared durable claim primitive; distinct typed per-mutation authority; no generic executor or claim reuse across purposes. |
| D6 | Static v2, pre-build security proof, post-artifact v4, independent bootstrap proof; no future E135 in build/tenancy, no new activation route. |

Resolve the following apparent conflicts before implementation: (1) E065 v1 remains historical and is not a current fallback; no new same-ID duplicate descriptor. (2) Phase DAG non-cyclic does not prove root execution: ops → observability → ops must be staged in separately authorized Q3, fresh state generation after each change. (3) `key_consumers` OPEN is not overwritten by the bounded notification resource matrix; missing actual selected purpose is BLOCKED. (4) Candidate current counts 26 roots/140 edges/71 predicates/55 interfaces/53 payload schemas/113 source rows are conditional arithmetic, not measured completed catalog. (5) Delta 06 names five edges but its key-profile schema and all selected key-purpose inventory are still incomplete. (6) E056 proves locked platform repositories only; E135 is post-artifact JFrog evidence, not a pre-build dependency. (7) Full promotion remains blocked outside DEV; fixing target_ref does not enable STG/PROD. (8) No vendor API success or offline comparison is execution authorization.


### 7.1 I01 — current catalog generation and selected edge dispatch

Keep 26 roots and all existing phase labels. Preserve all historical evidence and existing historical schemas; never select a historical contract as a fallback for a current edge. The following exact design deltas give 140 current edges, 71 predicates, 55 interface descriptors, 53 ordinary payload schemas and 113 source-register rows (arithmetic on the fixed baseline, not measured post-implementation inventory). Existing E065 is replaced in the *current* graph, not added as a parallel edge. All other existing edge rows remain unchanged. Current E065 retains unconditional `required_when:null` and V-01; E067 retains `ops_observability` and B-05,V-01; E066 is unchanged.

| Current edge | ID/version | Producer | Consumer | Predicate | Ordered gates |
|---|---|---|---|---|---|
| E065 | telemetry-ref-v2/2 | observability:base | observability:signals | null | V-01 |
| E136 | telemetry-log-source-ref/1 | platform:base | observability:base | platform_observability_logs | V-01 |
| E137 | telemetry-log-source-ref/1 | serverless-api:base | observability:base | serverless_observability_logs | V-01 |
| E138 | operations-helix-transport-ref/1 | ops-automation:base | observability:base | helix_operations_transport | B-05,V-01 |
| E139 | helix-queue-ref/1 | observability:base | ops-automation:dispatch | helix_adapter_dispatch | B-05,V-01 |
| E140 | helix-egress-allowlist-ref/1 | network-protection:firewall | observability:base | helix_o23_route | V-01,B-05,B-04,B-09 |

All new rows preserve deploy/BLOCK/VERIFIED_FOR_EXECUTION_CLASS/SAME_PROJECT_ENV_PARTITION_ACCOUNT_REGION/CONSUMER_INACTIVE_AND_RETENTION_SATISFIED_BEFORE_PRODUCER_RETIRE and ordered rc01 gate spellings. All new comparison outputs are comparison_only, not extra HANDOFF_PATHS. E035 and E036 retain their existing named input projections and ownership (operations_key_ref, operations_identity_ref); do not strip their writer paths as part of notification comparison changes.

Predicate catalog expressions for E136 and E137 are `all:[sel:producer,sel:observability]` with empty predicate gate list (edge V-01 retained). For E138/E139 use `all:[sel:observability,sel:ops-automation]`, gates B-05; E140 `all:[sel:network-protection,sel:observability,eq:[flag:security.network_firewall,true]]`, gates B-05,B-04,B-09. These are fixed catalog expressions, not a substitute for selector checks. In `_dispositions`, evaluate grammar first, then override **only these three exact Helix predicates** from the independently bound `selection.optional.bmc_helix`: false -> FALSE; true -> TRUE only when required roots/phases, firewall, EventBridge route and CMK plan are present, else BLOCKED. Missing active producer is never converted to FALSE. Consumer not in selected phases retains INACTIVE_CONSUMER; if Helix is selected, a separate profile constraint requires all expected phases and rejects an omitted destination even if individual edges are inactive. For E136/E137, a selected producer without required phase yields BLOCKED_MISSING_PRODUCER; no eligible producer for E065 is BLOCKED. For current notification-bearing profile, reject absent/unsupported schema or conflicting route/CMK plan. Other selector and predicate semantics unchanged.

Current profile v2 remains the closed v1 selection schema plus required notification_key_plan, schema_version=2, subject kind selection-profile-offline-v2; retain prior profile fields/28 flags/8 capability groups and legacy routes. Version dispatch must use exact integer and exact schema. Historical v1 cannot satisfy the new E065 or Helix/key-consumer path. Non-notification v1 comparisons remain supported only for unaffected contracts under current anchored catalogs; do not reinterpret older catalog evidence as current. Preserve the separate historical INT00 projection (fixed historical artifacts), not rewrite prior test fingerprints. Current `_anchored`, `_dispositions`, `_source_inventory`, edge-id validator (line 248), all exact source-register assertions, E065 current row and all dependent source family dispatch must use the exact current inventory. Reject duplicate descriptor/edge IDs before converting list to dict. Keep 135 requested-phase safety bound; it is not the edge count. No root_catalog change. Current-generation source tests and historical projection integration remain subject to the authorized later verification-source phase; no current test compatibility assertion.

New concrete issue: `_source_inventory` currently assumes one descriptor `producer_output` equals each row's top-level selector. E136 uses `platform`, E137 uses `telemetry_log_groups_candidate`; a shared descriptor cannot truthfully name both under that assertion. Define the new shared descriptor with an exact `producer_outputs` map `{E136:"platform",E137:"telemetry_log_groups_candidate"}` in lieu of `producer_output`, require the exact two-edge set and both exact row selectors, and keep all other existing one-output assertions. Do not weaken global descriptor checking or add a second interface merely for producer name. E065 current descriptor version 2 and new IDs are validated explicitly, not forced through the legacy version=1 assertion. Use the existing exact closed payload validators and independent evidence/approval classes from the corresponding storage/source contracts; preserve E065's historical requirement semantics for historical descriptor, no carryover of historical approvals.

New concrete file finding: `infra/catalog/alerts.d/O2.json` blob `f0e669b1b42ae95999943d22df72af2efff2b1be` is DRAFT_UNREGISTERED and repeats E065/E067, just like O1. Update only E065 interface ID in both current O1 and O2 fragments; leave E067 and O4 unchanged. Keep authorizes_execution=false, empty notification_targets and blocked activation unless the exact final reviewed source contract requires an additional candidate fragment. Historic artifacts untouched. Ownership and exact final combined path list must include O2 if written; no wildcard write permission. This is a newly identified additional candidate, not final authorization.

### 7.2 I02 — closed telemetry/transport source projections and flat companion membership

Use the selectors/payloads fixed in Delta 02/05/06: E136 `platform.log_group_arn` -> one actual canonical bare Logs ARN; E137 `telemetry_log_groups_candidate.log_group_arns` -> exact sorted two actual Lambda/API ARN values; E065 `telemetry_reference_candidate.telemetry_ref` -> closed keys log_group_arns, notification_routes, alarm_topic_arn. Normalize a provider policy-suffix `:*` only at the named Log Group ARN projection boundary after validating exact Logs ARN grammar; preserve actual evidence bytes and reject any other wildcard/path change. E065 exact sorted union of the selected E136/E137 owner payloads (no arbitrary additional group), nonempty; nullable topic iff SNS route absent; routes exactly profile plan; actual dedicated SNS ARN and ops key independently compared if selected. Preserve no-notification route and M2a null-gating. E067 `signal_reference_candidate.signal_ref` exact existing signal-ref schema, actual alarm resource output only, never from alarm name or a fixture; `signal_ids` nonempty exact registered selection and actual metric/composite relation. The registered alarm/signal catalog and mapping of each approved signal ID to the actual resource remains to be finalized; do not invent IDs or treat the single composite output as complete alarm coverage. E066 existing `operations_reference_candidate.operations_ref` normalized state-machine map->list and exact four-table reference retained.

E138 output selector `operations_helix_transport_candidate.transport_ref`, keys event_bus_arn,transport_dlq_arn,failure_topic_arn,ops_key_arn. Existing actual event_resources_candidate contains bus, archive, queue, topic and key (topic-derived); require separately acquired per-resource key associations, not assume one topic key proves them all. E139 `helix_queue_reference_candidate.queue_ref`, events_queue_arn,processing_dlq_arn,queue_kms_key_arn,function_arn,dedupe_table_arn; add actual existing queue KMS and table ARN outputs, not string-derived names. E140 payload is exact closed copy of egress-allowlist-ref v1 under the distinct Helix ID, existing firewall output read-only, independent route subject; compare complete topology and exact Helix FQDN against both mutation and readback endpoints. E118 remains independent PagerDuty and its approval cannot satisfy E140.

Flat companion design: derive active IDs from the validated current profile, not supplied IDs. For E065 require all selected E136/E137 and E033 if SNS selected; E138 requires E035 for its actual key/transport; E140 requires exact protected route and verified selection; E067 non-Helix requires E065,E066 and the dependencies of E065. For the selected Helix final dispatch comparison E067/E139, take the exact active notification group from E033,E034,E035,E036,E065,E066,E067,E136,E137,E138,E139,E140, excluding only legitimate non-selected log owners (at least one required); require access_root for both relevant roles, customer_managed, firewall, and all remaining group members active. E067/E139 may share the same comparison group without a new graph edge or a requirement to mutate in reverse order. All input documents for a requested comparison must share the current independently anchored producer generation per root. No initial staged apply is enabled by this final-group proof. `E033/E035` active per-resource evidence belongs to key proof; do not make them depend on future dispatch. Use E100 profile anchor for obs edges (E033/E034/E065/E136/E137/E138/E140), E101 for ops edges (E035/E036/E066/E067/E139) **within this notification comparison only**; do not widen legacy anchor semantics elsewhere. All share identical approved profile digest, selection generation and context, distinct edge evidence and approval refs. Reuse exact same raw edge observations across root sections only when existing repeated-edge rules and generation equality permit.

The existing `_dependent_source_edge` limits cross-root prerequisites to 8 and 4 MB, while `_bundle_phases` only admits direct companion members. The bounded final group contains up to 12 members; the ops-side root may need 7 distinct obs-side prerequisite observations and the obs-side root up to 5 ops-side observations (assuming full selected base/signals/dispatch closure). Do not expand global limits automatically. Derive flat complete companion sets for this named group from the verified profile; require local members in requested phases and one cross-root raw observation per required foreign edge, no nested prerequisite recursion or extras. Enforce existing 8 cross-root/4MB limits (if exceeded, BLOCKED, not truncated); require actual computed membership at final source freeze. Current `_bind_bundle` checks exact union of prerequisites and does not permit duplicates within a root section: choose the lexicographically first active dependent edge that declares each required cross-root member as the sole carrier, then associate it through the computed group, never attach to an unrelated edge. Extend `_source_consistency` with exact union, ops bus equality E138/E066, queue/table/role/key and failure-route separation, protected subnet/host consistency, selected signal allowlist, and E033/E035 same six-domain identity. This is an explicit design for the grouping, not evidence that the existing Binder implements it; exact fixture/caller integration remains open.

For v2 key inventory acquisition, the existing profile approval already binds raw profile and catalog anchors but does not possess the actual independent inventory bytes. Require a typed v2-only `notification_inventory_bytes` + separately anchored raw SHA-256 and its exact OFFLINE evidence subject; bind its raw/canonical digest into the current profile subject and `notification_key_plan` root inventory digests. Do not accept a caller-computed hash or success Boolean as independent observation. The same raw observation must be passed through `_source_profile`, Handoff and Release profile readers, without changing legacy v1 field sets. The closed inventory must derive selected known purposes from effective source configuration and owner readback, explicitly distinguish absent from unavailable, include root/scope/current source commit/tree and exact selected configuration projection, and reject any unknown selected purpose. The complete per-module configuration projection and all caller plumbing are still open. This explicit blocker avoids treating a profile supplied list as proof of the entire root's encryption coverage.

### 7.3 I03 — archive contract closed at design level; key/transport remaining

New fixed provider evidence: `hashicorp/terraform-provider-aws` tag `v6.72.0`, `internal/service/events/archive.go` blob `18f90dd89f8432b288409f08e5ce3d376c0fec08`, lines 65,111–112,150,161–186 confirm `kms_key_identifier` schema/create/read/update. See https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/events/archive.go . AWS https://docs.aws.amazon.com/eventbridge/latest/userguide/encryption-archives.html and https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-archive-event.html document separate archive encryption using source bus ARN context and recommend CMK for archive when source bus uses CMK. R5 B301/B303/B310–312 express supported per-resource CMK candidates and no runtime assertion; they do not specifically mandate archive encryption. Under delegated detailed design, include existing prepared Ops Archive in the CMK eventing lane (13th registered purpose `ops.event-archive`), not a new resource or default mode change. Existing unselected/fixture configuration unchanged.

Exact candidate edit in existing `infra/modules/eventing/main.tf.json` blob `c026fa1111642cd2534205e1944b99f2e4fc2f5b`: add `kms_key_identifier` to `resource.aws_cloudwatch_event_archive.this` with expression `${var.prepared_configuration == null ? null : each.value.key_arn}`. Extend `output.event_resources_candidate` actual prepared projection with `archive_key_arn=aws_cloudwatch_event_archive.this["candidate"].kms_key_identifier`. Keep name, event source, retention, pattern, resource address and M2a guard unchanged. Preserve current null/fixture route and no migration of existing AWS-owned historical ciphertext. No provider upgrade. Independent DescribeArchive current metadata must establish actual archive ARN, source bus ARN, configured key identity, and applicable state; match same-scope actual bus and `key-ref.keys.ops.key_arn`, not only the SNS-derived `key_arn`. Compare effective policy and permissions via existing independent key readback subject; absence or mismatched key is BLOCKED. New archive policy in sole KMS writer uses `events.amazonaws.com`, GenerateDataKey/Decrypt/ReEncrypt* conditioned on exact `kms:EncryptionContext:aws:events:event-bus:arn` for approved Ops bus intent, with DescribeKey separately (no nonexistent encryption context condition). Merge into existing ops key policy without duplicate statements, no key recreation or second policy writer. Real effective permission/association and past events remain unverified; this source contract does not authorize real re-encryption or migration.

Transport: preserve single existing Access role writer, propose exact `ops_helix_bus_forward` purpose with service trust `events.amazonaws.com`, reviewed fixed default bus forwarding Rule ARN and SourceAccount, exact PutEvents on Ops bus, bound permissions boundary. Do not make the Ops→Obs→Ops Phase graph a whole-root Apply cycle; actual staged execution is separately approved Q3. Queue policy for Adapter ingress grants exact rule SourceArn only, keep existing SNS permissions only when selected, no empty grant. Transport DLQ resource policy allows only reviewed EventBridge delivery rules, Adapter processing DLQ only existing redrive, fault topic never included in alarm allowlist. Existing role and key permissions plus actual independent transport readbacks must prove no competing consumer or feedback loop. Actual rule/target resources, KMS policy input schema/composition, IAM permission case and `_sec_service` purpose-specific readback, all optional log/APM/SSM/key consumer projections still need exact source specification; the 13-purpose notification matrix is not complete root coverage. Retain 15 historical OPEN entries, do not rewrite count to 13 (different concepts), no blanket TRUE or fake READY. The source implementation must not claim selected CMK-root readiness if any effective selected resource is unregistered or lacks a verified independent key/permission association.


### 8.1 I02 — resolve the actual signal ownership gap, not merely an output name

Fixed evidence: `infra/modules/observability_alarms/main.tf.json` `dce7ee6516ed660c1dcab46c6f3b1b5d5fd4`, current `infra/stacks/observability/main.tf.json` `5e180b3bd409c38caa7a6f8ad6b04759ef2b7670`, current obs root `769af06143dd56bdfadcd1b8d0ec0b3c874335fe`. Current module has exactly one `aws_cloudwatch_metric_alarm.this["candidate"]` and one `aws_cloudwatch_composite_alarm.this["candidate"]`, both conditional on `local.fixture_configuration`. That local admits only the offline zero-account fixture. Existing root and stack configuration remain null-gated. Consequently a nonzero-account operational signal cannot be produced by adding a composite ARN output alone. The locked output edit is necessary but not sufficient. R5 `Relationship_Matrix_Option_A.csv` B194/B195/B198 describe conditional composite-alarm SNS, EventBridge and metric evaluation; they do not specify any named metric, threshold, suppressor or signal identifier. O1/O2/O4 alert fragments are draft edge inventories, not actual signal registries. No approved concrete metric or additional signal catalogue was found in these inspected sources; do not invent monitoring coverage.

Delegated design registration: use the one new stable semantic identifier `cloudwatch.composite.primary` for the existing single metric/composite pair. This is a proposed **current-generation** design ID, not a historical ID and not an asserted deployed alarm. Place a closed `signal_contracts_v1` current registry in `infra/catalog/interfaces/contracts.json` containing exactly this entry: owner `observability`, phase `observability:signals`, FU `O2`, kind `cloudwatch-composite`, `metric_resource_address=module.composition.module.observability_alarms.aws_cloudwatch_metric_alarm.this["candidate"]`, `composite_resource_address=module.composition.module.observability_alarms.aws_cloudwatch_composite_alarm.this["candidate"]`, R5 references `["B194","B195","B198"]`. Preserve E067 `signal-ref` v1 and the historical descriptors. This registry is new design metadata, not a new interface/payload count. No change to O4; O1/O2 E065 current row correction only as R2. Do not register adapter error alarms, metric children, arbitrary external alarms, suppressors or unverified alarms as dispatchable signals. If more signals are actually required by controlling acceptance, this one-ID design is not sufficient and must be extended explicitly, never silently narrowed to one for acceptance.

Prepared candidate path (design specification, not activation): add separate root input `observability_signal_design`, default null and mandatory M2a null validation, closed object with exactly `name`, `namespace`, `metric_name`, `dimensions` (map string), `threshold` (finite number), `suppressor_arn` (same-account, same-region actual alarm ARN). Exact matching Terraform stack/module `prepared_configuration` for this alarm only adds `action_arns` (sorted list of exact approved topic ARN, empty if SNS absent). Do not change the historical `configuration` shape or fixture predicate. Root computes prepared `action_arns` from independently bound E065 topic and notification routes, not caller action destinations. Root variable `observability_signal_design` cannot contain arbitrary action ARN or enable flags. Require existing configuration null, DEV ca-central-1 nonzero account, exact reviewed signal design, bounded strings/dimensions, name same scoped project/environment prefix, no conflicting names, finite threshold, actual child/suppressor distinct from composite, and exactly one registered semantic ID. Maintain metric comparison `GreaterThanThreshold`, statistic `Sum`, period 60, evaluation_periods 3, treat_missing_data `missing`, composite ALARM(child ARN), suppressor wait/extension 60. These are existing evaluation semantics, not a newly chosen business metric. If the approved metric needs different evaluation semantics, BLOCK rather than silently change them. Preserve existing `for_each` address: selected configuration is prepared when non-null, otherwise fixed fixture; never admit simultaneous inputs. Prepared config null validation at root, stack and module stays closed. Keep metric and composite `actions_enabled=false`. In prepared route, set composite `alarm_actions` and `ok_actions` to exact SNS list (or empty), `insufficient_data_actions=[]`; retain existing fixture behavior. The root must not accept or publish any real configuration in Phase 02. Actual source output wrapper `signal_reference_candidate` has exactly `schema_version=1,status=BLOCKED,activation_permitted=false,scope,signal_ref`; `signal_ref` null when prepared branch absent or actual ARN pair absent, otherwise `composite_alarm_arns=[actual composite ARN]`, `signal_ids=["cloudwatch.composite.primary"]`. Source must use actual module outputs, never derived ARN as evidence. Add separate nonsecret `signal_configuration_candidate` projection of actual child/composite ARNs, actual rule/config, suppression and action destination metadata from the resource attributes. The current stack's candidate_resources can forward outputs but must not mark fixture as actual prepared output. No fixture or zero account can satisfy operational proof.

E067 source_readback.details current exact fields (in addition to existing outer source readback identity): `signal_id`, `metric_alarm`, `composite_alarm`, `suppressor_alarm`, `configuration_sha256`, `notification_routes`, `expected_sns_topic_arn`. `metric_alarm` contains exact `arn,name,namespace,metric_name,dimensions,threshold,period,evaluation_periods,comparison_operator,statistic,treat_missing_data,actions_enabled`; `composite_alarm` exact `arn,name,alarm_rule,actions_enabled,alarm_actions,ok_actions,insufficient_data_actions,actions_suppressor,actions_suppressor_wait_period,actions_suppressor_extension_period`; `suppressor_alarm` exact `arn,name,owner_receipt_sha256`. The source readback must be independent of the output: normalized DescribeAlarms metadata, one actual composite and corresponding child, exact ARN and scope match, approved design digest and actual predicate/evaluation values, action lists, 60/60 suppression, actual suppressor exists and is different from both. Rule parse must accept only one ALARM reference to exact child ARN, no boolean expressions, no name-only fallback. Bind raw evidence under existing E067 dependent-source subject and consumer-input exact comparison. For source-only closed draft, both action booleans false; no `READY_OFFLINE` if no actual current independent readback. No claim that runtime action configuration is enabled or delivery proven.

### 8.2 Native EventBridge signal boundary and transport rule design

AWS official https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/cloudwatch-and-eventbridge.html (composite state change example) confirms exact `source=aws.cloudwatch`, `detail-type=CloudWatch Alarm State Change`, account, region, resource ARN list, `detail.alarmName`, `detail.state.value`, `detail.state.timestamp`, `detail.previousState`, and suppression metadata `actionsSuppressedBy`, `actionsSuppressedReason`, optional `muteDetail`. https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/Acting_Alarm_Changes.html and https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/alarm-actions.html distinguish state-change event delivery from alarm actions. Do not rely on `actions_enabled=false` to prevent downstream EventBridge delivery. Two distinct explicit DISABLED rules in existing Ops Automation root: `"${project}-${environment}-rule-helix-forward"` on default bus and `"${project}-${environment}-rule-helix-dispatch"` on actual existing custom bus. Default bus is not created. Custom bus is not created again. Pattern for both exactly `{source:["aws.cloudwatch"],"detail-type":["CloudWatch Alarm State Change"],account:[scope.account_id],region:[scope.region],resources:sorted_exact_E067_composite_arns,detail:{state:{value:["ALARM","OK"]}}}`. No wildcard, generic Alertmanager source, failure-topic alarm, metric child, configuration change, INSUFFICIENT_DATA-as-recovery, schedule or archive replay. Receiver must independently validate the envelope and allowlist, require exact single approved alarm ARN and matching alarmName, timestamps from state not delivery, reject replay or unknown shape without attempting a mutation; derive lifecycle identity per prior D3-B. Rule match alone is not receiver authorization. Both targets use original event body, not input transformer or caller payload. Default rule target existing E138 bus, exact Access-owned forwarding role. Dispatch target actual E139 queue, no reused forwarding role for SQS. Existing transport DLQ for both targets, distinct from adapter processing DLQ; exact rule-scoped `sqs:SendMessage` resource grants and independently compared KMS authorization. No new queue. Source candidate retry defaults for classic rule targets: 86400 seconds maximum event age and 185 retries, explicitly preserve AWS classic default behavior (do not confuse retries of delivery to AWS target with retries of vendor mutation). Verify fixed provider field schema and final policy conditions before allowlisting. Source-only rule state disabled; adapter event source mapping stays disabled for the Helix prepared lane (existing mapping behavior must be reconciled; no activation by adding a config). Reject actual enabled route as a closed-draft claim. Separate vendor activation remains Q3. Official DLQ sources https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-rule-dlq.html and https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-rule-retry-policy.html.

Suppression is a genuine semantic distinction: SNS action suppression/mute is not proof of EventBridge suppression. Select state-change audit/event route rather than falsely reproducing SNS notification timing. In this design, native Helix event processing records ALARM/OK transitions including suppression/mute metadata as nonsecret event context; suppression must not be treated as an OK transition or a synthetic fresh ALARM. It does not assert Helix notification suppression parity. If controlling acceptance demands suppression/mute parity for vendor incident creation, there is a remaining contract for ALARM that persists after suppression ends (do not silently drop it or add polling infrastructure). Keep the already-approved lifecycle gate; no new live action authorized. This delegated distinction is explicit, not a claim of prior user approval of suppression semantics.

### 8.3 I01 — exact current profile inventory transport and caller boundary

R2 inventory fields need a consistent version discriminator across every caller, not a broad optional-key exception. Define v1 field set unchanged. V2 profile observation exact v1 fields plus `notification_inventory_bytes` (raw strict UTF-8 JSON <= 4,000,000 bytes) and `notification_inventory_raw_sha256` (independently anchored exact 64 lowercase hex). V2 profile subject adds `notification_inventory_raw_sha256`, `notification_inventory_sha256` (canonical digest of parsed inventory) to existing v1 subject field set, kind `selection-profile-offline-v2`; v1 rejects both new fields. No v2 downgrade if either field missing. Require digest equality against a distinct `VERIFIED` `OFFLINE` record in `profile_evidence_refs` with exactly this complete v2 profile subject and raw inventory SHA, independent from profile byte evidence, source envelope approvals/evidence and other operation/edge refs. Use existing authority context/canonical hash mechanism. Profile approval binds both digests; not a new authority or mutable self-attestation. Do not claim an evidence record can be produced by the comparator. `notification_key_plan.key_consumers[root].source_inventory_sha256` = canonical digest of independently observed `inventory.roots[root]`. Raw evidence bytes remain authoritative. V2 `notification_routes` exact approved plan; no caller flag override. `_profile_shape` must validate exact schema before dispatch, and maintain exact legacy count constraints. Fail closed unknown version/missing v2 inventory/mismatched refs/clock. Total existing bundle byte limit remains 64 MiB, per-prerequisite 4 MB, cross-root 8; no cap expansion. For present nonsecret metadata, no raw secret, tfvars, token, connection URL credentials, IAM private key or raw state publication.

Closed inventory contract: `schema_version` integer 1, `scope`, `selection_payload_sha256`, `consumer_commit`, `consumer_tree`, `notification_routes` identical to profile, `roots` exact selected affected roots (not all 26). Each root entry exact `root_id,source_commit,source_tree,configuration_projection,configuration_projection_sha256,resource_purposes,producer_state_identity`. `source_commit/tree` must match reviewed generation/state registry (not the consumer Git identity unless independently equal); `configuration_projection_sha256` hashes exact closed projection; `resource_purposes` sorted unique derived independently from below. Do not accept only a caller-selected list. `producer_state_identity` matches the authenticated context for actual owner, no synthetic nonzero state. The independent reader must supply *effective intended configuration* and *actual current resource readback* separately: null-gated checked-in defaults alone are not proof of an unselected operational configuration. Required plan fields explicitly null or typed metadata; missing field is UNKNOWN, never absence. If no authenticated effective configuration or actual source generation exists, comparator stays blocked. Selected AWS-managed lane still needs explicit plan and nonsecret inventory for v2 when current telemetry selected, even though `key_consumers` map is empty. Avoid treating no CMK as evidence of no selected resources.

Caller impact verified from fixed binder `3e6136e8c7f364ee79079263feca990fd9b3efb2`: `_PROFILE_INPUTS` (1503), `_storage_profile` (~1621), `_security_profile_input` (~1759), `_delivery_*` (~2206), `_egress_vault_*` (~2633), `_source_profile` (3185), `_dependent_source_edge` (3450+), `_bind_bundle.profile_input` (3778), `bind_security_runtime` (4371) and `bind_selection_profile` (1412). All exact field checks must use one shared internal version-aware field-set validator, including strict bytes/hash types and present fields; no widening of arbitrary kwargs. Every path forwards v2 raw bytes/anchor unchanged, including nested audit/storage/profile observations; old v1 shape remains exact for unaffected contracts. `_bind_bundle` reserves the inventory reference under same immutable profile identity only, includes raw inventory hash in per-edge raw observation identity and repeated-profile proof; different inventories under same profile ID/digest prohibited. `_source_profile` returns actual validated profile result and raw profile, no second selector. Handoff fixed source `f46ac53b017afff4a2d010d437c7dc0c434f89b4` passes raw bundle and is not a separate direct profile field decoder; no unnecessary new reader. Recheck any exact Handoff plan fields only if impacted. Release `cicd/promotion/selection_contract.py` `890754e86b661093623049ec160d51b50ddef42e` `_PROFILE_FIELDS`, `_profile_refs`, `_compare` call at 546 must discriminate v1/v2 and propagate these same raw fields, never construct from profile hashes. Do not widen generic observation field grammar for build/security extras; coordinate with I06 distinct exact field sets. Historic v1 profile subject remains unchanged. Current Profile return retains existing blocker semantics and supplies `notification_inventory_sha256` only for v2. Reserve and validate complete reference coverage before deriving predicates. This fixes the transport/field-set design, not all source projections or evidence acquisition.

### 8.4 I03 — independently derived effective resource inventory, coverage limit and concrete inputs

Inspected actual selected-root sources: `infra/modules/amp_workspace/main.tf.json` `72336d8af0c7765e4e17cb4e377329e2e92fcf18`; `infra/modules/log_detection/main.tf.json` `e70acd0574bae776c742a77aae0b95e90f1479fe`; `infra/modules/synthetics_canary/main.tf.json` `6660d9f4e3ccaeef4f9ec8bb4afa42b33f808ec1`; `infra/modules/ops_automation/main.tf.json` `30f6c049221fbd2cd8b612476318a8acca02b19d`; `infra/modules/ssm_operations/main.tf.json` `9c41b560256e69b60bc2aa74eafccc068de9eac5`; `infra/modules/dynamodb_table/main.tf.json` `00b2c56fe36e070edd71432e74c2bec5ea2485cd`; obs preimpl units `210b5c460f8b372de5d13e8ed4822b0d7e380743`, adapter root `b73cdd17dc3f481483fe1b3014c81fd4da4d3e46`, log-analytics root `6a48a0b0a47c10ea0fed0108f80bbcdd56028a87`, ops boundary `8ddede52983a1c233ede02f21ab8c872bac4756b`, SSM runbooks `9082fac50281f0e9f274bf218d0207e7e3483c98`. Actual ops table resource addresses `aws_dynamodb_table.ops["ops-findings"|"ops-operations"|"ops-analysis"|"ops-idempotency"]`; actual tables use CMK when configured. Existing Ops events prepared block requires ops key; AWS-managed selected existing Ops events/tables cannot be marked supported by bypassing validation. Source inventory needs to cover these additional lanes even when Helix is off.

Derivation table: the independent effective-config reader supplies exact nonsecret purpose-specific projections of the following actual config paths, not `selected:true` supplied by the caller. Null/empty map distinction must preserve current `for_each` semantics. Existing 13 registered notification purposes remain unchanged. For unsupported selected encryption-bearing resources outside that matrix, preserve BLOCKED; this is a bounded current contract, not entire-root coverage. The table identifies actual input boundaries and ownership, not yet a complete JSON schema for every optional lane.

| Root / effective configuration path | Derive selection / actual key boundary | Current contract status |
|---|---|---|
| obs dedicated SNS plan | routes includes sns -> obs.alarm-topic; actual topic CMK ops | registered |
| obs event_integration_adapter["helix"] | selected Helix, actual delivery_mode bmc_helix_v2, exact queue/table/log ARN and associations -> four Helix resource purposes | registered |
| obs event_integration_adapter other keys | enumerate actual map keys, explicit mode; queue/table/log/secret key association | not covered by Helix proof; unknown selected purpose BLOCKED |
| obs configuration.amp_workspace | actual non-null workspace config, `kms_key_arn` -> Prometheus workspace | missing full typed key/permission contract; not blanket ops |
| obs configuration.log_detection | actual non-null detector config, `kms_key_id` | missing full typed key/permission contract |
| obs configuration.synthetics_canary | actual non-null canary; S3 artifact owner/encryption independently verified, existing no explicit encryption_config | missing contract, not assumed no key |
| obs observability_signal_design / configuration.observability_alarms | approved single metric/composite; no direct CMK argument; actual SNS conditional key proof separate | signal design above; fixture cannot prove real alarm |
| obs cloudwatch_observability_addon | EKS addon actual config/owner and possible created log/telemetry resources | do not grant obs ownership of platform log group; selected unresolved downstream key inventory BLOCKED |
| obs amp_ingest_identity / amp_query_identity | IAM and existing workspace reference, not new workspace key writer | verify referenced workspace/identity; no new CMK purpose from role alone |
| obs managed_grafana | actual workspace config (module ownership), encryption capabilities must be proven | missing selected-resource contract |
| obs log_stream_forwarder map | actual purposes/destination, backup bucket key, stream and logging config, owner E115 | existing typed delivery proof not blanket root completeness; selected additional key purposes BLOCKED until exact projection |
| obs log_analytics_collection | actual private OpenSearch collection `kms_key_arn` | missing exact domain/permission readback; retain existing selection semantics |
| ops operations_design.events | actual non-null prepared events -> bus, archive, transport DLQ, notification topic, four ops purposes; pipe if configured | registered four, independently check any optional pipe encryption/role rather than assert unconfigured |
| ops operations_design.tables | non-null prepared tables -> four ops.table.* purposes, actual table SSE/key | registered |
| ops operations_design.policy_store | actual AppConfig application, environment, configuration profile; no content written | metadata only in current module; external content encryption not proven, no fabricated KMS association |
| ops operations_design.readback_workflow | actual state machine configuration; existing resource has no explicit encryption_configuration | missing exact customer-managed capability/contract; do not count as covered by ops table/bus proof |
| ops operations_design.maintenance / developer_schedule | actual maintenance window/scheduler schedule; scheduler queue/DLQ referenced separately | missing direct/indirect encryption contract; no ownership takeover |
| ops ssm_runbooks | actual selected automation documents, referenced roles/keys/targets | missing exact selected purpose/owner readback; keep BLOCKED if needed |

Key distinction: current E066 requires an actual bus, actual workflow and all four actual tables, so a Helix profile with only registered 13 purposes is insufficient for full I01–I03 closure if selected workflow requires unimplemented key coverage. Do not 'solve' by omitting E066 or turning off the selected workflow. Need exact Step Functions encryption configuration and independent policy readback plus other selected lanes. No revision to 15 historical OPEN entries or DEV default. In `notification_inventory` compare exact expected selected branch list against source configuration and owner actual resources; unexpected resource, unknown optional lane, missing required role, proof from fixture, or not observed = BLOCKED, not NOT_SELECTED. Explicitly document non-key-bearing metadata based on actual resource capability before concluding completeness. Do not treat absent explicit key field as proof of AWS-managed-only supported behavior. This is the remaining concrete inventory gap, not an external credential/tenant blocker.

Concrete adapter input/ownership changes: extend `event_integration_adapter` root map and module variables with `source_event_rule_arns` set(string), default empty; SNS `source_topic_arns` stays exact same-scope set, size 0..5 only when a nonempty approved event-rule set is present; non-Helix unchanged and SNS-only. For Helix native route require purpose `helix`, delivery mode `bmc_helix_v2`, exactly one reviewed dispatch rule ARN on actual custom bus and no SNS input for that Helix event route (SNS may serve another selected consumer, not a duplicate Helix ingress). Validate exact named same-account/region rule ARN, not arbitrary prefix. Keep SNS subscriptions only for actual nonempty selected SNS list; conditionally omit empty SNS Allow statement; add one exact EventBridge principal `events.amazonaws.com`, `sqs:SendMessage`, events queue resource, `ArnEquals aws:SourceArn` exact dispatch rule ARN, retain deny insecure transport. Preserve existing redrive policy and processing DLQ policy, no EventBridge ingress to processing DLQ. Existing adapter `alarm_topic_arn` exactly independently bound E138 failure topic, not selected SNS ingress. Add actual module outputs `queue_kms_key_arn=aws_sqs_queue.events.kms_master_key_id`, `processing_dlq_kms_key_arn=aws_sqs_queue.dlq.kms_master_key_id`, `dedupe_table_arn=aws_dynamodb_table.dedupe.arn`; existing queue ARN/function ARN outputs unchanged. Root `helix_queue_reference_candidate.queue_ref` selected only if helix mode/selection exact, actual resources non-null, E139 payload as R2. Add actual function log group ARN output only from actual owning module, not name construction; exact upstream output inspection still needed. Existing E138 output from operations-boundary existing event_resources, require `archive_key_arn` per R2. Preserve existing operations intake pipe purpose `operations-intake`, never route Helix through it. Rule/role names are intended exact input identities for no-cycle policies, not substitute for actual provider readback. Actual output/observed policy equality remains separate. Scope and key ARN are required evidence, not generated from guessed account or names. Current KMS root `f1615fb77e5109df1425b6b22c9f6c277953283f` module takes configuration and service_s3_access, no notification input: extend only existing writer to add a closed `notification_key_policy_design` null-gated input, exact reviewed per-service intent, preserve data/logs composition; exact complete statement matrix, effective resource projections and role/security purpose integration remain to be specified. Do not add blanket KMS grants or a second policy writer. No final permission claim.


### 9.1 Fixed-source resource capability inventory

Provider links use `https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/` plus the following relative paths. Provider support was inspected statically, not provider schema CLI, plan, or API execution. Resource modes and proposed associations are separate from proof of effective encryption.

| Purpose / owner | Existing repository evidence (path below `infra/modules/`; base blob) | Pinned provider evidence (relative path; blob) | Current design association and boundary |
|---|---|---|---|
| ops.readback-workflow / Ops | `ops_automation/main.tf.json` `30f6c049221fbd2cd8b612476318a8acca02b19d` | `sfn/state_machine.go` `cc8a987804bc42490a2f3f84a2c3bd2610ddfadd`, lines 75–97,224–225,286–289,502–507 | `encryption_configuration`: ops CMK; E066 required; external role `ops_readback` remains externally owned |
| ops.intake-pipe / Ops | `eventing/main.tf.json` `c026fa1111642cd2534205e1944b99f2e4fc2f5b` | `pipes/pipe.go` `5083c7beac1e0852a28b8fc44616d4084ec62c2c`, lines 82–85,167–169,225,279–281 | `kms_key_identifier`: ops CMK; only existing intake pipe if selected; never Helix transport; STOPPED retained |
| ops.schedule.start, ops.schedule.stop / Ops | `ssm_operations/main.tf.json` `9c41b560256e69b60bc2aa74eafccc068de9eac5` | `scheduler/schedule.go` `7a7fbf81d34fa10c670171d3e47fff85627aa5ad`, lines 104–107,470–472,556,604–606 | `kms_key_arn`: ops CMK for schedule payload only; referenced scheduler queue/DLQ and role independent; DISABLED retained |
| obs.amp-workspace / Observability | `amp_workspace/main.tf.json` `72336d8af0c7765e4e17cb4e377329e2e92fcf18` | `amp/workspace.go` `1b064ce9a07a31042f177436f2f56fea50e6af02`, lines 65–68,111–113,167 | existing `kms_key_arn`: logs; ForceNew; no automatic replacement |
| obs.log-anomaly-detector / Observability | `log_detection/main.tf.json` `e70acd0574bae776c742a77aae0b95e90f1479fe` | `logs/anomaly_detector.go` `030c582ccfd148b3ae2420fab290ea7a47a65e68`, lines 78–81,274 | existing `kms_key_id`: logs; RequiresReplace; detector key is not log group key |
| obs.grafana-workspace / Observability | `managed_grafana/main.tf` `11e52cb1e12473a8905714df4b4bd6f142f3388c`; `variables.tf` `f2e8e182892734adf0667dff959c225e8746c972` | `grafana/workspace.go` `de33b3e96a966be72173f007cbc82111478b33c0`, lines 92–95,217–219,292 | add `kms_key_id`: logs; create-only according to AWS, no in-place conversion even if provider schema does not force replacement |
| obs.canary-environment / Observability | `synthetics_canary/main.tf.json` `6660d9f4e3ccaeef4f9ec8bb4afa42b33f808ec1` | `synthetics/canary.go` `4038cfd830d8dfdf97f2d81c02e38834ed82b2bc`, lines 115–118,345–347,436,490–492 | `kms_key_arn`: logs; pertains to canary environment encryption, not artifacts or arbitrary code objects; independently verify actual canary/Lambda association |
| obs.canary-artifacts / existing bucket owner + canary | same canary blob | same provider blob, lines 56–77,682–688,700–706 | `artifact_config.s3_encryption.encryption_mode=SSE-KMS`, `kms_key_arn` from independently bound existing artifact bucket/prefix policy; no invented bucket or role |
| obs.forwarder-stream / Observability | `log_stream_forwarder/main.tf` `2a8f9d4727165657b1f06afe38f6d44121986293`, lines 185–192, existing IAM at 113–157 | `firehose/delivery_stream.go` `fcbd05694b70565afcb265a4a698d16c899e1abb`, lines 1259–1284 | existing CMK block already present for direct-put stream; keep existing per-purpose key input and log/failure destination contracts, do not add a second block. Provider conflicts with Kinesis/MSK source configs; do not generalize to those lanes |
| obs.log-analytics-collection / Observability | `opensearch_serverless_collection/main.tf` `5afc08f1caa2190f5c0c47c2641b1616ae0690bc`, lines 55–62,114 | `opensearchserverless/security_policy.go` `17e7ab37c1c72a50926f095a09e88f37ecf44b98` | existing encryption security policy `KmsARN` from `var.kms_key_arn`; logs, scoped actual collection, policy and grant readback; no second writer |

Existing Firehose and OpenSearch encryption configuration is NOT a new gap requiring duplicate resources. Scope-specific policy/effective configuration proof remains necessary. The AMP and log detector modules are currently fixture-only, and canary also fixture-only: do not make them operational by merely adding a key input, or use fixture output to satisfy real evidence. Grafana and log analytics keep existing null-gated root inputs. Existing E115 failure delivery proof is reused as a companion where relevant, not an unconditional claim of all Firehose resources. The existing 13 purpose set is a historical R3 bounded subset; additional purposes above are candidates registered by actual selected branch, not a measured final count. Dynamic forwarder purposes are the exact existing map keys, not a wildcard authorization.

### 9.2 E066 required workflow: precise source delta and acceptance

The current `operations_reference_candidate.operations_ref` requires the bus, readback state machine, and all four operations tables. Keep E066 v1 unchanged. In `infra/services/dev/ca-central-1/ops-automation/operations-boundary.tf` (base `8ddede52983a1c233ede02f21ab8c872bac4756b`), add `key_arn=local.operations_key` only to the prepared `readback_workflow` projection; derive it from the E035 actual six-domain key reference, never arbitrary caller key. In `infra/stacks/ops-automation/main.tf.json` (`87122b4d6a78f63cfb0f14584583c2938430b3e1`) and `infra/modules/ops_automation/main.tf.json`, extend only the prepared `readback_workflow` exact object with `key_arn=string`, require scoped same-account/region actual ops CMK and preserve all existing ASL hash, state-type, name, role, policy-store and null validation. The existing state machine resource address `aws_sfn_state_machine.this["candidate"]` receives `encryption_configuration` with `encryption_type="CUSTOMER_MANAGED_KMS_KEY"`, `kms_key_id=each.value.key_arn`, `kms_data_key_reuse_period_seconds=300` (delegated bounded design value). Preserve exact existing ASL and role, do not add Task states or execution functionality. Extend existing `policy_workflow_candidate.readback_workflow` actual projection with `encryption_configuration` read from actual resource attribute, not the input. Existing legacy fixture still admits no readback workflow. The existing workflow role is externally owned; do not create a replacement or edit external permissions, bind actual role and policy proof. The AWS caller must have DescribeKey/GenerateDataKey for create/update, Decrypt for definition-bearing describe, and the execution role needs GenerateDataKey/Decrypt. Scope crypto operations to actual state machine ARN with `kms:EncryptionContext:aws:states:stateMachineArn` and `kms:ViaService=states.ca-central-1.amazonaws.com` for applicable forwarded requests; DescribeKey gets its own applicable statement, no unsupported encryption-context requirement on DescribeKey. Verify effective identity and key policy, not just proposed statements. E066 still compares actual state machine ARN; E035 typed resource record adds this key proof, not a new E066 field. Missing external role permission or real current state => BLOCKED. No permission to mutate that role or run state machine. Provider and API support confirmed; design only.

### 9.3 Conditional operations lanes: no second transport or new owner

For existing intake pipe only, propagate ops key already present on the eventing prepared configuration to the existing `aws_pipes_pipe.operations["candidate"]` `kms_key_identifier`; add actual `pipe.key_arn` in existing event resources candidate when pipe selected, preserving existing pipe source, role and target. Use `ops_event_pipe` externally owned role, independent policy evidence; no Helix rule can use this pipe. For existing schedule start/stop only, pass ops key in `operations_prepared.ssm_operations.developer_schedule`, extend stack/module prepared type and local projection with `key_arn`; existing `aws_scheduler_schedule.dev["start"|"stop"]` gets `kms_key_arn` from that prepared value only. Legacy fixture has no new key and preserves behavior. Extend existing actual SSM candidate with per-schedule encryption key readback; keep start/stop DISABLED and existing approved cron, target, DLQ, group and role. Require exact independently observed scheduler role, source queue/DLQ policy and keys; the Ops root is not owner of those queues. Scheduler creator needs DescribeKey, GenerateDataKey, Decrypt and execution role needs Decrypt; constrain role and observed schedule encryption context (`aws:scheduler:schedule:arn`), not a service-wide grant. No new queue/key/role. Existing E035/E036 and the actual external owner contract must agree. No key assignment to SSM maintenance window/document or AppConfig metadata by conjecture: their actual service-owned metadata and referenced destinations/content require independent owner inventory. If selected content or generated downstream resource encryption cannot be established, keep BLOCKED. A disabled schedule is not evidence its stored payload is encrypted.

AWS Pipes documentation is internally inconsistent: description shows `aws:pipes:arn` while its key policy example shows `aws:pipe:arn`; do not choose one from inference or allow both as a workaround. Exact role-bound conditional policy remains a source blocker for the selected optional pipe until verified using another authoritative source or independently acquired representative encryption-context evidence. Not a blocker for the unselected pipe; never set its status READY on the basis of attribute support. This is explicitly a limitation of this pass.

### 9.4 Deterministic key-policy intent and proof boundary

Only the existing KMS root/module may compose the key policy. Preserve existing `data` service_s3 access and `logs` storage delivery statements and all original statements including denials. A new closed `notification_key_policy_design` is null-gated, not a raw policy JSON argument. In design, exact top fields `schema_version=1,scope,selection_payload_sha256,profile_binding_sha256,inventory_sha256,bindings`; bindings keyed by exact selected purpose, each carries `domain,resource_type,resource_arn,principal_arns,source_owner,configuration_sha256`. These are typed intent identifiers, not actions/conditions supplied by callers. The compiler maps each supported purpose to fixed service-specific templates, restricts principal/resource identity and matches existing domain keys. No generic arbitrary statements, wildcard principal without documented service/account restrictions, or extra `kms:*` grants; KMS policy `Resource:"*"` denotes this key, not a cross-key IAM entitlement. Derive deterministic unique Sids, reject collisions with any existing statement, preserve base policy and append only owned statements for each selected domain; no destructive rewrite, no key creation or additional policy resource. Readback comparison uses canonical parsed JSON and exact per-purpose generated statement digest, not text equality alone; check full resulting policy for extra conflicting permissions and deny weakening. Missing exact supported template or observed identity blocks that purpose and its selected group. Do not publish raw secret, role credential, tokens or state.

For each selected purpose derive a resource proof from actual source owner and independently acquired service metadata. Common exact fields for an encryption-bearing record: `purpose,owner_root,resource_type,resource_arn,configuration_sha256,source_commit,source_tree,state_identity,key_domain,key_arn,observed_key_arn,key_metadata_sha256,key_policy_sha256,identity_policy_sha256,grants_sha256,service_metadata_sha256`. Key fields are nonsecret; `identity_policy_sha256` and `grants_sha256` null only if that service-specific contract requires neither, not if missing observation. Raw metadata/policy/grant bytes are independently acquired bounded strict documents with separate raw digests and existing OFFLINE approval/evidence binding; do not treat record of digest alone as sufficient. Verify exact KMS key ARN, alias from key-ref, account/region, customer-managed symmetric ENCRYPT_DECRYPT, enabled, actual resource association, key policy and actual role/boundary or documented service principal grant. Exact observed source generation and expected config are required. Derive resource set from R3 actual effective input projection, not the caller's list; reject omitted, duplicated, unknown or extra selected resource. Validate policy readback under existing independent authority, not a live call from comparator. For all conditional branches distinguish explicit absent (independently verified), configured, or unknown. Unknown is BLOCKED. Do not pass aggregate proof of an unselected resource as approval of an entire root. This common record is a proposed design schema, not a complete per-service wire schema or verified implementation.

Service-specific acceptance and unresolved conditions:

- Step Functions: actual DescribeStateMachine encryption metadata, exact role ARN, actual definition digest from authorized readback, key policy and role policy as 9.2. KMS policy and identity writer boundaries separate; no external role mutation. This removes the provider-capability uncertainty for E066 but not complete I03.
- Scheduler: actual GetSchedule metadata including exact KmsKeyArn, target, state, schedule ARN, external role proof and queue/DLQ owner proof. Crypto-context exact schedule ARN verified in official example. Do not broaden to all scheduler roles. Creator role readback separate from execution role.
- AMP/Grafana: both use KMS grants. Require actual workspace metadata, grant grantee, operations and constraints independently; provider/API create-only behavior means existing mismatch is refusal, not replacement. For AMP, AWS docs describe `aps.<region>.amazonaws.com` ViaService and CallerAccount, but prose names `aws:amp:arn` while its example uses `aws:aps:arn`; do not invent a stricter context key. Grafana grant operations include service-managed grants; do not grant arbitrary CreateGrant to a workspace or CI role. Need exact supported creation principal and grant scope per existing owner before emitting policy. If Grafana queries CMK-protected AMP, independent access proof of actual Grafana workspace role for AMP key required. Never confuse the Grafana storage key with its query access.
- Log anomaly detector: use actual detector ARN, not log group ARN. AWS documents `logs.<region>.amazonaws.com`, SourceAccount, detector SourceArn and encryption context with detector ARN. Separate DescribeKey and re-encryption operations per documented condition. Exact generated detector identity may be unavailable before creation; if precreation policy requires documented same-account detector pattern rather than exact ARN, preserve least privilege and require explicit scope/actual post-create rebind; no wildcard change authorized as a workaround. Complete creation/observed policy template remains open.
- Synthetics: `kms_key_arn` for environment encryption and `artifact_config.s3_encryption` for result object encryption are distinct. Read actual GetCanary configuration, canary runtime support, actual Lambda environment encryption metadata when applicable, referenced artifact bucket/prefix encryption and key owner receipt plus role permissions; code bucket object/version and encryption separate. No secret environment values in proof. Existing closed fixture is not the real canary. Exact independent artifact owner binding and IAM templates remain open.
- Firehose: existing direct-put `server_side_encryption` and log group/backup S3 key use remain unchanged; inspect actual delivery stream encryption metadata and existing E115 related role/log/bucket policy, exact destination mode and secret metadata. Not supported automatically for Kinesis/MSK variants. OpenSearch Serverless: independently compare actual collection, named encryption policy document, actual selected KMS ARN and grants; no policy/collection replacement or broad encryption policy. Both still need a complete per-purpose readback mapping to the v2 inventory.
- SSM/AppConfig and addon-generated resources: verify actual selected service metadata, referenced content and downstream owner boundaries. No direct CMK attribute was established for the existing SSM maintenance window/document provider resources in this pass; this is not a general assertion that all data is adequately encrypted. No new encryption-bearing service or content storage to be added just to close I03.


### 10.1 I04 — concrete source input, transport and dispatch

Actual forwarder findings: `handler` unwraps arbitrary `Message`, then calls generic `normalize`, which allows caller-supplied normalized records, severity/status fallback and AlarmName fallback; `deliver` currently supports Helix POST for either open or closed events; `_secret_cache` is a single value/expires pair independent of ARN; `_OPENER` is built with `_NoRedirect` only; `_check_bmc_response` discards the ID; `already_sent` is nonconsistent and `record_sent` unconditional. Adapter `module.forwarder` currently provides one `SECRET_ARN`, 30-second Lambda timeout, scoped execution role from `lambda_workload`, and its own inline `aws_iam_role_policy.forwarder` grants GetItem/PutItem and existing SQS/key/ENI permissions. These are material source gaps; do not rely on payload names, AWS event-pattern matching, or warm-process cache to establish identity.

Use separate `helix_readback` optional object on existing adapter destination, forwarded through the root's typed adapter map (no second Lambda). Exact metadata: `secret_arn`, `secret_kms_key_arn` (nullable only with independently established AWS-managed secret encryption), `tenant_id`, `user_id`, `principal_id`, `api_version`, `owner_receipt_sha256`, `visibility_receipt_sha256`. Use only reviewed API-version combination documented in Delta 05; actual tenant compatibility must be reviewed. Existing mutation `secret_arn` must differ. Independently bind both ARN/version references, key ownership, tenant, read-only effective permission, full visibility and no unauthorized writer/merge policy. The metadata is not the authorization itself. Add `HELIX_ROUTE_JSON` env input, absent for other modes, canonical nonsecret object exactly `{schema_version,scope,route_id,queue_arn,dispatch_rule_arn,alarm_arns,origin,readback,baseline_receipt_sha256}`. `schema_version=1`; scope exactly existing five-key DEV scope; route_id=`helix`; sorted exact singleton composite alarm ARN from E067; queue and rule are actual compared identities from E139/E138; `origin` derived from exact validated endpoint, not an alternate user endpoint. Preapproved initial state and legacy ownership receipt is an independent provisioning prerequisite. Bind metadata to current E033–36/E067/E138–140 and actual effective route, IAM and artifact generation via existing security/selection authority. Do not permit the Lambda to treat an arbitrary env object or a receipt digest alone as a grant. No new per-event human approval mechanism; automatic event handling requires separately reviewed Q3 route execution authorization and exclusive ownership, while D5 governs operator configuration mutations. Keep root and module M2a null/disabled guards and Helix event source mapping disabled; no new runtime enable flag. Do not add independent executor, state store, token broker or security principal owner.

Add the exact readback secret permission to the existing adapter-owned `aws_iam_role_policy.forwarder` only for selected Helix mode: `secretsmanager:GetSecretValue` on exact second ARN with AWSCURRENT restriction (also pass `VersionStage='AWSCURRENT'` on the API request). Conditional `kms:Decrypt` on its actual scoped CMK with Secrets Manager ViaService and exact SecretARN encryption context. Existing single mutation-secret permission from `lambda_workload` stays; do not enlarge that generic module's one-secret contract or grant ListSecrets. Add readback key policy only in existing KMS writer under I03 matrix; preserve external secret ownership. Compare actual execution role, policy and effective permissions; no self-issued receipt. Non-Helix module inputs must refuse populated Helix-only metadata. All values are metadata, not key/token contents. No AWS calls here.

Function-level integration in `forwarder.py` (new private names chosen here, no separate Lambda file): `_strict_json(raw, limit)` strict UTF-8, duplicate keys and NaN/Infinity refused, enforce byte cap before decode; `_helix_route(config)` validates exact metadata and requires externally established route provisioning before dispatch, not caller-supplied READY boolean; `_normalize_helix_record(record, route)` parses only raw native EventBridge object; `_get_lifecycle(table,key)`, `_put_lifecycle(table,old,new)`, `_helix_transition(event,route,table,transport,context)`, `_helix_open`, `_helix_close`, `_helix_readback`; `_get_vendor_secret` takes explicit credential purpose and ARN; `_helix_request` dispatches only fixed LOGIN, SEARCH, CREATE, CLOSE methods and paths; `_check_bmc_response` returns validated accepted ID. Existing `handler` branches before `Message` unwrap or `normalize`: when bmc_helix_v2 is selected, require native reviewed route and call private handler; legacy unbound Helix POST path must refuse, no generic fallback. Preserve generic/PagerDuty input/payload semantics and existing tests for them, except D1 approved claim-before-send and transport hardening. No event execution in this phase. Existing `deliver` must not remain an alternate Helix mutation entry bypassing claim/route binding. Injectable transport/clock in later offline tests are not runtime authorization. The actual trusted deployed route/secret policy must be established separately; a Python object/type cannot authenticate the remote producer on its own.

Normalizer: require source SQS record `eventSource='aws:sqs'`, eventSourceARN exact configured queue ARN, awsRegion exact scope, nonempty bounded messageId for partial failure routing; raw body <=262144 UTF-8 bytes (local conservative cap, not AWS maximum); exact supported EventBridge identity fields `version='0'`, `id` valid UUID, `source='aws.cloudwatch'`, `detail-type='CloudWatch Alarm State Change'`, account/region exact, `resources` singleton exact approved CloudWatch alarm ARN, `detail.alarmName` equals actual ARN alarm-name suffix, `detail.state.value` in ALARM/OK, `detail.previousState.value` in ALARM/OK/INSUFFICIENT_DATA. Parse both state timestamps and envelope time as offset-aware RFC3339; accept 0–6 fractional digits, normalize to UTC with six fractional digits without rounding; refuse longer precision or nonmonotonic timestamp. Require previous-state timestamp strictly before new-state timestamp, event time not earlier than state timestamp, no future state relative to trusted clock beyond bounded 60-second skew; preserve exact normalized state identity. Reject replay-name metadata, SNS wrappers, arbitrary normalized events, Alertmanager, unknown states, metric children/failure alarms and out-of-scope account/region. Extra documented descriptive fields (reason, reasonData, configuration, suppression/mute) are not authority, do not forward raw nested data or use as identity. Bound parsed depth and field sizes, reject unsupported security-relevant envelope fields; same event state identity is not made different by delivery ID, reason text or SQS retry. `title` exact registered alarm name, fixed severity major for ALARM, ok for OK; description sanitized/bounded and never logged. Reject same-value transitions for mutation unless they are an exact duplicate of stored source transition. Require strict transition continuity for mutation; missing state transitions are not silently healed. Explicitly: ALARM→INSUFFICIENT_DATA→OK, or OK→INSUFFICIENT_DATA→ALARM, may not match the stored watermark; do not treat INSUFFICIENT_DATA as recovery or invent a generation. This is a conservative safety limitation of the current ALARM/OK route, not a claim of complete incident liveness. Independently reconcile gaps. If R5 requires automatic recovery across intermediate states, I04 remains open for a supported complete transition-ingress design; do not declare full lifecycle coverage on this narrower contract.

Credential: use explicit AWSCURRENT calls, validate returned ARN, VersionId and VersionStages contain AWSCURRENT, reject SecretBinary, enforce exact two-field JSON readback secret per Delta 05 and printable mutation key in existing three-part format. Separate cache by `(purpose,arn)`; no cross-purpose cache sharing. For Helix avoid persistent global JWT, use one invocation-local token obtained with strict login identity check; no refresh token, raw JWT payload authorization claim or fallback; credentials discarded on refusal/expiry. Retain TLS certificate and hostname verification, `_NoRedirect()` instance/class existing behavior and add explicit `urllib.request.ProxyHandler({})`; fixed same-origin HTTPS paths only. Cap login/ingestion/PATCH body at 65536 bytes and msearch at 262144 bytes, refuse truncated/duplicate-key responses. Bound each request by min(configured timeout, available invocation time), reserve time for outcome CAS. If insufficient remaining time before claim/send, return partial failure without vendor mutation. Do not raise the Lambda timeout or queue visibility budget as a silent performance workaround. A post-send timeout is ambiguity, not proof of rejection. Use API Key on CREATE/CLOSE only, Bearer on SEARCH only. Strict response rules and generation search body remain Delta 05 §2; do not reinterpret vendor field/enum variants; actual tenant/API/ownership proof is outstanding. Do not log raw body, token, Authorization header, vendor error text, secret or Event ID unnecessarily; stable sanitized diagnostic categories and existing EMF only.

### 10.2 I04 — record and compare-and-swap contract

Keep Delta 03 key derivation (`helix-lifecycle-v1:` + digest of scoped route/tenant/alarm identity, fixed `status='lifecycle-v1'`), exact record fields, and Delta 05 generation-specific source_identifier. Resolve serializer choice: use explicit DynamoDB NULL for nullable fields; reject absent or additional fields, unknown revision/generation, wrong key, old scope/tenant or malformed state. Existing `generation` is positive integer counter; add `generation_sha256` as a separate required immutable 64-hex generation digest within each open/close cycle (supersedes Delta 03 field set for the new not-yet-deployed schema; do not try to derive it from the later OK timestamp). Use `last_event_id` as original upstream EventBridge UUID, not SQS id. Canonical source transition identity is `(alarm_arn, last_transition_utc,last_transition_state)`; duplicate upstream delivery ID changes do not authorize a new mutation. `claim_id` is a unique lowercase UUID generated once by the winning invocation, nullable when no unresolved claim; `accepted_event_id`, `reconciled_event_id`, `reconciliation_sha256` explicit nullable until required by the state. No `expires_at` on lifecycle, including CLOSED. No migration of old sent rows or adoption by guessed Event ID. Initial missing item alone is insufficient to establish no legacy incident; require independent initial route/ownership baseline before provisioning. Preserve initial absent-OK refusal. All numeric values positive integers, convert DynamoDB Decimal only when exactly integral; bound generation/revision to 2^63-1 and refuse overflow.

`_get_lifecycle`: `get_item(Key=...,ConsistentRead=True)`; reject missing/malformed key/extra attrs where present. `_put_lifecycle`: create with `attribute_not_exists(dedupe_key) AND attribute_not_exists(#sk)` and `#sk=status`; replace whole item with condition `#rev = :rev AND #gen = :gen AND #gh = :gh AND #disp = :disp AND #claim = :claim` where aliases exactly `revision,generation,generation_sha256,disposition,claim_id`, expected values from independently acquired validated preimage (DynamoDB NULL for null claim). Require immutable key/scope/route/tenant/alarm, increment revision by one, generation/digest change only for new OPEN after CLOSED. Conditional failure is not claim success. A write transport error is not success even if subsequently observed record looks similar: refuse any send for ambiguous claim. After unambiguous successful claim, strong read confirms complete matching claim and expected revision before one request. Only that invocation may send. The record is not a time-limited lease; no timeout takeover or automatic cleanup. On response success, compare exact claim again and CAS ACCEPTED. If this fails, preserve unresolved state; do not send again. No unbounded retries. D1 non-Helix lanes retain their established delivery namespace and SENT TTL; IN_FLIGHT/UNKNOWN never TTL. Helix bypasses D1 per-SQS delivery key, because lifecycle control is the claim; do not double-claim under the wrong namespace.

Transition refinements to Delta 03: absent + initial valid ALARM from reviewed baseline can claim generation1; absent OK fails. OPEN_RECONCILED + strictly later OK requires previous ALARM timestamp equal to persisted open transition, unique exact current effective Event ID and reviewed ordinary event class; re-read after any waiting/claim and before PATCH, stop on drift. CLOSED + strictly later ALARM requires previous OK timestamp equal to persisted closed transition, fresh approved route and no unresolved legacy; increment generation and compute generation digest from this ALARM timestamp. Old or conflicting state transition never closes/reopens a newer incident. Exact duplicate in a verified terminal or OPEN_RECONCILED state acknowledges without mutation; stale/out-of-order not demonstrably covered by current generation is partial failure for investigation, not silently marked delivered. Claimed/ambiguous events remain partial failures even for exact duplicates. ACCEPTED permits bounded read-only reconciliation of the same generation; when a unique effective event passes full independent comparison, update by CAS only. CLAIMED after crash/ambiguous request requires independently established quiescence and ownership before reconciliation that advances the state; do not let a second worker steal a claim while the original may still send. Zero hits never authorize a retry. A matching closed hit can establish a terminal readback only for the exact owned CLOSE generation/ID, not arbitrary newer state. Preserve old confirmed vendor ID vs effective ID distinction; no merging/adoption on guessed class/name. At most one mutation attempt per claim and one bounded readback per step; failure after claim leaves unresolved state with SQS partial failure and configured DLQ. No new IAM UpdateItem/DeleteItem, table or queue. No exactly-once guarantee. Runtime liveness for late/missing transitions is still explicitly conditional on external reconciliation; don't suppress faults or claim verified closure from 200 alone.

I04 source candidates remain `forwarder.py`, adapter variables/main/outputs, observability adapter root input, ops dispatch and existing IAM/KMS/selection binder paths in R3/R4. The one added `generation_sha256` is required because a durable record that only stores the most recent OK timestamp cannot recompute the original ALARM generation. It is a preimplementation field addition, not migration. No additional batch/push. Acceptance inventory (future B12 only): native envelope vs wrong SNS/normalized/queue/ARN, replay, missing/invalid timestamp, conflicting previous-state, ALARM/OK and gap, duplicate before/after claim, concurrent claim loss, ambiguous claim, crash after send, accepted/verified distinction, stale recovery, new generation, credential cache separation, read-only token vs mutation credential, proxy/redirect, request budget exhaustion, wrong tenant/ID/multiple hits, missing baseline, disabled route, generic/PagerDuty regressions. No tests run.

### 10.3 I05 — one typed context per operator mutation; exact placement and callable boundary

Use existing `scripts/local-workflow/handoff.py` for shared private journal mechanics. Extract only the durable marker algorithm to module-private `_claim_approved_operation(host, subject)` and shared private `_JournalHost` base containing existing directory/file/approval/check and finish lifecycle. Keep `TrustedHandoffHost` public constructor, `_begin` exact bound-method checks, `_consume_plan` exact plan types/commit/tree, public `consume_authorization` purpose pair, confirmation tuple, marker bytes/schema, lock/flags/fsync/rollback assumptions unchanged. The private common method must check exact approved concrete host type, in-process active canonical subject and one-shot claimed state; do not expose a public generic consume. New `TrustedVendorOperationHost` is a separate concrete host, not subclass of `TrustedHandoffHost`. Explicit fixed purposes only Delta 07 table (six Sonar, four AppDynamics, one Sumo, two DD); no Helix automated event approval consumption via workstation journal. Preserve same AP-/OP- global marker namespace exactly. No new journal, daemon or arbitrary path import. `handoff.py` has Linux-specific fcntl and modifies sys.path to import preflight; preserve this as trusted workstation-only, never import/instantiate in offline CLI planning or Lambda. Inject the exact host from separately reviewed operator process, not through a user-provided file/flag/environment/URL. Pin module loading to repository-reviewed fixed file and reject symlink, path override or different loaded module identity; no broad sys.path search. Actual trusted process isolation/provisioning remains prerequisite, not an assertion made true by Python class membership. Do not weaken current Handoff guard or claim checks.

Proposed public construction API in trusted process only: `TrustedVendorOperationHost(*,purpose,operation_id,scope,read_observation,read_approval,credential_provider,exclusive_writer,directory_fd,directory_path)`. Purpose is a single exact enum; no user-chosen callbacks as CLI inputs; reader/authority channels independently authenticated by provisioning, separate callable identity, credential provider bound to exact reviewed target identity and purpose, exclusive writer actual externally effective lease plus local target lock. Require all nonnull, callable exact reviewed bindings (not booleans or self-issued READY), Linux isolated directory as current Handoff. Constructor alone does not authorize reads or mutations. Define separate fixed per-purpose sealed context types inside vendor host, no generic request executor. Each operation binds fresh raw context bytes and independent digest <=4MB, source commit/tree from actual clean reviewed repository via existing preflight, bound selection/profile/dependency/security observation as applicable and reserved-ref set; clock and lifetime independently reviewed, now <= context retrieval+30m. Typed `read_observation(purpose,target)` returns exact raw bytes and authenticated raw digest, closed normalized target/preimage/owner/desired/action record and actual writer proof; verify against exact purpose-specific comparator, fresh acquisition on every final comparison. `read_approval` existing exact raw+anchor, five-field schema and TTL. `credential_provider` releases only scoped in-memory credential after independent read authorization and existing activation gate; compare actual nonsecret credential identity/version to receipt, never digest secret bytes. `exclusive_writer` must establish actual exclusive ownership for target before read, hold through dispatch and verification, fail on drift/loss; local lock keyed by exact target digest supplements rather than proves tenant-wide ownership. No generic callback taking caller-provided success result. Missing provisioning or a reader that cannot prove effective visibility refuses. Host session starts only after exact client and purpose binding, cannot be reused for another mutation, finishes/cleans resources on all exits. Keep separate per-purpose context methods `verify_readback`, `consume_once`, `before_send`, `after_readback` private to fixed clients (names are source design choices). `consume_once` constructs canonical subject internally from compared observations, not user-provided subject. `before_send` called after rate limit/OAuth refresh immediately before transport; recheck revocation/expiry/actual source and exclusive writer and preimage, set local dispatched flag before initiating request. Never allow repeated dispatch, even when response proves failure; new reviewed attempt requires new operation and approval. No sleep/credential refresh after final authority check. Any consumed-but-unsent attempt remains spent. Do not conflate local replay prevention with remote atomic compare-and-swap.

Exact normalized observation envelope `vendor-operation-observation-v1`: `{schema_version,kind,purpose,scope,consumer_commit,consumer_tree,selection_payload_sha256,profile_binding_sha256,dependency_bundle_sha256,security_observation_sha256,vendor,tenant_id,api_version,origin,target,owner,current,desired,action,authority_identity,evidence_refs,observed_at,valid_until}`; schema_version integer1, kind exact; strict JSON and canonical digests, independent raw anchor; valid current times and <=30m acquisition window; no credential values, raw API response secrets or arbitrary method/path. `owner_identity_sha256=digest(owner)`, `current_readback_sha256=digest(current)`, `desired_sha256=digest(desired)`, `action_sha256=digest(action)`; derive existing exact subject in Delta 07, bind refs to independently verified evidence, sorted unique and disjoint from all selection/profile/dependency/security/other operation refs; require applicable proof digests, null only when closed purpose-specific applicability excludes proof. `owner` requires immutable tenant/parent/resource identity, reviewed complete visibility receipt digest, effective writer inventory/lease proof digest, actual credential principal identity/version metadata. A self-reported digest or boolean is not that proof; compare independent anchored documents, all claims exact. Final normalized `action` fixed method, api_operation, target, nonsecret_parameters; nonsecret body hash where applicable, DD secret reference/version-stage metadata only. Before-send checks current same raw/canonical facts ignoring only documented readback timestamp/clock advancement, not any authorization-relevant field. Approval record expires/revoked -> refuse, no mutation; after consumption require current identical authority. Reconciliation record states NO_CHANGE/ACCEPTED_UNVERIFIED/VERIFIED/RECONCILIATION_REQUIRED, actual verification against independent post-read, no success on malformed response. Existing journal records consumption, not remote outcome; independent reconciliation required for ambiguous outcome. Do not add mutable outcome fields to historic marker schema.

### 10.4 I05 — client-specific comparison and exact call sites

| Client / source boundary | Normalized current, action, postcondition |
|---|---|
| Sonar `plan_calls`, `read_state`, `Client.call` | Keep `sonarqube-state/v1` and existing desired/ownership validators. Complete project search, gate, condition, project assignment and new-code metadata; prove exclusive nonbuilt-in/nondefault gate, actual project ownership and complete visibility. For each selected action derive first pending call from a fresh plan and match exact approved method/path/parameters. Gate create: absent under complete visibility, not bare 404. Condition create/update: metric and immutable ID where present, exact existing op/error; select: owned project and prior gate/default; new-code: prior type/inheritance. Post-read verifies exact changed field/object and no unexpected managed-state drift. `Client.call` requires bound one-shot context on POST, no arbitrary method/path, GET independently authorized. Existing offline plan unaffected; fixed ProxyHandler edit remains. |
| AppDynamics `reconcile`, `Client._send`, `_exchange`, `resource` | Current application ID and account, complete unique ID/name catalogue, actual owned health-rule/policy detail excluding only server id under existing equivalent comparator. Derive first pending mutation only; no iteration over stale pending plan. Create absence and update exact immutable ID/name; payload enabled=false. Maintain token request as separate read/auth capability, TLS/no-proxy, existing rate lock; check mutation authority in `_exchange` after rate limiting and refresh and immediately before transport. Compare accepted ID and fresh complete detail; enabled=false and desired payload must match. |
| Sumo `reconcile`, `Client.request('create')` | Current complete collector and source listing, exact hosted collector ID/name, owned-source absence under complete reviewed visibility. Only paused complementary Polling source with existing desired builder, no update/delete/unpause, no native lake claim. Request remains one attempt, consume/check after throttle and just before POST. Returned accepted ID does not prove all source fields; independent detail read by exact ID and existing managed-field comparator, ignore only reviewed id/url/alive/lastUpdated. No URL disclosure. NO_CHANGE no consume. |
| DD `clients`, `create_subscriber`, `create_notification`, `read_key` | Exact stage context is created once by reviewed host and passed keyword-only to every function, no second trusted_context. Verify actual temporary STS Arn/UserId/account, no endpoint overrides/proxies, region, one SDK attempt, complete subscriber pagination and disjoint sources/owned ID/ARN/role/tags. Subscriber creation: no secrets client; desired/source pairs exact, new ID/ARN/role checked by independent read. Notification: owned READY, absence, exact target-role/PassRole, site endpoint, AWSCURRENT scoped secret; read key only after authorized absence, validate exact secret identity, refresh absence/current identity before claim/consume. Check one-shot authority immediately before SDK call, bind nonsecret endpoint/header-name/role/ref; accepted endpoint alone remains NOTIFICATION_CREATED_UNVERIFIED. Independent notification configuration readback still required. |

DD CLI fixed current lines338–390 discards context returned by `clients`, then calls stage functions that construct context again. Change reviewed programmatic call path to keep exact same context, actual SDK clients and one-stage operation; CLI remains closed, no default context construction or env flag. Sonar/AppD/Sumo existing activation gates remain false; do not enable direct CLI apply. Existing APIs that perform only offline plans remain callable with no host and without side effects. A direct raw Client mutation method without context must refuse before credential or network use. Do not claim typed signature or local lock alone establishes live authority. No generic executor/approval issuance or second ledger. Actual Sonar gate assignment-wide visibility, AppD Controller tenant and policy inventory, Sumo visibility, DD notification effective IAM and independently readable configuration, authenticated external lease/credential/observation provisioning are not fully pinned source contracts; do not replace them with arbitrary callback validation or accepted response. Source closure requires complete exact independent evidence schemas and matching real reader interfaces; actual tenant credentials and owner issuance remain external runtime prerequisites. This does not authorize any such actions.


### 11.1 I06 — locate the actual ECR publisher writer and close the source-selector gap

The previously unpinned ECR publisher source exists. `infra/services/dev/ca-central-1/registry/delivery.tf` blob `09673992fb4568c500ab5452d19b8f454a8c5d15` owns optional `module.delivery["this"]`, closed by `var.delivery == null`. Actual repository ARN list is derived from `module.repositories.repositories[p].arn` for exact `app_release_purposes` in ECR mode; it excludes locked mirror purposes and is empty for JFrog. Output `delivery.github_publish_role_arn` forwards `module.delivery["this"].github_publish_role_arn`, not an inferred IAM name. Root `registry/outputs.tf` blob `e9573000969e91008c507a08725aa4fa3ebc505c` supplies actual application ARN/URL from `artifact_reference_candidate.application_repositories.<purpose>`; `locked_repositories` remains the separate E056 input. Module `infra/modules/delivery_pipeline/main.tf` blob `5c42527f877ed537ffbe48aa5b87b2ece90ebe4e` lines 31–98 creates/uses GitHub OIDC provider and owns `aws_iam_role.publish`, `aws_iam_role_policy.publish`; `outputs.tf` blob `ed3e8c56a9640d65de930c4edb23c7e59f0ce166` lines 1–9 exposes publish role (null in JFrog) and provider ARN. No new role, provider, second IAM writer, or Access transfer. Keep preexisting provider ownership; independently read provider even if externally supplied. The root does not currently expose provider ARN directly; use existing module output via a narrow additive nonsecret root `delivery.github_oidc_provider_arn = module.delivery["this"].oidc_provider_arn` inside existing `try` object if final caller needs it. Preserve all old keys, null and guard; exact-shape consumers must be reconciled before freezing this candidate.

**Policy correction:** current `PushToListedRepositories` grants BatchCheckLayerAvailability, InitiateLayerUpload, UploadLayerPart, CompleteLayerUpload, PutImage, BatchGetImage, DescribeImages but not GetDownloadUrlForLayer. The candidate workflow (`15f270522ebb27e7dd34b2c700007d106fb608a0`) uses publisher credentials for push, signature and attestation verification (lines 191–264). Add `ecr:GetDownloadUrlForLayer` to that existing statement's exact application repository list, for the required registry blob-read path; not to wildcard resources or mirror permissions. AWS ECR service authorization identifies it as a repository-scoped read action, and ECR retrieval uses it for layer download: https://docs.aws.amazon.com/service-authorization/latest/reference/list_ecr.html ; https://docs.aws.amazon.com/AmazonECR/latest/userguide/image-push-iam.html ; https://docs.aws.amazon.com/AmazonECR/latest/userguide/ECR_on_EKS.html . Preserve token-only `ecr:GetAuthorizationToken` Resource ["*"], existing narrow CodeBuild `BatchGetBuilds` and log read grants, no StartBuild in selected GitOps path, no Delete, no EKS write, no mirror access. Do not assert this proves complete Cosign behavior; exact later B12 checks must verify signer, attestations, digest and required read paths. Module is a previously modified B11A file; preserve its actual base, no rollback. Existing trust exact `StringEquals` for `token.actions.githubusercontent.com:aud` = `sts.amazonaws.com` and `:sub` = reviewed subjects; `max_session_duration=3600`. Require exact publish subject `repo:<reviewed-owner>/<reviewed-repository>:environment:image-publish` for this lane; do not claim IAM independently enforces workflow_ref from that subject. Separate independent GitHub environment protection/main branch, actual reviewed workflow identity, repo ID and commit/tree proof; do not grant an arbitrary additional IAM condition or assume source comments prove effective policy. Distinguish GitHub hosted runner trust from EKS private workload O-23 routing. No fiction that a hosted build runner traverses the VPC firewall.

### 11.2 Pre-build observation: explicit normalized document and narrow comparison

Use existing `build_security_observation` outer exact object from Delta07: `{observation_bytes,observation_sha256,approval_ref,evidence_refs}`. No new orchestration path. Freeze candidate document `schema_version=1`, `kind=registry-build-observation-v1`, exact top-level `scope,app,purpose,lane,repository,consumer_commit,consumer_tree,selection_payload_sha256,profile_binding_sha256,producer,repository_readback,builder_readback,runner_readback,approval_binding` plus schema_version/kind. `producer` exact `{root,source_commit,source_tree,state_identity,repository_output_selector,repository_snapshot_sha256,builder_output_selector,builder_snapshot_sha256}`; two snapshots may refer to same actual root generation but must have distinct field identities and independent raw source provenance. `approval_binding` exact `{owner_identity_sha256,review_sha256,checked_at,valid_until}`. All digest leaves lowercase hex; commit/tree 40; UTC seconds, `checked_at<=now<valid_until`, age <=30m and context/approval expiry. Evidence contains raw independently acquired documents matching digests (not self-generated copies or unverified hash strings); reserve distinct refs globally, validate with existing context and `selection-build-security-offline-v1` Subject; missing raw, unsupported field, or changed identity BLOCKED. Normalized record exact semantic equality against independently anchored owner review and effective observations; use same canonicalization as selection_contract/binder. Raw documents' authenticated acquisition and effective policy proof are a required remaining contract, not established by these field names.

ECR `repository_readback` exact `{repository_arn,repository_url,repository_name,registry_id,selected_application_repositories,locked_repository_arns,repository_policy_sha256,encryption_readback_sha256,tag_mutability_readback_sha256}`. Selected set equals actual reviewed `app_release_purposes` projected from registry root and actual output; selected `purpose` must be present, every ARN/URL pair from actual provider output, no lock purposes or extra repositories. `builder_readback` exact `{role_arn,role_id,provider_arn,provider_url,client_ids,max_session_duration,trust_policy_sha256,inline_policy_sha256,attached_policies_sha256,permissions_boundary_sha256,session_restrictions_sha256,effective_permissions_sha256}`. Boundary may be null only if independently observed and approved absent; no fabricated ARN, no assertion effective permissions just because inline policy matches. `runner_readback` exact `{repository_full_name,repository_id,environment,ref,workflow_ref,workflow_sha256,environment_protection_sha256,checkout_commit,checkout_tree,transport_readback_sha256}`. Pin environment `image-publish`, main ref, actual reviewed workflow identity, no unreviewed caller/ref, actual workflow inputs/role variable equal provider output. Exact issuer/audience, role ID, actual role, permitted repository set, no extra effective writer. Build not artifact-bound: no image_ref, digest, E135, cluster pull credential, or post-build observation required or permitted. No direct auth based on a comparison status.

JFrog uses actual `artifactory_repositories_candidate.candidate.local` plus `artifactory_oidc_candidate.candidate.github/groups`, root blob `d31d85de05e61ae17f27ae9d9ff0e68493ced86a`; module blobs `24934128bc909333fcd4d45881f15b28d8763a97` (main), `27ce6601ce4b5c90b7acbc4de2fdd67fb4792c41` (outputs), `2b4812b687c868ecc7c091c4435d5a677b9bd25f` (variables). Exact repository record `{host,local_key,mirror_key,application_repository,repository_config_sha256,repository_permissions_sha256}`; host approved origin and local key `<project>-dev-docker-local`, purpose image path exact, no mirror/remote/virtual writing. Exact builder record `{provider_name,issuer_url,provider_type,organization,audience,permissive_configuration,mapping_name,claims,group_name,group_auto_join,group_admin_privileges,permission_targets,token_audience,token_lifetime_seconds,provider_readback_sha256,mapping_readback_sha256,group_readback_sha256,permission_readback_sha256,effective_permissions_sha256}`; provider GitHub, issuer `https://token.actions.githubusercontent.com`, organization reviewed repo owner, audience `jfrog-<project>-dev`, provider name `<project>-dev-github`, mapping `<project>-dev-publish`; claims exact `sub` and `workflow_ref` as fixed source, group `<project>-dev-ci-publish`, false permissive/auto_join/admin, target local repo with `READ,WRITE,ANNOTATE` only and reviewed include `**` (existing repo-wide scope, not fabricated per-app isolation), token audience `jfrt@*`, integer lifetime 300..3600, default 3600 only if actual selected config. Exact mapping, effective membership and permission readbacks not inferred from output names. Runner record same exact source identity schema as ECR, transport appropriate to actual approved runner. No new JFrog mapping or group. The source does not prove deployed effective readback/transport or token exchange; refuse until independent input exists.

### 11.3 Post-build and bootstrap — close side-specific field selection and evidence separation

For `selection-operation-offline-v4`, keep v2/v3 historical comparison and closed CLI guard. New security observation binds exact bundle identity and its raw security observation hash/canonical security digest, independently recomputed by existing `bind_security_runtime` from same request/context; reserve security refs disjoint from operation, profile, selection and bundle refs (return explicit normalized reserved ref set as part of binder result; do not reconstruct from result hashes). Require E135 only in applicable JFrog application operations, `source_ref` for promotion-source, `target_ref` for promotion-target, `image_ref` for other image-bearing operations. Side-specific comparison uses its own scope/registry repo and exact immutable digest; no cross-scope source proof, non-DEV refused. E056 private mirror stays separate. Application repository readback must identify actual image digest in actual lane, independently acquired signature and attestation metadata, source commit/tree, exact issuer/identity and reviewed artifact digest; current role/node/pull configuration evidence not interchangeable. No caller-supplied "verified" boolean. All active incoming/companion phases determined by current authenticated catalog and Profile, not optional missing observations. Existing `selection_contract.py` fixed blob `890754e86b661093623049ec160d51b50ddef42e`; `promote.py` blob `3d8dcdac5f3df406e3f46d9850319c2c9e5300ec`; binder `3e6136e8c7f364ee79079263feca990fd9b3efb2` `_sec_registry` 4168–4197 requires completed E135 in JFrog. ECR `_sec_registry` currently proves only locked repos/node read, not application artifact ownership. Need a distinct app artifact readback, not simply removing E135. Flux tenancy `selection-bootstrap-security-offline-v1` remains E102 plus prerequisites/protected-bootstrap, E056 actual mirror, and independent cluster, namespace, RBAC/policy, protected-bootstrap inventory identity. No application image/ref, app credential or generic `_sec_registry` bypass. Exact live bootstrap ownership/source projection remains OPEN.

Candidate workflow `require` at image-static/build/deploy and promotion gates remains before credential issuance. Candidate buildspec `239c2b8a3d02e1c93048d7e912b47efc0e9afc5c` has registry auth/verification path around 72–85; cannot use repo prefix + signature alone as security binding. No enablement, no direct runtime handoff from self-generated workflow metadata; fail closed on absent independently provisioned trusted observation. Host-to-CLI transport, actual external reader, post-artifact full document schema and bootstrap exact owned inventory remain missing implementation contracts. Do not claim I06 closed just because ECR source selector and pre-build schema are now pinned.

### 11.4 I07 — Elastic class-aware detection query, account mapping proof and E113 extension

AWS Security Lake official source versions and classes: https://docs.aws.amazon.com/security-lake/latest/userguide/cloudtrail-event-logs.html and https://docs.aws.amazon.com/security-lake/latest/userguide/open-cybersecurity-schema-framework.html . AWS-linked OCSF examples v1.1.0 CloudTrail `API Activity/README.md` blob `c7eeb1fe358cd7d0d3b414a411af92c1f95d47b4`, `Account Change/README.md` blob `8610ff5cf6db706065c6dca79732eaa2878667d7`, `Authentication/README.md` blob `bbb66be00d4a9cd9b30510cc801825ec9f890339`: respectively 6003, 3001, 3002; all document CloudTrail/AWS, `userIdentity.type` → `actor.user.type`, `eventName` → `api.operation`, `eventSource` → `api.service.name`, `awsRegion` → `cloud.region`, `eventCategory` → `metadata.product.feature.name`. Importantly none of the three reviewed tables establishes `recipientAccountId` → `cloud.account.uid`. AWS defines recipient separately from actor account (https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-event-reference-record-contents.html). Fixed Elastic package 2.10.1 source commit `b2bb9e0617a52d0ec2e171d6d375fd2c9bed1018`, default ingest pipeline blob `fcaead893d4e4e9062ebd5435ae8d7b60161fb2b`, copies `ocsf.cloud.account.uid` to `cloud.account.id`; this does not establish AWS's upstream recipient semantics. `metadata-fields.yml` blob `01b1c11c4dc4fa6b16408e751800dc8fa6e968e2` feature wildcard not proof of actual indexed Management field. Retain exact account predicate and fail closed on absent or ambiguous mapping. Do not use actor account or root ARN account as recipient, assume fallback is populated, or relax account/region scoping to make a rule match.

Current root `infra/services/dev/ca-central-1/external-services/main.tf` blob `fa17ec541eac579a0a6d845013f29a29929b8cdf` lines 714–788 has class 6003 in common KQL, incorrectly excluding other mapped classes for root activity. Exact candidate edit: remove only `ocsf.class_uid:\"6003\"` from shared predicate; retain existing dataset, namespace, CloudTrail name, non-pipeline-error, cloud.region, account predicate. Add `ocsf.metadata.product.vendor_name:\"AWS\"` and `ocsf.metadata.product.feature.name:\"Management\"` to common only as a jointly required mapping contract, because existing E113 allows other native sources and namespace alone is not management-only. This latter query field/value is a candidate conditioned on actual installed field caps and normalized source evidence; no claim of coverage until verified. Shared account clause stays `(cloud.account.id:"${var.aws_account_id}" or (not cloud.account.id:* and ocsf.unmapped.recipientAccountId:"${var.aws_account_id}"))`. Independent proof of both usable mapping branches and completeness is mandatory; if fallback unavailable but normalized recipient consistently mapped, independently prove absence of uncovered supported records and explicitly review the resulting source contract, not silently drop scope. Conflicting recipient/account evidence or unknown mapping = BLOCKED.

Append exact rule-specific clauses (KQL, strings represented below unescaped; HCL string quote escapes required):

| Existing rule key | Clause appended after shared KQL ` and ` |
|---|---|
| root_usage | `ocsf.class_uid:("6003" or "3001" or "3002") and ocsf.actor.user.type:"Root" and ocsf.api.operation:* and not ocsf.api.operation:"ConsoleLogin"` |
| trail_tamper | `ocsf.class_uid:"6003" and ocsf.api.service.name:"cloudtrail.amazonaws.com" and ocsf.api.operation:("StopLogging" or "DeleteTrail" or "UpdateTrail")` |
| kms_deletion | `ocsf.class_uid:"6003" and ocsf.api.service.name:"kms.amazonaws.com" and ocsf.api.operation:"ScheduleKeyDeletion"` |

Retain existing rule keys, names, severity/risk, tags, stream exact `logs-amazon_security_lake.event-<project>_dev`, module native Kibana query/kuery rule implementation, evaluation windows, root null guard, package pin and no new rule or legacy detection fallback. No policy to exclude failed API attempts; existing rule semantics preserved. Do not modify current E113 security-lake-ref v1 historical shape. Current `_lake_comparison` (binder lines 1900–1938) accepts only Elastic ACTIVE subscriber containing CLOUD_TRAIL_MGMT, exact independent AWS lake readback and consumer input; it does not prove installed Fleet/mapping/rules. Add distinct versioned comparison `elastic-security-detection-offline-v1`, referencing actual authenticated E113 result and its digests; do not turn E113's transport proof into rule proof or weaken existing security input. Require independent raw evidence for `{scope,consumer_commit,consumer_tree,selection_payload_sha256,profile_binding_sha256,lake_binding_sha256,tenant,package,transport,stream,mapping,rule_set}` with `tenant={deployment_id,origin,space_id}`, `package={name,version,installed_package_sha256,default_pipeline_sha256,template_sha256}`, `transport={subscriber_id,subscriber_arn,sqs_arn,sqs_url,role_arn,external_id_sha256,source_names,agent_policy_id,integration_policy_id,fleet_server_host_id,data_output_id,namespace,parquet_decode,preserve_duplicate_custom_fields,parser_sha256}`, `stream={name,index_template_name,default_pipeline,field_caps_sha256}`, `mapping={source_schema_version,management_feature_field,management_feature_value,recipient_field,recipient_fallback_field,normalized_samples_sha256,coverage_review_sha256}`, `rule_set={root_usage,trail_tamper,kms_deletion}` where each entry exact `{rule_id,rule_owner_sha256,index,language,query_sha256,enabled,interval,from,max_signals,severity,risk_score}` and actual reviewed owner and rule ID required. Validate against fixed module output and independently acquired Fleet/installed package, actual source version and field mapping, each rule's real scope/config; no actual secret or external ID contents in subject. Reserve approval and evidence refs independently of E113 and other lanes; no readback of proposed source treated as actual deployed config. Exact raw observation/owner acquisition and live package digest, management mapping and recipient mapping not yet proven. This is a concrete conditional query and comparator boundary, not a fully frozen final query safe for unrestricted deployment. If unsupported account/source mapping, return BLOCKED and record coverage gap rather than fabricate field. Later validation: 6003/3001/3002 root non-login positive, login/missing operation negative, nonroot/cross-account/cross-region/data/pipeline_error negative, CloudTrail service and exact operations, KMS scheduling, missing/conflicting recipient mapping refusal, tenant/version/stream/rule ownership drift. No testing, simulation, or Fleet/API access performed here.


---

# Appendix B — Exact Compiler / Binder catalog and source contracts

Source: `Portfolio_Codex_Preimplementation_Confirmed_Fixes_Batch11B_20261214_Internal_Compiler_Binder_Contract.md` | Original SHA-256 `5f0f3a8a7cd7ed2386d3435bb8385fe08aae88396b785e148b9fe78848259113`. Selected technical sections retained; §10 controls.

## 1. Exact catalog migration

In `infra/catalog/dependencies.json` replace E065 with the exact row below and append E136–E140. Preserve E001–E064, E066–E135 byte-equivalent in meaning and all existing predicate rows. Append the five predicates below. Do not reinterpret older approved evidence against the new graph. In current `alerts.d/O1.json` and `alerts.d/O2.json` replace only the E065 interface_id with `telemetry-ref-v2`; preserve E067 and O4. Current migration arithmetic: 26 roots, 140 edges, 71 predicates, 55 interface descriptors, 53 ordinary payload schemas, 113 source rows. These are target counts, not measured repository results.

### 1.1 Edge records
```json
[
  {
    "consumer": "observability:signals",
    "edge_id": "E065",
    "evidence_gate_ids": [
      "V-01"
    ],
    "evidence_gate_ids_rc01": [
      "V01"
    ],
    "graph": "deploy",
    "interface_id": "telemetry-ref-v2",
    "on_missing": "BLOCK",
    "producer": "observability:base",
    "readiness": "VERIFIED_FOR_EXECUTION_CLASS",
    "required_when": null,
    "scope_binding": "SAME_PROJECT_ENV_PARTITION_ACCOUNT_REGION",
    "teardown_rule": "CONSUMER_INACTIVE_AND_RETENTION_SATISFIED_BEFORE_PRODUCER_RETIRE"
  },
  {
    "consumer": "observability:base",
    "edge_id": "E136",
    "evidence_gate_ids": [
      "V-01"
    ],
    "evidence_gate_ids_rc01": [
      "V01"
    ],
    "graph": "deploy",
    "interface_id": "telemetry-log-source-ref",
    "on_missing": "BLOCK",
    "producer": "platform:base",
    "readiness": "VERIFIED_FOR_EXECUTION_CLASS",
    "required_when": "platform_observability_logs",
    "scope_binding": "SAME_PROJECT_ENV_PARTITION_ACCOUNT_REGION",
    "teardown_rule": "CONSUMER_INACTIVE_AND_RETENTION_SATISFIED_BEFORE_PRODUCER_RETIRE"
  },
  {
    "consumer": "observability:base",
    "edge_id": "E137",
    "evidence_gate_ids": [
      "V-01"
    ],
    "evidence_gate_ids_rc01": [
      "V01"
    ],
    "graph": "deploy",
    "interface_id": "telemetry-log-source-ref",
    "on_missing": "BLOCK",
    "producer": "serverless-api:base",
    "readiness": "VERIFIED_FOR_EXECUTION_CLASS",
    "required_when": "serverless_observability_logs",
    "scope_binding": "SAME_PROJECT_ENV_PARTITION_ACCOUNT_REGION",
    "teardown_rule": "CONSUMER_INACTIVE_AND_RETENTION_SATISFIED_BEFORE_PRODUCER_RETIRE"
  },
  {
    "consumer": "observability:base",
    "edge_id": "E138",
    "evidence_gate_ids": [
      "B-05",
      "V-01"
    ],
    "evidence_gate_ids_rc01": [
      "B05",
      "V01"
    ],
    "graph": "deploy",
    "interface_id": "operations-helix-transport-ref",
    "on_missing": "BLOCK",
    "producer": "ops-automation:base",
    "readiness": "VERIFIED_FOR_EXECUTION_CLASS",
    "required_when": "helix_operations_transport",
    "scope_binding": "SAME_PROJECT_ENV_PARTITION_ACCOUNT_REGION",
    "teardown_rule": "CONSUMER_INACTIVE_AND_RETENTION_SATISFIED_BEFORE_PRODUCER_RETIRE"
  },
  {
    "consumer": "ops-automation:dispatch",
    "edge_id": "E139",
    "evidence_gate_ids": [
      "B-05",
      "V-01"
    ],
    "evidence_gate_ids_rc01": [
      "B05",
      "V01"
    ],
    "graph": "deploy",
    "interface_id": "helix-queue-ref",
    "on_missing": "BLOCK",
    "producer": "observability:base",
    "readiness": "VERIFIED_FOR_EXECUTION_CLASS",
    "required_when": "helix_adapter_dispatch",
    "scope_binding": "SAME_PROJECT_ENV_PARTITION_ACCOUNT_REGION",
    "teardown_rule": "CONSUMER_INACTIVE_AND_RETENTION_SATISFIED_BEFORE_PRODUCER_RETIRE"
  },
  {
    "consumer": "observability:base",
    "edge_id": "E140",
    "evidence_gate_ids": [
      "V-01",
      "B-05",
      "B-04",
      "B-09"
    ],
    "evidence_gate_ids_rc01": [
      "V01",
      "B05",
      "B04",
      "B09"
    ],
    "graph": "deploy",
    "interface_id": "helix-egress-allowlist-ref",
    "on_missing": "BLOCK",
    "producer": "network-protection:firewall",
    "readiness": "VERIFIED_FOR_EXECUTION_CLASS",
    "required_when": "helix_o23_route",
    "scope_binding": "SAME_PROJECT_ENV_PARTITION_ACCOUNT_REGION",
    "teardown_rule": "CONSUMER_INACTIVE_AND_RETENTION_SATISFIED_BEFORE_PRODUCER_RETIRE"
  }
]
```
### 1.2 Predicate records

```json
{
  "platform_observability_logs": {
    "expr": {
      "all": [
        {
          "sel": "platform"
        },
        {
          "sel": "observability"
        }
      ]
    },
    "gates": [],
    "note": "Batch 11B current source contract; independent selection and readback required."
  },
  "serverless_observability_logs": {
    "expr": {
      "all": [
        {
          "sel": "serverless-api"
        },
        {
          "sel": "observability"
        }
      ]
    },
    "gates": [],
    "note": "Batch 11B current source contract; independent selection and readback required."
  },
  "helix_operations_transport": {
    "expr": {
      "all": [
        {
          "sel": "observability"
        },
        {
          "sel": "ops-automation"
        }
      ]
    },
    "gates": [
      "B-05"
    ],
    "note": "Batch 11B current source contract; independent selection and readback required."
  },
  "helix_adapter_dispatch": {
    "expr": {
      "all": [
        {
          "sel": "observability"
        },
        {
          "sel": "ops-automation"
        }
      ]
    },
    "gates": [
      "B-05"
    ],
    "note": "Batch 11B current source contract; independent selection and readback required."
  },
  "helix_o23_route": {
    "expr": {
      "all": [
        {
          "sel": "network-protection"
        },
        {
          "sel": "observability"
        },
        {
          "eq": [
            "flag:security.network_firewall",
            true
          ]
        }
      ]
    },
    "gates": [
      "B-05",
      "B-04",
      "B-09"
    ],
    "note": "Batch 11B current source contract; independent selection and readback required."
  }
}
```
### 1.3 Interface descriptors and payloads

Append the five descriptors; leave historical `telemetry-ref` v1 and `signal-ref` v1 definitions intact. Add the five new IDs to `interface_envelope_v2_schema.properties.interface_id.enum` only. Do not add them to the historical envelope enum. For each of the five new IDs copy the exact existing `requirements.storage-ref` (OFFLINE only, approval required, no LIVE). Keep the existing E067 requirement as historical metadata; the current dependent comparator must nevertheless require v2 OFFLINE approved evidence under §4. For E140 copy `interface_payload_schemas["egress-allowlist-ref"]` exactly, rather than introducing a looser generic schema. For the other four use the following closed structural schemas. Semantic identity, scope, ordering and cross-resource comparisons are additional mandatory checks. The log group name bound of 180 is a conservative current design limit for the reviewed scoped names, not a claim about the AWS general limit. If an actual approved name exceeds this bound, stop and reconcile this contract; never truncate an ARN. Current `_source_limits` already rejects strings over 255. No suffix wildcard in canonical log ARNs.

```json
[
  {
    "interface_id": "telemetry-ref-v2",
    "version": 2,
    "schema": "interface-envelope-v2 + interface-payloads.telemetry-ref-v2",
    "status": "SPECIFIED_SOURCE_CANDIDATE",
    "producer_output": "telemetry_reference_candidate"
  },
  {
    "interface_id": "telemetry-log-source-ref",
    "version": 1,
    "schema": "interface-envelope-v2 + interface-payloads.telemetry-log-source-ref",
    "status": "SPECIFIED_SOURCE_CANDIDATE",
    "producer_outputs": {
      "E136": "platform",
      "E137": "telemetry_log_groups_candidate"
    }
  },
  {
    "interface_id": "operations-helix-transport-ref",
    "version": 1,
    "schema": "interface-envelope-v2 + interface-payloads.operations-helix-transport-ref",
    "status": "SPECIFIED_SOURCE_CANDIDATE",
    "producer_output": "operations_helix_transport_candidate"
  },
  {
    "interface_id": "helix-queue-ref",
    "version": 1,
    "schema": "interface-envelope-v2 + interface-payloads.helix-queue-ref",
    "status": "SPECIFIED_SOURCE_CANDIDATE",
    "producer_output": "helix_queue_reference_candidate"
  },
  {
    "interface_id": "helix-egress-allowlist-ref",
    "version": 1,
    "schema": "interface-envelope-v2 + interface-payloads.helix-egress-allowlist-ref",
    "status": "SPECIFIED_SOURCE_CANDIDATE",
    "producer_output": "egress_allowlist_reference_candidate"
  }
]
```
```json
{
  "telemetry-ref-v2": {
    "type": "object",
    "additionalProperties": false,
    "properties": {
      "log_group_arns": {
        "type": "array",
        "items": {
          "type": "string",
          "pattern": "^arn:aws:logs:ca-central-1:[0-9]{12}:log-group:[A-Za-z0-9._/#-]{1,180}$",
          "maxLength": 255
        },
        "minItems": 1,
        "maxItems": 3,
        "uniqueItems": true
      },
      "notification_routes": {
        "type": "array",
        "items": {
          "type": "string",
          "enum": [
            "eventbridge",
            "sns"
          ]
        },
        "minItems": 0,
        "maxItems": 2,
        "uniqueItems": true
      },
      "alarm_topic_arn": {
        "anyOf": [
          {
            "type": "string",
            "pattern": "^arn:aws:sns:ca-central-1:[0-9]{12}:[A-Za-z0-9_-]{1,80}$",
            "maxLength": 255
          },
          {
            "type": "null"
          }
        ]
      }
    },
    "required": [
      "log_group_arns",
      "notification_routes",
      "alarm_topic_arn"
    ]
  },
  "telemetry-log-source-ref": {
    "type": "object",
    "additionalProperties": false,
    "properties": {
      "log_group_arns": {
        "type": "array",
        "items": {
          "type": "string",
          "pattern": "^arn:aws:logs:ca-central-1:[0-9]{12}:log-group:[A-Za-z0-9._/#-]{1,180}$",
          "maxLength": 255
        },
        "minItems": 1,
        "maxItems": 2,
        "uniqueItems": true
      }
    },
    "required": [
      "log_group_arns"
    ]
  },
  "operations-helix-transport-ref": {
    "type": "object",
    "additionalProperties": false,
    "properties": {
      "event_bus_arn": {
        "type": "string",
        "pattern": "^arn:aws:events:ca-central-1:[0-9]{12}:event-bus/[A-Za-z0-9._-]{1,64}$",
        "maxLength": 255
      },
      "transport_dlq_arn": {
        "type": "string",
        "pattern": "^arn:aws:sqs:ca-central-1:[0-9]{12}:[A-Za-z0-9_-]{1,80}$",
        "maxLength": 255
      },
      "failure_topic_arn": {
        "type": "string",
        "pattern": "^arn:aws:sns:ca-central-1:[0-9]{12}:[A-Za-z0-9_-]{1,80}$",
        "maxLength": 255
      },
      "ops_key_arn": {
        "type": "string",
        "pattern": "^arn:aws:kms:ca-central-1:[0-9]{12}:key/[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$",
        "maxLength": 255
      }
    },
    "required": [
      "event_bus_arn",
      "transport_dlq_arn",
      "failure_topic_arn",
      "ops_key_arn"
    ]
  },
  "helix-queue-ref": {
    "type": "object",
    "additionalProperties": false,
    "properties": {
      "events_queue_arn": {
        "type": "string",
        "pattern": "^arn:aws:sqs:ca-central-1:[0-9]{12}:[A-Za-z0-9_-]{1,80}$",
        "maxLength": 255
      },
      "processing_dlq_arn": {
        "type": "string",
        "pattern": "^arn:aws:sqs:ca-central-1:[0-9]{12}:[A-Za-z0-9_-]{1,80}$",
        "maxLength": 255
      },
      "queue_kms_key_arn": {
        "type": "string",
        "pattern": "^arn:aws:kms:ca-central-1:[0-9]{12}:key/[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$",
        "maxLength": 255
      },
      "function_arn": {
        "type": "string",
        "pattern": "^arn:aws:lambda:ca-central-1:[0-9]{12}:function:[A-Za-z0-9_-]{1,64}$",
        "maxLength": 255
      },
      "dedupe_table_arn": {
        "type": "string",
        "pattern": "^arn:aws:dynamodb:ca-central-1:[0-9]{12}:table/[A-Za-z0-9_.-]{3,180}$",
        "maxLength": 255
      }
    },
    "required": [
      "events_queue_arn",
      "processing_dlq_arn",
      "queue_kms_key_arn",
      "function_arn",
      "dedupe_table_arn"
    ]
  }
}
```
### 1.4 Exact source register rows

Replace the current register E065/E067 records with the corresponding records below; append E136–E140. In Python use an explicit current override of the historical E065/E067 tuple entries when constructing `_SOURCE_ROWS`; do not change their historical fixture meaning. Extend current dependent source IDs E120–E140; E065/E067 are additionally explicitly routed to current dependent comparison, not to legacy `_legacy_source_input` fallthrough. Use `NAMED_PROJECTION` for these seven source rows because producer projection comes from actual named output; independent readback remains compulsory. No new generic source kind. The E067 descriptor remains v1 with no new producer_output metadata; validate its exact current selector in its row. E136/E137 share a descriptor but their selector roots differ; validate `producer_outputs` exact map only for this ID. All other one-output invariants remain intact. Do not accept new IDs with a legacy envelope.

```json
[
  {
    "edge_id": "E065",
    "interface_id": "telemetry-ref-v2",
    "version": 2,
    "producer": "observability:base",
    "consumer": "observability:signals",
    "source_kind": "NAMED_PROJECTION",
    "output_selector": "telemetry_reference_candidate.telemetry_ref",
    "projection": "telemetry-ref-v2",
    "input_name": "comparison_only"
  },
  {
    "edge_id": "E136",
    "interface_id": "telemetry-log-source-ref",
    "version": 1,
    "producer": "platform:base",
    "consumer": "observability:base",
    "source_kind": "NAMED_PROJECTION",
    "output_selector": "platform.log_group_arn",
    "projection": "telemetry-log-source-ref",
    "input_name": "comparison_only"
  },
  {
    "edge_id": "E137",
    "interface_id": "telemetry-log-source-ref",
    "version": 1,
    "producer": "serverless-api:base",
    "consumer": "observability:base",
    "source_kind": "NAMED_PROJECTION",
    "output_selector": "telemetry_log_groups_candidate.log_group_arns",
    "projection": "telemetry-log-source-ref",
    "input_name": "comparison_only"
  },
  {
    "edge_id": "E138",
    "interface_id": "operations-helix-transport-ref",
    "version": 1,
    "producer": "ops-automation:base",
    "consumer": "observability:base",
    "source_kind": "NAMED_PROJECTION",
    "output_selector": "operations_helix_transport_candidate.transport_ref",
    "projection": "operations-helix-transport-ref",
    "input_name": "comparison_only"
  },
  {
    "edge_id": "E139",
    "interface_id": "helix-queue-ref",
    "version": 1,
    "producer": "observability:base",
    "consumer": "ops-automation:dispatch",
    "source_kind": "NAMED_PROJECTION",
    "output_selector": "helix_queue_reference_candidate.queue_ref",
    "projection": "helix-queue-ref",
    "input_name": "comparison_only"
  },
  {
    "edge_id": "E140",
    "interface_id": "helix-egress-allowlist-ref",
    "version": 1,
    "producer": "network-protection:firewall",
    "consumer": "observability:base",
    "source_kind": "NAMED_PROJECTION",
    "output_selector": "egress_allowlist_reference_candidate",
    "projection": "helix-egress-allowlist-ref",
    "input_name": "comparison_only"
  },
  {
    "edge_id": "E067",
    "interface_id": "signal-ref",
    "version": 1,
    "producer": "observability:signals",
    "consumer": "ops-automation:dispatch",
    "source_kind": "NAMED_PROJECTION",
    "output_selector": "signal_reference_candidate.signal_ref",
    "projection": "signal-ref",
    "input_name": "comparison_only"
  }
]
```
## 2. Profile-v2 source and semantic contract

Add `selection_profile_v2_schema` alongside (not replacing) `selection_profile_v1_schema`; the pre-existing `profile_v2_schema` is unrelated historical metadata. Clone v1 structure, set `schema_version.const=2`, require `notification_key_plan`. Do not modify any existing flags, capabilities, routes, scopes, identity/backend/root mode, phases or selection hashes. `notification_routes` belongs to this plan only, not legacy `routes`. Use this exact added schema; `key_consumers` is a map whose only legal keys are observability and ops-automation, empty only as allowed by selection/encryption semantics, and each value is a closed record. `purposes` contains exact registry identifiers, not arbitrary resource names. The enum is constructed from the complete approved typed purpose registry, not by discovering caller-provided strings. The existing 13 notification purposes (including archive) and required state-machine purpose are defined in R6; unresolved optional purposes must not be accepted as covered. Retain key_consumers OPEN in the historical matrix. No blanket replacement with TRUE.

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "notification_routes": {
      "type": "array",
      "items": {
        "type": "string",
        "enum": [
          "eventbridge",
          "sns"
        ]
      },
      "minItems": 0,
      "maxItems": 2,
      "uniqueItems": true
    },
    "key_consumers": {
      "type": "object",
      "additionalProperties": false,
      "properties": {
        "observability": {
          "type": "object",
          "additionalProperties": false,
          "properties": {
            "source_inventory_sha256": {
              "type": "string",
              "pattern": "^[0-9a-f]{64}$"
            },
            "purposes": {
              "type": "array",
              "items": {
                "type": "string",
                "pattern": "^[a-z][a-z0-9.-]{2,79}$"
              },
              "minItems": 1,
              "maxItems": 64,
              "uniqueItems": true
            }
          },
          "required": [
            "source_inventory_sha256",
            "purposes"
          ]
        },
        "ops-automation": {
          "type": "object",
          "additionalProperties": false,
          "properties": {
            "source_inventory_sha256": {
              "type": "string",
              "pattern": "^[0-9a-f]{64}$"
            },
            "purposes": {
              "type": "array",
              "items": {
                "type": "string",
                "pattern": "^[a-z][a-z0-9.-]{2,79}$"
              },
              "minItems": 1,
              "maxItems": 64,
              "uniqueItems": true
            }
          },
          "required": [
            "source_inventory_sha256",
            "purposes"
          ]
        }
      }
    }
  },
  "required": [
    "notification_routes",
    "key_consumers"
  ]
}
```
The structural purpose grammar is not authority: reject any unregistered/unsupported purpose at semantic comparison. Every v2 call must carry the two raw inventory fields specified in R6 §8.3. Validate exact observation key set by parsed strict profile schema_version (type int, not bool); no v2 downgrade, extra fields, absent values or unrelated selector. Parse profile and inventory independently, then verify their raw digests and complete matching approved subject/evidence before evaluating predicates. `_profile_inputs_for_version` is a private shared validator with a fixed v1 field set, plus exactly `notification_inventory_bytes` and `notification_inventory_raw_sha256` for v2. No arbitrary kwargs accepted. Forward bytes unchanged through `_storage_profile`, `_security_profile_input`, delivery and egress paths, `_source_profile`, `_bind_bundle.profile_input`, `bind_security_runtime`, and `selection_contract._compare`. The independent context approval is the authority for inventory raw digest, not a digest supplied by a caller alone. Reserve the immutable profile identity once across repeated identical observations; reject differing byte hashes, context or references. Preserve the 30-minute acquisition window and all existing evidence expiry/revocation checks.

### 2.1 Selection and disposition algorithm

1. Before dictionary compilation, enforce unique edge IDs, descriptor IDs and exact expected sets. Update `_anchored` and `_dispositions` current count assertions, source range and edge ID checks; retain the existing requested-phase safety limit of 135, root catalog digest and unrelated schema limits. Keep `_SOURCE_ROWS` length 113. Validate descriptors and requirements under the same anchored catalog bytes. Compare the exact seven current rows in §1.4 separately from historical rows; preserve unrelated current row assertions. Do not silently use a cached compiled catalog of different anchors.
2. Evaluate the full existing predicate grammar first; for `key_consumer` on the two affected roots only, inject a derived closed inventory result into the existing internal evaluator, not a new caller boolean. With CMK mode, validated complete registered effective inventory -> TRUE (or FALSE only for independently verified empty selection); unknown/missing/unsupported -> BLOCKED. Existing key-bearing selected roots other than these two remain unchanged. Do not treat selection/configuration as proof of actual key policy.
3. Derive `helix = selection.optional.bmc_helix is True` only from verified selection. E138/E139/E140 predicate FALSE when helix false. When helix true, require obs/ops/network-protection/kms/access selected, respective base/dispatch/signals/firewall phases, E100/E101 selection-bound phases and identity_source access_root for affected roles, security.network_firewall true, customer_managed and eventbridge in routes. Missing requirements BLOCKED; never turn a missing producer into FALSE. For an omitted consumer phase keep INACTIVE_CONSUMER and emit a profile blocker so selected Helix cannot disappear from final readiness.
4. E136/E137 active iff both owning and destination roots selected and phases present. If selected producer phase missing, BLOCKED_MISSING_PRODUCER. E065 active iff consumer signals selected, requires nonempty selected log-owner set. SNS requires ops key proof; neither route is allowed to infer a topic. E067 remains conditional on existing ops_observability predicate, not automatically Helix-only. Profile v1 cannot satisfy these current notification comparisons. Current caller must not pass v1 to a current required edge as a way to skip proof.
5. Compute edge dispositions once using authenticated profile and selection. Compute companion requirements from this validated selection/phase information, not from arbitrary requested edges or from mutable output of previous edge iteration. Enforce the group closure after all dispositions exist. Do not use the current loop over DEPENDENT_SOURCE_EDGES alone for E065/E067. Never mark an active missing companion NOT_SELECTED. Block a group if any required leaf is missing or blocked. Preserve unrelated `_source_companions` behavior.

## 3. Concrete snapshot/projection and consumer comparison

All paths reuse `_strict` bounds, `_egress_vault_origin`, exact current v2 envelope, OFFLINE approval/evidence, actual producer state registry, same scope and generation. Existing `_source_snapshot` nested single-key shape requires explicit scalar-to-list conversion at E136 and list-to-object conversion at E137; do not change its generic semantics. Snapshot wrappers contain only the named projected path. Do not accept a broad entire root output as a substitute. Exact actual identities must be read from the current producer; deterministic expected names are constraints, not evidence. For E136/E137 canonicalize `:*` only on exact log-group ARN at this named boundary, check partition/account/region/service/name; preserve original snapshot bytes/digest and independently observed bare ARN. No other wildcard trimming.

| Edge | Exact projection from snapshot | Comparison value (`consumer_input.fields`) |
|---|---|---|
| E136 | `{"log_group_arns":[bare(snapshot["platform"]["log_group_arn"])]}` | same closed payload |
| E137 | `{"log_group_arns":sorted(bare(each of snapshot["telemetry_log_groups_candidate"]["log_group_arns"]))}` exactly 2 distinct real ARN values | same closed payload |
| E065 | exact `telemetry_reference_candidate.telemetry_ref` object, schema above | same closed payload |
| E067 | exact `signal_reference_candidate.signal_ref` object; existing v1 payload | same closed payload |
| E138 | exact `operations_helix_transport_candidate.transport_ref` | same closed payload |
| E139 | exact `helix_queue_reference_candidate.queue_ref` | same closed payload |
| E140 | exact `egress_allowlist_reference_candidate` | same closed payload, validated by route-specific O23 checks |

`consumer_input.fields` equality proves comparison-only data, not permission to write Terraform variables. Keep E035/E036 existing HANDOFF_PATHS and E066's existing named map-to-array conversion. No new generic handoff path. For E137 require exactly two actual log groups corresponding to Lambda and API Gateway, not two copies of one source. E065 log_group_arns equals sorted unique union of eligible E136/E137; assert nonempty and no duplicate producer ARN, no omitted or additional group. E065 routes exact authenticated plan; alarm_topic_arn null iff sns absent, else exact actual dedicated topic with E033 ops CMK association, distinct from E138 fault topic. E067 signal_ids exactly `["cloudwatch.composite.primary"]`; composite_alarm_arns exactly one actual prepared composite from R6 §8.1; require actual distinct metric, composite, suppressor and exact alarm rule/threshold/timing/actions; never accept fixture account. Both actions_enabled false, prepared composite ALARM and OK action lists identical to SNS selection, insufficient list empty, independent suppressor proof. E138 bus matches E066, queue/fault topic match actual existing Eventing resources and E035 ops key; do not infer archive association from topic key. E139 queues distinct from each other and E138 transport DLQ; actual KMS, function and table match selected Helix adapter output. E140 verifies exact Helix selector, approved single DNS FQDN (no suffix), all reviewed O23 topology/paths/actual endpoints; separate subject from E118. Retain all routes and full inventory in its copied payload, including non-Helix routes. Do not require PagerDuty to be selected for E140. Preserve other O23 route evidence and do not normalize vendor credentials or endpoints into generic source payload strings.

### 3.1 Exact independent readback boundary and dispatch

Use `_source_leaf` existing `source_readback` outer fields (`source_commit`, `source_tree`, `state_identity`, `payload_sha256`, `scope`, `output_name`, `output_path`, `projection_sha256`, `details`) unchanged, and existing `consumer_input` outer fields (`scope`, `input_name`, `fields`, `consumer_commit`, `consumer_tree`). Route the seven explicitly listed current IDs through a dedicated `_notification_source_input` branch before the historical `_legacy_source_input` or `_typed_input` dispatch; it must require exact details schema per edge. No fallthrough returning supplied fields. E136 details exact `log_group_arn`, `owner_root`, `resource_configuration_sha256`; E137 details exact `lambda_log_group_arn`, `api_access_log_group_arn`, `owner_root`, `resource_configuration_sha256`; compare owner names to platform/serverless-api, actual log ARNs to projections and use separately approved source-config raw evidence. E065 details include exact `notification_routes`, `log_group_arns`, `alarm_topic_arn`, `topic_key_arn` (last two null iff SNS absent), `configuration_sha256`; compare to validated E065 payload and companions. E067 details schema exactly R6 §8.1 (nested metric/composite/suppressor fields). For E138/E139/E140, R6 and Delta06 give required comparison targets; the complete actual normalized readback shapes for resource policy, role, rule, VPC/path and service metadata must be implemented and independently acquired before their comparator can return COMPARED. Do not implement an unconditional dict equality or fake success for these edges. This is an explicit remaining source-contract gate, not a runtime-only prerequisite. Required additional raw evidence must be bounded, strictly parsed, individually authenticated and bound to the existing source generation; a hash-shaped field by itself proves nothing. No arbitrary extra keys in `_DEPENDENCY_DOCS`. Use explicit per-edge required sets, not global optional documents. Source record identity must bind any additional raw evidence digests. Preserve v1 subject for unaffected edges. New notification group subject may use `dependent-source-input-offline-v2` with existing identity plus current inventory and additional raw document identities; no fallback to v1 proof of a changed contract. Do not choose final field set by omission of required service-specific evidence.

## 4. Flat companion closure without recursive binding or circular execution

Use immutable derived sets; braces below denote a set of IDs, not an ordered Apply sequence. Let L be all selected E136/E137 (must be nonempty for E065). Let K be `{E033}` iff sns is selected. Let H be `{E033,E034,E035,E036,E065,E066,E067,E138,E139,E140}` union L when Helix selected. Full H has 11 or 12 members. Use `_SOURCE_SELECTION` overrides only in current notification comparisons: E100 for E033/E034/E065/E136/E137/E138/E140, E101 for E035/E036/E066/E067/E139. Preserve existing other source family anchors. For E033/E035 independent key proof, E034/E036 role proof, E136/E137 log proof, and E066 existing operations proof, no new dispatch-dependent companions. E065 companions = L union K. E138 companions = `{E035}`. E140 uses independent route proof and actual adapter metadata, no E118 dependency. E067 non-Helix companions = `{E065,E066}` union L union K; E067 and E139 selected Helix final proof each require H minus self. Do not recursively call public bind_edge/bind_root from these comparison groups. One validated leaf table and one record comparison pass; a companion reused for both final proofs must have identical raw document identities and one same-edge approval, never a second edge's approval. Inactive extras are prohibited. Same-root companions must be part of selected requested phases. Cross-root observation set is exact union of all required companions minus local incoming active set. At full H, ops root has 7 obs-side incoming companions and obs root has at most 5 ops-side companions (including E067/E139 only if actually required by that comparison request); retain 8-entry and 4 MB group limits, 64 MB bundle limit, 26-root and 135-requested-phase limits. A request outside these bounded closures refuses, not expands global limits. No new orchestration or staged Apply; final proof cannot authorize an initial apply where output has not yet been created.

All selected leaves must agree on same consumer commit/tree, scope, profile binding and selection digest. Producer generations equal per root, not necessarily across distinct roots. Verify exact producer state identity from anchored context and both snapshot/readback. Reuse a same-edge observation in a second root only under existing repeated-edge identity rule; disallow independent edge approval/evidence reference collisions. Domain review reference reuse only under existing immutable same domain-review identity, not E118 edge approval or input/readback reuse. Preserve exact gate checks and `activation_permitted=false` in every result. Do not globally weaken `_storage_records`, `_source_limits`, `_bundle_projection` or `_bundle_limit`. Do not permit partially compared leaf table to return complete `READY_OFFLINE` for a required group.


---

# Appendix C — Resource inventory and Transport Readback

Source: `Portfolio_Codex_Preimplementation_Confirmed_Fixes_Batch11B_20261214_Internal_Resource_Transport_Readback_Contract.md` | Original SHA-256 `1e50050d42d365fcecfe8b2e809dac93d0f8ec8f5fef1d4380ab8612c86670df`. Selected technical sections retained; §10 controls.

## 1. Control, scope and precedence

Fixed base `a2ec3b1fa00cf34e34a8ff909c24fb2301bbc731`, tree `1e480809a7fe2727cc8a298157f7e30c6a81100b`. Read with Consolidated Closure Register R6 §§7–11, I08 Source Boundary, and Internal Compiler Binder Contract §§1–5. This document resolves the concrete readback data shape, owner mapping, comparison sequence and core policy-template selection for the first outstanding item in Compiler Binder §5. It supersedes inconsistent details only as explicitly stated. Do not change architecture, historical evidence, 26 roots, 140 planned edges, 71 predicates, 55 descriptors, 53 ordinary payload schemas, 113 source rows, six key domains, existing resource addresses, M2a or any guard. No independent push of six locked fixes. No test, import, lint, syntax check, Terraform command, CI, state change, credentials, real cloud or vendor call. New repository paths or writer permissions are not granted by this document.

Resolve rule-name conflict in older Delta03/06 versus R6 §8.2: the current names are `<project>-<environment>-rule-helix-forward` and `<project>-<environment>-rule-helix-dispatch`; do NOT create or admit an additional `-rule-helix-ingress` alias. The Access role remains `ops_helix_bus_forward`. E138–E140 payloads, selectors and graph from Compiler Binder §1 remain unchanged. E066 remains mandatory where selected and its operations-ref v1 stays unchanged. The default bus is not created. Distinguish a configured CMK on a classic EventBridge bus from encryption of AWS-origin service events: AWS documents that service-origin events use AWS-owned encryption on the bus. Do not claim that CloudWatch ALARM event content is universally CMK-encrypted merely from bus key configuration. Verify archive/queue and applicable rule configuration encryption separately. If controlling policy demands CMK protection for every AWS-origin event within the bus, report a genuine incompatibility, not READY.

## 2. Effective configuration projection and purpose derivation

Use the exact inventory envelope and profile-v2 subject from R6 §8.3 and Compiler Binder §2. All records below are normalized independent evidence, not new public tfvars schemas or service API wire shapes. `A` = reviewed account, `R` = ca-central-1, `P` = project + "-" + environment. `H` = Helix selector from authenticated selection. `digest` = existing canonical JSON digest; raw SHA256 separately covers exact UTF-8 bytes. Object keys are exact; `?` means a required field whose value may be JSON null, not an optional key. Boolean types are strict, numeric integer fields exclude booleans. ARN references must match actual resource owner and scope; construct names below for expected identity only. No fixture or synthesized actual evidence.

The independently acquired effective configuration projection for each root is a closed map over the following paths. Each path value is explicit null (independently observed absence) or a typed record; maps are exact actual keys, including non-Helix entries. Require the independent source configuration observation to prove completeness of the entire root input inventory and intended config. Never derive absence from null-gated checked-in defaults alone. For each record below, `configuration_sha256` is digest of the approved normalized effective configuration for that actual path, backed by independently authenticated raw evidence. No secrets, opaque configuration values or raw Terraform state in the evidence. The full projection raw document is the `notification_inventory_bytes` already defined. Its `configuration_projection_sha256` is digest of this closed projection, not hash of a list of selected purposes. Reject unknown keys, unknown selected lanes, missing metadata, or discrepancy between expected plan and actual source inventory. For a lane with unsupported current crypto template, include it in the projection and return BLOCKED; do not convert it to null or remove its selected purpose.

| Root / path key | Exact non-null record fields | Derivation |
|---|---|---|
| observability / `alarm_topic_design` | `topic_name,signal_id,configuration_sha256` | `obs.alarm-topic` iff sns route, require approved primary signal; expected topic name from reviewed design, not guessed |
| observability / `observability_signal_design` | `name,namespace,metric_name,dimensions,threshold,suppressor_arn,configuration_sha256` | primary signal only, R6 §8.1 exact metric and composite proof; no direct key consumer |
| observability / `event_integration_adapter` | map purpose -> `delivery_mode,source_topic_arns,source_event_rule_arns,alarm_topic_arn,queue_kms_key_arn?,table_kms_key_arn?,log_kms_key_arn?,destination_host,secret_metadata_sha256?,configuration_sha256` | exact key `helix` and H plus native mode -> four Helix purposes; other non-null map entries are independently selected unresolved crypto lanes, never ignored |
| observability / `configuration` | exact map `amp_workspace,observability_alarms,log_detection,synthetics_canary` -> nullable records `resource_name,configuration_sha256,key_arn?` | reject non-null legacy fixture branch for operational proof; future non-fixture typed prepared inputs need their own reviewed contract, not a v1 fixture promotion |
| observability / `cloudwatch_observability_addon`, `amp_ingest_identity`, `amp_query_identity`, `managed_grafana`, `log_analytics_collection` | each nullable record `resource_name,configuration_sha256,referenced_resource_arns,key_arn?` | require independent owner/child-resource inventory; not automatically CMK-covered. AMP identities alone are not key writers |
| observability / `log_stream_forwarder` | map actual purpose -> `destination,backup_bucket_arn,kms_key_arn,destination_secret_metadata_sha256?,configuration_sha256` | actual E115 lane, preserve existing policy/key scopes; additional independent typed crypto proof required |
| ops-automation / `operations_design` | null or exact keys `events,tables,policy_store,readback_workflow,maintenance,developer_schedule` | independently inspect all components; below defines each nested record |
| ops-automation / `ssm_runbooks` | `configuration_sha256,referenced_resource_arns` | non-null requires independent referenced data/role/key inventory, no automatic direct CMK |

Operations nested records: `events={name,retention_days,sources,pipe?,configuration_sha256}` where pipe is null or `{role_key,source_arn,configuration_sha256}`; `tables={approved_pitr_days,configuration_sha256}`; `policy_store={application_name,environment_name,profile_name,configuration_sha256}`; `readback_workflow={name,role_key,definition_sha256,configuration_sha256}`; `maintenance={window_name,approved_patch_cron,duration_hours,cutoff_hours,configuration_sha256}`; `developer_schedule` is the existing boolean, not an invented map. All except developer_schedule nullable. Preserve existing real input `operations_external_roles`, `operations_event_source_reference`, `operations_schedule_reference`, `operations_key_ref`, `operations_identity_ref` as individually verified referenced dependencies, not separate new resource selectors. Exact intended configuration for these references is required in their existing readback proofs. No actual value of any secret is recorded. The projection uses named plan keys, not Terraform variable renames. Check non-null legacy `configuration` of ops root separately as forbidden for operational proof; require observed absence in root inventory. Unknown prepared fields are blocked until schema updated.

Current core registry (14 purposes = existing 13 plus workflow). `ops.table.*` names are the actual unprefixed module table names, not guessed scoped variants. Scope proof includes real state owner and tags; names alone cannot prove unique ownership. `source_inventory_sha256` per root is digest of that root's complete normalized inventory record. `purposes` = sorted exact derived registry IDs for the selected covered branches. Any selected additional unregistered encryption-bearing purpose produces `TYPED_KEY_CONSUMER_UNSUPPORTED`, not a smaller successful list.

| Purpose | Owner | Domain | Expected identity / source |
|---|---|---|---|
| obs.alarm-topic | observability | ops | approved dedicated topic actual output |
| obs.helix.events | observability | ops | SQS `P-sqs-helix` |
| obs.helix.processing-dlq | observability | ops | SQS `P-sqs-helix-dlq` |
| obs.helix.lifecycle | observability | ops | DynamoDB `P-dynamodb-helix` |
| obs.helix.function-logs | observability | logs | `/aws/lambda/P-lambda-helix` |
| ops.event-bus | ops-automation | ops | EventBridge event-bus `P-eventbus-ops` |
| ops.event-archive | ops-automation | ops | archive `P-eventbus-ops`, actual ARN from owner; no replacement |
| ops.transport-dlq | ops-automation | ops | SQS `P-eventbus-ops-dlq` |
| ops.notification-topic | ops-automation | ops | SNS `P-eventbus-ops` |
| ops.table.findings | ops-automation | ops | DynamoDB `ops-findings` |
| ops.table.operations | ops-automation | ops | DynamoDB `ops-operations` |
| ops.table.analysis | ops-automation | ops | DynamoDB `ops-analysis` |
| ops.table.idempotency | ops-automation | ops | DynamoDB `ops-idempotency` |
| ops.readback-workflow | ops-automation | ops | Step Functions `P-sfn-approval-readback` |

Membership: obs.alarm-topic iff sns; four obs.helix.* iff H and exact selected adapter; four ops.event-* / transport / notification iff operations_design.events is non-null; four ops.table.* iff tables non-null; workflow iff readback_workflow non-null. E066 requires all six (bus + four tables + workflow) and policy-store dependency under existing source guard. Require the independently observed policy-store metadata to match the three named metadata-only objects; if any hosted/deployed configuration content is selected or discovered, it is a separate unresolved content-owner proof. No claim that service-owned metadata has CMK. Require complete independent inventory of AppConfig content/deployments and SSM/addon downstream resources before treating those paths as absent or metadata-only. CMK-dependent resources with AWS-managed plan remain BLOCKED, not converted to AWS-managed by design. Optional AMP, detector, Grafana, canary, pipe, scheduler and other adapters remain as in R6 §9: attributes known, complete service-policy/owner proof not yet supplied. Firehose/OpenSearch retain existing configured encryption and their selected additional proof. Do not remove any selected optional requirement to obtain acceptance.

## 3. E033/E035 exact raw observation contract

Resolve naming discrepancy with Delta06: use the existing `_lake_document(docs, field)` convention, so the pair is `key_consumer_readback_bytes`, `key_consumer_readback_raw_sha256` (not `key_consumer_readback_raw`). Add only for E033/E035 current v2, mandatory. Subject kind remains `dependent-key-consumer-offline-v1` from Delta06. Existing four `_DEPENDENCY_DOCS` required; no other edge accepts the new fields. Raw document max 131072 bytes under current `_lake_document`; if proof exceeds limit, fail closed and reconcile rather than expand limits. Exact top keys: `schema_version=1,scope,edge_id,selection_payload_sha256,profile_binding_sha256,consumer_commit,consumer_tree,producer_generation_sha256,consumer_state_identity,source_inventory_sha256,bindings,documents`. `producer_generation_sha256=digest({source_commit,source_tree,state_identity,payload_sha256})` from authenticated E033/E035 envelope. State identity consumer equals independently anchored actual selected-root state in profile inventory. `source_inventory_sha256` equals validated root digest in profile. `bindings` keyed by exact derived purpose IDs. Each record exact `resource_arn,key_domain,key_arn,resource_document,policy_document,key_metadata_document,permission_document,grants_document?` where final value null only for a template that does not require grants. All document identifiers are literal map keys referencing the independently evidenced document inventory below; no unreferenced records. Resource identity cannot repeat under multiple purposes; shared CMK document may repeat only within same immutable edge proof and domain.

`documents` is a closed map with keys equal to the set of referenced document identifiers. Each value exactly `{kind,raw_sha256,evidence_ref,document}`. `document` is the parsed normalized nonsecret observation; for this embedded form use canonical UTF-8 JSON bytes as its exact raw artifact, computed with the existing digest serialization (not pretty-printed outer file). This is a new explicitly defined normalized evidence format; independent collector must emit that exact standalone canonical record and have its raw hash anchored, not claim it is AWS wire bytes. Verify `raw_sha256=SHA256(canonical(document))`; independent context record `class=OFFLINE,status=VERIFIED`, actual scope, current expiry, exact subject and SHA, evidence ref unique within edge except immutable same-document reference. Raw outer document must also have its own distinct evidence ref. All nested evidence refs appear in the edge envelope evidence_refs and exact coverage checked; retain existing baseline snapshot/input/readback refs and prohibit cross-edge or other-operation reuse. If raw original API response is retained externally, collector receipt must bind its source and completeness; never include secret-bearing API responses in this structure. The comparator only reads already authenticated offline observations, not AWS. Do not accept a normalized proof from an unauthenticated caller or a self-generated summary.

Every document exact common header `{schema_version:1,scope,owner_root,source_commit,source_tree,state_identity,observed_at,valid_until,kind,body}`. Owner/root generation matches actual owner, not always KMS or consumer. Time check `observed_at <= now < valid_until`, no relaxation of existing expiry/gate rules. `kind` at outer record equals inner kind. Key metadata/body and policy/body below belong to KMS owner, resource/body to resource owner, permissions/body to actual role/resource owner, external grants to key owner with separately identified grantee. For external producer not in existing authenticated state/authority registry, fail closed until an existing approved external-owner proof is available. No synthetic state identity.

Closed body shapes for core services (keys listed are exact; lists sorted unique, maps exact keys):

| Document kind | Exact body fields and comparison |
|---|---|
| `kms-key-v1` | `key_arn,alias_name,key_manager,key_state,key_spec,key_usage,enabled,rotation_enabled` = selected key-ref, CUSTOMER, Enabled, SYMMETRIC_DEFAULT, ENCRYPT_DECRYPT, true, true |
| `kms-policy-v1` | `key_arn,base_policy,expected_policy,actual_policy,statement_digests` ; derive expected from authenticated preexisting base plus fixed templates in §4; compare actual canonical normalized policy; exact preserve all base denials; statement digests are sorted unique per new Sid. No generic evaluator of arbitrary IAM policies; unsupported effective condition or conflicting additional grant blocks |
| `sns-topic-v1` | `topic_arn,kms_key_arn,policy,subscriptions,publishers` ; compare owner and exact approved alarm publisher inventory, no Helix ingress subscription and no failure loop; subscription/publisher list must be complete |
| `sqs-queue-v1` | `queue_arn,queue_url,kms_key_arn,sqs_managed_sse_enabled,visibility_timeout_seconds,message_retention_seconds,receive_wait_time_seconds,redrive_policy?,redrive_allow_policy?,policy` ; require CMK, managed SSE false, actual queue identifiers, exact role/rule or redrive policy; compare approved settings; adapter 180/345600/20, processing DLQ 1209600 retention and byQueue allow only event queue; existing transport DLQ preserve approved baseline retention, do not infer default as proof |
| `event-bus-v1` | `event_bus_arn,kms_key_arn,policy?,archive_arns,rule_arns` ; exact approved actual bus policy (null only independently confirmed absent), complete archive/rule inventory, no new unapproved producer or routes |
| `event-archive-v1` | `archive_arn,source_bus_arn,kms_key_arn,retention_days,event_pattern,state` ; expected bus/key and approved retention/pattern, ENABLED archive; no replay authority |
| `dynamodb-table-v1` | `table_arn,table_name,key_schema,billing_mode,sse_type,kms_key_arn,sse_status,pitr_enabled,pitr_days?,deletion_protection_enabled,ttl_enabled,ttl_attribute?` ; actual KMS association and enabled, approved PITR; Helix keys dedupe_key/status type S and TTL expires_at, ops PK/SK type S except idempotency PK only, TTL false/null, deletion protection true; do not alter existing address or TTL |
| `logs-group-v1` | `log_group_arn,kms_key_arn,retention_in_days,log_group_class,deletion_protection_enabled` ; match actual lambda_workload output and selected approved config; bare group ARN, not stream wildcard |
| `sfn-workflow-v1` | `state_machine_arn,role_arn,definition_sha256,encryption_type,kms_key_arn,kms_data_key_reuse_period_seconds,state_machine_type,status` ; exact E066 workflow, fixed ASL, STANDARD, ACTIVE, CUSTOMER_MANAGED_KMS_KEY, 300; ACTIVE is service resource state, not authorization to start executions |
| `iam-effective-v1` | `role_arn,role_id,trust,inline_policies,attached_policies,boundary_arn?,boundary_version?,boundary_document?,effective_allowance_receipts` ; complete current role policy inventory and default versions, compare exact expected owned statements and existing boundary/approved owner proof. External roles require independent authorization, do not infer from name. Effective allowance receipts bind principal/action/resource/conditions and approved policy generation; no simulate result is treated as universally authoritative. Unknown SCP/session/explicit deny or unreviewed policy -> BLOCKED |
| `kms-grants-v1` | `key_arn,grants` ; each grant exact `grant_id,grantee_principal,retiring_principal?,operations,constraints` ; complete paginated ListGrants normalized current inventory, exact service-required grant operation set and constraint type with correct table/account or other service context. Unresolved grantee, ambiguous constraints or unreviewed broader grant -> BLOCKED. Do not create or revoke grants here |

Policy maps must be strict JSON objects with exact permitted IAM grammar; canonicalization sorts unordered action/resource/principal lists only where semantics are known, preserving `NotAction`, `NotResource`, condition operator and all original denials. Reject duplicate Sid, duplicate key, unknown statement constructs in new templates, `IfExists` or wildcard broadening. Do not implement a general IAM simulation engine. Actual authority comes from approved complete readback and existing independent evidence. A digest is not a permission receipt. Optional resource metadata fields remain unaccepted until their specific schema/template supplied. For shared documents across distinct E033 and E035 approvals use separate independent evidence records bound to each subject, not copy one approval reference; verify identical KMS generation and canonical contents in group consistency. If independent evidence acquisition cannot meet this, block; do not loosen reference reuse protections.

## 4. Core policy and identity derivation

Only existing KMS root/module composes CMK key policy; no extra key policy resource. Use R6 §9.4 typed intent with actual approved expected identities at configuration stage and actual readback separately. `notification_key_policy_design` remains null-gated, no arbitrary statements. Policy templates below describe newly owned additions, not replacement of existing base. Deterministic Sid `B11BNotification` + fixed purpose/template suffix, stable unique ordering. `Resource:"*"` is only for the owning key's key policy, IAM policy uses exact key ARN. Preserve existing data/logs storage composition and all base statements. Require supported documented condition context; lack of independently approved evidence means no successful source comparison. Do not introduce unconditioned service crypto grants as fallback.

| Template | Principal and exact action set | Conditions / decision |
|---|---|---|
| classic event bus and archive crypto | Service events.amazonaws.com; kms:GenerateDataKey, kms:Decrypt | StringEquals `kms:EncryptionContext:aws:events:event-bus:arn` = exact bus ARN, `aws:SourceArn` = exact bus ARN (AWS classic bus example); archive context uses source bus; separate DescribeKey service metadata validation statement limited to owning key as documented, not crypto context; independent actual archive readback |
| CloudWatch topic publisher | Service cloudwatch.amazonaws.com; kms:GenerateDataKey*, kms:Decrypt | SNS resource policy exact topic + SourceAccount + alarm ARN(s); key-policy source condition must be supported for the actual publisher path. Do not claim SNS topic policy proves KMS condition. If source context unconfirmed, no policy readiness; do not fall back to unrestricted CloudWatch crypto |
| EventBridge SQS target/DLQ publisher | Service events.amazonaws.com; kms:GenerateDataKey, kms:Decrypt | exact rule-scoped SQS resource policy; verify effective KMS SourceArn mapping on SQS path (AWS docs support SourceArn but example uses SQS source ARN, not proof for each EB call). Require evidence of supported actual condition for both forward and dispatch, no unconditioned fallback |
| Lambda queue consumer | actual adapter execution role; kms:Decrypt | exact queue key, approved actual IAM role and SQS permissions; no write to DLQ or replay. Verify source path condition in actual key policy/role receipt |
| forwarder logs | regional Service logs.ca-central-1.amazonaws.com; kms:Encrypt, kms:Decrypt, kms:ReEncrypt*, kms:GenerateDataKey*, kms:Describe* | ArnEquals `kms:EncryptionContext:aws:logs:arn` = actual bare group ARN, same existing log composition pattern; any separate caller DescribeKey only as applicable, not invented crypto grant |
| DynamoDB core tables | actual approved table provisioner and runtime roles only | existing approved key policy and constrained service grants; crypto operations and grants according to actual service need; independently compare exact `aws:dynamodb:tableName` and `aws:dynamodb:subscriberId` context. Never copy account-wide AWS-managed sample policy or give runtime CreateGrant. If exact creation grant principal/operations not approved, block rather than add broad grant |
| workflow | actual external workflow execution role; kms:GenerateDataKey, kms:Decrypt; separate authorized provisioning/readback identity | R6 §9.2 exact stateMachineArn context and applicable ViaService, separate DescribeKey; no permission mutation to external role; no StartExecution grant |

Official verification in this pass: classic bus encryption https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-encryption-event-bus-cmkey.html ; SQS source conditions https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-key-management.html ; SNS KMS https://docs.aws.amazon.com/us_en/sns/latest/dg/sns-key-management.html ; DynamoDB grant and encryption-context contract https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/encryption.usagenotes.html . The new Custom Event Bus API encryption protocol is not the classic rule-based lane used here. Do not substitute its `event-busv2` context. No claim that condition choices requiring representative runtime evidence are established by these examples. This is why full policy template closure is not claimed.

Access role integration: `service_identity_design.ops_helix_bus_forward={resource_name:P+"-rule-helix-forward",glue_tables:{}}`, exact event principal list `["events.amazonaws.com"]`, `service_source_arns` exact default rule ARN `arn:aws:events:R:A:rule/P-rule-helix-forward`. Extend existing service principals, role selector, expected-name and source ARN maps, not separate role resource. Trust existing shape `Version=2012-10-17,Statement=[{Effect:Allow,Action:sts:AssumeRole,Principal:{Service:[events.amazonaws.com]},Condition:{StringEquals:{aws:SourceAccount:A},ArnEquals:{aws:SourceArn:[forward_rule_arn]}}}]`. Runtime policy exact new Sid `PutHelixEvents`, Allow `events:PutEvents`, Resource list `[actual E138 bus ARN]`; derive expected deterministic bus name for intent without creating Access->Ops apply cycle. Match actual ARN in final readback. Existing `service_runtime` composition must not add S3/Kafka/log/metadata grants for this purpose. Extend `_SECURITY_SERVICES` and `_sec_service` explicit branch (before existing firehose default); preserve current shape and permission-boundary proof; compare expected normalized runtime policy content, not source policy hash alone. E036 existing identity-ref must contain this purpose and actual role. Do not widen external roles or passrole: future operator PassRole independent exact role, service scope and authorization. Role is not target identity for SQS. New role name `P-role-ops-helix-bus-forward`. Do not create if H false. Root `operations_external_roles` stays restricted to existing two purposes. IAM Source/permission writer fixed files `f74634282417c528eae7a3e65cd280e983e13aa2`, `11741c3121e8bdfb2e771a3b0f6bdcf27ffbe7d5`; actual boundary schema and role records stay unchanged.

## 5. E138/E139/E140 exact transport readback and group checks

E138/E139/E140 use existing `_DEPENDENCY_DOCS` pair formats. `source_readback.details` exact fields below. Resource/role readbacks referenced by digest must resolve to the independently acquired normalized documents from §3, and their specific expected owner/source generation and approval. Use one additional per-edge `transport_readback_bytes` / `transport_readback_raw_sha256` pair, mandatory only for E138/E139/E140 in current v2; same bounded document pattern (`schema_version,scope,edge_id,selection_payload_sha256,profile_binding_sha256,consumer_commit,consumer_tree,documents`), exact coverage of referenced docs, distinct approvals/evidence. Core same-edge identities and shared resource metadata canonical consistency are checked once at flat group comparison. Reserve all new refs and raw identities. No runtime credentials or URL credentials in proof.

E138 details exact `{event_bus_arn,transport_dlq_arn,failure_topic_arn,ops_key_arn,bus_document,archive_document,transport_dlq_document,failure_topic_document}`. First four equal payload. E138 `operations_helix_transport_candidate.transport_ref` from actual operations event_resources; source keys must match E035 ops CMK. Preserve existing `operations_notification_reference_candidate`. Add actual archive key output to event_resources, do not treat input as actual. Compare complete rule inventory, archive association, disabled Helix routes when present, and transport DLQ actual queue owner. No competing consumer, subscription, redrive-to-ingress, pipe source or processing DLQ alias. Actual absence of these connections must be independently observed, not assumed from intended policy. Need complete transport inventory receipt; if unobservable, block.

E139 details exact `{events_queue_arn,processing_dlq_arn,queue_kms_key_arn,function_arn,dedupe_table_arn,events_queue_document,processing_dlq_document,table_document,log_group_document,function_document,mapping_document,forwarder_role_document,mutation_secret_document,readback_secret_document,forward_rule_document,dispatch_rule_document}`. First five equal payload. Adapter module actual outputs reuse `module.forwarder.log_group_arn`, `.log_kms_key_arn`, `.execution_role_arn`, `.vpc_configuration` (confirmed actual owner outputs in lambda_workload/outputs.tf blob `3ea4e0f7209cd3a95f7fdd49180984ba153042bc`); no Lambda workload module edit needed to obtain those. Add these nonsecret actual outputs to existing adapter output only. Adapter main blob `dab95e4cdcb8e6eadb13d4c807173770bbcb9fd9`; existing names, queue and table keys/TTL as §2. Additional transport document bodies:

- `helix-function-v1`: `function_arn,execution_role_arn,log_group_arn,vpc_id,subnet_ids,security_group_ids,runtime,architecture,timeout,artifact_bucket,artifact_key,artifact_version,artifact_sha256,environment_config_sha256` ; compare existing 30s/python3.13/arm64, immutable S3 artifact version and approved nonsecret configuration digest, never export full env. Bind actual source queue, scope, tenant identity, credential ARN references and exact signal allowlist to prepared config as R6 §10. Require actual endpoint identity and environment evidence without fetching secret value.
- `helix-mapping-v1`: `uuid,event_source_arn,function_arn,state,batch_size,maximum_batching_window_in_seconds,function_response_types,maximum_concurrency` ; exact queue/function, Disabled, ReportBatchItemFailures. Preserve existing batch 10/window 5/concurrency 2 unless I04 timeout-budget design explicitly supersedes; no enabling. Runtime multi-request deadline remains I04 concern.
- `helix-secret-metadata-v1`: `secret_arn,key_arn?,owner_identity_sha256,current_version_id,version_stages,credential_purpose,tenant_identity_sha256,permission_receipt_sha256` ; actual metadata only, distinct ARNs for mutate/readback, AWSCURRENT and exact separate purpose, same reviewed tenant, external owner evidence required. No actual tokens/secret value/API call in Phase02.
- `helix-rule-v1`: `rule_arn,event_bus_arn,state,event_pattern,targets` ; `targets` exactly one map entry with exact `{id,arn,role_arn?,dead_letter_arn,retry_policy,input?,input_path?,input_transformer?}` ; last three must be null. Rule state DISABLED, pattern exact R6 §8.2; default bus real scoped ARN (not created), forwarding target E138 custom bus + role from E036; dispatch rule on same actual bus, target E139 queue, role null, both transport DLQ E138, max event age 86400 and retries 185. Target ID fixed `helix-bus` / `helix-queue` respectively, design identifiers only. Reject any extra target, transform, replay route, false scope, duplicate alarm ARN or mismatch. Both rule observations from actual Ops producer generation (not adapter producer generation). Complete inventory of rule targets required.
- `helix-transport-inventory-v1`: exact `bus_rule_arns,rule_targets_by_arn,queue_consumers_by_arn,sns_subscriptions_by_topic_arn,redrive_sources_by_queue_arn,pipe_sources_by_arn,archive_replay_authorized` ; require complete independent inventory and no extra consuming mapping on event queue, no Helix SNS source, no loop; archive_replay_authorized=false under closed draft. Add this document reference as `transport_inventory_document` to E138 and E139 details (final exact shape includes it). Any existing non-Helix connection must be independently approved, disjoint from these routes; do not delete it. No assertion of resource inventory completeness from AWS config alone.

Queue grants: existing adapter events queue policy `SnsSourceTopicsOnly` omitted when Helix SNS list empty, add `HelixDispatchOnly` Allow Service events.amazonaws.com Action sqs:SendMessage Resource exact events queue ArnEquals aws:SourceArn exact dispatch rule ARN; existing DenyInsecureTransport retained. Operations transport DLQ same allow for two exact rule ARNs, existing transport deny retained. Processing DLQ no EventBridge publish grant; existing byQueue redrive allow and deny remain. Operations failure SNS allows CloudWatch Publish for exact four adapter alarm names from current `dlq,backlog,errors,permanent`, actual ARN readback, plus independently reviewed existing disjoint publishers only. The primary alarm is not a failure alarm. Dedicated topic only primary signal if sns. Separate KMS proof from resource policy as §4. Do not add processing DLQ to target DLQ configuration. Require no unauthorized publisher or competing consumer in complete actual readback.

E140 reuse `_o23_network` and `_o23_paths` exact existing validators; do not call the PagerDuty-only `_o23_input`. Generalize `_o23_domains` internally by explicit expected selector (default existing `and.pagerduty=true`) with existing full catalog domain/evidence checks; do not weaken PagerDuty hardcoded FQDN constraint. For Helix require exactly one selected `optional.bmc_helix=true` route, literal tenant DNS host only for this route, no wildcard/suffix and same host for mutate+readback; other approved route selectors still independently validated. Other route review records may be same immutable domain review identity, but E118/E140 edge approvals/evidence distinct. Exact consumer fields for comparison_only: `{vpc_id,subnet_ids,allowed_hosts,delivery_mode,endpoint_url}` with allowed_hosts=[reviewed host], delivery_mode=bmc_helix_v2, endpoint_url exact HTTPS origin + `/events-service/api/v2.0/events` (no credentials, query, fragment, proxy, redirect, alternate port). `details` = existing `_o23_input` expected firewall readback keys (including full route_paths, domain_inventory_sha256) plus `{helix_route_id,adapter_function_document}`. Compare exact source route/policy/endpoints, all private subnet paths as existing helper, no alternate NAT or IPv6 route, actual E139 function subnets subset of protected private set, same VPC and exact SG approved egress (TCP443 only and no unapproved ingress). Require separate `helix-network-identity-v1` doc `{vpc_id,subnet_ids,security_group_ids,security_group_rules,route_paths_by_private_subnet}` and add `network_identity_document` to E140 details. Validate actual SG rules against intended existing adapter rule; AWS API endpoint access paths must be independently approved, not inferred from SaaS hostname. Require exact protected route and identity metadata, no bypass. Bind actual credential origin to same reviewed host in I04. `_source_limits` currently forbids URL strings; allow only this field-specific validated endpoint in consumer fields, do not relax recursive global string restrictions or permit arbitrary URL-bearing payloads. Use comparison-only (never a tfvars projection from observed route).

All transport docs are verified before declaring a leaf COMPARED; check cross-edge equalities in flat H only after all required leaves validated. E138 cannot depend recursively on E139 readiness; use actual approved route inventory as its own observation and compare with E139 in final group. For leaf-level independent evidence generation distinguish an identical owner generation from actual per-edge approval. E140 cannot require E118 or accept PagerDuty fallback. Bind readback raw digest and canonical digest and exact sorted document evidence refs to `dependent-source-input-offline-v2` for current seven new/updated notification edges with additional observation documents, maintain historical subject for unaffected edges. Add fields to `_source_records` and `_bind_bundle` identities and repeated-edge verification; evidence records exact subject including existing prerequisite digest, scope, selection, profile and source generations. All readback document identities within limits; failure returns BLOCKED. No opaque proof or boolean ready claim bypasses this.


---

# Appendix D — Lifecycle, API Authority, Release and Elastic Runtime Integration

Source: `Portfolio_Codex_Preimplementation_Confirmed_Fixes_Batch11B_20261215_Internal_Runtime_Integration_Contract.md` | Original SHA-256 `15ff5fb375847cf4cfeaaaea1c9873758b228c54ae65422f4c15454d1ae71e2d`. Selected technical sections retained; §10 controls.

## 2. I04 — lifecycle continuity and effective route binding

### 2.1 Intermediate state transport (controlling refinement of R6 §§8.2,10.1–10.2)

The previous ALARM/OK-only filter cannot track ALARM → INSUFFICIENT_DATA → OK or OK → INSUFFICIENT_DATA → ALARM. Include `INSUFFICIENT_DATA` in the exact state-value list of BOTH existing-design Helix rules (forward and dispatch); all other pattern conditions remain unchanged: same scoped account/region, aws.cloudwatch, CloudWatch Alarm State Change, exact selected composite alarm ARN and expected state-transition detail. Keep rule names from Resource Transport §1, disabled state, single targets, transport DLQ separation, no transform/replay and exact scope. SNS primary actions and suppression behavior do not change: no insufficient-data SNS action. INSUFFICIENT_DATA is a watermark-only event, not an incident creation or recovery, not a new vendor route, not a new alarm or new resource. This is an explicit delegated design refinement, not a claim that the source has been edited. Keep E067 signal inventory, E138/E139 schemas and edge count unchanged; replace only the expected rule state list in the current transport readback comparator. Validate readback against the full exact pattern on both rules.

`_normalize_helix_record` admits all three state values in current and previous state, requires actual previous timestamp strictly earlier than current, retains all existing origin, scope, queue, alarm, time and strict JSON restrictions. Do not allow same-value events to initiate a mutation; an exact stored duplicate is harmless only under the existing verified-state rules. Unknown state or missing intermediate delivery is not repaired from a reason string, current vendor status, arrival time or an invented predecessor.

### 2.2 Concrete record and transition semantics

Extend R6 §10.2's existing proposed non-TTL control record, before any deployment, with required `open_transition_utc` (UTC six-fraction-digit timestamp or explicit null). `last_transition_state` now admits ALARM, OK, INSUFFICIENT_DATA. It describes the last verified *source transition*, independent of `disposition` (incident state). `generation_sha256` is derived from immutable incident identity and the actual opening ALARM timestamp, not later watermark changes. Keep original canonical identity / PK / SK, claim UUID, positive revision, generation and accepted/reconciled IDs. `open_transition_utc` and generation identity are immutable within an incident generation, including close and watermark-only transitions. A new open after verified CLOSED increments generation and sets new open timestamp/hash; no legacy migration. An optional pre-first-incident baseline record is NOT created under this proposal: absent record can admit first ALARM only if separately reviewed baseline and actual predecessor establish no existing incident; first OK or INSUFFICIENT_DATA without an existing record is partial failure for baseline reconciliation. Initial-state coverage therefore still depends on a real baseline provisioning contract.

Before any transition, strong GetItem, validate exact record fields/ownership and disposition invariant, prove predecessor from both state value and normalized previous timestamp, require strict monotonic timestamp. Existing CAS expression includes revision, generation, generation hash, disposition, claim; also require persisted last_transition_state and last_transition_utc from validated preimage. Full item replacement only; revision increments once; no UpdateItem/DeleteItem/new table. Identical duplicate of most recent verified transition may acknowledge; equal timestamp with conflicting state, unknown older transition, or newer event whose predecessor does not equal the persisted watermark fails closed. Conditional failure means no mutation. An ambiguous CAS result is not authorization to send. Re-read and compare exact complete claim before single mutation. Do not use a TTL lease or automatic claim takeover.

| Valid current disposition | Incoming contiguous state | Action / result |
|---|---|---|
| No record | ALARM from independently proven incident-free baseline | claim initial generation and one CREATE under R6 |
| No record | OK or INSUFFICIENT_DATA | partial failure; baseline required; no vendor mutation |
| OPEN_RECONCILED | INSUFFICIENT_DATA | CAS watermark only; maintain same open ID/generation/disposition |
| OPEN_RECONCILED, prior watermark INSUFFICIENT_DATA | ALARM | CAS watermark only; existing incident remains open, no duplicate CREATE |
| OPEN_RECONCILED | OK | independently re-read exact effective owned open ID, claim CLOSE, one PATCH, reconcile CLOSED |
| CLOSED | INSUFFICIENT_DATA | CAS watermark only; preserve closed generation and vendor ID |
| CLOSED, prior watermark INSUFFICIENT_DATA | OK | CAS watermark only; retain CLOSED, no PATCH |
| CLOSED | ALARM | verify no unresolved legacy incident, increment generation, claim CREATE, one POST |
| OPEN_CLAIMED / CLOSE_CLAIMED | any newer state | no advancement/send; independently established quiescence and reconciliation required |
| OPEN_ACCEPTED / CLOSE_ACCEPTED | identical owned transition | bounded read-only reconciliation of same accepted ID, then CAS if uniquely verified |
| OPEN_ACCEPTED / CLOSE_ACCEPTED | different transition | no new mutation or watermark advance; finish owned reconciliation separately then redrive eligible later event |
| Any | invalid, missing predecessor, unproven older or conflicting transition | partial failure, existing DLQ and explicit reconciliation; never manufacture continuity |

The table is applied only after predecessor check; identical duplicate is handled before that check for verified states because its previous timestamp is older than the current watermark. In all ambiguous states, identical duplicate is not successful delivery. Preserve no-TTL durable CLOSED watermark. Do not introduce a generic event-history ledger. Standard SQS may reorder or fail to deliver transitions; this design fixes contiguous intermediate-state handling, not arbitrary loss or exactly-once/liveness guarantees. If a requirement mandates autonomous recovery of lost events, the existing standard-queue/no-new-store architecture and unverified authoritative history reader do not prove it; keep that requirement OPEN rather than declare coverage. Existing partial failure and DLQ are the boundary.

### 2.3 Effective security binding (metadata only, not runtime grant)

Reuse the exact E139 `helix-function-v1`, mapping, rule, transport-inventory, secret-metadata and E140 network-identity documents from Resource Transport §5; no duplicate competing observer. `HELIX_ROUTE_JSON` remains R6 §10.1's closed object. Define `_helix_route_binding` as an internal comparator in existing binder, not a new interface/edge or runtime authority issuer. Its inputs are authenticated selected profile and the complete flat H leaf table, independently anchored observation `helix-route-security-offline-v1` and existing security-runtime observations. The normalized route-security body has EXACT keys:

```
{schema_version,kind,scope,consumer_commit,consumer_tree,
 selection_payload_sha256,profile_binding_sha256,bundle_sha256,
 notification_inventory_sha256,edge_bindings,route_config_sha256,
 execution_role_document,mutation_secret_document,readback_secret_document,
 function_document,mapping_document,forward_rule_document,dispatch_rule_document,
 transport_inventory_document,network_identity_document,
 key_policy_documents,baseline_document,ownership_document}
```

`schema_version=1`, `kind=helix-route-security-offline-v1`. `edge_bindings` is exact map over H with each value `{source_commit,source_tree,state_identity,payload_sha256,input_sha256,prerequisite_bindings_sha256}` from verified actual leaf/result (null prerequisite only where none). No caller-supplied READY results. Each document reference is `{evidence_ref,raw_sha256,canonical_sha256}` with actual independent raw UTF-8 JSON bytes provided using existing bounded evidence acquisition channel, hash verified against independently anchored context, exact semantic shape from the named contract. Same immutable evidence already reserved inside a bundle may be referenced as lineage only, not reused as a new approval or independent proof; new route subject's evidence and approval are disjoint. Check scope and all source/consumer generations, raw bytes and canonical digest, actual route config digest (constructed from exact validated values, not arbitrary env). Match actual dispatch rule, queue/function, mapping disabled, allowed composite ARN, exact single tenant FQDN, security group, subnet paths, separate mutate/readback secret identity/version, key owner and role policies. No event source, secret, principal or region fallback. Check complete no-extra-publisher/consumer/replay topology, no competing vendor writer. Rebind same actual profile and bundle, never accept a caller boolean, a hash alone, generated fixture, or self-authored policy as proof. Compare effective current role permission and resource-policy/grant proofs; I03 unresolved statements prevent positive route result. Result carries identity/hash/`activation_permitted=false` only. Existing activation guard remains and operator execution still separately gated. Lambda must have independently provisioned reviewed route/config/permissions and baseline; it may not interpret an offline comparator result or arbitrary env receipt digest as permission to activate. No alternative `deliver()` path bypassing CAS.

Baseline document shape: `{scope,route_id,tenant_identity_sha256,alarm_arn,baseline_state,baseline_transition_utc,legacy_inventory_document,owned_incident_inventory_document,observed_at,valid_until,owner_review_ref}`. Incident absence requires independently authenticated complete legacy and current tenant visibility, exact alarm/route scope and no preexisting unowned/matching unresolved event; empty search alone is not enough. Ownership document: `{tenant_id,route_id,writer_principal_id,reader_principal_id,reader_user_id,writer_permission_document,reader_permission_document,visibility_document,exclusive_writer_document,observed_at,valid_until}`. Reader and writer identities distinct; no raw tokens or secret values. Actual tenant permission, baseline, visibility, effective ownership, and deployed route provisioning still lack an authenticated acquisition path in the available source; this shape does not magically prove them. I04 therefore remains end-to-end OPEN, not because the intermediate-state algorithm is unspecified.

## 3. I05 — typed operation and receipt composition

R6 §10.3–10.4 and Delta07 control the exact purpose list, paths, methods, one-mutation subjects, shared private journal mechanics, AP-/OP- namespace and preserved Handoff constructor. Do not change marker format or existing `_begin` exact method/type checks. One actual exclusive writer session must cover fresh read, final comparison, consume, immediate dispatch, postcondition; local lock is supplementary only. No generic execute(request), no credentials in observation records, no CLI user-provided callback, no default trusted context. Before-send refuses stale or revoked authority, changed preimage, wrong client/tenant/target/credential identity, unbound caller, reused ID or unavailable actual external exclusivity. All current CLI and provider activation gates remain false.

For the common `vendor-operation-observation-v1` in R6 §10.3, replace unspecified owner leaf structure by exact keys:

```
owner = {tenant_id,parent_id,resource_id,owner_identity_sha256,
         inventory_document,visibility_document,writer_document,
         credential_identity_document,owner_review_document}
authority_identity = {authority_id,reader_principal_id,writer_principal_id,
                      target_sha256,lease_id,lease_epoch,issued_at,expires_at,
                      authority_receipt_document}
action = {method,api_operation,target,nonsecret_parameters}
```

`parent_id` and `resource_id` are required keys, null only for purpose-specific nonapplicability or verified create absence. These are normalized identifiers, not raw credential values. `authority_receipt_document` and other document references use the same reference shape in §2.3; read raw documents via the existing independently anchored trusted context, verify exact subject, raw/canonical hashes, scope, issuer and lifetime. Require target digest from exact typed target, immutable tenant identity, actual reader visibility and exact authorized writer session; both approval and external writer lease must be valid at dispatch. Mere `lease_id`/epoch and local exclusive lock cannot establish a remote fencing guarantee. Do not fabricate one for a vendor. Current/desired/action must come from existing client-specific validated state/plan builder, not arbitrary caller dict. Compare identical canonical effective preimage after rate-limit/OAuth/SDK initialization; timestamps may advance but authority/target/config may not. Consume via existing durable namespace only after actual plan comparison; consumed-but-unsent remains spent. NOOP requires actual equality and no consumption. Any remote response uncertainty produces RECONCILIATION_REQUIRED, not permission to retry.

### 3.1 Client integration and required normalized evidence

For each purpose, existing trusted host supplies current documents and separate raw owner/authority receipts. Actual complete inventories require pagination termination proof, unique stable IDs, tenant scope, and list/detail consistency. Existing client specific request and response allowlists remain exact. Canonical document bodies below are additional observation requirements, not API wire formats.

| Client | Independently observed current document, exact keys | Required comparison / effect |
|---|---|---|
| SonarQube | `{origin,organization,project_key,project_id,project_inventory_sha256,gate_id,gate_inventory_sha256,gate_assignment_inventory_sha256,gate_builtin,gate_default,condition_inventory_sha256,new_code_configuration,managed_state_sha256}` | Existing `read_state`/`plan_calls` result recomputed; all projects/gate assignments visible and owned custom gate, first pending operation only; target condition/project/gate actual ID. Post-read exact changed field plus unchanged unrelated managed fields. No ownership from name. |
| AppDynamics | `{origin,account_id,application_id,application_name,application_inventory_sha256,health_rule_inventory_sha256,policy_inventory_sha256,target_detail_sha256}` | Complete independently authenticated app/rule/policy lists and actual detail, existing equivalent comparator, immutable update ID, disabled payload. Read/auth refresh before final check; after check no wait/refresh. |
| Sumo Logic | `{origin,organization_id,collector_id,collector_name,collector_inventory_sha256,source_inventory_sha256,target_detail_sha256}` | Complete hosted collector and source inventory, exact source name/absence, paused complementary Polling source only, existing managed-field comparator. Detail by accepted ID independent of create response; no update/delete/unpause. |
| Datadog subscriber | `{scope,sts_account,sts_arn,sts_user_id,lake_arn,subscriber_inventory_sha256,owned_subscriber_id,owned_subscriber_arn,owned_role_arn,source_pairs_sha256,tags_sha256,disjoint_source_review_sha256}` | Existing list/get/tags comparisons, complete pagination <=100 as current, independently approved other subscribers, create only when owned ID absent. No Secrets Manager client on stage 1. |
| Datadog notification | subscriber document above plus `{subscriber_status,subscriber_endpoint,notification_absence_document,target_role_document,passrole_document,secret_metadata_document,endpoint,header_name,http_method}` | Actual owned READY, no endpoint plus independently established notification absence, exact site URL, POST and DD-API-KEY, effective target trust/PassRole and AWSCURRENT secret owner/version. No raw API key in evidence. |

Nullable resource-specific fields only for verified absence; independently referenced inventory must be actual closed document (not a hash-only assertion). Existing bounded client parser/plan rules supply detailed record schemas. Required visibility and ownership beyond existing parser remain explicit external proof requirements; no inferred all-visible from HTTP 200, list count, or accepted result. In particular complete Sonar gate assignments, AppDynamics tenant-wide inventory, Sumo complete list/detail and external exclusive writer enforcement are not established by available source. No declaration of a supported positive authority path for those without a real reader/owner provisioner.

### 3.2 Datadog single-context correction

Fixed source `cicd/security-lake/configure_datadog_subscriber.py` blob `faad241014437e0b2ff6e3724106354de681584e`, lines184–337 and current CLI. Existing `clients(stage,cfg)` produces context, but stage functions independently call `trusted_context` and `read_key` calls it again. In trusted programmatic path construct exactly once; pass keyword-only `context` to `create_subscriber`, `create_notification`, `read_key` and existing `inspect_subscribers`; no fallback creation, no context substitution. Before stage execution validate actual bound client object identity, STS identity and scope, exact purpose/stage, same approved immutable cfg digest, host/lease identity and stage-specific dependency/authority. `read_key` requires exact context from notification stage and same bound secrets client; AWSCURRENT response ARN, VersionId, VersionStages exact metadata and existing DD payload remains exact single field `api_key` as current source; do not confuse Helix reader secret. Return secret in memory only; no secret on stage 1. Compare current absence and identity once more immediately before one SDK mutation, consume once and mark dispatched. No generic `create_subscriber_notification` call path without this context.

`get_subscriber` currently exposes subscriber endpoint/status; neither proves effective authorization header, target role, or secret version used by notification. A returned `subscriberEndpoint` matching request proves accepted endpoint only. Preserve `NOTIFICATION_CREATED_UNVERIFIED`; an independently readable effective configuration and actual matching target-role/secret-use receipt is necessary for VERIFIED. Do not assume a missing notification detail API, expose key value, create/delete to probe, or treat CLI state as live proof. This is an actual source/acquisition blocker; do not close I05 by adding an unconditional refusal and calling it implemented. No change to actual native DD ingestion residual boundary.

## 4. I06 — post-artifact and bootstrap comparison contracts

Preserve R6 §11.2 exact pre-build observation and its separate subject; existing ECR publisher owner and six locked edits unchanged. The existing `selection_contract.py` blob `890754e86b661093623049ec160d51b50ddef42e` lines296–386 proves actual operation input fields, including promotion side, build_commit/tree, render `build_source_commit`, lock and digest, and Flux tenancy without app/image. Current actual DEV-only profile comparison and guard remain. Build before artifact must not require E135 or K8s application pull credentials. Do not add new public CLI activation or pass trusted observations via arbitrary environment paths. Existing `_profile_refs`, `_operation_bundle`, `_compare`, `inspect_operation` and `require_trusted_selection` remain the caller boundary.

Post-artifact `artifact_observation` is EXACT `{observation_bytes,observation_sha256,approval_ref,evidence_refs}`; raw max 4 MB, bounded strict UTF-8 JSON, canonical identity separately recomputed. Accept only alongside required actual dependency bundle/security observation and only the supported post-artifact operations from Delta07. Normalized document keys:

```
{schema_version,kind,scope,app,purpose,lane,operation,consumer_commit,
 consumer_tree,selection_payload_sha256,profile_binding_sha256,bundle_sha256,
 security_observation_sha256,repository,repository_generation,
 image_ref,artifact_digest,manifest_document,source_provenance_document,
 signature_document,attestation_documents,artifact_owner_document,
 checked_at,valid_until}
```

schema_version=1, kind=`application-artifact-observation-v1`. Repository identity from actual owner and same lane (ECR application output; JFrog E135 actual application repository), never E056 mirror. `repository_generation` exact `{root,source_commit,source_tree,state_identity,output_selector,snapshot_raw_sha256}`. `image_ref` exact side-specific immutable input (`source_ref`, `target_ref` or `image_ref`), `artifact_digest` exact suffix, actual repository equality and source generation; reject tag-only references or wrong scope. `manifest_document` normalized `{repository,image_ref,manifest_digest,media_type,manifest_raw_sha256}` with actual registry raw manifest bytes; hash raw bytes and compare digest, not canonicalized JSON. `source_provenance_document` normalized `{repository_full_name,build_commit,build_tree,artifact_digest,build_identity_sha256,source_receipt_sha256}` with verified source identity; compare build_commit/tree when operation supplies both, build_source_commit for applicable render/record, otherwise independently reviewed source provenance bound to exact artifact and operation subject. Do not equate consumer commit with build commit automatically. `signature_document` normalized `{artifact_digest,issuer,certificate_identity,verification_receipt_sha256,verified_at}`; enforce exact reviewed signature identity/issuer from current inputs and existing signer policy, actual authenticated independent verification receipt (not a claimed true flag). `attestation_documents` exact required purpose-dependent set from existing candidate verification policy; each document binds actual subject digest, actual predicate type and independently verified receipt, no skipping SBOM/vulnerability verification where currently required. Artifact owner record binds actual repository/registry owner, immutable artifact and complete ownership review. Actual raw signature verification is not performed by a metadata equality check; independent trusted verifier acquisition still needs real implementation/provisioning. Missing raw or receipt, wrong digest, stale/expired proof, unknown field or wrong operation refuses.

Combine with existing `security_observation` and `bind_security_runtime` recomputation. For current v4 subject extend v3 with security raw/canonical hash, exact sorted security purpose IDs, artifact raw/canonical hash and repository generation digest; independent evidence refs across prebuild, artifact, operation, security and bundle; same existing reserved-reference exact-repeat rules inside the same proof only. Derive operation reference sets, validate exact scope/profile/selection/commit/tree and current actual bundle; no reuse of prebuild approval for postbuild. Preserve historical v2/v3 comparisons for their historical semantics only; they cannot satisfy new required v4. Actual artifact and signature receipt verification must exist before any positive v4 comparison. All returned results offline, activation false. Promotion-target selector correction remains required but does not make STG/PROD eligible: current target comparison remains BLOCKED, no synthesized scope or environment exception.

`flux-tenancy`: separate `bootstrap_security_observation` envelope identical four keys to artifact observation, no app/purpose/application image, digest, E135 or app secret. Normalized exact body:

```
{schema_version,kind,scope,consumer_commit,consumer_tree,
 selection_payload_sha256,profile_binding_sha256,bundle_sha256,
 parameters_sha256,contract_sha256,inventory_sha256,boundary_sha256,
 cluster_identity_document,locked_mirror_document,
 namespace_inventory_document,rbac_inventory_document,
 policy_inventory_document,protected_bootstrap_document,
 ownership_document,checked_at,valid_until}
```

kind=`flux-bootstrap-security-observation-v1`, version1. Four parameter/contract/inventory/boundary digests must equal existing `_validate_inputs` `flux-tenancy` fields; exact E102/E056/required protected-bootstrap closure as Delta07. Cluster identity document `{cluster_arn,cluster_uid,issuer,api_endpoint_identity_sha256,owner_review_sha256}`; lock inventory compares exact E056 locked repositories and actual reviewed image lock digest, no application registry grant; namespace, RBAC, policy and protected-bootstrap docs require complete normalized manifest inventory (GVK, namespace, name, owner/UID, spec digest) compared to the already reviewed actual protected-bootstrap inventory and exact operation parameters, not an arbitrary namespace list. No create-only deployment proof from nonexistent resources. Bootstrap subject binds raw/canonical observation, bundle identity and separate approval refs. Compare actual generation and complete effective permissions, not candidate desired manifests as live readback. Return offline proof only. Unsupported/unknown ownership, no actual protected-bootstrap reader or receipt is BLOCKED. This does not authorize applying manifests or runtime credential issue.

Existing workflow, CodeBuild buildspec, renderer, release_lock and promotion callers must consume these exact authenticated observations before the respective security decision, preserve current gate and no login/auth before authority. Pre-build independent runner proof, effective policy, post-artifact verified signature/attestation transport and bootstrap inventory acquisition remain unsupported by a concrete trusted provider in available source. Do not implement a generic CLI JSON switch or auto-generated observation to satisfy them. I06 remains OPEN; these are concrete comparison inputs, not an executable authority chain.

## 5. I07 — Elastic normalized mapping and exact rule comparison

Use R6 §11.4 class-specific KQL and fixed package 2.10.1. No change to E113 historical `security-lake-ref` v1, no Actor Account substitution, no raw CloudTrail fallback, no new rule or native vendor scope expansion. Current `elastic_stack_config/main.tf` blob `3affe5a008f98417d60ba25ab1a5b9d55799e4a8` lines164–184 confirms `type=query`, `language=kuery`, `enabled=true` behind root null gate, `from=now-15m`, `to=now`, interval 5m, max_signals100, exact security stream index, author `<project> platform team` and sorted union project/environment/rule tags. Compare full effective rule config and actual tenant/space/owned rule IDs independently. Correct the R6 rule-set record by requiring exact additional `type,to,name,description,author,tags` fields; no omitted fields via digest-only equality. The three existing keys, risk/severity (73/high,99/critical,73/high), names, description and tags from fixed external-services module remain. Actual `enabled=true` readback may be verified only after separately authorized provisioning; no rule creation/enabling in Phase02, no source guard relaxation. Keep E113 as transport proof only; new detection comparator requires separately authenticated E113-bound proof and current selection, profile, scope and generation. No claim of data coverage from package installation alone.

### 5.1 Independent source mapping evidence

`mapping` in R6 is not proof by itself. Bind the following exact `mapping_observation` body through existing trusted context with raw and canonical digests, separate evidence refs:

```
{schema_version,kind,scope,lake_binding_sha256,package_version,
 source_schema_version,source_population_document,field_caps_document,
 pipeline_document,mapping_samples,coverage_review_document,
 management_feature_field,management_feature_value,
 recipient_field,recipient_fallback_field}
```

kind=`elastic-cloudtrail-mapping-observation-v1`, version1. Require package 2.10.1 and independently verified source version matching documented OCSF 1.1.0 contract; don't silently accept another version. Selected source population is independently derived from actual E113 subscriber source names/accounts/regions and source version, not assumed Management only. Exact literal management field/value candidate `ocsf.metadata.product.feature.name` / `Management`; field caps and actual normalized samples must establish this value and field usable in KQL. Recipient candidate fields are only `cloud.account.id` and fallback `ocsf.unmapped.recipientAccountId`. No user-configurable arbitrary field/expression, no actor account or ARN. If actual mapping incompatible, return BLOCKED; do not loosen query. Require actual installed package/pipeline/template readback, approved field semantics and independently observed source-to-index provenance. Field caps establishes field queryability/type, not semantic mapping.

Each mapping sample record EXACT `{sample_id,source_record_document,indexed_record_document,source_identity,normalized_identity}`. Source identity `{event_id,recipient_account_id,actor_account_id,actor_type,event_category,event_name,event_source,aws_region,source_class}`; normalized identity `{event_id,cloud_account_id,unmapped_recipient_account_id,actor_account_id,actor_type,product_name,product_vendor,management_feature,operation,service_name,region,class_uid,event_kind,dataset,namespace}`. Nullable only for legitimately absent fields proven by original raw observation (recipient identity required for supported cases; nullable actor account not substitute). Documents sanitized independently without losing identity fields; verify event correlation/provenance using actual source-to-normalized receipt, not sample name. These are normalized evidence schema fields, not a claim that a particular indexed field name for event_id is proven; if no reliable correlation exists, mapping proof cannot pass. Validate each exact source value against actual normalized field record: dataset/namespace scope; class string 6003/3001/3002 as appropriate; CloudTrail/AWS; management category, operation, service, region and actor type; normalized recipient identity must equal original recipient even when actor differs. If primary account present it must equal recipient; if fallback also present it must agree. If primary absent require independently proven fallback equal recipient. Conflicting values, missing mapping or unrecognized class are coverage failure, not a silently ignored positive. Require at least one independently observed representative of every supported class and each used recipient branch, cross-account actor≠recipient cases, and exclusions (other account/region, non-management, pipeline error, missing operation, root ConsoleLogin, nonroot). Coverage review must prove mapping for the supported source population, not merely finite positive examples. No synthetic rows represented as observed evidence. Negative events establish exclusion behavior, not successful positive data mapping. Require independently approved explanation of source population/class/recipient mapping completeness; sample inventory cannot establish universal completeness by itself. If only primary mapping exists, require reviewed proof all supported recipient-bearing records map there; do not claim the fallback usable if unobserved, and do not silently rewrite the accepted query contract.

### 5.2 Detection comparison

Recompute the exact common KQL and class-specific clauses from R6 in existing external-services module, with exact scope, fields and expected query digest. Compare actual tenant/space IDs, installed package/pipeline/template, dedicated Fleet config and E113 subscriber/queue/role/source/namespace/parse identity, stream field caps, actual three rule IDs and complete effective rule settings above, raw evidence and owner review. Use the existing independent evidence context, separate approval subject `elastic-security-detection-offline-v1`, exact E113 binding digest, new mapping and rule raw/canonical hashes and reserved refs. Unknown field, tenant, version, unsupported mapping branch, unproved sample population, wrong rule or ownership is BLOCKED; never accept a self-generated query or matching desired hash as an actual rule readback. The normalization comparator is now specified; authenticated sample acquisition, source-to-index semantic proof and actual tenant/installed Fleet evidence remain unestablished. Do not declare I07 closed by a permanently blocked placeholder. Keep supported native Elastic design in Internal; the other three native vendor lanes remain in Native-Residual, not moved here.


---

# Appendix E1 — Helix API and independent readback protocol

Source: `Portfolio_Codex_Preimplementation_Confirmed_Fixes_Batch11B_20261214_Closure_Delta_05.md` | Original SHA-256 `00b87a4a0f6b201bb7b0e090e9e5c3e009ee32bf95114b48ee02d583b45cfe35`. Selected technical sections retained; §10 controls.

## 2. D3-B accepted protocol and exact local contract

Primary references consulted: BMC Helix Operations Management 26.2 Event management REST API (raw document search and individual event update), https://docs.helixops.ai/bin/IT-Operations-Management/Operations-Management/BMC-Helix-Operations-Management/bhom262/Policy-event-data-and-metric-data-management-endpoints-in-the-REST-API/Event-management-endpoints-in-the-REST-API/ ; BMC Helix Portal 26.4 authentication API, https://docs.helixops.ai/bin/Helix-Common-Services/BMC-Helix-Portal/BMC-Helix-Portal/helixportal264/Role-based-access-control-management-with-the-REST-API/Access-and-authentication-for-the-REST-API/ . The combination is a supported-source design target subject to review of the installed tenant's actual API versions. Do not treat documentation examples as live tenant evidence or reproduce example tokens.

### 2.1 Credential / identity / transport

Use the existing forwarder Lambda and exact scoped Secrets Manager references. Mutation retains its existing ingestion credential; one separately provisioned user-level read credential uses a strict JSON object with exactly `access_key`, `access_secret_key`, both nonempty bounded strings. Keep tenant ID, user ID, principal ID, approved origin, API version, reviewed visibility/permissions receipt and both secret references as independently anchored non-secret configuration metadata, not self-asserted fields of the secret. Read-only user requires actual `core.events.view` and complete visibility for this adapter's event inventory, no mutation authority. Separate cache/custody per credential ARN; don't reuse the mutation cache. Only `GetSecretValue` at AWSCURRENT for the exact new ARN, with the actual ARN/version and scoped existing CMK access independently compared; no secret listing, wildcard or new domain. No token/credential/response body in logs, Terraform state, DynamoDB, output, evidence, exception text or CLI. Fixed HTTPS origin and exact paths, no ambient proxy, redirects, arbitrary query or alternate origin; retain TLS validation. A separate origin is not implicitly admitted. Reject missing/mismatched identity, expired or incomplete authority, unexpected format, duplicate keys and oversized bodies. No refresh flow or durable token storage.

Login POST `/ims/api/v1/access_keys/login`, request object exactly the two credential fields. HTTP 200 JSON response: require documented `tenant_id`, `user_id`, `principal_id` exact match to independently reviewed expected identity; extract nonempty bounded `json_web_token` (three nonempty base64url segments, no whitespace); reject malformed types, duplicate keys, missing required fields. `token` is a refresh token, never use/store it. Known `tenant_name` is descriptive, not authority. Allow non-authoritative documented server metadata only; do not accept new auth claims as privileges. Use token only as Bearer on same origin msearch. No local unverified JWT claims are proof of identity or authorization. Obtain a new initial access token per bounded invocation if needed; no automatic mutation retry due to token expiry. Existing API Key POST/PATCH remains isolated and cannot call msearch by substituting its own key. No token broker.

### 2.2 Generation correlation and exact request

For the new Helix EventBridge lane, keep incident correlation stable, and separate each incident generation: incident SHA-256 over compact deterministic UTF-8 JSON `["helix-incident-v1", project, environment, partition, account_id, region, alarm_arn, tenant_id]`; generation SHA-256 over `["helix-generation-v1", incident_sha256, normalized_alarm_transition_time]` where time is the actual ALARM transition from the validated source event, normalized to UTC with exact precision and no rounding. `source_identifier` sent in POST is the 64 lowercase hex generation digest, not the stable incident hash. This is a deliberate design refinement over the old `_vendor_key` use for Helix; preserve generic/PagerDuty behavior and key namespaces. Never take recovery's own transition time as the generation of the incident it closes; use the current persisted reconciled open generation after a strict increasing watermark check. Old same-key rows without generation/tenant authority are legacy; do not silently adopt or overwrite them. Unresolved historical incidents require independent reconciliation before migrating that source. Reject same-time conflicting transition, stale OK for a later ALARM, missing transition identity, and unrecognized alarm ARN. Scope upstream event dedupe by validated source transition identity, not SQS MessageId alone. Stable incident, generation, delivery, vendor ID remain four distinct identities. Existing single-table CAS plan remains (Delta 03); no TTL on unresolved claim, no implicit reuse of expired lease.

Exact read request body, compact single-line JSON, `POST /events-service/api/v1.0/events/msearch`:

```json
{"size":2,"query":{"bool":{"filter":[{"query_string":{"analyze_wildcard":true,"query":"source_identifier.keyword:<64 lowercase hex generation digest>"}}]}},"sort":{"creation_time":{"order":"desc","unmapped_type":"boolean"}},"script_fields":{}}
```

The angle-bracket text is a specification placeholder only, never a live string. Substitute only an internally derived validated 64-hex digest. No status filter (would hide duplicates or closed events), no fuzzy search, caller query, wildcard, or user-provided time window; use size 2 to expose ambiguity. BMC documents the raw query form and source_identifier.keyword. The size 2 constraint and generation encoding are local design decisions. Keep search bounded by existing request/response limits and Lambda remaining time. A search limit or a restricted tenant can conceal events; never use incomplete results as proof of absence. If vendor retention/policy removes a required event, refuse and reconcile.

### 2.3 Exact comparison / transition behavior

Parse strict JSON; require outer HTTP 200 and `responses` list of exactly one result, nested status 200, `timed_out` false, `_shards.failed` zero and successful equals total (skipped shards may be a subset of successful), `hits.total.relation` equals `eq`, count is nonnegative integer, returned hits count equals total for success. Zero results are not proof an ambiguous POST did not happen; two/more, incomplete count, partial result or inconsistent metadata refuse. For a successful unique result require exact `_source.source_identifier`, `_source._tenant_id`, nonempty `_source._identifier` with safe single path-segment grammar `[A-Za-z0-9_.:@-]{1,256}` excluding dot segments, exact reviewed ordinary EVENT class representation, known state and expected generation/ownership. This lexical grammar is a conservative local allowlist; unsupported vendor ID representation must refuse rather than be guessed. Do not use `_id`, message similarity, display ID or the ingress response as fallback. Require matching actual effective event ID before any PATCH; if a policy merged into a different ID, only independently reviewed exclusive ownership and generation match can reconcile; otherwise quarantine. A closed hit is never treated as an open event. Documented field/enum variations or tenant-specific class representation require explicit versioned review, not permissive fallback. No proof of tenant visibility from search response alone; separately review full-scope permissions and policy before runtime enablement.

Open: preflight reviewed route and identity; claim; POST v2 one EVENT; validate acceptance response and record ID in CAS; fresh search reconciles the one effective open event. Recovery: validate transition generation and freshness; fresh read matches current owned Event ID and nonterminal eligible state; CAS claim; immediately compare identity and state before PATCH `{"status":"CLOSED"}` on exactly one encoded safe Event ID at `/events-service/api/v1.0/events/<id>`; success requires HTTP 200, documented string statusCode `200`, `successfullEventIds` exactly the single requested ID and no failure entries; mark CLOSE_ACCEPTED only. Fresh read then requires same generation/tenant/ID and CLOSED before terminal CAS. Do not set `_identifier` on POST; vendor docs warn of overwrite risks. If write response is ambiguous or readback fails, preserve claim/accepted state and block new mutations for incident; subsequent processing may only perform bounded read-only reconciliation and a verified CAS update, never resend mutation automatically. Do not treat temporary absence, 400 already closed, 207, timeout or 5xx as verified success. No distributed exactly-once claim; exclusivity with external writers is a prerequisite. API acceptance and effective state remain distinct. A new generation cannot overtake an unresolved previous one. For genuinely late events after closed generation, use persisted monotonic watermark and refuse conflicting history; don't resurrect old generation. Keep reviewed tenant policy and access receipts separate from transport evidence. No live checks performed.

## 3. Phase graph: retain 140-edge candidate, explicitly split execution concerns

Confirmed fixed `run.py` blob `c1a67780ab315f12fb8088d14e14e0aa59486a4f` lines 544–608 executes root-wide plan/apply, not phase-targeted applies; only separate existing artifact publish route has a narrowly scoped target. Do not add general `-target`, allow new root execution, bypass `require_legacy_dependent_absent`, or weaken saved-plan/approval checks. The existing handoff is offline and the bundle uses current producer generation per root. Its phase labels do not perform Terraform partial applies. Keep E138 ops base -> obs base and E139 obs base -> ops dispatch as comparison dependencies; E136/E137 and E140 as Delta 04. A future separately authorized deployment must perform ops base with dispatch configuration null, acquire actual base output; then obs base/signals, acquire actual queue/alarm output; then ops dispatch from fresh generation. Reacquire and rebind all affected evidence after state changes; cannot use stale pre-dispatch state as current source, assume future output, or conflate phase ordering with execution. A final offline bundle can bind the one current generation per producer after both sides are independently observed, not mixed state versions for one root. The staged operational application and reapproval mechanism is Q3 execution scope, not implemented/authorized by this delta; any source contract relying on pre-existing phase execution must remain blocked. Keep M2a null, dispatch disabled. No new orchestrator, state backend, root or module owner.

### 3.1 Telemetry owner projections (fixed)

E136 actual owner output `platform.log_group_arn` (root outputs.tf blob `7e49c04cf05bc0334eb1a1cd1bf1230b1b398325`, line 16) maps to `{"log_group_arns":[arn]}`; preserve root file read-only. E137 actual child values `module.lambda_workload.log_group_arn` and `module.http_api.access_log_group_arn` (stack outputs.tf blob `9586395bbf2902f2f076ee331a2ac7064dc3e57a`, verification fields lines 50,66) forward sorted distinct actual two-element list through new stack `telemetry_log_groups_candidate` and same root output from `module.serverless_api.telemetry_log_groups_candidate` (root blob `5b4095372ba20a1896b6cb6c86c5f5699eea41e9`). Payload exactly `log_group_arns`, no resource reconstruction from names. E065 v2 union from independently bound selected E136/E137, routes sorted subset `eventbridge`,`sns`, topic actual iff SNS else null, no empty union, no `:*` policy suffix. Preserve explicit v1 history and current v2 ID separation (Delta 02). E067 actual composite alarm output and registered signal IDs only; E066 unchanged. A root/phase missing where required refuses; no fake ready output. This fixes the source selectors and data shape, not all graph compiler and receipt migration details.

### 3.2 Material inherited CMK predicate blocker (do not suppress)

`infra/catalog/capabilities.json` blob `c68b3ce049ca273c931c3a2edd0dc677d2be1590` defines `key_consumers.observability` and `key_consumers.ops-automation` as OPEN; `_predicate_status` in binder blob `3e6136e8c7f364ee79079263feca990fd9b3efb2` lines 1287–1295 returns TYPED_KEY_CONSUMER_PENDING for this atom. Existing E033/E035 use it. Under customer-managed profile the selected routes cannot simply assert READY by setting a flag, adding an ops CMK ARN, or forcing a predicate TRUE. D2/D3-A/D3-B require a concrete typed per-resource policy/readback closure; this is an actual source prerequisite, not just a missing tenant value. Preserve OPEN semantics for unrelated consumers. Resolve only the selected Observability and Operations key-consumer contracts with exact resource/purpose/key ownership and independent readback; if the existing compiler cannot accommodate the typed evidence without a versioned profile extension, specify that extension before allowlisting. Do not add a parallel edge to bypass E033/E035, mutate legacy fixture digest, or disable encryption. No blanket marking of all key consumers as implemented. Full Internal edge/predicate/interface counts remain provisional pending this closure and the E138–140 register. E136/E137 source projections are concrete; profile migration is not finalized.

### 3.3 EventBridge policy boundaries (documented requirements)

Use existing ops CMK. AWS official EventBridge key permissions include DescribeKey, GenerateDataKey and Decrypt; data crypto statement limited to actual intended custom bus encryption context `kms:EncryptionContext:aws:events:event-bus:arn` and exact bus/source restriction; DescribeKey separate, not gated on encryption context. Do not copy an apparent SourceAccount ARN formatting issue in AWS example; account conditions use exact account ID where applicable. Queue-policy writer remains existing queue owner; default rule and custom dispatch rule exact ARN grants only on existing standard ops transport DLQ, custom dispatch rule only on adapter events queue; no DLQ-to-input redrive. Keep the two failure lanes distinct; independently verify queue encryption, service KMS conditions and no conflicting consumer. Ref: https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-encryption-key-policy.html and https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-rule-dlq.html . Policy statement exact final conditions and target retry configuration still need freeze against owner and provider source; no wildcard grant or unreviewed policy replacement.


---

# Appendix E2 — Typed common operation authority and release proof

Source: `Portfolio_Codex_Preimplementation_Confirmed_Fixes_Batch11B_20261214_Closure_Delta_07.md` | Original SHA-256 `7ab3928bc36a904ff363b88e8491dcd4f50f6a0d2a83798963d368d1ac93a7ce`. Selected technical sections retained; §10 controls.

## 2. D5 implementation contract: typed authority, private journal primitive

### 2.1 Shared claim mechanics (same existing host source; no new journal)

Extract only the current durable marker body from `TrustedHandoffHost.consume_authorization` into private internal `_claim_approved_operation` in `handoff.py`, called exclusively by existing handoff path and new purpose-specific vendor host. It takes an internally derived immutable subject and already authenticated private session object, not a user-provided callback returning success. Preserve `_begin`, `_consume_plan`, `_consume` public signatures and exact Handoff purpose pair. Preserve `_directory`, `_file` checks (Linux, actual absolute private path outside repository/temp/run/dev, owner, mode 0700, no writable parent/symlink, fd identity, regular 0600 one-link files), lock `journal.lock`, `LOCK_EX|LOCK_NB`, `O_NOFOLLOW|O_EXCL`, ap-/op- markers, fsync both files and directory, readback bytes/inode, reread independent approval before claim and after claim, no marker deletion on failure. Both consumers use same approval ID and operation ID key space with no purpose prefix. Subject digest and authorization digest remain in marker, never credential or API body. Preserve old receipt exactly and refusal/ambiguity semantics. `journal_ambiguous` means no execution, no retry, independently reconcile on same durable store. No claim that local lock enforces remote exclusive writers. Do not expose public generic consume method. Existing host lifecycle remains exact; new separate typed host cannot pass itself as TrustedHandoffHost. No arbitrary import path or plugin loader. Reuse preflight canonical/strict helpers without weakening their semantics.

Vendor context is one instance per exact mutation, immutable purpose, fixed client type, scope, operation id, approved target and nonsecret desired metadata. Independent authenticated observation reader, approval reader, credential acquisition capability, exclusive writer capability, and clock are mandatory; reader outputs are not accepted from config files, env flags, CLI, or caller-provided READY summaries. Host deployment/authentication of those channels remains an external prerequisite; source must provide enforceable contract and default-refuse without it, not a dummy success reader. Do not create new daemon/remote service/CLI. Direct execution remains disabled. No credential acquisition until existing activation gate and the separate read/credential capability checks succeed; no mutation before durable consumption. Read-only lookup or token acquisition never consumes mutation approval; cannot mint one. Credential values stay in memory, never passed into canonical subject, diagnostics, files or marker. No external mutation using a raw unbound Client method. All final checks must happen after waiting/rate-limiting/token refresh, immediately before request transmission, not only before building an entire reconcile plan. If current facts drift or expiry/revocation occurs after consumption, refuse dispatch and retain markers. One consumed operation cannot issue another request. Post-read requires separately authorized read capability, not second mutation. Preflight compare may happen again without mutation; no automatic retry after send or uncertainty.

### 2.2 Subject and exact purpose/action table

Retain v0.99 `vendor-operation-runtime-v1` field set: `kind,purpose,operation_id,scope,consumer_commit,consumer_tree,selection_payload_sha256,profile_binding_sha256,dependency_bundle_sha256,security_observation_sha256,vendor,tenant_id,api_version,origin,target,owner_identity_sha256,current_readback_sha256,desired_sha256,action_sha256,evidence_refs,authority_identity`. Require exact fields, bounded strict JSON, actual readback/approval anchored independently, current local source generation, 64 lowercase hex digests, 40 lowercase hex Git identities, purpose-specific exact target (below), canonical HTTPS origin (no userinfo, path, fragment, query, redirect or implicit proxy), no raw credentials. `security_observation_sha256` nullable only for a purpose with no security-runtime requirement proven by the selected operation contract, not because observation was missing; `dependency_bundle_sha256` must be a verified applicable bundle digest or explicit null only when no dependency bundle applies. Evidence refs sorted unique and disjoint from approval ID and unrelated lanes. Approval format existing exact five keys `{approval_id,status,subject,issued_at,expires_at}`, separate trusted raw digest, status APPROVED, TTL 1..900, no expired/revoked/replayed. No arbitrary action path. `action_sha256` binds canonical `{method,api_operation,target,nonsecret_parameters}` generated by fixed client, and exact request-body bytes digest where nonsecret. For secret-bearing DD notification bind exact credential reference/version stage and role, never digest the secret value or include raw authorization header. Final wire body derived from approved action + separately retrieved scoped credential only. `owner_identity_sha256` covers actual immutable owner/tenant/parent and exclusive-writer proof, `current_readback_sha256` covers complete strict normalized preimage, `desired_sha256` covers exact expected postcondition. Bind source/API version and tenant, no default edition equivalence. Record `NO_CHANGE`, `ACCEPTED_UNVERIFIED`, `VERIFIED`, `RECONCILIATION_REQUIRED` as distinct outcomes; only independently verified postcondition may be VERIFIED; failure before dispatch does not imply remote rejection; network/parse/5xx ambiguity no second send.

| Purpose (fixed new identifier) | Existing method/operation | Typed target identity and precondition |
|---|---|---|
| sonar.project.create | POST api/projects/create | exact project key, approved name absent in complete search; exclusive namespace |
| sonar.gate.create | POST api/qualitygates/create | exact gate name absent under reviewed administrator visibility |
| sonar.condition.create | POST api/qualitygates/create_condition | owned non-built-in/non-default exclusive gate, exact metric absent |
| sonar.condition.update | POST api/qualitygates/update_condition | same gate, existing immutable condition id and metric, exact current op/threshold |
| sonar.gate.select | POST api/qualitygates/select | owned project key and exclusive gate name; exact previous assignment |
| sonar.new-code.set | POST api/new_code_periods/set | owned project key, exact prior period type/inheritance |
| appd.health-rule.create / appd.policy.create | POST existing RESOURCE collection | immutable Controller account/app ID, exact collection + desired name absent from complete inventory, enabled=false |
| appd.health-rule.update / appd.policy.update | PUT existing RESOURCE collection/id | same immutable app/collection + owned positive id, exact current state and desired disabled payload |
| sumo.cloudtrail-source.create | POST /api/v1/collectors/{collector-id}/sources | immutable deployment and hosted collector ID, desired name absent, Polling paused, approved complementary source, not native Security Lake |
| dd.lake.subscriber.create | AWS SecurityLake CreateSubscriber | exact lake/account/region/source pairs/subscriber name/owner and complete inventory absence; no Secrets Manager client |
| dd.lake.notification.create | AWS SecurityLake CreateSubscriberNotification | existing owned subscriber ID/ARN/role, READY and notification absent, exact site HTTPS endpoint, target role and PassRole, secret ARN AWSCURRENT |

The target object for each action contains exactly the relevant fields above, with absent resource represented by explicit null id and absence evidence, not a guessed id. Each client must validate its exact method/path and parameters via its existing desired/config builders; future operations not in table refuse. No Delete, unpause, shared gate/default change, generic HTTP execution, or native Sumo source using legacy schema. No approval consumption for NOOP. Sonar `plan_calls` remains proposal-only; recompute first pending action from fresh `read_state`/ownership, compare exact first action, no use of stale multi-action list. Add `ProxyHandler({})` and no redirect; do not interpret 404 alone as proof of absence. AppD `reconcile` currently prepares all pending actions then sends in a loop; change to one approved mutation per context, reacquire complete inventory and individual current id, keep `_RATE_LOCK`, final approval/identity check after delay and token refresh inside `_exchange` immediately before dispatch. Client OAuth read/token capability distinct from mutation. Sumo keep post_attempted guard, bounded full list checks, separate future owned detail readback; create acceptance may not prove desired source fields; endpoint not logged. DD eliminate second `trusted_context` acquisition: `clients(stage,cfg,*,context)` and `create_subscriber(...,*,context)`, `create_notification(...,*,context)`, `read_key(...,*,context)` must use same exact sealed stage context, bind actual securitylake/secrets clients and STS Arn/UserId, preserve endpoint/profile/no-proxy/temporary credential checks, one total SDK attempt. `read_key` only allowed in notification context after reviewed absence and target role check; reacquire absence/current identity before consuming; check revocation immediately before SDK send. Do not log response containing key. Replace unconditional stub with explicit typed capability check that refuses absent unprovisioned host; not an env toggle. Existing CLI invocation without trusted host remains refused. Do not change activated workflows.

Unclosed D5 items: exact live administrator/edition ownership readback contracts for Sonar, AppD complete inventory and action ownership, secure host acquisition/credential integration and DD effective IAM/notification independent readback. Those must remain explicit prerequisites; no claim of full client source completion merely from the typed boundary. Native Sumo source and Datadog normalized detection remain residual, distinct from existing complementary/configuration APIs.

## 3. D6: pre-build, bootstrap, post-build and promotion separation

### 3.1 Pre-build (`image-build`)

`image-static` retains existing v2 pure source/profile comparison and never accepts dependency/security/build observation. `image-build` retains existing `_roles`, E104, E093 iff JFrog, DEV-only and exact `_validate_inputs` (repository/build_commit/build_tree, no image_ref). Add sole permitted extra key `build_security_observation` to the existing observation shape, mutually exclusive with dependency_bundle/security_observation. Closed object `{observation_bytes,observation_sha256,approval_ref,evidence_refs}` with bytes <=4M, SHA256(raw), sorted unique refs; same anchored context and now, scope, selection/profile/consumer identity. Add pure private comparator `_build_security` in selection_contract.py, no provider SDK, shell, external read or credential acquisition. Bind candidate source and independent raw current and review documents separately, using exact evidence digest and role/purpose, expiry, reviewed commit/tree and state registry LOCAL generation (no derived-name proof). Source and current records have closed versioned shape with `scope,app,purpose,lane,repository,producer_root,source_commit,source_tree,state_identity,producer_output_name,producer_output_path,repository_identity,builder_identity,transport_identity`; use exact producer root and selector below; review pins source SHA and exact expected current, current source generation must equal independently anchored state registry. `repository_identity` and `builder_identity` contain nonsecret metadata and policy/readback digests, not actual auth material. Missing evidence returns BLOCKED; malformed, contradictory, stale, unknown fields or generation refuse. Compare exact observed repository to inputs and existing application_repository; check actual builder trust/policy/role identity and applicable route/TLS/transport proof, not just name, proposed ARN, or caller assertions. Keep distinct build identity from CodeBuild reader and cluster pull identity.

| Lane | Repository source selector | Builder/source evidence |
|---|---|---|
| amazon_ecr | `registry` root, `artifact_reference_candidate.application_repositories.<purpose>` | actual repository_arn and repository_url, app-specific ECR repository permission + required registry auth token policy, GitHub OIDC provider/issuer/audience/subject and reviewed workflow identity, boundary and independently reviewed role/policies; no new role by inference |
| jfrog_artifactory | `artifactory` root, `artifactory_repositories_candidate.candidate.local` and `artifactory_oidc_candidate.candidate.github/groups` | actual local repo key, exact approved host and path, existing GitHub provider name/audience, immutable mapping claims `sub=repo:<reviewed_repo>:environment:image-publish` and `workflow_ref=<reviewed_repo>/.github/workflows/image-supply-chain.yml@refs/heads/main`, permissive=false, non-admin/non-auto-join publish group, exact repo-level READ/WRITE/ANNOTATE target and no other permissions/DELETE/MANAGE/admin, existing token lifetime and OIDC route/TLS readback. Mapping and permission docs read independently, not implied by group names. |

JFrog fixed module already exposes `identity_mappings` but root output does not include it; extend root candidate with mapping names if exact allowlist permits, not a new provider/writer. Do not claim app path isolation from existing `**`. ECR application writer role owner/source remains to be pinned (existing workflow `ECR_PUBLISH_ROLE_ARN` is input, not proof). Exact structured trust/permission validation for ECR and JFrog independently anchored policy readback remain source closure items; no opaque SHA standing in for permissions. Never require E135, actual digest, future artifact, K8s E102, registry pull config, or E056 from this comparator. No pre-build credential retrieval or login. Extend v2 subject with `kind=selection-build-security-offline-v1`, build-security raw/canonical observation SHA and `repository_generation_sha256`; compare exact independent operation and security approval/evidence (all pairwise disjoint), operation evidence must cover actual security observation digest and derived proof. Preserve all v2/v3 historical schemas; old v2 build comparisons cannot be used as build-security proof.

### 3.2 Post-artifact v4

Retain existing `dependency_bundle={root_phases,observation}`; accept `security_observation={security_observation_bytes,security_observation_sha256,approval_ref,evidence_refs}` only for supported post-artifact DEV operations and only alongside dependency bundle. Reuse actual binder.bind_security_runtime with EXACT same raw bundle observation, root_phases, expected_scope and clock; no caller-supplied result. Check returned status SECURITY_BOUND_OFFLINE, activation_permitted false, exact scope/consumer_commit/tree/bundle_sha256/profile_binding_sha256/selection_payload_sha256, exact raw and canonical security digest, sorted purpose IDs. Derive refs from security request, from every operation selection envelope, top profile, bundle.reserved_refs, and operation evidence; require pairwise disjoint security and operation refs with prior families; intentional repeated bundle-internal refs only under existing exact repeat rules, never cross-purpose reuse. Subject extends v3 fields with `kind=selection-operation-offline-v4`, `security_observation_raw_sha256`, `security_observation_sha256`, `security_purpose_ids`. Operation evidence must cover bundle digest and actual security digest. Return safe metadata only, no secrets, no commands, no activation; do not discard runtime blockers. V2/v3 historical summaries not a substitute for v4. For app artifact proof, require exact actual app repository inventory as above (not E056 locked repos), plus immutable digest/owner/signature/scan evidence appropriate to existing operation. Prebuild approval is not postbuild evidence; not the same subject or writer credential.

Phase seed table for new v4, not a change to Terraform execution order:
- All DEV app post-artifact comparisons: registry:selection-bound (E104), platform-addons:selection-bound (E102), platform-addons:prerequisites (E055/E056 + selected KMS/access/backend edges), E056 REQUIRED_SELECTED; JFrog adds artifactory:selection-bound E093 and platform-addons:jfrog-app-bound E135, only actual matching app digest. ECR forbids E135 and non-null Artifactory host. Include producer generations for all active edges.
- Workload render/release: add platform-addons:protected-bootstrap (E057) and platform-addons:workloads (E059, E060 when Argo), Argo adds platform-addons:argo-ready (E058). Sample API requires observability:selection-bound E100; dbt requires data-warehouse:selection-bound E095. `database=true` requires database:selection-bound E096, database:resource and database:compute-bound, active exact DB companion closure. Existing Vault selection requires platform-addons:vault-bound E119 and vault-config:configured actual producer; bind its selection and current ownership. Preserve existing Splunk/OpenSearch log-failure E115, Splunk E114, PagerDuty E117/E118 pairing only in selected Event Adapter lane; no E117/E118 for independently verified Alertmanager lane. Actual route_context source, not caller Boolean. When selected deliveries exist, add security-baseline:selection-bound E105 and observability:selection-bound E100 even if app=dbt. If Helix selected and relevant operations/credentials are in scope, require the exact finalized Helix bindings, not E118 reuse. Do not demand unrelated SIEM activation merely to compare an app release. `image-deploy` remains direct Helm refused; comparison uses app post-artifact registry and required selected credential/security context, never authorizes deployment. Promotion-source DEV uses same app artifact registry proof with source_ref, not target_ref. Promotion-target or STG/PROD source returns BLOCKED until separately implemented current scope registration; do not synthesize an STG/PROD context. `_operation_bundle` JFrog comparison switch `{promotion-source:source_ref,promotion-target:target_ref,other:image_ref}`; guard field validity by existing operation schema.
- Phase list canonical order from bound profile; no caller-supplied arbitrary expansion or fallback to missing predicates. Include same-root mandatory producer phases for each selected phase, include required cross-root companion edges through existing bundle mechanism; recursively require producer phase present/earlier in independently bound profile, not implicitly a new write/root apply. Exact required seed and derived closure only, no unrelated extras. All active incoming edges and companions must be bound; missing/blocked predicate or source generation blocks; false predicates admit no observation. Exact profile anchor per root (E102/E104/E100/E105/E095 etc.); never reuse another root's selection envelope. Final root_phases and observation sets must be computed from actual current catalog, with existing `_bundle_phases`, `_source_companions`, and `bind_handoff_bundle` validation, not a new graph or selector. Final exact phase/companion integration for new B11B catalog remains to be checked after E136–E140 and typed key/identity contracts are fixed. Current `bind_security_runtime` may reject valid intended new role purposes until explicit source/permission rules exist; do not add a generic principal escape.

### 3.3 Flux tenancy, promotion and caller boundaries

`flux-tenancy` remains no app/purpose, no image_ref, no E135, E102 and protected-bootstrap, Kustomize required; do not route through app `_sec_registry` or force JFrog application credential. Add separate bootstrap-only proof subject `selection-bootstrap-security-offline-v1` requiring actual E056 locked private mirror and platform bootstrap identity/namespace/policy ownership, no application secret/pull grant. Required platform-addons selection-bound/prerequisites/protected-bootstrap, same active incoming/companion binding rules; use common pure security record validation, not weakening app binder. Need exact bootstrap readback schema (namespace/policy/RBAC/artifact inventory) and scope of existing ownership; currently source gap, so return BLOCKED until implemented. No app readiness claim from bootstrap proof.

`promote.py` already constructs independent source and target requests and denies actual execution unless both pass the existing guard. Preserve that boundary and use exact side-specific observations, distinct approval/evidence across environments. Current DEV-only comparison means full promotion remains BLOCKED; never infer target proof from source, or compare target against DEV context. Keep legacy v2/v3 offline read path, no activation. `image-supply-chain.workflow-candidate.yml` has static/build/deploy `require` before credential issuance, and JFrog/AWS OIDC branches; preserve disabled candidate and guards. `release_lock.py`, `render_workloads.py`, `promote.py` and delivery buildspec must continue failing closed without independent observation; no generated fake fixture as operational observation, no direct shell/login before approval, no workflow enable or token issuer. Actual trusted host-to-caller acquisition schema remains to be established, not an optional bypass. Existing CLI not proof of ready-to-run. CodeBuild read lane remains separate from publishing/promotion and cluster pull. Existing ECR/JFrog artifact and signature guard remain.


---

# Appendix F — Targeted KMS evidence resolution

Source: `Portfolio_Batch11B_Internal_KMS_Evidence_Resolution_20261215.md` | Original SHA-256 `3b2abb0505fe49805959c6780c10449c50f9400a3587d6f1fbf034c19a0b0b17`. §10 controls.

## 2. Evidence resolution

| Contract | Supported by retrieved AWS documentation | Decision / limitation |
|---|---|---|
| AMP cryptographic encryption context | The prose says `aws:amp:arn`; the example context, example conditional policy, GenerateDataKey and Decrypt example CloudTrail request parameters use `aws:aps:arn`. | Adopt `aws:aps:arn` as the expected cryptographic context, matched to the actual same-scope workspace ARN. Remove the spelling ambiguity only. This is documentary evidence, not a deployed observation. |
| AMP grant | The service creates grants on behalf of the provisioning principal; documentation has a CreateGrant example, but that example does not include a constraint field in its request parameters. | Do not infer the exact constraints of all three grants from the cryptographic context. Preserve provisioning/reader/writer separation; require actual approved principal, grant operations and constraint evidence. Do not automatically create a second key or replace an existing workspace. |
| DynamoDB CMK provisioner | The customer-key section identifies Encrypt, Decrypt, ReEncrypt*, GenerateDataKey*, DescribeKey and CreateGrant; grant section identifies the table-specific encryption context. | Separate the existing approved provisioning authority from runtime data-plane roles. Use explicit existing role identity, scoped ops key and DynamoDB-mediated permissions; do not copy the broad AWS-managed-key policy. The documented cross-region example does not establish global-table requirements in this DEV single-region lane. |
| DynamoDB grant comparison | Documented context keys are `aws:dynamodb:tableName` and `aws:dynamodb:subscriberId`. | For each exact selected table, compare independently read grant constraints to actual table name and account, key ARN, grantee, operation set and existing approved provisioning authority. A grant ID or hash alone is insufficient. No unconditional runtime CreateGrant. Do not add permission to revoke a live service grant as part of normal lifecycle handling. |
| CloudWatch -> SNS | SNS KMS documentation identifies the CloudWatch service principal, publisher crypto permissions and generic confused-deputy controls. CloudWatch's alarm-notification page establishes alarm SourceArn and SourceAccount for the SNS resource policy. | Keep exact alarm ARN and account in the SNS resource policy. Do not equate that resource-policy evidence to proof of KMS request context. Existing strict KMS conditional design remains a candidate requiring path-specific evidence; no unconditional fallback. |
| EventBridge -> SQS | The target documentation identifies the events service principal, Decrypt and GenerateDataKey; its key-policy example omits conditions. | The resource-level rule ARN restriction is distinct from the KMS condition. Do not invent a KMS SourceArn or use the bus encryption context for queue encryption. The example alone does not satisfy the accepted restrictive shared-key contract. Both dispatch and transport-DLQ paths remain blocked pending exact applicable context evidence. |
| EventBridge Pipes | The same official page uses `aws:pipes:arn` in its context description and `aws:pipe:arn` in its policy example. | Do not grant both spellings as a fallback. Keep the affected selected Pipe lane blocked pending authoritative clarification or independently obtained representative request/grant evidence. |

For AMP crypto readback, require exact workspace ARN from the actual source projection (not a fabricated workspace ID); compare the current key ARN with the independently established logs-domain key and the observed context name/value. Verify the current raw evidence and subject identities using the existing independently anchored record mechanism. Do not accept examples from the public documentation as actual account evidence. Do not add an encryption-context condition to DescribeKey merely because it applies to cryptographic requests. Do not make a CreateGrant condition dependent on an as-yet-unavailable workspace ID without an independently established provisioning contract. Preserve the existing fixture-only gates and no-replacement rule. No new Source path or schema authorized by this note.

## 3. Authoritative references inspected

- AWS AMP encryption at rest: https://docs.aws.amazon.com/prometheus/latest/userguide/encryption-at-rest-Amazon-Service-Prometheus.html — sections Encryption context and Monitoring your encryption keys; GenerateDataKey/Decrypt and CreateGrant examples.
- DynamoDB encryption usage notes: https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/encryption.usagenotes.html — customer-key permissions, grant delegation, encryption context.
- SNS KMS management: https://docs.aws.amazon.com/us_en/sns/latest/dg/sns-key-management.html — publisher permissions and AWS service sources.
- CloudWatch alarm notifications: https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/Notify_Users_Alarm_Changes.html — SNS resource-policy conditions.
- EventBridge targets: https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-targets.html — encrypted targets and SQS limitations.
- EventBridge Pipes encryption: https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-encryption-pipes-cmkey.html — conflicting context spelling.


---

# Appendix G — Whole-scope requirements, O-23 / Native-Residual and retained acceptance

Source: `Portfolio_Codex_Preimplementation_Confirmed_Fixes_Batch11B_20261214_DRAFT_v0_99.md` | Original SHA-256 `2330a548ea2f46406dc1071e002519dff9873658b2ea703683b7acf76bbdbcab`. Selected technical sections retained; §10 controls.

### 0.13.1 Approved native and notification architecture; explicit remaining contracts

D3-A authorizes design of the existing operations custom-bus path through the existing adapter queue and worker, conditional existing ops CMK only as needed. D4 authorizes Splunk Cloud + Federated Analytics + ES, Sumo Hosted Security Lake source + CSE, existing Elastic Fleet, existing Datadog S3 subscriber/HTTPS and native SIEM. Neither decision establishes entitlement, API schema, actual effective route, or implementation authority. Keep the DEV default and all six KMS domains; do not silently require CMK for unrelated paths. D2-A allows required versioned telemetry and cross-root dependency design, not arbitrary catalog rewrites. T-F1/T-F2 remain open for exact phase/predicate/legacy projection contracts, source owner inventory and SNS/topic/key policy; V-F1/V-F2 remain open for immutable EventBridge origin, queue/DLQ permissions, exact durable lifecycle/readback and O-23 route proof. Retain v0.97/v0.98 constraints and earlier source facts. Do not label these as source-complete solely because the topology is approved.

S-F1 (Splunk): missing supported Federated Analytics Security Lake connector create/read/ownership automation and ES-native rule deployment schema for chosen edition/version. S-F2 (Elastic): missing exact package 2.10.1 artifact/mapping evidence; existing E113/Fleet reused; correct common root detection class scope only with exact mapping. S-F3 (Sumo): missing supported dedicated hosted source API type/config/readback and notification endpoint custody plus native CSE field mapping. Provider 3.5.1 generic C2C resource is not evidence of that source's compatibility and may persist secrets. S-F4 (Datadog): missing native Security Lake inbound normalized field/dataset/grouping mapping and rule readback; retain existing 4.33.0 native resource. Current official integration https://docs.datadoghq.com/integrations/amazon-security-lake/ establishes inbound Lake integration, not normalized field names; https://docs.datadoghq.com/observability_pipelines/destinations/amazon_security_lake/ describes the opposite direction, and is not evidence for inbound mapping. Neither is a substitute for a versioned mapping. These are SOURCE_GAP / EXTERNAL_CONTRACT_REQUIRED where missing schema prevents implementation, not merely RUNTIME_NOT_VERIFIED. No further repetitive broad vendor search or invented fields. Obtain actual versioned public artifacts or nonsecret vendor-approved API/schema contracts; if unobtainable, report the specific gap to Owner for an explicit scope/completion decision, not an automatic manual-only route or migration. Preserve independent tenant entitlement/identifiers and future runtime evidence as external prerequisites distinct from missing source.


## 2. Confirmed fixed-source gaps and residual work register

These findings originated at pre-11A reference commit 9bf0b0666dbc781ad9346c297968d5e296c10def. §0 records actual post-11A targeted confirmations and remaining uncertainty. Do not treat unrechecked historical findings as fresh verification.

| ID | Fixed-source finding | Required source completion |
|---|---|---|
| B11B-T01 | observability root `candidate_interfaces.produced.telemetry-ref` is BLOCKED/null; stack exposes module objects only; log detection accepts a log-group ARN, does not own that log group; addon/canary/AMP outputs do not prove Log Groups; alarm topic ownership not wired | E065 named output, actual producer/owner boundary, strict consumer comparison |
| B11B-T02 | `observability_alarms` has metric and composite alarm resources but only `alarm_arn` output, fixture-only config; composite actions disabled; root signal-ref BLOCKED/null | E067 composite alarm ARN + stable signal IDs + exact dispatch ownership/readback |
| B11B-T03 | `ops-automation/operations-boundary.tf` already provides operations-ref and `operations_notification_reference_candidate` from eventing; not the observability topic by implication | Reuse E066; separate notification source, consumer and adapter fault sink; prevent loops |
| B11B-V01 | Splunk logs/index delivery and ES security index separated; `splunk_saved_searches.detection` is legacy raw CloudTrail query and root forces `security_detections=false` | Native ES detection + native ingestion source, not relabel existing saved search |
| B11B-V02 | Elastic native Security Lake Fleet and security rule source exist; E113 supports independently matched Elastic lane | Complete any missing producer/consumer/Fleet rule binding, preserve independently selected Logs/Security/AI |
| B11B-V03 | Sumo native CSE rules exist but complementary CloudTrail polling explicitly suppressed; E112 requires disjoint source proof | Native source/field mapping and rule integration; explicit disjoint complementary source if approved |
| B11B-V04 | Datadog SIEM rules use legacy raw CloudTrail field queries; Datadog Security Lake path distinct from E113 SQS | Native Lake/S3 ingestion and verified native mapping to actual rule source; no APM-only resources in SIEM-only mode |
| B11B-V05 | `event_forwarder` supports PagerDuty and Helix modes and TTL dedupe; B10H E118 compares PagerDuty VPC route only; lifecycle and ownership gaps remain | Exact selected destination and route binding, complete delivery lifecycle and retry/unknown-result policy without feedback |
| B11B-V06 | Other external delivery targets and vendor credentials are selection metadata, not proof of selected transport | Independently scoped endpoint/route/source/credential binding for selected vendor lanes; do not render on metadata alone |
| B11B-A01 | SonarQube `Client` rejects redirects but default proxy handler remains; apply explicitly refuses missing live ownership/writer contract | Fixed operation transport, independent current ownership, existing guard and safe reconciliation |
| B11B-A02 | AppDynamics already has fixed origin, no proxy/redirect, OAuth and reconcile code; activation closed | Integrate actual trusted ownership/approval/context into guarded operation path; preserve OTIS/OTIG separation |
| B11B-A03 | Sumo API has restricted transport and unknown-create handling, activation guard; Datadog subscriber `trusted_context()` always refuses | Complete guarded trusted context/reconciliation with actual owner contract, not an arbitrary local input or flag |
| B11B-C01 | B10J `selection_contract._operation_bundle` compares dependency bundle; no B11A security comparison wired at reference; `release_lock.project_application` runs pure resolver; materialization remains refused | Use one common security comparison and require exact selected purposes, generation, operation inputs, route authority; actual execution still closed |
| B11B-C02 | JFrog E135 compared for app image; E056 platform ECR stays; current operation bundle excludes build/static to avoid future image dependency | Complete registry auth and release-stage contract without requiring future output, credential transfer or mirror migration |
| B11B-C03 | CI workflow candidates, Sonar/Trivy/Checkov/Cosign, OIDC/CodeBuild paths exist separately | Align candidate inputs and ownership, do not enable CI or make unselected tools mandatory |

The fixed source register already tracks E065 and E067 as `SOURCE_CONTRACT_PENDING`; E071 external-owner validation implemented in 10J is not reopened. Confirm new B11A API/receipt fields by actual source before writing any integration. Report any B11A residual source blocker rather than absorbing it silently.


### 4.2 Remaining route bindings

B10H E118 proves the PagerDuty VPC path only; B11A plans security-runtime comparison for credential and registry lanes. Do not generalize one E118 receipt to unrelated endpoints or mark all O-23 reviewed from a port-443 NetworkPolicy. Reuse actual independent domain inventory, Firewall rule group/policy attachment, VPC/subnet/route/endpoint observation, route owner and no-direct-NAT-bypass logic. Match exact host per selected route, TLS SNI, exact approved endpoint, policy/route digests and selected source generation. No `0.0.0.0/0` authorization change, new DNS resolver or firewall activation. If a route does not traverse a VPC (AWS-managed Firehose/Metric Streams, external operator/vendor SaaS service), require its own service-managed transport/credential/tenant proof, not E118 VPC evidence or invented NAT dependency. Preserve separate `logs`, `nr-metrics` failure storage and role contracts E114–E116.

Required route-by-purpose inventory for final spec:

| Lane | Scope / required proof |
|---|---|
| Datadog Agent | Only APM-selected; its tenant site and agent-owned credential; separately reviewed source (DogStatsD/agent telemetry) |
| Datadog OTLP relay | Same selected APM lane but distinct SA/Secret with api-key only (11A); direct OTLP endpoint from approved site; no logs duplicate |
| Dynatrace | Selected DynaKube and approved tenant endpoint; exact approved collector/agent ownership |
| New Relic | Selected K8s telemetry exporter, plus separate AWS Metric Stream delivery if selected/configured; license reference per actual contract |
| Splunk Observability | APM only; not Splunk Platform HEC or ES |
| AppDynamics OTIS | DEV only, prior to 2027-04-01T00:00:00Z, independent UTC and route evidence; no OTIG fallback |
| AppDynamics OTIG | external gateway contract pending, no guessed gateway/endpoint/credential or implicit OTIS fallback |
| Elastic logs/security/AI | independent logical targets with approved endpoint/CA, private Fleet/SQS role lane distinct from logs/query; ECK one cluster, separate identities |
| Sumo / SolarWinds | unresolved placement not guessed; native SIEM and complementary collection independent; approved tenant/namespace, route owner required |
| PagerDuty | E117/E118 Lambda path vs direct Alertmanager exclusive per source |
| Helix | approved v2 endpoint/event owner; separate source/credential/fault sink |
| JFrog | E135 app repo; E056 ECR retained; cluster OIDC pull and CodeBuild role/HTTPS proof distinct from other SaaS |

Where fixed O-23 schema only represents PagerDuty, decide whether an additional comparison-only route family within the existing security-runtime evidence is sufficient or an explicit catalog extension is needed. Preferred reuse: extend existing independent security-runtime comparison with per-purpose route records using the same canonical authority and fixed source, without adding a second receipt/binder or implicit deployment dependency. **FINALIZATION REQUIRED V-F2:** read actual 11A implementation, fixed domain inventory schema, resolver outputs and route contract; define exact route IDs, fields, source selector and evidence subject (version if necessary) per selected lane; do not accept a caller-provided allowlist or `route_ok=true`. Need approved placement/tenant external contracts for Sumo/SolarWinds/OTIG where absent, not automatic installation. O-23 firewall selection remains independent; external VPC path missing approved firewall remains blocked, no direct NAT fallback.

## 5. Native SIEM and vendor source completion

### 5.1 Common detection intent and source mapping

Retained CloudTrail threat intents (existing source uses root_usage, trail_tamper, kms_deletion): root use excluding the specified ConsoleLogin case; trail stop/delete/update; KMS ScheduleKeyDeletion. Preserve exact scope/project/environment/account/Region, source ownership and intended exclusions, do not broaden these into new detection requirements without decision. Native source is the actual selected ingested security dataset, not a legacy `source:cloudtrail`/`sourcetype=aws:cloudtrail` query pasted into a native OCSF pipeline. Define explicit versioned native source descriptor (vendor, ingestion mode, data source/dataset/index/stream, schema/version, owner, event family, field mapping and normalization evidence, rule IDs, reviewed query/payload digests, disabled/activation guard). Scope match exact, separate security vs logs vs AI destinations, no shared producer authorization based solely on provider name. Independently reviewed field mapping must demonstrate positive events and near-match negatives; actual event samples/tenant credentials are not fabricated or acquired in Phase 02. Mapping may be stored as nonsecret approved schema metadata, not executable user-provided query with arbitrary interpolation. Rule objects disabled/candidate or owner guard closed until separate authorization. Verify no duplicate/native+raw detection on same event source unless independent disjoint design; don't convert missing native support to generic logs and call it SIEM.

### 5.2 Splunk Enterprise Security

Fixed `infra/modules/splunk_platform_config/main.tf` owns indexes and read-only role; `local.detections` legacy raw search (`index=<security> sourcetype=aws:cloudtrail`) and `splunk_saved_searches.detection`. Root `external-services/main.tf` selects logs/security index independently and explicitly forces `security_detections=false`. B10F E113 supports native Elastic, not Splunk ES success. Preserve Splunk log HEC E114, no security log index reuse. Design needs actual ES detection content with ES version-specific native security semantics (event/finding-based and corresponding action/metadata) and approved ingestion route. A saved search may be an underlying mechanism in a supported version, but an ordinary `splunk_saved_searches` with generic query is not evidence that ES-specific detection is implemented. Splunk official 8.5 docs distinguish event-based/finding-based detections and adaptive responses; 8.x version/tenant and exact writable API/provider mapping are not fixed here. Do not silently enable legacy raw query or invent API endpoint or unsupported provider attribute.

**FINALIZATION REQUIRED S-F1:** choose reviewed ES edition/version, actual Lake SQS consumer owner (and approved native source mapping/dataset), native detection deployment mechanism (supported pinned provider fields or restricted owner-scoped API), exact native action/disabled representation, import/ownership conflict strategy. If provider lacks required native support, propose bounded source adapter or versioned declarative payload only with documented consumer and approval contract; specify actual endpoint/request/response/ownership in v1.0, not a placeholder or a parallel generic writer. Existing Splunk platform management URL is not HEC. If missing tenant/API contract prevents implementation, record native ES source gap for completion decision (not an external-only runtime blocker). Preserve E113 native lane distinction and same-scope binding; do not promote Splunk to READY by accepting its SQS metadata alone.

### 5.3 Elastic Security

Fixed `external-services/main.tf` uses `elastic_security_lake_fleet` with actual `data_stream_name`/index template and `elastic_stack_config` native `elasticstack_kibana_security_detection_rule`. Existing KQL filters dataset `amazon_security_lake.event`, environment namespace and OCSF actor/API fields; preserve and use actual Fleet output + E113 independently compared role/SQS/subscriber/source IDs, Fleet host and data output. Do not invent default Fleet IDs or a second cluster. Check native CloudTrail management source, actual dataset/namespace/schema and policy/template attachment. Ensure logs ILM/role independent, security native stream separate, AI index/embedding/roles independent; every single/pair/triple selection consistent. Do not add duplicate rule set when existing source already sufficient; if actual fixed source and binding cover it, reuse. Candidate rule IDs and disabled state should be exposed via existing `security_rule_ids`, not fabricated. Any exact KQL mapping correction needs the fixed Fleet integration schema/evidence; runtime fields still unverified. **S-F2:** confirm actual pinned integration schema/version and E113 source/consumer coverage; only residual changes in final allowlist.

### 5.4 Sumo Logic Cloud SIEM

Fixed `sumologic_config` has native `sumologic_cse_match_rule`, output cse_rule_ids; root distinguishes `sumologic_native` from `sumologic` complementary CloudTrail polling. `cicd/sumologic/configure_source.py` is complementary API source and is not native SIEM ingestion. E112 currently remains BLOCKED when native and complementary source disjoint evidence missing. Preserve native CSE rule type and current disabled semantics, configured partition/collector scope, exact source mapping. Determine approved native ingestion path and native normalized record fields; bind independently verified tenant, source identity, parser/mapping, native CSE rule IDs, scope and disabled state. Complementary raw CloudTrail source may not be enabled simply because native is selected; need approved nonoverlapping event/data source identity and existing storage/key/policy/owner proof. No arbitrary polling principals, reused native dataset or caller-asserted disjointness. Do not treat CSE match rule existence or generic monitor as proof of native route. **S-F3:** exact approved native route/source API contract, normalized rule mapping and placement (if Kubernetes collector needed); confirm root output includes actual CSE IDs if missing, extend existing output without exposing credentials. No namespace guessed. Distinguish absence of external IDs/tenant from missing source implementation.

### 5.5 Datadog Cloud SIEM

Fixed `datadog_integration/main.tf` comments identify local SIEM rules as LEGACY_RAW_CANDIDATE; queries use raw CloudTrail fields. Datadog Security Lake ingestion uses separate S3 subscriber/notification integration in `cicd/security-lake/configure_datadog_subscriber.py`; do not repurpose Elastic/Splunk native SQS E113. Existing config module native `datadog_security_monitoring_rule` must use actual approved normalized native source mapping (Datadog official documents OCSF normalization and Amazon Security Lake content pack, not proof of actual tenant fields or pinned Terraform provider behavior). Keep exact account/Region/source prefix/KMS constraints of current integration and distinct SIEM-only vs APM-only vs both; do not create agent/relay or APM monitor from SIEM selection alone. Source proof includes current subscriber identity, source list/prefixes, notification endpoint/authorization under custodian, normalized dataset/schema, rule IDs and readback. Avoid new broad role grant or plaintext external_id/API key. Use native field mappings and query syntax verified for selected ingestion version, not guessed `ocsf.*` path. **S-F4:** resolve actual supported AWS Security Lake Datadog notification route ownership, native mapping and supported provider rule payload; implement missing source logic rather than simply tagging raw rules as native. Any change to selector/schema/edge requires explicit final decision. No external subscriber creation or key acquisition in this batch.


### 7.2 Actual renderer use of credential projection

`cicd/promotion/release_lock.py`: `project_application` runs `resolve_delivery` with selection/route context and existing parameter catalog; `_mapping` calls `require_trusted_selection`; render_templates/record/rollback/generate existing ownership boundary. `scripts/platform-bootstrap/render_workloads.py` uses release lock and calls guard. B11A resolver and unchanged catalog exact key contract confirmed in §0.2; the pure resolver is not itself a security proof. Use pure projection only to enumerate selected requirements; no untrusted route context creates permission. Actual candidate rendering contract receives validated typed nonsecret metadata only under the already existing protected render/operation path, with fixed templates and exact placeholders, no raw YAML snippets from caller. Do not write new renderer or arbitrary substitution mechanism. Preserve Kustomize=false, selected GitOps exclusivity, no inactive non-null component inputs. Application AWS Secrets Manager mounts remain file-only; vendor CSI sync separate exact purpose Secret, VSO static path and dynamic DB role remain separate. No CSI+VSO for same destination; preserve separate `app-config` and `app-db-credentials`, DB IAM vs Vault optional credentials, ECK and AWS managed service credentials outside vendor resolver. Require exact namespace and SA, reviewed exclusive destination owner, private digest-pinned holder image, admission/RBAC, token mount, sync/reload evidence per 11A. Do not generate manifests in this batch, nor substitute unknown vendor namespaces. Validate selection of every active supported vendor and absence of inactive credentials, report unsupported route rather than silently falling back. If existing rendering functions are intentionally blocked, implement the callable validated projection/render integration behind existing guard, not enable materialization or claim actual generated assets.

### 7.3 Registry and supply-chain alignment

Retain ECR platform mirror lock and separate application repo (ECR vs JFrog); E056 independent of E135. Existing `cicd/promotion/selection_contract.application_repository` derives repository from reviewed selection; verify actual host, repository/purpose, immutable digest, lock/signature/provenance, registry auth evidence and OIDC route. Do not let JFrog application selection remove AWS image/lock mirrors. B11A registry pull refresher actual hardened source and Terraform `delivery_pipeline` Artifactory secret IAM are prerequisites; don't rewrite them unless a concrete remaining defect with explicit approval. Existing private CodeBuild verify/deploy project, exact OIDC claims, ECR repo scopes, JFrog read token ARN only (Secret value injected by designated custodian), no arbitrary internet HTTPS or public fallback. No access token in build args/logs, no broad push on mirror repos, no release verify role widening. Distinguish pre-build credentials from post-build artifact proof. Preserve promotion direction, same artifact digest/signature, separate source/target owner approval; no tag-based fallback, no STG/PROD promotion activation.

### 7.4 CI candidate files

Review `cicd/github-actions/image-supply-chain.workflow-candidate.yml`, `image-mirror.workflow-candidate.yml`, `release-lock.workflow-candidate.yml`, existing `cicd/github-actions/scripts/build-image.sh`, `oidc.sh`, `tools.sh`, `github-app-token.sh`, `cicd/promotion/promote.py` and `infra/modules/delivery_pipeline/buildspec-deploy.yml` only as needed for final source alignment. No active `.github/workflows` change, workflow promotion, dispatch or execution. Use actual selection/operation guard in candidate inputs, no independent CLI flag to pick registry/backend/GitOps; explicit fixed versions and checked image/digest lock; Trivy/Sonar/Checkov/Cosign existing separate roles, Trivy selected conditions per approved selection, Sonar only when selected with independent ownership; Cosign/Checkov contextual not new selectors. Preserve existing ECR mirror write separation, no ambient credentials/personal PAT, no unreviewed GitHub App token scope, no supply-chain relaxation. Do not claim a candidate workflow can safely invoke build/deploy if actual authorization remains closed. **C-F2:** compare candidate code and actual 11A changes, enumerate exact remaining defects and only necessary file writes. Existing provider/lock and active workflows are not in draft candidate permission. If a new artifact/API requires external pin, review and obtain explicit decision before finalizing; no automatic dependency upgrades.


## 10. Acceptance and handoff to Batch 12A / 12B (source-only)

Acceptance of future 11B requires exact approved source files implemented, normal push successful and limited rights closed. No test/CI/validation/renderer execution. Proposed acceptance criteria for final specification:

1. E065/E067 actual named producer output from existing/explicitly approved owner resources and validated effective consumer route; no pending-source stub, placeholder ARN, inferred topic ownership, graph cycle or stale generation; exact source register and catalog constraints. Null/incomplete runtime evidence remains BLOCKED by design, not proof of missing implementation. E066/E071 retained.
2. Required selected vendor path uses exact native ingestion/rule or event lifecycle source and typed binding; inactive input suppression; no generic/raw fallback, cross-source credential reuse or unsupported routing. Native rule source cannot be marked complete solely because a placeholder output is BLOCKED. Nonselected or externally unprovisioned tenant/role/route remains nonoperational.
3. API ownership and reconciliation source uses independent approved existing capability, bounded transport, exact operation subject/current owner, minimal intended actions, durable consume/unknown-result logic. No real API call or credentials acquired. No new authority store or execution permission.
4. Existing release/renderer/CI candidate path consumes actual B11A security-runtime compare result via raw independently anchored input; no trusted result injection, no bypass of Q3/M2a/O-05/O-23, no unselected credentials, no future output dependency, ECR mirror/legacy paths preserved. No generated assets/active CI change.
5. Report each remaining item as SOURCE_GAP, OWNER_DECISION_REQUIRED, EXTERNAL_INPUT_REQUIRED or RUNTIME_NOT_VERIFIED, with file/path/contract, accountable owner and next authorized phase. `NOT_VERIFIED` is not a substitute for actual missing source. Exact protected count and commit/push evidence per final report.

Test Source handoff (not write/run now):

- E065 log group source selector, null/no output, wrong topic owner/account/region, canonical vs wildcard ARN, source actual vs synthesized, stale generation/approval, duplicate log group, correct comparison and no activation; E067 composite vs metric alarm, missing or duplicate stable IDs, route owner, E065/E066 companions, inactive predicate, cross-root profile mismatch, topic policy/fault-sink loop, no implicit activation. E071 independent owner receipt retained.
- Event lifecycle: CloudWatch/Alertmanager recognized source, PagerDuty trigger/resolve exact contract and 202 response schema, Helix supported lifecycle mapping, cross-tenant/route mismatch, simultaneous claims, timeout after send, unknown result reconciliation, duplicate suppression, TTL, batch partial failures, permanent vs retryable status, no credential/body echo, disjoint source owners and cross-adapter loop refusal.
- Vendor matrix: Splunk logs vs ES vs both, native ES metadata not generic saved search; Elastic logs/security/AI all 7 nonempty combinations plus none, separate roles/streams, E113; Sumo native vs complementary/disjoint vs overlap, native CSE only, null placement; Datadog APM-only/SIEM-only/both, no agent/relay in SIEM-only, native Lake mapping not raw, E113 not reused; New Relic metrics vs logs and failure prefixes; OTIS cutoff/DEV-only and OTIG no fallback; SolarWinds placement; each selected O-23 route owner/host/scope/endpoint/path and no NAT bypass.
- API/authority: unselected no calls; absent/expired/revoked scope/owner/operation approval; source/target drift, unsupported version/method/path, duplicate key/malformed/oversize response, proxy/redirect/TLS refusal, token/secret diagnostics sanitization, conflict/shared resource, partial/unknown action and no blind replay; B11A replay/lock regressions, no caller-provided approval digest as authority; real credentials and API calls not used in offline tests.
- Release/renderer: B10J v2/v3 compatibility; new security-aware subject, raw/digest mismatch, refs reuse, wrong profile/bundle/consumer generation, missing/extra selected purpose, ECR mirror kept with JFrog app, registry auth and image digest match, prebuild no future E135 dependency, Kustomize=false, Flux/Argo exclusivity, CSI/VSO per purpose and file-only app, Vault dynamic option, correct no-active path and activation false; actual renderer invocation/CI execution only in later separately authorized phases.

Batch 12A should implement Unit/Regression/Security test source against finalized 11A/11B APIs. Batch 12B should integrate test source and static coverage reconciliation against R5 22 selection rows, retained relationship evidence, 135 (or explicitly approved revised count) edges, final graph and all remaining SOURCE_GAP items. Preserve existing tests and fixture assumptions; explicit approved source/schema changes may require expectation updates but no weakened negative/security coverage. No execution until separately approved. Both remain planned one request each.

