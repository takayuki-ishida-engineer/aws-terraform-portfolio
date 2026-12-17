# Batch 11B-4 — Duet Governance Resolution v1.0

- 文書種別: 正式承認前のGovernance契約案（DRAFT / NOT EFFECTIVE）
- 作成: Claude Duet（Duet自身の実行環境、Read-only読取のみ）
- 作成日: 2026-12-17（UTC）／2026-12-16（America/Toronto）
- Repository: `takayuki-ishida-engineer/aws-terraform-portfolio`
- Branch: `claude/preimpl-option-c-20261211`
- Base Commit: `53b654884e472e1f8029566f771d23cb9a6ff5fb`（Branch HEADと一致を読取確認）
- Base Tree: `ec57a5f387478c2b1dec6aad2b5e7db07ddbd8d6`（Commit objectから読取確認）
- Parent: `3851c3f6b6ff63f216780f6247ea702ced2748ae`（Commit objectから読取確認）
- 上位方針: MASTER POLICY v19.1（2026-12-13、添付MD）
- Phase: Phase 02 — Source Implementation

> 本書は契約案であり、承認・権限付与・規則変更・実装権限の発効を一切行わない。
> 実施した操作は、公開Repositoryの読取（clone / cat-file / ls-tree / show / archive）、静的な規則照合、本MDの作成のみ。
> テスト・Lint・Build・Terraform・CI・`git apply --check`・Push・PR・Repository変更は実施していない。

### 入力資料の受領状況（重要）

| 資料 | 状態 |
|---|---|
| MASTER POLICY v19.1 | 受領・全文読取 |
| 「添付されたGovernance契約案」 | **未受領**（今回の添付はMASTER POLICY 1件のみ） |
| 「既存調査結果」（F01〜F19の対応表、19/7 Candidate、Allowlist 12件、Logical Order 10段階） | **未受領** |
| 固定GitHub Source | 公開Repositoryから固定Commitを読取 |

このため、F01 / F07 / F11 / F12 / F19 の**実Path**、Allowlist 12件の新Blob、19 Candidate・10段階の内訳は本書で確定できない。Repository上の規則から**候補**を示すが、事実として扱わない（推測による解消禁止に従う）。

---

## 1. Executive Decision

1. **推奨方式: A + B の一体Decision（Phase 02用）＋ C の後続Gate化（Phase 05/07前提条件）＋ D は最小限の後続整合のみ。**
   - Phase 02の単一Atomic Commitは、Batch限定Owner Decisionに**Exact Writer Manifest（12 Path、Base/New Blob、論理Writer、Codex委任）**を内包させて成立させる。Catalogは「実Writerはexact manifestとtrusted base Decisionを要する」と規定しており（E-05）、この方式は現行規則内で成立する。
   - Ownership Catalogへの先行登録（0007系）は、**同一Deltaに含められない**（E-11: catalog不変要件、E-12: 規則数431固定）。したがって本Batchには含めず、**PR作成前（Phase 05完了前）の必須Gate**として別Batch・INT Writer承認で実施する。
   - AGENTS.mdのv18.0記載・Codex退役記載・新規Branch/テスト/PR手順との矛盾は、MASTER POLICY §03（L79）に従い**矛盾を記録し、Owner Decisionで後続工程への延期を正式化**する。AGENTS.md自体の改訂（GOV Writer）は後続でよく、11B-4の前提条件にしない。
2. **未登録7件の帰属**: F03/F04/F05/F06/F14 = **CI-INT（branch main, EXCLUSIVE, fu null）**、F08 = **PR-O（integration, EXCLUSIVE, fu未定）**、F09 = **PR-C（integration, EXCLUSIVE, fu未定）**。現行推奨案は未適用0007案と**完全に一致**（E-08〜E-10）。ただし0007は未適用でありCANDIDATEのため、**現時点での正式帰属はない**（Catalog上UNASSIGNED、E-07）。Owner Decisionで「Batch限定の論理Writer指定」として帰属を確定する。
3. **既存5件**: 論理Writer（Catalog上のOwner）、実際のファイル編集者（Codex、機械的適用のみ）、Git格納者（Codex、単一Commit/通常Push）を分離して契約化すれば、指定先行実装Branchでの一体適用は成立し得る。ただし**5件の実Pathが未受領**のため、Path単位の最終判定は保留（EXTERNAL_INPUT_REQUIRED）。
4. **新たに発見した確認事項（BLOCKING候補）**: 直前のBatch 11B-3 Commit（`53b6548`）は `scripts/local-workflow/handoff.py`（Catalog row 418: **GUARD-01 / EXCLUSIVE_MAIN_ONLY / R3_OWNER_APPROVED_FOR_PLAN**）を非main Branch上で変更している（E-15）。これがF02に当たるか、当時どのDecisionで許可されたかはRepository上で確認できない。11B-4のBaseにこの変更が含まれるため、**Owner確認が取れるまでBase採用の適格性は未確定**とする。
5. **現時点の判定: NO-GO（条件付き）。** Section 12の条件が全て満たされればGO推奨に切り替えられる構造で契約案を提出する。

---

## 2. Evidence Register

固定Commit `53b6548…` における読取結果。行番号は当該Blobの行。

| ID | 資料 / Path（Blob） | 位置 | 内容 |
|---|---|---|---|
| E-01 | MASTER POLICY v19.1 | L14–16, L60–79 | 検証フェーズ外の実行検証禁止。禁止例に `git diff --check`、Lint、CI dispatch。非検証フェーズではPush・PR作成等でCIを誘発しない（L72）。Repository既存指示との矛盾は記録し、正式な契約変更まで保留、Guard迂回禁止（L79）。 |
| E-02 | MASTER POLICY v19.1 | L194, L199, L232–236 | DecisionにID・Authority・固定Base/HEAD/Tree・Exact Files・Writer等を記録。個別承認なしの書込み禁止。Codex Taskは許可Exact Files・固定開始点・**指定先行実装Branchへの通常Commit/Push**に限定、Push成功で即終了。検証・CI・PR・Merge付加禁止。O-02/O-13/O-21等は個別Decision必要。 |
| E-03 | MASTER POLICY v19.1 | L204 | 1 State/Resource/Managed Attribute 1 Writer。Writer変更・Guard経路変更は正式化。 |
| E-04 | `AGENTS.md`（f5fda22） | L3–10, L22, L30–34, L52–55, L382–394, L203, L213 | 支配方針をv18.0と記載。「Codex is normally retired」。Ownerが明示指定した現行方針を使用、矛盾時は停止しOwner Decision。Future phasesは明示許可で可。新規Branchは最新mainから、branch→commit→push→PR→CI→独立レビュー→Owner承認。`git diff --check` 実行。Offline/Security test必須。 |
| E-05 | `infra/catalog/ownership.json`（6699e32） | L11–14 | `status: SOURCE_CONTRACT_ONLY_NO_EXECUTION_AUTHORITY`、`writer_authority: CATALOG_DESIGN_ONLY; actual writer requires exact manifest and trusted base Decision`、「No rule here grants write authority」。 |
| E-06 | 同上 | 全431規則 | match: EXACT 260 / DIRECTORY 169 / PATTERN 2。write_mode: EXCLUSIVE 362 / EXCLUSIVE_MAIN_ONLY 26 / PROTECTED_NO_WRITE 15 / GENERATED_ONLY 12 / APPEND_ONLY 9 / MANIFEST_GATED 7。branch: integration 338 / main 93。 |
| E-07 | 同上 ＋ `main_fu_registry.py` の解決規則で静的照合 | — | F03/F04/F05/F06/F08/F09/F14 の7 Pathはいずれも一致規則なし（UNASSIGNED）。 |
| E-08 | `docs/preimplementation/ci-patches/0007-…patch`（0962536） | L1–37 | 未適用。対象2ファイル（ownership.json、test_int00_contracts.py）。`cicd/`はCI-INT。規則数431→503。適用にはINT Writerの承認が必要（L35–36）。適用後もWriter未割当17 Path（L33）。 |
| E-09 | 同上 | L346–356 | `cicd` DIRECTORY / CI-INT / branch main / EXCLUSIVE / fu null / CANDIDATE。 |
| E-10 | 同上 | L390–400, L445–455 | `infra/modules/instance_schedule_controller` → PR-C / integration、`infra/modules/event_integration_adapter` → PR-O / integration、いずれもDIRECTORY / EXCLUSIVE / fu null / CANDIDATE。 |
| E-11 | `scripts/ci/main_fu_registry.py`（fbe8c4e） | L176–202 | `exclusive_writer`: EXACT > PATTERN > 最長DIRECTORY。未割当は `main_fu_source_writer_unassigned`、PROTECTED_NO_WRITE混在や非EXCLUSIVEは拒否。`validate_source_writers`: **Base/HeadでCatalog同一を要求**（`main_fu_source_writer_catalog_changed`）。 |
| E-12 | `scripts/ci/integration_catalog.py`（c59e770） | L658–700（L680） | Writer Catalog bootstrap経路で `len(rules) == 431` を固定要求。 |
| E-13 | `docs/step3/qualification/main-fu-registry.json`（7f48870） | L2–5 | schema `main-fu-source-full-v1`、decision `OD-V17-A2-FULL-02`、`expires_at 2026-12-07T13:57:44+00:00`（**失効**）。`exact_writers` 541件に対象7 Pathは**不在**。 |
| E-14 | `scripts/ci/integration_contract.json`（bc1ef7e） | L1562–1577, L1443 | `recovery_writer_manifest`: decision、protected_base、fu、writer、`write_mode MANIFEST_GATED`、path、mode、old/new blob、`one_shot`、`authority OD-DELEGATION-01`、expires_at、scope。「一般的なMANIFEST_GATED権限は付与しない」。→ **再利用可能な構造、失効済み権限**。 |
| E-15 | Commit `53b6548`（11B-3）差分 ＋ ownership.json L4428付近（row 418） | — | 11B-3は対象7 Pathのうち6件（F03/F04/F05/F06/F08/F14）を変更済み。加えて `scripts/local-workflow/handoff.py`（GUARD-01 / EXCLUSIVE_MAIN_ONLY）を変更。 |
| E-16 | `scripts/ci/draft_trusted_manifest.py`（f8b251e） | L84–97 | M2a用Exact Manifest検証案。`.github/`、`scripts/ci/`、`scripts/repository-hygiene/`、`AGENTS.md`、`tests/expected-counts.json` は `p2-trust-path` として除外。FU集合はS1–8/C1–6/O1–7/A1–6固定。 |
| E-17 | `.claude/hooks/pre_tool_guard.py`（27e9921） | L36–44 | PROTECTED: AGENTS.md、CLAUDE.md、.claude/**、.github/**、scripts/ci/**、scripts/local-workflow/**、docs/step3/**、lock類等。`cicd/**`、`infra/modules/**`、`infra/catalog/**`、`ops/**` は非該当。 |
| E-18 | `CLAUDE.md`（73a51fc） | L5–8, L44–46, L55–58 | 現行MASTER_POLICYとexact Decisionが支配。保護Path編集の確認は「Scope内の変更承認のみで方針免除ではない」。完了は必須コマンド成功とCI成功。Catalog上CLAUDE.mdはWriter未割当（照合結果）。 |
| E-19 | `.github/workflows/*.yml`（Base Tree） | `on:` 節 | push Triggerは `main` のみ（emulator-contracts、emulator-rehearsal）。pull_request / pull_request_targetは main・integration/** 向けPR時のみ。他はdispatch / workflow_call。→ **先行実装Branchへの通常Pushのみでは、Base Tree上のWorkflowは起動しない**（静的読解）。 |
| E-20 | `docs/preimplementation/ci-change-candidates.md`（94205a5） | L22, L129, L173 | 0007はINT registration待ち。L173は「pass 10, 490 rules」、patch本文は503規則（pass 11）→ **文書間の記載差**（0007本文が新しい）。 |
| E-21 | 0007 patch `index` 行 L41, L844 | — | 前提Blob `6699e32`（ownership.json）、`dbb4608`（test_int00_contracts.py）が現Baseと一致（Git識別情報の照合のみ、適用可否は未検証）。 |

対象7 PathのBase Blob（`git ls-tree` 読取）:

| ID | Path | Mode | Base Blob |
|---|---|---|---|
| F03 | cicd/security-lake/configure_datadog_subscriber.py | 100644 | 678a0c3c9d8436aa7e2fdd6caade688b09ad248a |
| F04 | cicd/promotion/selection_contract.py | 100644 | 1a1a8a9204a18bfd679e033daf893b87057776cb |
| F05 | cicd/promotion/promote.py | 100644 | ce4a3f332ee75d386ebb3bbdc58267180e8f0bbc |
| F06 | cicd/github-actions/scripts/oidc.sh | 100644 | 79997c10cd2245ac96a3cfc088842e19690bf398 |
| F08 | infra/modules/event_integration_adapter/main.tf | 100644 | 4704e7cec8c9a1617d44fe8fba67f743207c2510 |
| F09 | infra/modules/instance_schedule_controller/main.tf | 100644 | a37e0092d8b9ece21893a1a50d61b33b467254a4 |
| F14 | cicd/appdynamics/configure_controller.py | 100644 | caefd51f082fc8d31aa7bb97ac27fe33d2e926ae |

---

## 3. Governance Conflict Matrix

| ID | 規則A | 規則B | 衝突内容 | 分類 | 解消方式 | Owner Decisionのみで解消 |
|---|---|---|---|---|---|---|
| C-01 | AGENTS L3–10（v18.0支配） | MP v19.1 | 支配方針の版不一致 | INTEGRATION_CONFLICT | AGENTS L30「Ownerが明示指定した現行方針」に従い、DecisionでMP v19.1を支配方針として明示指定。AGENTS本文更新は後続（GOV） | 可（暫定）。恒久はD |
| C-02 | AGENTS L22（Codex退役） | MP L192, L234（Codex委譲） | Codex起用 | OWNER_APPROVAL_REQUIRED | 「normally」の例外としてBatch限定でCodexを指名 | 可 |
| C-03 | AGENTS L382–383（最新mainから新規Branch） | MP L234（指定先行実装Branchへの通常Push） | Branch方式 | INTEGRATION_CONFLICT | 11B-4を「既存先行実装Taskの継続」としてDecisionで指定。最新main追随はPhase 05/07のWave作成時に延期 | 可 |
| C-04 | AGENTS L203, L213, L394（テスト、`git diff --check`） | MP L14, L70 | 非検証フェーズでの必須検証 | INTEGRATION_CONFLICT | MP L79に従い矛盾記録＋Phase 04/06へ延期。免除・削除なし | 可（延期契約） |
| C-05 | AGENTS L384–388（PR→CI→レビュー） | MP L72, L234 | PR/CI誘発 | INTEGRATION_CONFLICT | Phase 07/08へ延期 | 可（延期契約） |
| C-06 | CLAUDE.md L55–58（完了=コマンド/CI成功） | MP L234（Push成功で終了） | 終了条件 | INTEGRATION_CONFLICT | 11B-4の終了条件をDecisionで定義。Claudeの独立レビューはPhase 02では静的レビューに限定 | 可 |
| C-07 | Catalog E-05/E-07（7 Path未割当） | MP L194（Writer記録必須） | Writer不在 | CONFIGURATION_GAP | Exact Writer ManifestでBatch限定帰属。Catalog登録はC（後続） | Phase 02は可。main統合前はC必須 |
| C-08 | main_fu_registry E-11（Catalog不変要件） | 0007を同一Commitに含める案 | 同一Delta不可 | INTEGRATION_CONFLICT | 0007系は別Batch・先行Merge | 不可（構造上） |
| C-09 | integration_catalog E-12（431固定） | 0007（503） | CI側期待値 | CONFIGURATION_GAP | Phase 05でCI-INT側の整合が必要 | 不可（CI変更） |
| C-10 | Catalog branch=main（CI-INT）とbranch=integration（PR-O/PR-C/PR-S/INT）の混在 | 単一Atomic Commit | 最終配送経路の不一致 | INTEGRATION_CONFLICT | Phase 02は先行実装Branchに集約可。Phase 05/07で配送経路別Waveへの分割可否をOwner判断 | 延期のみ可 |
| C-11 | Catalog row 418（handoff.py: EXCLUSIVE_MAIN_ONLY） | 11B-3 Commit（非mainで変更） | 非委任規則とBase内容 | SECURITY_GAP（要確認） | Ownerが当時のDecisionを提示、または当該変更の扱いを決定 | Owner確認必須 |
| C-12 | main-fu-registry anchor（OD-V17-A2-FULL-02） | 現在 | 2026-12-07失効 | — | 権限根拠として使用しない（構造のみ参照） | — |
| C-13 | integration_contract recovery_writer_manifest（OD-DELEGATION-01） | 現在 | 失効・one-shot | — | 構造のみ再利用、権限は新規Decision | — |

---

## 4. Exact Writer Register — 12 Paths

凡例: 論理Writer = Catalog上またはDecision上の責任主体。編集者・格納者は全件Codex（機械的適用）予定。

| ID | Path | Base Blob / Mode | 現行Catalog | 論理Writer（案） | Branch class | write_mode | FU | Protected（Guard） | 0007整合 | 判定 |
|---|---|---|---|---|---|---|---|---|---|---|
| F01 | **未受領** | 未取得 | 受領資料ではCI-INT / main | CI-INT | main | EXCLUSIVE（要確認） | null（CI-INTはFU集合外） | `scripts/ci/**` または `.github/**` なら **Protected** かつ `p2-trust-path` | — | EXTERNAL_INPUT_REQUIRED |
| F03 | cicd/security-lake/configure_datadog_subscriber.py | 678a0c3… / 100644 | UNASSIGNED | CI-INT | main | EXCLUSIVE | null | 非該当 | 一致（cicd DIR） | CONFIGURATION_GAP → Decisionで解消可 |
| F04 | cicd/promotion/selection_contract.py | 1a1a8a9… / 100644 | UNASSIGNED | CI-INT | main | EXCLUSIVE | null | 非該当 | 一致 | 同上 |
| F05 | cicd/promotion/promote.py | ce4a3f3… / 100644 | UNASSIGNED | CI-INT | main | EXCLUSIVE | null | 非該当 | 一致 | 同上 |
| F06 | cicd/github-actions/scripts/oidc.sh | 79997c1… / 100644 | UNASSIGNED | CI-INT | main | EXCLUSIVE | null | 非該当（`.github/**`外） | 一致 | 同上。OIDC関連のためSecurity reviewer指定を推奨 |
| F07 | **未受領** | 未取得 | 受領資料ではPR-O / O4 / integration | PR-O | integration | EXCLUSIVE | O4 | 候補次第 | — | EXTERNAL_INPUT_REQUIRED |
| F08 | infra/modules/event_integration_adapter/main.tf | 4704e7c… / 100644 | UNASSIGNED | PR-O | integration | EXCLUSIVE | **未定**（Owner判断） | 非該当 | 一致 | CONFIGURATION_GAP → Decisionで解消可 |
| F09 | infra/modules/instance_schedule_controller/main.tf | a37e009… / 100644 | UNASSIGNED | PR-C | integration | EXCLUSIVE | **未定**（Owner判断） | 非該当 | 一致 | 同上 |
| F11 | **未受領** | 未取得 | 受領資料ではPR-C / C3 / integration | PR-C | integration | EXCLUSIVE | C3 | 候補次第 | — | EXTERNAL_INPUT_REQUIRED |
| F12 | **未受領** | 未取得 | 受領資料ではPR-S / S7 / integration | PR-S | integration | EXCLUSIVE | S7 | 候補次第 | — | EXTERNAL_INPUT_REQUIRED |
| F14 | cicd/appdynamics/configure_controller.py | caefd51… / 100644 | UNASSIGNED | CI-INT | main | EXCLUSIVE | null | 非該当 | 一致 | CONFIGURATION_GAP → Decisionで解消可 |
| F19 | **未受領** | 未取得 | 受領資料ではINT / integration | INT | integration | EXCLUSIVE | null（INTはFU集合外） | `infra/catalog/**`なら非該当 | — | EXTERNAL_INPUT_REQUIRED |

### 4.1 既存5件の候補（参考・未確定）

Catalog上で受領資料の帰属に合致し、かつ11B-3で変更されたPathを候補として挙げる。**確定にはMain Astraの調査結果が必要。**

| ID | 候補Path | Catalog規則 |
|---|---|---|
| F01 | `scripts/ci/draft_interface_binding.py` 等 `scripts/ci/**` | row 1: CI-INT / main / EXCLUSIVE（L32） |
| F07 | `ops/lambdas/event_forwarder/forwarder.py` | row 370: PR-O / O4 / integration（L3918） |
| F11 | `scripts/platform-bootstrap/render_flux_tenancy.py` | row 123: PR-C / C3 / integration（L1318） |
| F12 | `infra/modules/network_firewall/**`、`infra/modules/dns_firewall/**`、`infra/services/dev/ca-central-1/network-protection/**` | rows 44/45/52: PR-S / S7 |
| F19 | `infra/catalog/dependencies.json`、`infra/catalog/interfaces/**` 等 | rows 6–14: INT / integration |

### 4.2 未登録7件の個別判定

| 判定項目 | F03/F04/F05/F06/F14（cicd） | F08（event_integration_adapter） | F09（instance_schedule_controller） |
|---|---|---|---|
| 既存規則内の正式帰属 | なし（UNASSIGNED、E-07） | なし | なし |
| Owner限定Decisionで解消可否 | **Phase 02の書込みに限り可**（E-05: exact manifest＋trusted base Decisionを要求） | 同左 | 同左 |
| Exact Writer Manifestで解消可否 | 可（E-14の構造を再利用、権限は新規） | 可 | 可 |
| Catalog先行登録の要否 | Phase 02: 不要。**main向けPR前: 必須**（E-11） | 同左 | 同左 |
| FUの必要性 | 不要（CI-INTはFU集合外、E-16/main_fu_registry L41） | **要判断**: PR-O配下のためmain FU source reviewでexact_writers対象となる可能性。O1–O7のいずれかの割当、またはnull維持をOwner決定 | 同左（C1–C6またはnull） |
| Protected Path | 非該当（E-17） | 非該当 | 非該当 |
| 必要Decision | Batch Writer指定（OD-B11B4-WRITER-01案）。cicd全体のCI-INT登録はO-13/O-21系のWriter・Ownership Decision | 同左＋FU決定 | 同左＋FU決定 |
| 必要な正式根拠 | 0007 `cicd` 規則（E-09）、MP L194 | 0007 L445–455 | 0007 L390–400 |

### 4.3 既存5件の兼務・Branch適合性

| 観点 | 判定 |
|---|---|
| EXCLUSIVEの意味 | Catalog上の単一論理Writer。物理的な編集者を限定する規定はCatalogにない（E-05は「exact manifestとtrusted base Decision」を要求）。→ **論理Writerの承認済みPatchをCodexが機械的に格納する方式は、Decisionで明示すれば適合し得る** |
| EXCLUSIVE_MAIN_ONLY | mainのみ。先行実装Branchへの適用は**不可**。F02および26規則（RT-01、GUARD-01、EMU-PARITY-01）は対象外を維持 |
| branch=integration（F07/F11/F12/F19） | 最終配送はintegration系。先行実装Branchは「staging」として扱い、Phase 05で配送経路を確定 |
| branch=main（F01） | 最終配送はmain。F01がProtected Pathの場合、編集はGuardの「ask」対象（E-17）であり、確認はScope内承認のみ（E-18 L44–46） |
| 兼務 | 1 Commitに5論理Writer（CI-INT、PR-O、PR-C、PR-S、INT）＋新規7件が同居。各論理Writerの**個別承認（Patch内容の承認）**をDecisionに列挙することが条件 |

---

## 5. Minimum Change Strategy

| 方式 | 既存Source変更 | 管理負担 | 将来保守 | 再承認 | Base変更 | 現行規則との整合 | 評価 |
|---|---|---|---|---|---|---|---|
| A. Batch限定Owner Decision | なし | 小 | Catalog未登録が残る | Batch毎 | なし | 単独ではWriter記録（MP L194、E-05のexact manifest）が不足 | 単独不採用 |
| B. Exact Writer Manifest＋個別Delegation | なし | 中 | 同上 | Batch毎 | なし | E-05・E-14と整合 | Aと統合して採用 |
| **A+B（推奨）** | **なし** | 中 | main統合前にCが必要 | 本Batchのみ | **なし** | 整合（Phase 02の範囲） | **採用** |
| C. 別BatchでOwnership登録（0007系サブセット） | ownership.json、test_int00_contracts.py、CI側期待値（E-12） | 中 | 恒久解消 | INT承認＋CI | **あり**（先行Merge後にBase更新） | 整合。ただしCI変更を伴いPhase 05以降 | **後続Gateとして採用** |
| D. MASTER POLICY / Repository Governance改訂 | AGENTS.md（GOV、Protected） | 大 | 恒久 | Owner＋GOV | あり | 整合 | **AGENTS.mdのv19.1整合のみ後続で採用**。11B-4の前提にしない |

**推奨根拠**: A+BはSource・Base変更ゼロでPhase 02の禁止事項（検証、CI誘発、PR）に触れない。CはE-11によりそもそも同一Deltaに入れられないため、後続化が唯一の整合的配置。Dは矛盾を恒久解消するが、MP L79の「記録して保留」で11B-4は進められるため前提にしない。

**C実施時の推奨範囲**: 0007全体（72規則）ではなく、少なくとも本Batchの3規則（`cicd`、`event_integration_adapter`、`instance_schedule_controller`）を含むこと。0007全体を採るかサブセットかはOwner判断（全体採用なら他のpreimplementation Pathも同時解消）。

---

## 6. Required Owner Decisions

| No | Decision ID案 | 内容 | Phase 02で必須 | 根拠 |
|---|---|---|---|---|
| D-1 | OD-B11B4-POLICY-DESIGNATION-01 | MP v19.1を11B-4の支配方針として明示指定。AGENTS.md v18.0記載との矛盾を記録 | 必須 | AGENTS L30–34、MP L79 |
| D-2 | OD-B11B4-WRITER-01 | 12 PathのExact Writer Manifest（論理Writer、Base/New Blob、Mode、FU）を承認 | 必須 | E-05、MP L194 |
| D-3 | OD-B11B4-FU-01 | F08/F09のFU（O?/C? またはnull）を決定 | 必須（null維持を選ぶ場合もその旨を決定） | main_fu_registry L41、E-13 |
| D-4 | OD-B11B4-DELEGATION-01 | Codex（実Actor特定）へ機械的適用・単一Commit・通常Pushを委任。AGENTS L22の例外 | 必須 | MP L192, L234、E-14 |
| D-5 | OD-B11B4-PHASE-DEFERRAL-01 | AGENTS L203/L213/L382–394、CLAUDE.md L55–58の要件をPhase 04/06/07/08へ延期（免除・削除なし） | 必須 | MP L79 |
| D-6 | OD-B11B4-BASE-ELIGIBILITY-01 | 11B-3による `scripts/local-workflow/handoff.py`（EXCLUSIVE_MAIN_ONLY）変更の扱いを決定（当時のDecision提示、またはBaseとしての扱い） | 必須 | E-15、row 418 |
| D-7 | OD-B11B4-REGISTRATION-GATE-01 | Ownership登録（C）をPR作成前の必須Gateとして記録。実施はINT Writer承認・別Batch | 必須（Gateの記録のみ） | E-08、E-11 |
| D-8 | OD-GOV-AGENTS-V19-ALIGN-01 | AGENTS.mdのv19.1整合改訂（GOV Writer、Protected） | 不要（後続） | E-04、E-17 |
| D-9 | O-13 / O-21系 | cicd/全体およびpreimplementation PathのWriter・Ownership恒久変更 | 不要（Cと同時） | MP L232 |
| D-10 | O-02系 | 12 PathにProtected Source（例: F01が`scripts/ci/**`）が含まれる場合の具体的変更承認 | F01確定次第 | MP L131, L232 |

---

## 7. Proposed Batch Authorization Contract

```yaml
decision_id: OD-B11B4-IMPL-AUTH-01        # 案。D-1〜D-7を束ねる親Decision
status: DRAFT_NOT_EFFECTIVE
authority: Owner (takayuki-ishida-engineer)  # 承認時にOwnerが記入
policy: MASTER POLICY v19.1 (2026-12-13) — explicitly designated (D-1)
phase: Phase 02 — Source Implementation
scope: >
  Batch 11B-4 の確定Patch（Main Astra作成・Owner承認済み）を、
  Exact 12 Pathに対し単一Atomic Commitとして指定先行実装Branchへ格納する。
  技術仕様の変更・再設計を含まない。DEV限定。
repository: takayuki-ishida-engineer/aws-terraform-portfolio
branch: claude/preimpl-option-c-20261211
base:
  commit: 53b654884e472e1f8029566f771d23cb9a6ff5fb
  tree:   ec57a5f387478c2b1dec6aad2b5e7db07ddbd8d6
  parent: 3851c3f6b6ff63f216780f6247ea702ced2748ae
  eligibility: PENDING (D-6)
exact_paths:            # 12件。new_blob と未受領5件は Owner/Main Astra が記入
  - {id: F01, path: "<要入力>", mode: "<要入力>", base_blob: "<要入力>", new_blob: "<要入力>", writer: CI-INT, branch_class: main,        fu: null,  protected: "<要判定>"}
  - {id: F03, path: cicd/security-lake/configure_datadog_subscriber.py, mode: "100644", base_blob: 678a0c3c9d8436aa7e2fdd6caade688b09ad248a, new_blob: "<要入力>", writer: CI-INT, branch_class: main, fu: null, protected: false}
  - {id: F04, path: cicd/promotion/selection_contract.py,              mode: "100644", base_blob: 1a1a8a9204a18bfd679e033daf893b87057776cb, new_blob: "<要入力>", writer: CI-INT, branch_class: main, fu: null, protected: false}
  - {id: F05, path: cicd/promotion/promote.py,                         mode: "100644", base_blob: ce4a3f332ee75d386ebb3bbdc58267180e8f0bbc, new_blob: "<要入力>", writer: CI-INT, branch_class: main, fu: null, protected: false}
  - {id: F06, path: cicd/github-actions/scripts/oidc.sh,               mode: "100644", base_blob: 79997c10cd2245ac96a3cfc088842e19690bf398, new_blob: "<要入力>", writer: CI-INT, branch_class: main, fu: null, protected: false}
  - {id: F07, path: "<要入力>", mode: "<要入力>", base_blob: "<要入力>", new_blob: "<要入力>", writer: PR-O, branch_class: integration, fu: O4, protected: "<要判定>"}
  - {id: F08, path: infra/modules/event_integration_adapter/main.tf,   mode: "100644", base_blob: 4704e7cec8c9a1617d44fe8fba67f743207c2510, new_blob: "<要入力>", writer: PR-O, branch_class: integration, fu: "<D-3>", protected: false}
  - {id: F09, path: infra/modules/instance_schedule_controller/main.tf, mode: "100644", base_blob: a37e0092d8b9ece21893a1a50d61b33b467254a4, new_blob: "<要入力>", writer: PR-C, branch_class: integration, fu: "<D-3>", protected: false}
  - {id: F11, path: "<要入力>", mode: "<要入力>", base_blob: "<要入力>", new_blob: "<要入力>", writer: PR-C, branch_class: integration, fu: C3, protected: "<要判定>"}
  - {id: F12, path: "<要入力>", mode: "<要入力>", base_blob: "<要入力>", new_blob: "<要入力>", writer: PR-S, branch_class: integration, fu: S7, protected: "<要判定>"}
  - {id: F14, path: cicd/appdynamics/configure_controller.py,          mode: "100644", base_blob: caefd51f082fc8d31aa7bb97ac27fe33d2e926ae, new_blob: "<要入力>", writer: CI-INT, branch_class: main, fu: null, protected: false}
  - {id: F19, path: "<要入力>", mode: "<要入力>", base_blob: "<要入力>", new_blob: "<要入力>", writer: INT, branch_class: integration, fu: null, protected: "<要判定>"}
writer_model:
  logical_writer: 各Pathの writer（上表）。Patch内容の承認責任を負う
  author_of_patch: Main Astra（技術判断・確定Patch作成）
  file_editor: Codex（機械的適用のみ。内容の追加・修正・再生成は禁止）
  git_storer: Codex（単一Commit、通常Push）
  catalog_status: F03/F04/F05/F06/F08/F09/F14 は Catalog未登録。本Decisionの帰属はBatch限定であり、Catalog登録を代替しない
exclusivity:
  - EXCLUSIVE: 論理Writerごとの単一責任を維持。同一Pathに複数論理Writerを置かない
  - EXCLUSIVE_MAIN_ONLY: 対象外。F02および全26規則は委任しない
  - PROTECTED_NO_WRITE / GENERATED_ONLY / APPEND_ONLY / MANIFEST_GATED: 12 Pathに含めない（含まれる場合は停止）
delegation:
  delegate: "<Codex実Actor／実行環境／GitHub権限を記入>"   # 未取得
  authority_ref: OD-B11B4-DELEGATION-01
  one_shot: true
  permitted:
    - 固定Baseのcheckout（読取）
    - 確定Patchの適用（Exact 12 Pathのみ）
    - 適用後Blob識別子と manifest new_blob の照合（Git識別情報のReadback。MP L73により実行テストと区別）
    - 単一Commit作成（作成者情報・Co-author規則はRepository規則に従う）
    - git push origin claude/preimpl-option-c-20261211（通常Push、明示Remote/Ref）
    - Push結果のReadback（Remote HEAD）
authorized_changes: Exact 12 Pathの内容変更のみ（Mode変更・追加・削除・移動なし。必要な場合は停止）
prohibited_actions:
  - 12 Path以外の変更、Patch内容の改変・再生成
  - ownership.json / AGENTS.md / CLAUDE.md / MASTER POLICY / CI / Workflow / Lock / Evidence の変更
  - テスト、Lint、Build、fmt、validate、plan、git diff --check、git apply --check を検証目的で実行
  - PR作成、Workflow dispatch、CIを誘発する操作、Merge、Force Push、Branch作成・削除・Rebase
  - main・integration/** へのPush
  - 実AWS/EKS/SaaS操作、認証試験、Secret取扱い
  - Guard拒否の迂回、権限変更
phase_deferral:            # D-5。免除・削除ではなく延期
  - AGENTS L203/L213 offline/security tests → Phase 04（技術検証）/ Phase 06（Local Full CI）
  - AGENTS L394 git diff --check → Phase 04 / 06
  - AGENTS L382–383 最新mainからの新規Branch → Phase 05/07 のWave作成時（最新main基準、MP L175）
  - AGENTS L384–388 PR・PR Safety CI・Full CI → Phase 07
  - 独立レビュー（Merge前）→ Phase 08
  - CLAUDE.md L55–58 完了条件 → 11B-4では「Push成功＋Readback」を終了条件とし、CI成功条件はPhase 07で適用
independent_review:
  phase_02: Claudeによる静的照合（manifest一致、変更範囲、Security境界、R5/選択契約への影響）。実行検証なし
  phase_08: Merge前独立レビュー（MP L180–182）。Codex・Main Astraの自己レビューは独立レビューに数えない
git_delivery:
  commits: 1（Atomic）
  push: 通常Push（Fast-forward）。Remote HEADがBase Commitと一致しない場合は停止
  completion: Push成功とRemote Readback（新HEAD・Tree・変更Path一覧）の報告で即終了
expiration: "<Ownerが記入（例: 承認時刻からの有効時間）>"   # 架空値を入れない
stop_conditions:
  - Remote BranchのHEADが 53b6548… と不一致
  - いずれかのPathのBase Blob/Modeが不一致、またはPatch適用後Blobが new_blob と不一致
  - 12 Path以外に差分が生じる
  - 12 PathにEXCLUSIVE_MAIN_ONLY / PROTECTED_NO_WRITE / GENERATED_ONLY / APPEND_ONLY / MANIFEST_GATED が含まれる
  - Protected Path編集でGuardが deny、または Scope外の確認要求
  - 当該Branchを head とする open PR（main / integration/** 向け）が存在する（PushがCIを誘発するため）
  - Workflow Triggerが Base Tree の読解（E-19）と異なる
  - 有効期限切れ、Actor/権限が Decision と不一致
  - Secret・実値・認証情報の混入を検知
approval_requirements:
  - Owner: D-1〜D-7 の承認、exact_paths の全項目確定、expiration と delegate の記入
  - 各論理Writer（CI-INT / PR-O / PR-C / PR-S / INT）のPatch内容承認（Ownerが兼ねる場合はその旨を明記）
  - F01がProtectedの場合: O-02系の個別承認（D-10）
remaining_blockers: Section 10 / 12 参照
```

---

## 8. Required Repository Governance Changes

**11B-4の前提として必要なRepository変更: なし。**（A+BはSource変更ゼロ）

後続で必要な変更（いずれも本Batchでは実施しない）:

| No | 対象 | 理由 | Writer / 承認 | 時期 |
|---|---|---|---|---|
| R-1 | `infra/catalog/ownership.json`（少なくとも `cicd`、`infra/modules/event_integration_adapter`、`infra/modules/instance_schedule_controller` の3規則） | main_fu_registry L196 の unassigned拒否、L198–200 の catalog不変要件により、main向けPR前に先行登録が必要 | INT（E-08 L35–36）、O-13/O-21系 | Phase 05前の別Batch・別PR |
| R-2 | `infra/modules/context/tests/test_int00_contracts.py`（規則数・digest） | 0007と同時に必要 | INT | R-1と同時 |
| R-3 | `scripts/ci/integration_catalog.py` L680 の431固定、`integration_contract.json` の closure delta | 規則数変更に伴うCI側整合（期待値改変で誤実装を通さないこと、MP L173） | CI-INT（Protected） | Phase 05 |
| R-4 | `AGENTS.md` の支配方針（v18.0→v19.1）、Codex役割、先行実装Branch・Phase別検証の記述 | C-01〜C-05の恒久解消 | GOV（Protected、E-17） | Phase 10または別GOV Batch |
| R-5 | `CLAUDE.md` のWriter登録 | Catalog上未割当（0007適用後も未割当17 Pathに含まれる、E-08 L33） | GOV | R-4と同時 |
| R-6 | `docs/preimplementation/ci-change-candidates.md` L173（490規則）とpatch本文（503規則）の記載差 | 記録の整合 | GOV | 文書整合時 |

---

## 9. Codex Execution Eligibility

| 条件 | 状態 |
|---|---|
| 確定Patch（Main Astra作成）とnew_blob一覧の確定 | 未確認（未受領） |
| Exact 12 Pathの確定 | 7/12のみ確定（Base Blob取得済み） |
| Base適格性（D-6） | 未確定 |
| 論理WriterごとのPatch承認 | 未取得 |
| Codexの実Actor・環境・GitHub権限 | 未取得 |
| Decision発効（Owner承認・有効期限） | 未発効 |
| Push先がWorkflow push Trigger外 | 静的にはTrigger外（E-19） |
| open PRの不存在 | **未確認**（本セッションからGitHub APIの読取が許可されていない）。Codex実行直前の停止条件に指定 |
| Guard（.claude/hooks）との整合 | Codex環境は`.claude`の対象外。Guardを迂回しない旨をDecisionで規定。F01がProtectedの場合は追加承認 |

**判定: 現時点で INELIGIBLE。** 上記の未取得項目が揃えば、単一Codexによる一体適用は以下の成立条件で適格となる。

1. 論理Writer（Catalog/Decision）と編集者・格納者（Codex）の分離がDecisionに明記されている。
2. CodexはPatchを改変せず、適用後Blobがmanifestと一致する場合のみCommitする。
3. 12 PathにEXCLUSIVE_MAIN_ONLY等の非委任規則Pathが含まれない。
4. Push先は指定先行実装Branchのみで、CIを誘発しないことが直前に確認されている。
5. 終了条件はPush成功とReadbackで、テスト・CI・PRを付加しない。

---

## 10. Remaining External and Environment Conditions

| No | 事項 | 分類 | 解消主体 |
|---|---|---|---|
| X-1 | F01/F07/F11/F12/F19の実Path・Base Blob | EXTERNAL_INPUT_REQUIRED | Main Astra（既存調査結果） |
| X-2 | 12 Path全件のnew_blob（確定Patch） | EXTERNAL_INPUT_REQUIRED | Main Astra |
| X-3 | 添付予定だったGovernance契約案・既存調査結果 | EXTERNAL_INPUT_REQUIRED | Owner |
| X-4 | 11B-3でのhandoff.py（EXCLUSIVE_MAIN_ONLY）変更の根拠 | OWNER_APPROVAL_REQUIRED | Owner |
| X-5 | Codex実Actor・権限・実行環境 | EXTERNAL_INPUT_REQUIRED | Owner |
| X-6 | Decision有効期限 | OWNER_APPROVAL_REQUIRED | Owner |
| X-7 | open PRの有無 | NOT_VERIFIED | Codex実行直前に確認 |
| X-8 | F08/F09のFU | OWNER_APPROVAL_REQUIRED | Owner |
| X-9 | 0007の適用可否（`git apply --check`） | NOT_VERIFIED（検証フェーズで実施） | Phase 04以降 |
| X-10 | 最終配送経路（main系とintegration系の混在、C-10） | INTEGRATION_CONFLICT（延期） | Phase 05でOwner判断 |

---

## 11. Acceptance Criteria Evaluation

| 受入条件 | 評価 | 根拠 |
|---|---|---|
| 全12 Pathの帰属・必要条件を個別判定 | **PARTIAL** — 7件は確定判定、5件は受領資料の帰属＋Catalog候補を提示、実Path未受領で保留 | Section 4 |
| 未登録7件の解消方式を明確化 | **MET** | Section 4.2、5 |
| 既存5件の兼務・Branch適合性を判定 | **MET（条件付き）** — 方式としての適合条件は確定、Path単位は保留 | Section 4.3 |
| 単一Codex一体適用方式の成立条件を確定 | **MET** | Section 9 |
| Owner Decisionだけで解消可能な事項を分離 | **MET** | Section 3（右列）、6 |
| 正式な規則変更が必要な事項を分離 | **MET** | Section 8 |
| Guard、非委任、既存Securityを維持 | **MET** | Section 7 exclusivity / prohibited / stop |
| Ownerが判断可能な具体的契約案を提出 | **MET（未記入項目あり）** | Section 7 |
| 根拠不足を推測によって解消しない | **MET** — 未受領・未確認は全て明示 | Section 1, 10 |

---

## 12. GO / NO-GO Recommendation

**判定: NO-GO（現時点）／ 条件充足でGO推奨。**

GOへの切替条件（全て必須）:

1. X-1・X-2・X-3: 12 Path全件の実Path・Base/New Blob・ModeがOwnerにより確定され、Section 7に記入される。
2. X-4（D-6）: handoff.py変更の扱いがOwnerにより決定され、Base適格性が確定する。
3. D-1〜D-5、D-7がOwner承認され、F01がProtectedの場合はD-10も承認される。
4. 各論理WriterのPatch内容承認が記録される。
5. X-5・X-6: Codex実Actor・権限・有効期限が記入される。
6. Codex実行直前にX-7（open PRなし）とRemote HEAD一致を確認できる。

GO後も、Ownership登録（R-1〜R-3）はPR作成前の必須Gateとして残る。Phase 02の完了は「承認済み設計 ≠ 実装済み ≠ Activation許可 ≠ 検証済み」（MP L236）を維持し、Source充足以外を主張しない。
