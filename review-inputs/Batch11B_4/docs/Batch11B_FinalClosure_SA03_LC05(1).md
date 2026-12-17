# Batch 11B Final Limited Closure — LC-05 Implementation Actor and Governance Eligibility Closure / SA03

調査基準日：2026-12-16（Toronto）｜Phase 02｜固定Sourceの静的読解・既存証跡の再利用｜Owner向け OD-I03 判断資料

## 1. Research Status

**RESEARCH_COMPLETED。推奨：対象に保護例外・Writer未確定Pathを含み得るMethod Cは総合 LEVEL 3。** 単一担当という設計自体には一律の禁止がない。Ownerが内部AstraをChatGPT第一担当の**当該Batch限りの実行経路**に明示指定し、既存Writerの範囲内で権限を限定できる部分は LEVEL 2 が候補。現時点で内部Astraが書き込めると認定したPathは **0**。

決め手は、固定Catalogが自らを実行権限でないと明記し、対象26参照Fileに `main` と `integration` の異なる規則、明示的な `EXCLUSIVE_MAIN_ONLY`、さらに9件の規則未一致が共存すること。単一Commitに収める合意だけでは解消しない。実効規則に拒否された範囲への同じ方式の強行は LEVEL 4。F17/F18を変えて自分に権限を与えることも不可。

| 軸 | 結果 |
|---|---|
| 技術仕様 | LC-05は実装主体・許可条件を確定する。個々の技術仕様は他担当およびMain Astraの専管。Gitの未実証を技術契約未確定の理由にしない |
| Governance | OD-I01は第一候補選択、OD-I02は計画のみ。OD-I03未決定。Implementation Authority / Governance Authority ともに `CLOSED` |
| Git／環境 | 既存適合Checkout・共有・編集／実効認証／通常Commit・Pushは未実証。MD作成・共有の実績とは別 |
| Batch／実効性 | `SOURCE_INCOMPLETE` / `RUNTIME_NOT_VERIFIED`。Pilot、実装、Activation、資格付与、Merge、次工程移行なし |

## 2. Assigned Scope and Exclusions

対象は LC-05（指示書 §16）。評価単位は R3-06再調査版の WS01–WS10 と F01–F26、既存I02-Aの登録差分（**F19内。27件目ではない**）。評価は「そのPathで変更が必要になった場合」であって、次回Allowlistでも編集指示でもない。以下の F-ID は R3-06 系、過去の R3-05 の F-ID は `R5:Fxx` と区別する。

| 調査開始時の区分 | 対象 | 扱い |
|---|---|---|
| EXISTING_EVIDENCE_SUFFICIENT | Method Cの選択、標準App制限、Git APIの非等価性、固定Workflowの既知Trigger、Pilot素案、既存Sourceの技術的接点 | §5で再利用。Capability Matrix再作成、方式比較、一般製品仕様の再調査なし |
| TARGETED_RESEARCH_NEEDED | 主体の明示性、旧限定承認の失効・適用範囲、Writer/FUの空白、共有Pathとmain限定、保護契約整合、承認と独立レビュー、操作確認の境界 | 指示書 §8 条件3・6。原本の該当箇所だけを固定Commitと照合 |
| NOT_RESOLVABLE_IN_CURRENT_SCOPE | 実Actor、現在の権限と実効Guard、Git経路、独立した実観測、実環境、Ownerの未決事項 | §16–17の提供者と成立条件を明記し、未確認は停止。試行で埋めない |

SA01のArchitecture／AWS Config、SA02のRegistry存在確認・修正仕様・26候補の技術採否、GitHub App機能やモデル適用の調査、全体Source再レビューは除外。対象Source・テスト・検証スクリプトの実行、リポジトリ変更、Git操作試験、Pilot、他担当への再割当はしていない。

## 3. Authoritative Documents and Access Status

以下は証跡の参照名。長文資料は原則として取得テキストの1始まり行番号、PDFは印刷ページ・節を併記する。過去指示は履歴であり今回の命令ではない。

| ID | 原本・正本と該当範囲 | Accession Status・限界 |
|---|---|---|
| M | [MASTER INSTRUCTION — DOTS v1.3](https://chatgpt.com/library?file_id=libfile_fde3_f-e791ddcdce588191b5cc2aad60b60b44_2aa3ae31939481919b89dabd59f0b318&account_id=personal)、全3,308行。§§0–9、10–13、16–25、特にOD-I01～03 | DIRECTLY_CONFIRMED。承認済み事項と未決事項を分離 |
| P | [AWS_Terraform_Portfolio_MASTER_POLICY_20261213_v19_1.pdf](https://chatgpt.com/library?file_id=libfile_fde3_f-a519df15c9bc8191a0c2a5da23c2b87f_2aa3ae31939481919b89dabd59f0b318&account_id=personal)、全11ページ、特に pp.1–3、5、7–9、11 | DIRECTLY_CONFIRMED。現行上位方針。実行許可証ではない |
| B3 | [Portfolio_Codex_Batch11B_3_20261215_FINAL_v1_0.md](https://chatgpt.com/library?file_id=libfile_fde3_f-2a8ac8d0f9d48191bf893b0a4858946c_2aa3ae31939481919b89dabd59f0b318&account_id=personal)、§0 / Part I §§1–3, 8、Appendix A/G、Part II | DIRECTLY_CONFIRMED。本文および内包された旧仕様の同定は§4 |
| B2 | B3 L917–2553。11B-2 v1.0はL921からEOF、特に§§1–4, 6, 8 | DIRECTLY_CONFIRMED。実行指示は旧版。Part Iの変更点に優先しない |
| B1 | Batch 11B-1 六ファイルの限定契約 | 原指示書単体 UNAVAILABLE。B2 L927–966の既存承認範囲・Push後の六件と検証延期条件は DIRECTLY_CONFIRMED。旧例外IDの全文、個別署名・許可証は復元しない |
| A | [Portfolio_Codex_Preimplementation_Confirmed_Fixes_Batch11A_20261214_v1_2.md](https://chatgpt.com/library?file_id=libfile_fde3_f-d4cb17c188d4819192efeebc64766413_2aa3ae31939481919b89dabd59f0b318&account_id=personal)、L7–38, 169 | DIRECTLY_CONFIRMED。CI-INT/GUARD-01とAGENTSの一回限定処理の先行契約。許可の存続は示さない |
| I | [Owner提示「Batch 11B-3 実装結果」](https://chatgpt.com/c/6b2184ea-c62c-83e9-80f6-5a4f4c49a9c9?messageId=8d87f071-50bc-4648-9705-21a508e0010f) §§1, 4, 6–7 | DIRECTLY_CONFIRMED は提示された報告本文。Push権限・実行ログを独立実証した意味ではない |
| R5 | [dots調査結果Part3_SA01_SA03_SA04_SA05(1).md](https://chatgpt.com/library?file_id=libfile_fde3_f-14448f2064d88191a1843b1be5218196_2aa3ae31939481919b89dabd59f0b318&account_id=personal)、R3-05 / SA05 L1723–2182 | REUSED_PREVIOUS_EVIDENCE。R5は本書内での報告略号で、Architecture R5ではない |
| R6 | [dots調査結果Part3_SA06(1).md](https://chatgpt.com/library?file_id=libfile_fde3_f-dcf8f0d35b848191b42eeb11fba9a9a3_2aa3ae31939481919b89dabd59f0b318&account_id=personal)、特に L1–25, 49–79, 112–147, 162–206, 239–259 | REUSED_PREVIOUS_EVIDENCE。再調査版。旧版は RECOVERY_FAILED で不使用。F-IDのBlob・ModeとWriter側は独立照合 |
| G | [固定GitHub Source](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/53b654884e472e1f8029566f771d23cb9a6ff5fb)：AGENTS、Ownership、該当するWriter・保護資料 | DIRECTLY_CONFIRMED／INDEPENDENTLY_RECONFIRMED、§7。Branch最新や有効権限とは別 |

LC-05で設計図の読み替え・リソース判断は不要のため、R5図面・ZIP内設計やSA02の旧Network再調査は新たに確認せず、M §§4–6にある承認済み設計境界のみ使用。前回統合監査の採否はMのAP-07/08と訂正事項に限定。別の版やAI回答単独から例外を認定しない。

## 4. Fixed Source and Version Baseline

| 項目 | 固定値・扱い |
|---|---|
| Repository / Branch | `takayuki-ishida-engineer/aws-terraform-portfolio` / `claude/preimpl-option-c-20261211`（指定先行Branch名。現時点の先端未取得） |
| [Commit](https://api.github.com/repos/takayuki-ishida-engineer/aws-terraform-portfolio/git/commits/53b654884e472e1f8029566f771d23cb9a6ff5fb) | `53b654884e472e1f8029566f771d23cb9a6ff5fb` |
| [Tree](https://api.github.com/repos/takayuki-ishida-engineer/aws-terraform-portfolio/git/trees/53b654884e472e1f8029566f771d23cb9a6ff5fb?recursive=1) | Commitのtree = `ec57a5f387478c2b1dec6aad2b5e7db07ddbd8d6`。固定Commit指定の再帰Tree 2,138 entries、truncated=false |
| Parent | `3851c3f6b6ff63f216780f6247ea702ced2748ae`、1件。B3 L34の旧開始HEAD。これを今回の開始点としない |
| B3 文書 SHA-256 | `857b7a76a2d352ce3bc9ae455c6c38ca201964732cd92384257e64bbccdcb581`。取得テキストをLF連結、末尾LFを含めた451,085 bytesで指定値一致 |
| B2 文書 SHA-256 | `c7bed3caf35526ce5f9552ecf57286de051948c110480435fedc66d0e36c3be4`。同じ表現でB3 L921–EOFを算出しL919と一致 |
| 適用版 | MASTER POLICY v19.1 / DOTS v1.3 / 固定AGENTS（冒頭はv18.0） / 11B-3 FINAL v1.0。報告におけるGit Blob SHAと上記文書Digestは別物 |

確認は固定資料の読取処理のみ。文書ハッシュ一致は内容同定を補強するが、署名、現在権限、原本ファイルの転送経路、Repositoryの実Checkoutを保証しない。

## 5. Existing Evidence Reused

| 旧ID／位置 | 再利用する結論 | 今回新たに認定しないこと |
|---|---|---|
| R5:P01–P03、R5:F01–F03、R01、§§9–12 | 非検証Phase、既存Checkout、通常Push、実装者の別途認定、単一格納責任、個別Protected許可 | 現在のPolicy適合・書込権限は自動移転しない |
| R5:G01–G06、§§8.3–8.4、CF04–06 | API≠通常Push。固定7 Workflowは当該Branchへの明示的な直接push該当なしとの既存読解。Open PRや適用元・外部自動化次第で間接起動の余地 | 非起動の証明、実効Ruleset、認証成功。既存の製品調査は反復しない |
| R5 §§15–17、R3-05-OD01–08 | 最小操作確認、非Portfolio隔離Pilot案、独立readback、成功直後終了 | M OD-I01/02で候補・計画まで進んだだけ。実行許可は別 |
| R6:F01–F26、WS01–10、PC01–07、CF-01–08、C01/C02 | 共通Fileの単一責任、候補・Callerの接点、今回の母集団 | 調査対象File≠編集対象。Caller成立、技術採否、実効権限を追認しない |
| I §§1,4,7 | 前回は15既存File、Writer Rule一致5（integration 3、CI-INT 1、GUARD-01 1）、未一致10との報告。通常Push後CLOSED | 今回の26件との件数比較で権限を類推しない。旧実行主体と内部Astraの同一性も示さない |

## 6. Targeted Additional Research Performed

1. P §§03,05,06,06A,08を、固定AGENTSの実行手順・停止条項、AとB2/B3の期限付き処理に照合した。恒久改訂と単発Decisionの境界を§10に示す。
2. R6のF-IDを固定TreeのPath・Blob・Modeに対応付け、現行Ownershipの431行の規則集合から EXACT、PATTERN、DIRECTORY の適用を読解した。未一致を埋める案は未適用資料としてのみ照合した。
3. 実装Branchと保護されたmainでの資格を混同しないため、固定Source内で関連する登録、既存のWriter解決・保護規則だけを確認した。履歴上の合格や現在有効な実行許可に読み替えていない。
4. 11B-1単独原本と11B-3実装報告の既存記録を必要部分に限り探索した。前者はB2に残る記述まで、後者はOwner提示本文を取得。公開製品仕様の再検索・現行Branchの照会・適用試験は行っていない。

## 7. Evidence Register

### 7.1 Governance Original Evidence Register

資料IDは§3と対応。以下の各判断はすべてPhase 02／11B、特記なき限りOD-I03関連。外部Vendor・Runtime Authorityそのものは発行も検証もしない。

| ID | Evidence Type / Accession Status | 原本位置・旧ID | 確認事実・限界 |
|---|---|---|---|
| E01 | OWNER_APPROVED / DIRECTLY_CONFIRMED | M §§0–7、16、18–25 / OD-I01,02,03、AP-07～10 | 調査と個別成果物だけ。Owner採否とMainの技術統合は後続 |
| E02 | GOVERNANCE_ORIGINAL / INDEPENDENTLY_RECONFIRMED | P pp.1–3 L21–41,65–101,125–162 / R5:P01 | 実行検証の延期、誘発禁止、識別・範囲・結果読取との差。矛盾は正式な契約変更まで保留 |
| E03 | GOVERNANCE_ORIGINAL / INDEPENDENTLY_RECONFIRMED | P pp.7–9 L351–370,388–428,467–479 / R5:P02 | 役割、独立性、Decision項目、保護変更、Writer、Codex Task限界。単一Actorの資格や例外は未付与 |
| E04 | GOVERNANCE_ORIGINAL / DIRECTLY_CONFIRMED | P pp.5,11 L249–265,545–554,572–581 | O-25の個別保護要件、現行正本、実質変更時のみ改訂。単なる記録更新とは別 |
| E05 | GOVERNANCE_ORIGINAL / DIRECTLY_CONFIRMED | A L9,11–38,169 / O-02・O-13-B11A-01 | 旧8 Path、うち保護4。GUARD-01・CI-INTに対象Branch一回限りの明示条件。検証延期、Pushで終了。提案IDを再発行しない |
| E06 | GOVERNANCE_ORIGINAL / DIRECTLY_CONFIRMED | B2 L927–974,1043–1064,1095–1108,1121–1140 / B1参照 | 旧64上限、O-02 / O-13-B11B-2-01は提出時限定の提案識別子。個別の保護拒否と全体停止。B1はL935–960の限定的な記録のみ |
| E07 | GOVERNANCE_ORIGINAL / INDEPENDENTLY_RECONFIRMED | B3 L7–44,63–77,193–208,212–275,805–807,917–921,1225 / R5:P03 | 64+4上限、旧§0優先、既存Writer、用途限定、Branch固定、通常Push後即終了、I02-Aとの接点 |
| E08 | PREVIOUS_RESEARCH / DIRECTLY_CONFIRMED | I §§1,4,6–7 / R6:P08補足 | 実施報告の限定権限CLOSED。Git操作ログ・今回の許可ではない |
| E09 | PREVIOUS_RESEARCH / REUSED_PREVIOUS_EVIDENCE | R5 §§7,8.3–8.4,9–13,15–17、G01–G06、CF01–07 | 経路と主体、承認分離、Pilot。今回のGit環境は未確認 |
| E10 | PREVIOUS_RESEARCH / REUSED_PREVIOUS_EVIDENCE | R6 §§7,10–13,16 / F01–26、PC01–07、WS01–10、CF-01–08 | 該当技術接点のみ。新しいAP-08の採否はMが優先。X01–10への対応は§16 |
| E11 | DERIVED_ANALYSIS / DIRECTLY_CONFIRMED（入力） | G01–G10、E01–E10の照合。本書§§8–13 | 役割とPath別の条件付き判定。採否・有効性をOwnerへ留保 |
| E12 | PROPOSED_DESIGN / UNVERIFIED（未承認） | 本書§§10,12,14–17 | 追加Decision・停止条件・Pilot承認セットの提案。例外の実施ではない |

### 7.2 固定Source証跡

全G行は `FIXED_SOURCE`、G01/02は `INDEPENDENTLY_RECONFIRMED`、G03–10は `DIRECTLY_CONFIRMED`。URLは§4のCommit固定。F群の技術関数と行はR6再利用、Blob・Modeは固定Tree、規則はG02の直接読解（§11）。

| ID | Fixed Commit URL / Path・行 | Git Blob SHA / Mode | 確認事実・限界 | 関連 |
|---|---|---|---|---|
| G01 | [`AGENTS.md` L3-55](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/AGENTS.md#L3-L55) | `f5fda22fc8c78bddb453b86b1359dde360608e56` / 100644 | R5:F01。L20–47は方針優先・矛盾停止。L380–401,594–635,660–665のBranch/検証/PR規則、677–688,801–806の世代差。旧役割記録だけでは現在権限なし。 | 全Path / OD-I03 |
| G02 | [`infra/catalog/ownership.json` L11-35](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/ownership.json#L11-L35) | `6699e321f6fa61de519726fad7dc782f547cbba2` / 100644 | R5:F02、R6:F18。status, writer_authority, writer_catalog.rule。CI-INT L26–35、GUARD-01 L4422–4431。設計規則であってExact Manifest・trusted base Decisionを代替しない。 | WS01–10 / O-02・13・21 |
| G03 | [`scripts/ci/main_fu_registry.py` L171-244](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/ci/main_fu_registry.py#L171-L244) | `fbe8c4ef0f2fc24cf0c64db1da03df1b14122d6f` / 100644 | exclusive_writer・validate_source_writers・active_registry・registered_rows。L40は対象FU定義。main限定の登録であり、先行Branchへの作業許可判定器ではない。 | F01–26 / 適用時のみ |
| G04 | [`docs/step3/qualification/main-fu-registry.json` L1-8](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/docs/step3/qualification/main-fu-registry.json#L1-L8) | `7f48870bd0fab795407f783b6f9debedd3f2ad1f` / 100644 | main-fu-source-full-v1、OD-V17-A2-FULL-02、v2。該当L154,237,245,262,283,383,492。旧delta、期限付き。 | F10/11/19/20/21/25/26 |
| G05 | [`infra/modules/context/tests/test_int00_contracts.py` L212-220](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/context/tests/test_int00_contracts.py#L212-L220) | `dbb46086b6023eb4224d812080791d55cdc5b323` / 100644 | owner_forとL361–377のINT witnessを静的読解。EXACT/DIRECTORY、no_writer、ambiguous_writer、431とDigest pin。全Branch用の認可手段ではない。 | F18/F19・未一致9件 |
| G06 | [`docs/preimplementation/ci-patches/0007-ownership-preimplementation-writers.patch` L1-36](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/docs/preimplementation/ci-patches/0007-ownership-preimplementation-writers.patch#L1-L36) | `09625364042087b619fd2e37adf467707550c840` / 100644 | 未適用の案。L346–355 cicd、390–400 schedule controller、445–455 adapter。INTによる登録、FU・採否保留。採用済み規則ではない。 | F03–06/08/09/13/14/16 |
| G07 | [`docs/preimplementation/ci-change-candidates.md` L120-132](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/docs/preimplementation/ci-change-candidates.md#L120-L132) | `94205a5797b9800436b2f4c740c96500e0b808fd` / 100644 | L22,129,173,195も参照。0007はINT登録待ち、C3関連の別資料にも独立許可が必要。世代別候補件数は固定Catalogに優先しない。 | F11/15/18・未一致9件 |
| G08 | [`CLAUDE.md` L37-53](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/CLAUDE.md#L37-L53) | `73a51fc36caa573c377dcf607e54d64e2e34986f` / 100644 | L5–8はClaude Code追加規則と共有AGENTSを区別。保護確認は例外付与ではない。Claudeの操作経路を採用しない。 | F01/02/17、Actor |
| G09 | [`.claude/hooks/pre_tool_guard.py` L35-44](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/.claude/hooks/pre_tool_guard.py#L35-L44) | `27e9921da8bccebedcdfeed9db4df7db01b1c4ab` / 100644 | 保護対象リストのうちF01/F02/F17との接点。L102–104,142–144参照。追加ハーネス側の証拠であり内部Astraでの適用を実証しない。 | WS01/02/10 |
| G10 | [`scripts/ci/integration_catalog.py` L658-681](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/ci/integration_catalog.py#L658-L681) | `c59e770508524283a26a4f586b8dd7a141094942` / 100644 | writer_catalog_bootstrapは旧BaseにCatalogがない初期経路。既存Catalogの更新許可ではない。 | F18 / INT |

## 8. Confirmed Technical Findings

### 8.1 権限と役割の区別（Actor Definition Matrix）

| 主体 | 原本上の位置づけ | Method Cで必要な境界 |
|---|---|---|
| Owner | P §06 L388,396–398 / G01 L20–28。Scope、Risk、費用、承認、実行、保護、最終Merge・公開 | Architecture・Governance・Pilot・実装・格納・Merge・最終受入の決定者。工程間の承認流用不可 |
| ChatGPT | P §06 L390。許可範囲内の第一担当（実装を含む） | 主体区分。特定の端末、Git Actor、子担当を列挙する規定ではない |
| Main Astra | M §§2,4,16.5,24。技術統合・最終仕様・Exact Path・割当・完成評価 | 実装と格納に参加せず独立条件を満たす範囲で後続監査候補。Ownerの権限を代行しない |
| Main implementation actor | P §06にこの名称での個別資格定義なし。ChatGPT第一担当は存在 | 「工程の主担当」と「main BranchのWriter」を分ける。Actor名、期間、担当、対象、許可操作を指定するまで未選任 |
| Dots | M §1の指示伝達・起動・原本受渡し。Pに固有資格なし | 経路管理。自ら実装・格納・技術承認・権限再付与をしない |
| Internal Astra / Subagent | Pで自動継承条項なし。Mの本調査では調査担当のみ | 将来、別Decisionで1体を指定・同一実行期間・同一適合Checkout・順次処理。不測の交代や他担当への再委譲なし |
| Codex / Codex Task | P §§06,06A。委譲条件とBatch 05E以降の固有限定条項 | 旧履行先。内部AstraをCodexと同一視せず、操作制限だけを新Decisionへ明記 |
| Claude | P §06 L392–393、G08。特定の包括調査はRead-only | 委譲条件があっても今回は未選任。G08/09は権限移転の根拠ではない |
| Delegated Actor | P §06はChatGPTで実行不能、独立性・重大な不確実性へのCodex/Claude委譲を記述。任意の再委譲権ではない | 内部担当が同じChatGPT経路という明示指定を受けられない場合、別種の委譲主体扱いの要否をOwnerへ。黙示許可なし |
| Integration Owner | G02のINTその他論理担当と、Mの技術統合責任は別。Pに全Path横断の万能編集職なし | Mainの統合責任≠INT Writer。統合専用Fileは該当Writerの責任と制御を維持 |
| Main-only Actor | Pに「Main Astraなら可」の規定なし。G02はbranch・mode・ownerで制限 | main上の限定責任をモデル名に読み替えない。未成立時は保留、直接main書込み不可 |
| Logical Writer / FU | G02 L11–14、P §06 L410–414。ファイル側の設計所有、State/Resource/Managed Attribute側の単一Writerは別レイヤー | 目的・変更属性・許可範囲の承認根拠。1 Fileへの複数実編集者や複数Runtime Writerを作らない |
| 実際のFile Writer | 個別Manifestに対応する実編集者。G02のラベルだけでは未特定 | Git格納者を兼ねてもPath別委任と排他が必要。Approval・独立証跡を自分で発行しない |
| Git Actor | 特定Repository/Branchへの実効権限を持つ認証主体 | Author/Committerメタデータやサービス利用者と別。実効権限、強制保護、委任の全てが必要 |
| Approval Authority | P §§06,06AのOwner決定と、既存Runtimeの認証された承認発行元を分離 | Writerの自己承認不可。Git認証はRuntime承認ではない。TTL 1–900秒はRuntime契約でありBatchの有効期間ではない |
| Independent Reviewer | P §05 L364–370、§08 L575。実装者の自己レビュー不可 | 非実装／非格納、独立した証跡アクセス、自己承認排除、固定対象への判定。別モデル名・アカウントだけを独立性の根拠としない |

### 8.2 単一担当が複数Writer境界を扱える条件

**無条件には扱えない。一律の兼務禁止とも読めない。** G02はPathを論理責任に対応付けるが、同一実行者への複数資格の一括付与や、異なる資格の同一人への委任可否を網羅していない。したがって次の全条件を独立した証跡で満たす場合だけ、既存Ownershipを維持した代理編集をOwnerへ提案できる。

- 各Pathの既存論理Owner、FU、許可目的、Branch、書込モード、適用Guardを特定。Contributorを主Writerへ置換しない。Ownerが対象の1体を各Writerの許可された実施主体として明記し、当該責任分担が既存契約で許されることを確認する。
- 同一Fileの変更は全ACG目的を一つの限定Manifestに束ね、単一の実編集者を一度だけ割り当てる。許可目的の和集合で各条件を緩和しない。同時に満たせない要求、職務分離違反、担当者の非代替性があれば、該当不可分単位を保留する。
- Git格納は承認された実変更一式を一つのCommitにする責任に限定。Git操作の排他と論理Source Writerごとの承認は両方必要。IAM、KMS、Credential、State、Secret、Approval、Journal、Runtimeの独立主体を統合しない。
- File資格と格納資格が同一の人に正しく成立しても、レビュー・Owner承認の代行は許されない。モデル、プラン、同一ユーザーアカウント、以前のPush成功、MDの作成可否は資格証明ではない。

## 9. Corrected Previous Findings

| 参照 | 維持・訂正・限定の内容 | 影響 |
|---|---|---|
| R5 §9.1・OD01–03 | 恒久改訂不要の可能性は維持。MでMethod C第一候補と隔離Pilotの計画のみ承認済み。実行者の資格・Pilot実施は未承認 | 方式の再選定は不要。OD-I03は別判断 |
| R6 WS03/04/06/09 | F03–06,08,09,13,14,16は固定Catalog上で**未一致**。G06に候補はあっても適用されていない | 未確認と既存Writer認定を区別。既存Rootや過去の編集実績から継承しない |
| R6 WS07・L191 | F20はG02 L517–527のPR-S/S1設計規則に一致。F10と同一分類でも用途と許可は別 | 実効Writerはなお未確認。二つの別Path承認が必要 |
| R6 WS08、B3 L225,1225 | F19は従前のNetwork比較では参照。今回はM §§11,15.3のI02-A候補として**別目的**の審査が必要。O2はSignal意味上のFUでありFileのWriterはINT、fu=null | Registryの存在・編集要否はSA02が確定。旧I01やNetwork承認の横展開不可 |
| R6 WS09、L118 / M §12 | RC01-S02はACG-02、未解決の外部契約待ち。ACG-01ではない | F13をACG-01の通常対象としない。共有接点のみ |
| R6 WS01/02 / E08 | 過去のBinder・Handoff編集の報告はある。G02のmain設計と、前回の先行Branch限定要請は同義でない | 前例から次回の許可、今回のActor資格またはGuard通過を推定しない |
| G03/G04 | 本固定Tree内に過去の `exact_writers` 列がある。現行の包括許可ではない | 期限・固定delta・protected base条件が異なる。次回のManifestを必須とする |

## 10. Exact Contract and Decision Matrix

### 10.1 OD-I03 / Method C Eligibility Matrix

LEVELは**必要な承認の種類・衝突の強さ**であり、実装済み・技術充足の尺度ではない。§11の主要判定は指定先行Branchで当該目的の変更を仮定した条件付き判定。例外が未承認の状態で「実効拒否が観測された」とは扱わない。

| Level | 条件・例 | 処理 |
|---|---|---|
| LEVEL 1 — Existing governance fully sufficient | 既存制約の静的読解、今回の調査対象としての参照。新しいSource書込みでこのレベルに該当するものはない | 許可された読取に限定。書込み許可には転用しない |
| LEVEL 2 — Existing Master Policy sufficient, batch-specific limited authorization required | P §06のChatGPT第一担当内で個別指定でき、既存の有効なWriter・適用Branch・Exact Purpose・職務分離をそのまま満たせる部分 | 新たなBatch DecisionとAGENTSの正式な限定整合でのみ実施候補。integration区分が指定先行Branchに適用可能と正式に認定されなければLEVEL 3へ |
| LEVEL 3 — Specific protected paths or actor definitions require separately approved governance exception or amendment | CI-INT、GUARD-01のmain制約、保護されたINT目的差分、規則未一致、内部Astraを通常の第一担当と分類できない場合 | 一般Batch承認の外で目的ごとの保護許可、既存権限の明証、例外・正式整合または改訂が必要。原則保留。LEVEL 3は必ずしもMASTER POLICYの改訂を意味しない |
| LEVEL 4 — Method C incompatible with current governance for the specified scope | 保護回避、自己承認、非委譲専任者の代替、直接main、未許可代替格納、実効拒否下の書込み、権限取得用F17/18変更 | その構成では実施不可。該当単位を保留し、必要なら別主体・別契約を改めて決定。自動変更しない |

**総合判定の適用法：** 現時点は LEVEL 3。必要対象がすべてLEVEL 2の条件に収まり、共通資格・契約整合が成立すれば限定案はLEVEL 2。保護例外が許容されず必須の不可分Pathが残るときは、その範囲のMethod CはLEVEL 4。非編集のF17/18や保留候補を理由に全体をLEVEL 4としない。未割当は「禁止が明文化されている」こととは違うが、どちらも書込みの開始条件を満たさない。

### 10.2 Codex Contract Applicability Matrix

| 旧条項・主語 | 適用区分 | 新Actorでの条件・判断 |
|---|---|---|
| P §06の第一担当と委譲先、G01 L20–37 | 主体固有 | ChatGPTの実装責務は許可範囲内。内部Astraは明記なし。Ownerが責任と同一経路性を明示できる場合に限りLEVEL 2候補。違う委譲種別なら別途審議 |
| P §06A L472–475 各Codex Task | 主体固有＋同等制約を準用可能 | Exact Files、固定開始点、指定先行Branch、通常Commit/Push、成功即終了を新契約にも明記。名称変更や自動承継では不可 |
| P §§03,06、G01の恒久保護 | 経路共通 | 検証や誘発の禁止、無費用、最小権限、Guard、Secrets、既存State/Writer、一貫性、失効・誤認防止を弱めない |
| A L19,38,169、B2 L960,972 | 旧一回限りの契約。形式のみ準用可 | Ownerの新しい期限付きDecisionで、適用するAGENTSの工程・検証・Branch・PR時期を正式に整合。契約未成立なら停止。旧例外は再利用しない |
| B1六件、B2旧64件、B3最大68件 | 対象・起点固有 | Actor・Path・Blob・Mode・用途・Branch・終了まで再固定。旧Branch作成条件（B2 L966）はB3 L23,39で持ち越せず、新実行にも使わない |
| B2 L931,1100、M §18 | 旧裁量を継承不可 | 過去の実装レベル選択権は今回の準備原則に優先しない。未決の技術事項はMainへ戻し、担当者に設計・Writer・判断を残さない |
| B2 L1099–1108、B3 L23–26,197–204 | 操作原則は条件付きで準用可 | 独立部分の続行、部分格納、対象ゼロ時の処理は、次回の明示範囲と不可分条件に従う。確認のための試行や任意の部分Commitを許さない |
| B2 L1123–1130、B3 L197–204 | Batch再承認必須 | 一時Identityの正確な値、Commit Message、通常Push一度、既知の結果と権限終了。以前のIdentityやメッセージを自動採用しない |
| G02、G03、P §06A | Actor名に依存しない保護。例外・変更は別 | 既存の実効制約への抵触、変更なしの権限取得不能は停止。Writer/Ownershipの実質移転、恒久的な責務変更は§12.3に従う |
| M §§3,7,16.7、P §§03,06 | 現行契約で許可できない | API Commit代替、Force、Guard迂回、実効拒否後の別経路、自動認証試験やPilot、CI誘発、別Branch、PR、Merge |

### 10.3 決定レコードの最小束縛（提案、発行ではない）

```text
Owner Decision: ID, authority, task, scope, policy/specification version + digest,
  actor designation, execution route, expiry, dependencies, restrictions, stop and result.
Baseline: repository, authorized branch + remote identities, base commit/tree/parent,
  governing blobs, applicable protection / approved decision evidence.
Per path: exact path + base blob + mode + operation + purpose, logical writer,
  FU / branch class / protection, actual delegate and authorization proof,
  allowed symbols, changing and forbidden boundaries, atomic unit and dependencies.
Delivery: authorized checkout, exclusive custody, actual Git actor, author/committer,
  exact message, one atomic commit / normal push, no automation, immediate close.
Review: separate authority, independent reader, readback scope, acceptance owner.
```

これは審査用の記録項目であって新Registry、API、Policy文案、実行スクリプトではない。固定前の未知値は未決として明記し、仮のActor・Decision ID・権限を作らない。

## 11. Source / Function / Resource / Caller Mapping

### 11.1 File / Writer / FU Eligibility Register — 原本対照

下表のF番号はR6 §7の原番号。各リンクの行および続きの行範囲は旧技術Evidence位置であり変更許可範囲ではない。全26件のPath・Blob・Modeを再帰Treeで再照合、全件 `100644`。規則番号は `writer_catalog.rules` の**0始まり**添字。規則の有無と実効委任を分離する。

- **全行共通の実効Writer**：実効変更主体は未確認／今回の内部Astraに書込み権限なし。表のOwnerは既存の**設計上の論理Writer**。一致した全行で `allow_delete=false`。未一致も削除不可。EXCLUSIVEは論理責任の一意性であり、単一担当への全権付与ではない。
- 規則列 D = DIRECTORY、E = EXACT。照合はExact優先、PATTERN、最長Directory。G02にある証明書用PATTERN 2本は該当なし。F07は `certificate_` 除外に該当しない。G05の限定owner_forはPATTERNを処理しないため、全Pathに有効な権限判定器とはしない。
- `C` = CANDIDATE、`R` = REV6_CANDIDATE、`P` = R3_OWNER_APPROVED_FOR_PLAN。X = EXCLUSIVE、XM = EXCLUSIVE_MAIN_ONLY。main/X と main/XM は別。integration/X は通常のIntegration責任限定であり、指定Branchへの適用は別の証明が必要。未一致はFU nullではなく規則自体が未特定。
- 右端のGateは§12.1に接続し、実効資格・委任・分離・求める承認までを行単位で適用する。L2/3/4は§10のLEVEL。F17/18は本Batchで禁じた目的での編集判定で、読取り自体はL1。

| ID | Exact Path、旧行範囲 | Base Blob SHA（Git） | G02 規則・行 | Owner / FU | Branch / Mode / Status | Gate・主判定 |
|---|---|---|---|---|---|---|
| F01 | [`scripts/ci/draft_interface_binding.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/ci/draft_interface_binding.py#L1498-L1590) 1498–1590; 2566–2696; 3462–3999; 4477–4636; 5102–5495 | `48786dbf77ed726cef88a743c07655ed88720d88` | [1 D L26–35](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/ownership.json#L26-L35) | CI-INT / null | main / X / C | B・L3 |
| F02 | [`scripts/local-workflow/handoff.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/local-workflow/handoff.py#L638-L858) 638–858; 862–1107; 1379–1540 | `37a959abf2c87f428c6984d93c39a9c4bb6a0d3a` | [418 E L4422–4431](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/ownership.json#L4422-L4431) | GUARD-01 / null | main / XM / P | H・L3 |
| F03 | [`cicd/security-lake/configure_datadog_subscriber.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/cicd/security-lake/configure_datadog_subscriber.py#L83-L117) 83–117; 192–271; 273–439 | `678a0c3c9d8436aa7e2fdd6caade688b09ad248a` | なし | 未特定 / 未特定 | 不明 | U・L3 |
| F04 | [`cicd/promotion/selection_contract.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/cicd/promotion/selection_contract.py#L296-L387) 296–387; 453–752; 806–1019 | `1a1a8a9204a18bfd679e033daf893b87057776cb` | なし | 未特定 / 未特定 | 不明 | U・L3 |
| F05 | [`cicd/promotion/promote.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/cicd/promotion/promote.py#L138-L208) 138–208 | `ce4a3f332ee75d386ebb3bbdc58267180e8f0bbc` | なし | 未特定 / 未特定 | 不明 | U・L3 |
| F06 | [`cicd/github-actions/scripts/oidc.sh`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/cicd/github-actions/scripts/oidc.sh#L59-L80) 59–80; 113–118 | `79997c10cd2245ac96a3cfc088842e19690bf398` | なし | 未特定 / 未特定 | 不明 | U・L3 |
| F07 | [`ops/lambdas/event_forwarder/forwarder.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/ops/lambdas/event_forwarder/forwarder.py#L366-L449) 366–449; 449–609; 642–699 | `74e3a6cd2c6553764a482395d69ca99fb379dfcd` | [370 D L3908–3921](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/ownership.json#L3908-L3921) | PR-O / O4 | integration / X / R | I・L2 |
| F08 | [`infra/modules/event_integration_adapter/main.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/event_integration_adapter/main.tf#L16-L119) 16–119; 119–148; 288–298 | `4704e7cec8c9a1617d44fe8fba67f743207c2510` | なし | 未特定 / 未特定 | 不明 | U・L3 |
| F09 | [`infra/modules/instance_schedule_controller/main.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/instance_schedule_controller/main.tf#L41-L88) 41–88; 237–254 | `a37e0092d8b9ece21893a1a50d61b33b467254a4` | なし | 未特定 / 未特定 | 不明 | U・L3 |
| F10 | [`infra/modules/kms_key/main.tf.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/kms_key/main.tf.json#L51-L61) 51–61; 77–168 | `f8ce1d8074d9b01b55ba2c9ef54ea0e6283fd50f` | [38 D L407–416](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/ownership.json#L407-L416) | PR-S / S1 | integration / X / C | I・L2 |
| F11 | [`scripts/platform-bootstrap/render_workloads.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/platform-bootstrap/render_workloads.py#L122-L236) 122–236; 242–273 | `e0eb77d2a49327e5fc1db996c05d9067c9aeb558` | [123 D L1312–1321](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/ownership.json#L1312-L1321) | PR-C / C3 | integration / X / C | I・L2 |
| F12 | [`infra/services/dev/ca-central-1/network-protection/network-firewall-rule-group.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/network-protection/network-firewall-rule-group.tf#L149-L166) 149–166 | `8a81feec58f1ab33984d0f6a1a6348076d7d7718` | [52 D L554–564](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/ownership.json#L554-L564) | PR-S / S7 | integration / X / C | I・L2 |
| F13 | [`cicd/sonarqube/configure_project.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/cicd/sonarqube/configure_project.py#L268-L349) 268–349 | `29ac5f1303ec507f7a49f4ab2d17192f7aaa0b2d` | なし | 未特定 / 未特定 | 不明 | U・L3 |
| F14 | [`cicd/appdynamics/configure_controller.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/cicd/appdynamics/configure_controller.py#L183-L234) 183–234; 340–409 | `caefd51f082fc8d31aa7bb97ac27fe33d2e926ae` | なし | 未特定 / 未特定 | 不明 | U・L3 |
| F15 | [`scripts/platform-bootstrap/render_flux_tenancy.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/platform-bootstrap/render_flux_tenancy.py#L59-L127) 59–127 | `377148befee40a7b6cea93a37326bef036568c32` | [123 D L1312–1321](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/ownership.json#L1312-L1321) | PR-C / C3 | integration / X / C | I・L2 |
| F16 | [`cicd/promotion/release_lock.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/cicd/promotion/release_lock.py#L419-L504) 419–504; 635–725 | `9baea56fb78e3694808d2df3b5172d620105a170` | なし | 未特定 / 未特定 | 不明 | U・L3 |
| F17 | [`AGENTS.md`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/AGENTS.md#L20-L55) §Governance; L704–724 | `f5fda22fc8c78bddb453b86b1359dde360608e56` | [37 E L397–406](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/ownership.json#L397-L406) | GOV / null | main / X / C | Z・L4 |
| F18 | [`infra/catalog/ownership.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/ownership.json#L11-L14) writer_authority / writer_catalog.rules | `6699e321f6fa61de519726fad7dc782f547cbba2` | [9 E L106–115](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/ownership.json#L106-L115) | INT / null | integration / X / C | Z・L4 |
| F19 | [`infra/catalog/interfaces/contracts.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/interfaces/contracts.json#L2952-L3015) 2952–3015; 4624–4686 | `5f38760998952b373f42203e9913be0371cf1a4e` | [6 D L76–85](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/ownership.json#L76-L85) | INT / null | integration / X / C | T・L3 |
| F20 | [`infra/services/dev/ca-central-1/kms/main.tf.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/kms/main.tf.json#L32-L38) 32–38; 65–70; 94–97 | `cb6e17de619abe03761e944402b2dc8cd97122ff` | [49 D L517–527](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/ownership.json#L517-L527) | PR-S / S1 | integration / X / C | I・L2 |
| F21 | [`infra/modules/eventing/main.tf.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/eventing/main.tf.json#L43-L128) 43–128 | `fcf4538f758d0bb0d416ace176696792168bf37a` | [82 D L874–883](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/ownership.json#L874-L883) | PR-O / O7 | integration / X / C | I・L2 |
| F22 | [`infra/services/dev/ca-central-1/observability/preimpl-event-integration.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/observability/preimpl-event-integration.tf#L8-L87) 8–87 | `4a9241e6d8e2c590a5acc846951e0eea8f6d46aa` | [84 D L894–906](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/ownership.json#L894-L906) | PR-O / O1 | integration / X / C | I・L2 |
| F23 | [`infra/services/dev/ca-central-1/developer-access/instance-schedule.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/developer-access/instance-schedule.tf#L20-L74) 20–74 | `448ecacde62dfd1c99540269e88897e39ff160e0` | [88 D L944–954](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/ownership.json#L944-L954) | PR-O / LR-DEV | integration / X / C | I・L2 |
| F24 | [`infra/services/dev/ca-central-1/ops-automation/operations-boundary.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/ops-automation/operations-boundary.tf#L255-L407) 255–407 | `77bf68ef084fea52bc4e811545128af2f8110164` | [85 D L907–921](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/ownership.json#L907-L921) | PR-O / O4 | integration / X / C | I・L2 |
| F25 | [`infra/modules/dynamodb_table/main.tf.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/dynamodb_table/main.tf.json#L39-L90) 39–90 | `00b2c56fe36e070edd71432e74c2bec5ea2485cd` | [78 D L834–843](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/ownership.json#L834-L843) | PR-O / O3 | integration / X / C | I・L2 |
| F26 | [`infra/modules/ops_automation/main.tf.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/ops_automation/main.tf.json#L32-L36) 32–36; 53–68; 92–97 | `baa48f1bb532eadfde6871eb526238e544499555` | [79 D L844–853](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/ownership.json#L844-L853) | PR-O / O4 | integration / X / C | I・L2 |

**母数整合**：WS01–10の20 Path（F01–F20）＋周辺参照6 Path（F21–F26）＝26。G02一致17＝main 3＋integration 14（PR-O 7、PR-S 3、PR-C 2、INT 2）、未一致9。主判定はL1 0、L2 12、L3 12、L4 2＝26。これは変更の必要件数でも、Mの「最大26 Source候補」の分類でもない。

### 11.2 用途・変更限界・職務分離のPath別補表

「候補境界」は将来SA02とMainが必要と認定し、§12と§17の許可を全て満たす場合の上限。**今許可するのは全て参照のみ**。既存PC・Function・Resource名はE10再利用であり、新たな変更契約の確定ではない。表中の旧行から承認が漏れ出ないよう、B3の上限表（L67–70、212–275）／Iの変更台帳（§4）との対応も示す。記号は 旧上限行番号／旧実施番号、— は該当なし。

| ID / WS | ACG・責務、Producer／Caller接点 | 候補境界と当該Writerに必要な制限 | 禁止・分離対象 | B3行 / I番号 |
|---|---|---|---|---|
| F01 WS01 | 06/07/08/09A/10/12、13接点。PC03–07、bind_handoff_bundle、_source_leaf、_helix_route_binding、_o23_paths | CI-INTの単一編集責任者が、明記した比較・拒否と必要Callerの整合だけを扱う | CI判定弱体化、Edge変更、実効Policy、未承認v2・独立Readerの代行不可 | 273 / 13 |
| F02 WS02 | 01/03/04、02/13保留接点。PC01/02/07、TrustedVendorOperationHostとJournal | GUARD-01の指定用途・既存Host内だけ。主経路、対象限定例外、担当資格を個別確定 | 消費位置変更、Journal分岐、権限・Approval自給、別Writer、preflight/runへの波及不可 | 274＋L14 / 14 |
| F03 WS03 | 04、create_notification、read_key、_Stage→Host | 既存Subscriber・Role・Evidence比較接点。F02との結合制約を満たす原本単位 | 実秘密読取、主体兼任、独自Subject、未確認の正式通知扱い不可 | 218 / 5 |
| F04 WS04 | 06/07、inspect_operation→_proofとCaller | 既存selectionと世代比較。F05/11/15/16と共通の1編集者に限定 | 未来の証拠、署名発行者兼任、非DEV実行許可不可 | 217 / 4 |
| F05 WS04 | 06、_requests、inspect_promotion→F04 | 既存PromotionのSource/Target境界と拒否伝播に限定 | 実Promotion、自己承認、既存両側判定の迂回不可 | 215 / 3 |
| F06 WS04 | 05、jfrog_login／github_tokenとCLI | 明示された応答拒否の範囲のみ。新旧の目的差を正面から記録 | 実認証、Mapping創作、Publisher権限受領、Workflow変更不可 | 68 / 2 |
| F07 WS06 | 10/11、handler→_helix_transition、_reconcile、_budget | PR-O/O4の非証明書Lambda、既存比較・予算。F08の資格は別 | 未認証入力拡大、既存Claim・調停変更、Tenant操作不可 | 272 / 12 |
| F08 WS06 | 08/10/11、F22→events/dlqとLifecycle接点 | Moduleの未設定Writerを解消した場合のみ。Queueや既存Callerの範囲を別指定 | F07・F22資格の流用、時間設定変更・Activation不可 | 239 / 10 |
| F09 WS06 | 08、F23→commands | schedule側のCMK属性比較が必要な場合のみ。F08とは別経路 | F23所有権継承、別Controller起動・Schedule変更不可 | — / — |
| F10 WS07 | 08/09A、F20→kms_key、F01 inventory | PR-S/S1、既存Domain証拠と比較に必要な場合のみ | 実Policy・Grantの拡張、Key発行権限、未確定Intent不可 | 243 / 11 |
| F11 WS05 | 07、render_workloads.render→F04 | PR-C/C3、既存Renderer比較境界に限定 | 承認された実DeploymentやCatalog/別のPR-C資料の編集とはしない | 275 / — |
| F12 WS08 | 12、FQDN ProducerとF01のRC05-N02 | PR-S/S7。B2 L1055では明示的にread-only。新規の用途別承認とF01の両方を要する | 片側変更、Route移行、Firewall緩和、実Allowlist操作不可 | — / — |
| F13 WS09 | 02保留、PC01 read_state→F02 | 共通接点の保持を参照。外部待ちRC01-S02の変更は除外 | 過去のI05修正を根拠にSonar正常系を追加しない | 219 / 6 |
| F14 WS09 | 01、Client/reconcile、PC01 | Origin・既存Schema境界。必要なHost変更はF02のGateを別途通す | 既存資格使用、Tenantへの送信、Approval代行なし | 212 / 1 |
| F15 WS05 | 07、render→require_trusted_selection | PR-C/C3、必須Raw入力のCaller差分が確定した場合のみ | 過去のpassthrough許可を拡張しない。実Bootstrap、RBAC付与なし | 67 / 15 |
| F16 WS04 | 07、release_lockの既存入力 | 同じ契約を保つための必須差分に限る。単なる参照なら除外 | 実Lock取得や解除・Workflow権限、Commit権限への転用不可 | 216 / — |
| F17 WS10 | GOV、AGENTS、全体実行契約 | 制約照合のみ。正式整合が必要なら別のGovernance案件 | 本Batchの編集、自己資格獲得、要件の除去不可 | — / — |
| F18 WS10 | INT、writer_catalog、Manifest基準 | 規則参照のみ。登録・Pin整合は別の保護対象 | 0007適用、Owner書換え、自己認可、テスト契約変更不可 | — / — |
| F19 WS08 | INT、I02-A Registry、12は参照。B3 L1225、M §15.3 | 追加必要性が確定した場合、Signal目的に絞ったO-02とINTの承認。設計Owner observability/O2と分離 | 過去I01許可での編集、Edge/Interface拡張、Alarm実効性認定不可 | 225 / — |
| F20 WS07 | 08/09A、KMS Root→F10 | PR-S/S1。正式なCaller変更が当該範囲内で必要な時だけ。contributing_fus_via_manifestは空 | F10と同一目的扱い、架空入力・09B/09C、実Key付与不可 | 261 / — |
| F21 PC04/05 | 08、eventing、Rule/Target/Transport | PR-O/O7。既存比較に関わる場合のみ。CF-05共有 | Pipes Context保留の解除、発火、別Writer作成不可 | 242 / — |
| F22 PC04 | 08、observability→F08 | PR-O/O1。O2寄与はManifest経由のみ。Root限定 | F19やF08編集権限、Activation、State変更不可 | 263 / — |
| F23 PC04 | 08、developer-access→F09 | PR-O/LR-DEV。Root固有。G03 L40の標準FU集合との差があり、経路が該当するなら整合が必要 | 任意のO番号への置換、Controller編集権限の推定不可 | — / — |
| F24 PC05 | 08、ops-automation・Queue/Rule比較 | PR-O/O4。O3/O5/O7はManifest上の寄与のみ | Root横断権限・新規輸送経路・起動権限なし | 267 / — |
| F25 CF-05 | 08保留、DynamoDB inventory | PR-O/O3。RC03-S02/S07等の保留接点を参照 | Grant整備・実Table変更、Scope追加不可 | — / — |
| F26 CF-05 | 08保留、追加Consumer projection | PR-O/O4。RC03-S07保留接点を参照 | Consumer追加・未確認観測の代替・実行不可 | 248 / — |

F21–26はWS枠を増設せずPC/CFから参照を保持した。対応の旧来の記述と新しい申請目的が異なる箇所は、旧来の許可を新目的に適用しない。保留・参照専用PathのL2/3は将来審査した場合の資格区分であり、次回対象への繰上げではない。

## 12. Architecture and Governance Boundary

### 12.1 Protected Source Approval Register

次の規則は§11の各行に共通適用。下記の「個別許可」は具体的なDecisionが正式に発行され、既存の上位契約と実効制御が同時に認める場合に限る。単にOwnerが方法を好むこととは異なる。

| Gate / Path | 既存保護と目的 | 必要な正式決定・委任条件 | 職務分離／委任不能時 |
|---|---|---|---|
| B / F01 | CI-INT main/X。CI判定・共通Binder。A L19,38、B2 L972、G02 L26–35、G09 | O-02で明示した目的、対象先行Branch特例、CI-INTの単一Writer委任、該当Guardの実効許可。O-13/O-21関係を明記。main一般権限なし | CI維持責任と実装、外部証拠発行・独立判定を分離。既存main限定が優越なら保留 |
| H / F02 | GUARD-01 main/XM、計画承認。Host・Journal・Approval。G02 L4422–4431、A/B、G09 | O-02で正確な用途・対象部位、先行Branch上の正式取扱い、GUARD-01資格と委任可否を個別決定。guardの許容が前提 | 既存承認発行・消費・Readback責任を分離。非代替又はmain専用の実効規則なら当該方式不可 |
| U / F03–06,08,09,13,14,16 | 未一致。G02、G03、G05–07。保護なしと解釈しない | 既存の有効な別規則があれば、trusted baseからExact Writer・FU・適用Branch・条件を提示。なければO-13/O-21で責任と適用範囲を正式解決、保護対象ならO-02も必要 | 候補・隣接Root・委譲元の流用なし。登録必須なら別途正規整合まで保留。実装者を自己登録させない |
| I / F07,10,11,12,15,20–26 | integration/X、該当PR-S/O/CのFUのみ。G02該当行 | 明示された既存Writerの許可範囲で個別委任、Exact File決定、対象Branchの適合・FU証跡。保護変更ならO-02。論理責任・Ownership変更ならO-13/O-21 | 主Writerは1者。Contributor・Git Actor・Runtime Writerを置換しない。実効規則が異なればL3、拒否ならL4 |
| T / F19 | INT integration/X。Interface Catalogの共通意味・世代保護。G02 L76–85、P §04A、B3 L225,1225 | Registryが必要な場合だけ、新たなI02-A用途で保護Source個別承認、INT委任と必要な同時変更先すべての資格。CI-INTとの混同不可 | 意味責任O2とINTを分離。独立Issuer・Readerを代替しない。既存の狭い権限が新目的を覆う証跡なし |
| Z / F17,18 | GOV main/X と INT integration/X。自己認可を防ぐ統制原本 | 今回は変更不可。別のGovernance手続で正式対象・別Writer・保護変更・必要な整合工程を承認する場合以外、読取だけ | 実装者は自分の手続を緩和できない。本Batchの変更目的としてはL4 |

**O-02 / O-13 / O-21 の扱い。** P §06A L467–470が明示するのはO-02＝具体的Protected Source変更、O-13/O-21等＝Writer・Ownership変更の個別Decision。各IDに固有の内部様式や排他的な承認主体を本文だけから創作しない。現行Writerを保つ場合でも、実行者の指定と委任の適合を記録し、変更に該当するかをOwnerが明示する。変更なら関連決定を別途取得し、適用・有効化を確認するまで停止する。非該当とするなら対象と理由を明記する。いずれも旧ID名の引用だけでは不足する。

### 12.2 EXCLUSIVE_MAIN_ONLY と未登録Path

- F02の `branch=main`、`owner=GUARD-01`、`fu=null`、`write_mode=EXCLUSIVE_MAIN_ONLY`、`R3_OWNER_APPROVED_FOR_PLAN` は同時に保持すべき属性。「Main Astraを名乗ればよい」「単独担当だからよい」「mainへ直接書けばよい」のどれも成立しない。G03の `exclusive_writer` がXMを候補の一つとして扱うことは、先行BranchやSubagentへの委任許可ではない。主担当の資格が人・経路に関してどこまで代替可能かは追加の正式根拠が必要。
- G04の `exact_writers` は541 Path中、今回の7件（F10/11/19/20/21/25/26）に一致する。しかし `expires_at=2026-12-07T13:57:44+00:00` で基準日時点に失効済み。G03はprotected baseと一致するAnchor、期限、delta、inventory、exact_writersを要求する。旧Registryの存在も、仮にWriter文字列が一致することも、新しいBranchでの個別認可にならない。
- G06の未適用案は `cicd`（該当7件）→CI-INT/main、F08→PR-O/integration、F09→PR-C/integration、いずれもFU null、候補にすぎない。この案を取り込んだ仮想Catalogで判定しない。G05の件数とDigestの固定、G03の保護Base比較にも留意する。G10の初期導入手順を既存Catalog更新に転用しない。実施には別の正式な登録・整合手続が必要であり、当該Patchを適用する判断は本調査の対象外。
- Integration-onlyは対象の統合責任とBranch分類に従う制約で、`claude/preimpl-option-c-20261211` がすでにどの範囲にも承認されたという意味ではない。現行Commitを読めることも、今後のWriter変更可否とは独立する。

### 12.3 MASTER POLICY改訂の要否

| 条件 | 現行条項と衝突の有無 | 必要最小差分・扱い |
|---|---|---|
| ChatGPT責任内の一時的な経路指定だけ | P §06 pp.8、§08 p.11。既存の役割と権限を変えないなら実質変更とは限らない | 恒久改訂必須とまではいえない。対象1体・期限・権限範囲・責任・停止・レビューをBatch Decisionで明記。未明示のまま開始しない |
| 既存AGENTSとの時期・先行Branch差 | G01 L30–47,380–401,594–623,660–665,679–688 と P §§02–03,06A | 現行Owner指定Policyを明示し、AGENTS側で必要な正式な限定契約を別途成立させる。既存手順の後続Gateへの延期と当該Branch継続を明記。正式変更を要求する実効制御があれば完了まで停止 |
| 恒久的な異種の実装主体や新規委譲経路を設ける | P §06 L388–398、§06A L472–475、§08 L580–581。既定の役割・Codex限定主語だけでは責任が変わる | 実質変更なら改訂が必要。§06に実施主体・委任元・再委譲禁止・責務終了、§06Aに対象種別と等価な限定Git条件だけを追加検討。個別権限はなお別 |
| Writer変更・Protected経路変更 | P §06 L396–398,410–414,426–428、§06A L469。既存単一Writerを維持した個別変更か、役割そのものの変更かで分岐 | 前者は正式Decisionと必要なRepository整合。後者で役割・安全が実質変更なら§06の所有・分離・安全境界を正式再定義。無承認緩和は不可 |
| 検証工程、独立レビュー、承認や終了責任の実質変更 | P §§02–03、05 L364–370、06、06A、08。現在の責任分離・工程と衝突 | 本方式では採らない。進めるには該当する工程・独立性・承認主体と終了条件そのものの上位改訂が必要。単発の例外文言で迂回不可 |

**Architecture側の不変条件**：STG／PRODを設計基準、DEVを縮小実装とし、26-root、6 KMS Domain、M2a、Q3、Kustomize=false、既存Resource Identity／State Address、最小権限、非活性Guard、既存Approval境界を維持する。OD-N01/02、OD-A01～07は設計判断でありリソース追加、実環境、移行、Protected変更の許可ではない。

## 13. Atomic Dependencies and Shared Source

### 13.1 依存台帳（M §17）

| Dependency ID | Related Task / Candidate | Exact Input / Source | Interface / Required Condition | 欠落時の影響 / Main Astra統合判断 |
|---|---|---|---|---|
| D01 | SA02 LC-01、I02-A、ACG-09A | F19の変更要否、既存Schemaと必要Caller、F01との同時変更有無。SA02の確定台帳 | INT→CI-INT。各目的の独立許可と不可分範囲が同じ版 | 不明なら当該単位を除外。Registry不要時はF19を外す |
| D02 | SA02 LC-04、ACG-01/03/04、保留02 | CF-01/02のF02,03,13,14の最小用途・共通HelperとVendor境界 | GUARD-01＋U。Hostの保護用途とClient側の実施者を両方確定 | F02不可なら依存分を保留。Host不要で独立成立するかはMain判断 |
| D03 | SA02 LC-04、ACG-05～07 | CF-03/04のF01,04,05,06,11,15,16、各Callerの要否 | U＋CI-INT＋PR-C。非活性のまま、同じ世代・承認対象 | 不要なRendererを追加せず、不可分か否かを明示 |
| D04 | SA02 LC-04、08/09A/10/11 | CF-05/06、F01,07–10,20–26の実変更・保留境界 | CI-INT、PR-S/O、U。独立KMS責務と保留7件を維持 | 実Policy・Authorityに依存する単位を除外、Producerだけ先行させない |
| D05 | SA02 LC-04、12、RC05-N01/N02 | CF-07、F01,F12、F19の参照区分 | CI-INTとPR-S/S7の双方の許可。RC05-N02はProducerと拒否側を一体化 | 片側不可ならN02全体を保留。F19のI02-A用途と混ぜない |
| D06 | SA02 LC-04、13保留 | CF-08、F01/F02共有箇所とU10の非変更境界 | Elastic 6件を一体保留。既存共通処理の不変条件を確定 | 分離不能なら影響する共有変更を保留 |
| D07 | SA01 LC-02/03、011–017 | SA01の設計差分とExact Path候補、追加Resource・State・役割影響 | Architecture→最終Manifest。対象外Pathや新Writerを既存26件へ混入しない | 今回の審査外は別途審査。Mainが重なりを判定しOwnerへ |
| D08 | 全Task / 共通 | OwnerのDecision、Mainの固定仕様と承認対応表、実効管理者の権限・非起動根拠 | B/I/H/U/T/Zと全体Gateが同一Base・同一有効期間 | 失効・齟齬なら該当操作停止。共通前提なら全体停止 |

上表は必要な入力の指定で、他担当の最終報告を受領済みとは扱っていない。技術的な分割が承認されていない場合、1件の権限不足でその不可分単位の全Pathを止める。共通Fileの別機能が独立して残るのは、許可された目的、非変更境界、実際のCaller、責任分離をMainが事前確定しているときだけ。

### 13.2 Conflict Register

| ID・Task・ACG | Exact Source | Requirement A / B | Evidence | 選択肢 → 推奨 / 未決 |
|---|---|---|---|---|
| C1 LC-05 / 全件 | AGENTS.md L382–401,594–623,660–665 | 新Branch・検証・PR手順 / 指定先行Branch・非検証・即終了 | E02,05–07,G01 | 正式な限定契約又は保留 → 後続義務を維持する限定整合。Ownerが適用範囲と期限を決定 |
| C2 LC-04/05 / 01,03–04,06–12接点 | F01/F02、G02 L26–35,4422–4431 | main制約 / 先行Branchでの単一実装 | E05–08,G02 | 個別適合の明証・例外又は保留 → 事前にB/Hを独立決定。委任不能なら実施主体または対象を変更 |
| C3 LC-01/05 / I02-A・09A | F19、B3 L225,1225 | INTの旧I01用途 / 新しいI02-A差分 | E07,G02,E10 | 参照のみ又は別目的承認 → SA02要否確定後の個別審査。INTをobservabilityへ移さない |
| C4 LC-04/05 / 01–08接点 | Uの9 Path、G06 L346–355,390–400,445–455 | 未適用のWriter候補 / 正式な責任を必要とする編集 | G02–07 | 既存の正式根拠提示、別登録又は保留 → 未解消なら保留。Ownerが承認主体を確定 |
| C5 LC-05 / 全件 | P §§05,06A、B3 L204 | 格納直後終了 / 格納結果の独立監査 | E03,07,09 | 実装者の追加読取又は別Reviewer → 前者は不可。後者を別工程・別許可で設定 |
| C6 LC-05 / 全件 | 固定Branch、G03 L213–244、G04、R5 §8.4 | 歴史的な資格・非起動実績 / 今回の実効条件 | E09,G03–04 | 履歴転用不可 → 期限内の新規適合情報、非起動条件をOwner・管理者が準備。なければ停止 |

## 14. Deterministic Implementation Scope

### 14.1 Source技術仕様の範囲（実行経路から独立）

本担当は技術仕様を作り直さない。M AP-08の24局所候補＋ACG-09A 1件＋I02-Aの既存差分1件は最大26件。既存38件の再分類は24＋7＋1＋6であり、最後のRegistry差分は別管理。7外部待ち・ACG-13の6件一体保留を解除しない。09B/09C、AWS実効権限の追加、Resource・State移行は対象に入れない。

実装担当へ渡せるのは、Mainが確定したTask/版、既存Path、変更箇所・Caller・目的・不可分依存・変更禁止条件、失敗時の停止、対象ゼロ／部分成立の扱い、既存Writerと承認済み割当が一意な単位だけ。製品・Schema・Authority・Evidence採否・依存・Security方針・検証方式は渡す前に解決する。未確定な事項は§16に分離する。承認済み差分との静的範囲一致を確認する以外の独自設計を担当に残さない。

### 14.2 実装経路の制約（将来の承認時のみ）

次表は将来の**必要性の分類**であり、確認コマンドの提案や今回の実施記録ではない。「必須」= 該当段階に進むなら成立必須、「条件付き」= 当該事象又は別工程でのみ扱える。「取得できないので省略」を意味しない。Authorityの適格判断、実効保護の判断は承認前のOwner・管理者・Mainが行い、担当は許可された非機密情報との一致と失効の有無のみ確認する。認証試験・試験書込み・権限変更を含めない。

#### Operational Check Matrix（M §16.6、34項目）

| # | 項目 | 分類 / 時点 | 最小限の照合と停止 |
|---|---|---|---|
| 01 | Repository identity | 必須・開始 | 完全名と承認された同一Repository。別Fork・不明は停止 |
| 02 | Origin | 必須・開始/格納前 | 取得先と送信先の両方、想定外の宛先なし。機密を記録しない |
| 03 | Branch | 必須・全期間 | 指定済み既存先行Branch、変更・作成・直接main不可 |
| 04 | Base Commit | 必須・開始 | 新Decisionの固定Commitそのもの。旧仕様開始点へ戻さない |
| 05 | Base Tree | 必須・開始 | Commitに紐づく完全な固定Treeと一致 |
| 06 | Parent | 必須・開始 | 固定Baseの親と親数を照合。新Commitの親とは別 |
| 07 | Local HEAD | 必須・編集前/Commit前 | 期待Baseからの移動なし |
| 08 | Remote HEAD | 必須・編集前/格納直前 | 指定Branchの先端が固定Baseと一致し排他継続。default HEADを代用しない |
| 09 | Worktree | 必須・前後 | 準備済みで初期清浄、後で承認変更のみ。汚染・競合なら保全停止 |
| 10 | Index | 必須・前後 | 初期差分なし、選択後は承認した全変更だけ、他Writer不在 |
| 11 | Untracked files | 必須・前後 | 未追跡混入や生成物なし。既存未追跡Lock等を勝手に削除しない |
| 12 | Base Blob | 必須・編集前 | 全対象の固定Blob一致。欠損・別版は停止 |
| 13 | Git Mode | 必須・前後 | 承認Mode維持。今回参照26件は100644、変更や予期しない型不可 |
| 14 | Symlink | 必須・編集前 | 対象・親経路が別物を指さず、実体が承認Pathと一致。不明なら停止 |
| 15 | Exact Path | 必須・全期間 | Manifestどおりの既存File・操作・用途のみ。追加や暗黙の関連修正なし |
| 16 | Write permission | 必須・編集前/格納前 | 事前証明された実Actorの当該操作に対する許可。権限試行は禁止 |
| 17 | Writer eligibility | 必須・編集前 | Owner承認した委任先・期間・FU・Branch・担当の一致。自己判定や旧許可流用不可 |
| 18 | Protected Scope | 必須・編集前/格納前 | 適用Guard・正確な目的・例外証跡を照合。拒否・不明なら停止 |
| 19 | Branch Protection | 必須・開始/格納前 | 適用制限、署名、PR、必要Checkを満たす処理か。競合時は変更しない |
| 20 | Ruleset | 必須・開始/格納前 | 有効な上位・下位制御の合成結果が認めること。不明・期限切れ不可 |
| 21 | Active Workflow | 必須・開始/格納前 | 適用定義・イベント・外部自動化の非起動条件。変更や無効化はしない |
| 22 | Push Trigger | 必須・格納前 | Branch、Path、イベント、間接起動を含む。不明なら非検証PhaseでPush不可 |
| 23 | Open PR | 必須・開始/格納前 | 同一HEADの既存PR、対象側設定、synchronize等。起動可能性を排除できなければ停止 |
| 24 | File change scope | 必須・編集後 | 指定箇所・用途・保護・未変更領域を静的に照合。技術テスト化しない |
| 25 | Changed Path list | 必須・Stage前 | 正式に選択された全不可分単位と過不足なし。追加・削除・改名・Mode差分不可 |
| 26 | Staged Path list | 必須・Commit前 | 変更予定と一致、他差分なし。空Commitや中間状態の公開不可 |
| 27 | Author | 必須・Commit前後 | 承認済み一時値と形成結果の一致。恒久設定を変えない |
| 28 | Committer | 必須・Commit前後 | Authorとは別項目で照合。認証主体の証明ではない |
| 29 | Commit Message | 必須・Commit前後 | 今回専用の承認文言と一致、旧文言の流用・秘密混入不可 |
| 30 | Commit SHA | 必須・Commit後Push前 | 形成済み単一CommitのID・Treeと提出範囲を特定 |
| 31 | Commit Parent | 必須・Commit後Push前 | 唯一の親が承認Base。親追加や別履歴なら送信不可 |
| 32 | Normal Push result | 必須・Push時 | 1回の実応答を成功／拒否／不明で記録。成功なら即終了 |
| 33 | Ambiguous Push result | 条件付き・結果不明時 | 状態を保全し既知事実のみ報告。自動再送・追加照会・修復不可 |
| 34 | Post-push independent readback | 条件付き・別工程 | 独立受入には必須。別許可の非実装Readerが照合。実装担当のPush後操作は禁止 |

#### Technical Verification Boundary Matrix

| 行為 | Phase 02分類 | 理由・境界 |
|---|---|---|
| Test、Lint、Formatting／check、自動静的解析、技術検証スクリプト、Syntax execution・Import | 禁止技術検証 | P §03、B3 L77。軽量・自動であることは例外でない。Test Source編集も本件で許可しない |
| Build、Helm template、Kustomize build、レンダリング、依存導入 | 禁止技術検証・対象外 | 実行結果を作らない |
| `git diff --check`、Terraform fmt/init/validate/test/plan、Provider schema取得CLI、CI | 禁止技術検証 | G01の旧義務は正式な限定契約で延期。免除ではない |
| Runtime verification、AWS・EKS・SaaS操作、認証試験、State、Approval消費 | 禁止。技術検証の許可だけでも不足 | 別権限・実環境安全境界に関係する。実際の指示はない |
| New technical research、仕様選定、未定義値補完 | 実装担当には禁止（操作確認外） | 静的な読取であっても新たな技術判断はMainへ差し戻す |
| 既存の非機密識別情報、変更範囲、操作結果の読取 | 上記表の時点・権限に限定 | 技術的な合格証拠を生成しない。成果物自体の保存確認はM §23・P §03の別範囲 |

### 14.3 Git Delivery Governance Contract

1. **成立前**：正式な通常Git経路、同一Actor・同一Workspace・準備済み既存Checkout、限定承認と実効権限の両方、全期間の排他を必要とする。対象Repositoryは§4のものだけ。対象Branch、仕様SHA-256、Base Commit／Tree／Parent、個別Blob・Mode、Writer、失効条件を新Decisionに固定。現行先端を無断で新Base扱いしない。
2. **作業中**：一体変更先を事前に絞り、承認済みの既存Fileのみ逐次編集。無関係差分を保持し混在なら停止。承認された目的の集合と実差分が同じことを静的に照合。Index／Worktree／Branchへの競合を防止。対象の追加、別Branch、設定変更、Clone・Fetch・切替・修復で環境を整える処理は含まない。
3. **格納時**：承認範囲に合う実変更だけをPathごとに選択する。空ならCommit・Pushともなし。不可分単位の途中やCheckpointは格納しない。許可された場合のみ、承認された一時Author／Committer、指定Message、Baseを唯一の親とする通常Commit 1件、指定先行Branchへの通常の非ForceのPush 1回。恒久設定・別Refは変更しない。現行300ファイルPR上限は別段階の上限で、変更件数やPR作成の許可ではない。
4. **排他**：Push直前までの先端一致は必要だが、確認から更新までの競合防止とは別。既存保護で他Actorによる更新・巻戻し・削除を排除し、承認した世代を保てる条件が必要。非Fast-forward拒否だけで厳密な固定Base保護を推定しない。不成立時は停止。
5. **終了**：成功時点で当該実装・格納権限を閉じる。既知のCommit ID・Parent・変更Pathと件数、実施主体、未処理単位、Pushの実応答、失効、未検証範囲を事実として報告するだけで、実装者の追加照会は行わない。失敗・曖昧時も追加変更せず保全停止し、権限を継続中と扱わない。
6. **非等価性**：R5 G01–04、§8.3を再利用。Contents APIはファイル単位で途中状態を生じ得る。Git Data APIは複数BlobからのCommit形成とRef更新が別で、通常Pushではない。GraphQLで親を拘束できても同等なIdentity・通常Push契約を満たすとは限らない。いずれも代替不可。現在の通常Git能力を認定しない。

## 15. Deferred and Excluded Scope

### 15.1 Mandatory Stop Conditions

| 事象 | 停止範囲 | 保全・報告条件 |
|---|---|---|
| Base mismatch、Origin/Branch/Tree/Parent不一致、適合Checkoutなし、AGENTS差異、汚染 | 全体 | 書込み前停止。新しい固定対象または環境準備は別Decision。無断修復不可 |
| Missing blob、Mode差異、Symlink、Path実体の不一致 | 固定Base同一性を損なう場合は全体 | 期待値と実際の差を記録。仕様に必要だがAllowlist外と事前判明しただけなら、該当単位を未承認として隔離 |
| Ownership mismatch、未解消資格、Unexpected protected file | 編集前に既知の個別制約なら当該Pathと不可分単位。共通統制の変化・想定外差分なら全体 | 実効Guardの拒否を試行で調べない。許可がないPathの編集・別Actor代理なし |
| Unapproved changed path、未承認Stage、混入、Partial commit risk | 全体 | 実状態を破棄せず停止。自動除外、途中Commit、無断Reset・Stashなし |
| Remote branch advancement、同時書込・競合 | 全体 | 新しい先端へ追随しない。無断Rebase、Merge、別Branch、Forceなし |
| Permission failure、Authentication failure、実効Guard拒否 | 実際の全体権限・格納拒否は全体。明確な事前のFile限定禁止は上記の個別処理 | 認証・権限昇格、Tool切替、別経路試行をしない。秘密情報を除いた障害だけを記録 |
| Workflow trigger risk、保護が検証・PRを要求、Open PR不明 | 全体 | 確認不能なら格納を含め着手しない。Workflow停止・書換えで通さない |
| Commit失敗、生成結果不一致、Push rejection | 全体 | 既知の局所Commitの有無と拒否を区別。再Commit・追加Push・強制・自動再試行なし |
| Ambiguous push outcome | 全体 | 成否不明。再送不可。別途許可された独立Readerが確認するまで成功・失敗を断定しない |
| 不可分な技術依存、未確定条件 | 他の承認済み差分に影響しない部分だけ個別保留可 | Mainが事前に部分実施を認めた場合のみ独立部分を継続。全体一体条件なら停止 |

個別停止の記録には対象、用途、失敗した条件、根拠、不足入力、依存範囲、既存状態を含める。全体停止後は別承認なく権限を復活させない。既存のCI、Guard、テスト、Journal、他者の作業を変更しない。

### 15.2 除外範囲

実装契約の最終確定・変更Path選定・例外付与、実装・Git格納、CI、PR、Merge、Branch操作、保護変更、管理正本更新、実運用の権限取得、Pilotの実行は対象外。設計承認を理由にO-23の安全境界や既存Closure検査を変更しない。Batch 12A/12BやPhase 09を開始しない。

## 16. External / Environment / Runtime Dependencies

| 分類 / ID | 不足する正式入力・提供者 | 解除条件 | 影響 |
|---|---|---|---|
| OWNER_DECISION_REQUIRED / Q1 | Owner：OD-I03、指定Actor、委任、期限、検証延期とAGENTS整合、保護許可 | §17の独立Decisionと有効な対象別Manifest | 全体資格または該当不可分単位。技術仕様の確定は妨げない |
| EXTERNAL_CONTRACT_REQUIRED / Q2 | 既存論理Owner・Governance責任者：Writerの実効原本、Main-only・未登録・統合専用の扱い、職務分離の適合証跡 | 現行有効なtrusted base Decision、目的とPathの一致、責任矛盾なし | F01/02/19、未一致9件ほか。未決なら当該単位保留 |
| EXTERNAL_CONTRACT_REQUIRED / Q3 | 正式な通常Git経路の提供主体、Repository管理者：認められる使用条件、認証主体と既存最小許可、保護 | 許可された経路・対象で実施できる正式条件。資格情報そのものは不要 | 整わなければPilotも実装も不可。一般仕様の追加検索で代替しない |
| ENVIRONMENT_CHECK_REQUIRED / Q4 | 環境管理者・別途許可された担当：C01/C02、適合Checkout、競合排除、実効保護、PR・Trigger | 承認された時点の非秘密証跡と§14.2の確認 | 未実施。旧環境・固定Treeだけでは書込みや非起動を保証しない |
| RUNTIME_EVIDENCE_REQUIRED / Q5 | 別許可Pilotの実施者と独立Reader：通常Gitの単一Commit・Push・独立照合 | §17.3の隔離条件を満たす実結果 | 格納経路の運用証拠だけ。実AWS等のRuntime判定、Portfolioの書込許可とは無関係 |
| EXTERNAL_CONTRACT_REQUIRED / Q6 | 既存X01～X10の各Owner、独立Issuer・Reader・権限主体。R6 L239–253 | 既存の正式入力・同一世代・非自己承認条件を担当別に充足 | X01/07→Vendor、X02→Helix、X03/04→AWS、X05/06/08→保留Native、X09/10→JFrog/供給網。Git Actorへの継承なし。保留部分を技術契約と混同しない |
| UNVERIFIED / Q7 | 旧B1単独原本・当時の資格証明、実効権限ログ | 必要時にOwner保有の原本・正式Decisionの範囲を照合 | 先例の個別資格を再認定できない。今回の新規限定承認を設計することは可能 |

## 17. Remaining Owner Decisions

### 17.1 OD-I03 Recommended Decision

**推奨は「既存責任を維持できる範囲に限り、内部Astra 1体をChatGPT第一担当のBatch限定実施経路として指名できる。指名だけでは書込みを許可しない」**。先に役割と停止条件を決め、別途実効資格とPath別承認が揃った範囲だけを実装対象にする。例外の包括承認や先行するPolicy全面改訂を求めない。

| 対処 | 適用条件 | 採否の境界 |
|---|---|---|
| Batch限定正式Delegation | 主体区分・非代替ルールと矛盾せず、Pathごとの委任が可能 | 第一候補。対象1体、期限、再委譲不可、権限終了を明記 |
| 既存Policy内の個別承認 | Writer・FU・Branch・用途が一致し新たな責任移転なし | L2を優先。Protected許可とActor資格を混ぜない |
| Protected Pathだけ保留 | 不許可部分のない独立単位がMainにより確定済み | 依存する変更全体も保留。必要な同時変更が崩れるなら部分実施不可 |
| 実装主体の変更 | 実在する専任Writerしか編集できず、兼務不能 | 指定範囲の現行Method CはL4。Ownerが次の方式を別途決める。今回自動切替なし |
| 正式な改訂 | 恒久的な委譲区分・権限・安全・工程・責務の実質変更 | §12.3の該当箇所だけ。Repository個別権限を自動付与しない |

### 17.2 Required Batch-level Authorization / Independent Review Boundary

以下の各行は承認の論点で、発効済みIDを新設しない。実際に発行するときはP §06 L396–398の全項目を付す。

| 順序 | 承認対象と提供者 | 発効条件・分離 |
|---|---|---|
| 1 | Owner：Actor区分とMain/Dots/実施者の責任、同一人による編集・Git格納兼務 | 再委譲なし。ChatGPT主担当という原則と矛盾なく、P §06A相当の制約を明文化。例外の必要性を明記 |
| 2 | Owner＋Governance：AGENTSと工程の限定整合、保護・Writer決定 | 対象版、延期する義務、後続Gate、正規のBranch、停止・失効を明示。保護を外さない |
| 3 | Main Astra：技術統合、最終仕様とExact Manifest、不可分性、担当案。Owner：対象・目的別実装許可 | §10.3を充足。割当は承認範囲内。File別の未割当・共有・保護・条件付き箇所を解消するまで対象外 |
| 4 | Owner：格納操作、Identity、回数、Base保護、非起動、許容される実施結果 | 実装許可と区別。限度を明示した同一Decision内の別条項でも識別可能にする。許可されない場合、格納を前提とする実装は開始しない |
| 5 | Owner：非実装Reader・Reviewerと別のReadback許可。Main Astra：後続技術監査・完成評価 | Pushした担当が結果を自ら再取得して独立性を主張しない。レビュー対象・時点・権限・利害分離を明確化 |
| 6 | Owner：検証工程移行、CI、PR、Merge、最終受入 | それぞれの後続工程で別途実施可否を決定。実装者の事実報告を代用しない |

**独立性の具体条件**：P §05は実装者の自己レビューを排除し、必要なら別環境又は別のレビュー主体を用いる。モデル・アカウントの一致又は相違だけで合否を決める規定ではない。本案では、Main Astraが設計統合・仕様作成を担っても、実ファイル編集・Index・Commit・Pushには関与せず、実装報告と別に取得した不変のRemote証跡を照合できる場合に限り、実装との独立性を主張できる。自ら定めた設計の妥当性まで独立に再審査したとは称さない。その点の独立性が必要又は責務が重なる場合は、Ownerが別の非関与Reviewerを承認するまで保留。

Post-pushの別Readerは、承認先のRemote Ref、Commit、唯一の親、Tree、全差分、Blob・Mode、Author／Committer・目的・対象外混入の有無、権限・自動化逸脱の有無を独立確認する。確認結果は対象Commit、時刻、取得者、証跡、未確認を明示。これは後続の固定Base/HEAD/Tree、CI Run/Attempt、Required Checks、未実施・失敗・取消、Security境界、R5との一致、Ownerの承認を確認するMain Merge前レビューを代替しない。

### 17.3 Pilot Authorization Requirements（OD-I02の計画内）

計画のみ条件付き承認済み。**実行・準備作業とも今回行わない。** R5 L2098–2130を再利用。実行には少なくとも以下を独立したPilot Decisionに含める。Portfolioに対する実装許可とは別。

| Owner承認項目 | 必須条件 |
|---|---|
| 対象と隔離 | Portfolio本体・Fork・実データと接続しないOwner管理下のDisposable Repository 1個。準備済み既存Checkout、非mainの専用Branch 1本、固定Commit／Tree／Parent。Workflow、Open PR、外部Webhook、Deployment、Secrets、実システム連携なし |
| 主体・費用・アクセス | 正式に許容された通常Git経路、内部担当1体、必要最小の期限付き対象Repository書込みのみ。管理権限・他Repository・保護回避・Workflow変更なし。追加費用0。権限付与・認証の責任者と失効を別途明示 |
| 入力・実施限度 | 事前にOwnerが指定した非機密既存Dummyテキスト2件を最小組とし、正確なPath、Base Blob、Mode、期待文字列、UTF-8、日本語・改行・末尾改行を固定。承認済み一時Identity、Message、通常Commit 1件、同じBranchへの通常Push 1回だけ |
| 停止と報告 | §15条件、未知・権限逸脱・自動化リスクは停止。追加試験、修復、再送、別経路、PR・Mergeなし。成功時は即終了。機密を出さず実応答のみ記録 |
| 独立確認と終了責任 | 選任した非実装Readerが別権限でRemote Ref、親、Tree、変更Path・内容・Mode・Identity、意図しない処理なしを照合。Owner又は別指定の管理者が権限撤回と後始末の対象・期限・証跡を管理。担当の勝手な削除操作は禁止 |

不明項目が1つでもあれば合格としない。試験用の権限は期限又は停止時点で終了。Pilot成功は試験した経路・世代の操作事実に限り、Portfolioの権限、共有Workspace、Writer資格、実装済み、Runtime成功を示さない。

## 18. Acceptance Criteria Evaluation

| AC ID | Status | Evidence | Remaining Condition |
|---|---|---|---|
| AC-SA03-01 | SATISFIED | E02–07、G01–05、§§3–7 | P・AGENTS・Ownershipの原本と優先関係を特定。旧B1単独原本は未取得、現権限の根拠にしない |
| AC-SA03-02 | SATISFIED | E01,03、§8.1 | 主体の区別を明示。個別実装Actorの正式指名は別途 |
| AC-SA03-03 | SATISFIED_FOR_SOURCE_ONLY | G02–09、§§11–12 | Pathごとの規則・未一致・XMを分類。現在有効な委任、実効審査は未実施 |
| AC-SA03-04 | SATISFIED_FOR_SOURCE_ONLY | E11、§§10–12 | 4段階と全26件を判定。実効拒否や適用契約が確定した場合は条件に応じて再区分 |
| AC-SA03-05 | SATISFIED | E02–07、§12.3 | 適用内・個別決定・上位改訂の条件を分離。改訂や承認自体は未実施 |
| AC-SA03-06 | SATISFIED | E02,07,09、§14.2 | 最小確認34件と禁止検証を分離。操作未実施 |
| AC-SA03-07 | SATISFIED_WITH_EXISTING_EVIDENCE | E01,09、§17.3 | Pilot実行には別の正式承認、隔離・撤回・後始末条件が必要 |
| AC-SA03-08 | SATISFIED_WITH_EXISTING_EVIDENCE | M §16.2、E09、§§1,14,16 | 実証の主張なし。環境と証跡は引き続き未取得 |
| AC-SA03-09 | SATISFIED | E11,12、§§10,12,17 | OD-I03の具体案と分岐を提示。採否そのものはOWNER_DECISION_REQUIRED |

9項目＝SATISFIED 5、SATISFIED_FOR_SOURCE_ONLY 2、SATISFIED_WITH_EXISTING_EVIDENCE 2。これは調査課題への回答状況。実装許可は別軸で `BLOCKED_GOVERNANCE`、Git実効性は `BLOCKED_ENVIRONMENT`、外部依存未充足の正の受入は `BLOCKED_EXTERNAL`。

## 19. Errors, Limitations and Unverified Items

- 11B-1の単独版の限定承認原文と当時の実効決定一式は未取得。B2に残る六件と検証延期条件、Aの前例を超えて権限を推定しない。旧権限を再利用できないため、欠落を設計判断で補う必要はない。
- 11B-3の実装結果はOwner提供記録。実行者の内部資格、Git認証・実ログ、署名、実効保護の当時の全証跡ではない。固定Source取得は現在のBranch HEAD・環境確認とは異なる。
- 今回のtrusted base Decision、実行Actor／委任証明、対象Branchの正式な例外適用、実効Guard、Branch Protection／Ruleset、Workflow・Open PR・競合、Git格納能力、Pilot結果はいずれも未確認。既に拒否が発生したという主張ではない。
- G03–05は限定された確認規則であり、現在のリポジトリ全体の権限判定器ではない。G08–09はClaude追加規則。適用外と断定したり、別環境経由の回避を正当化したりしない。
- LC-01～04の最終変更File、追加Path、Atomic独立性の最終判断は対象外。技術成立・実装経路・本番実証の未確認を混同しない。

## 20. Final Research Status and Handoff

LC-05：**RESEARCH_COMPLETED**。現行の責務を維持する場合の適合条件、例外が必要なPath、非委任・拒否時の停止、独立監査の条件を提示した。**OD-I03は未決定、Method Cは候補のみ**。Main Astraが技術台帳と本書のF-ID／Gateを対応させ、Ownerが具体的な許可・保留範囲を決めるための資料である。

| 状態 | この調査での扱い |
|---|---|
| TECHNICAL_CONTRACT_DETERMINED / SOURCE_READY | 個別Sourceの技術採否は本担当では認定しない。経路の未確定だけで技術仕様を否定もしない |
| IMPLEMENTATION_AUTHORIZED | なし。Implementation / Governance Authority = CLOSED |
| SOURCE_IMPLEMENTED / SOURCE_COMPLETE | 新規実装なし。Batch 11B = SOURCE_INCOMPLETE |
| RUNTIME_VERIFIED / PRODUCTION_QUALIFIED | 認定なし。RUNTIME_NOT_VERIFIED。Pilot実施なし |

本書以外の成果物・実装指示・承認記録は作成していない。
