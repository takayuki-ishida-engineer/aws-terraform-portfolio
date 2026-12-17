# Batch 11B Final Limited Closure — LC-01 / LC-04 / SA02

## 1. Research Status

**RESEARCH_COMPLETED（固定 Source 上の限定調査）**。I02-A の Primary Signal Registry は **CONFIRMED_EXISTING_REQUIREMENT_GAP**。既存の Alarm 作成式・出力・比較用文字列は正式登録ではない。新たな監視要件や別 ID は不要。§8 の登録と同じ原本を使う Binder 検査を一対とし、§10 の ACG-09A は既存 Evidence の比較・拒否に限定する。

26 件の候補を一意に分類した。これは 26 件の変更許可ではない。共通ファイルでは局所的な拒否強化が可能でも、正の動作に必要な独立入力がない。**Phase 02 = SOURCE_INCOMPLETE / RUNTIME_NOT_VERIFIED。Implementation Authority と Governance Authority は CLOSED。**

## 2. Assigned Scope and Exclusions

Scope は LC-01（既存 I02-A 登録と Consumer）および LC-04（承認済み 24、RC03-S03 の 09A 部分、既存差分 R3-03-001）。参照専用の 7 件と U10 一体保留の 6 件は分母外。追加 Finding 0。Architecture の採否・Config 設計は SA01、実装主体・実効 Writer・Git 資格は SA03、最終統合はメイン Astra。以下の変更記述は仕様候補であって、Patch、実装指示の発効、実行成功の主張ではない。固定情報の読取と本報告の作成のみ。Pilot、実機操作、実装、Git 書込、テスト、権限変更、Runtime 検証なし。

## 3. Authoritative Documents and Access Status

| ID | 種類・取得状態 | 文書・位置 | 適用と限界 |
|---|---|---|---|
| M | OWNER_APPROVED / DIRECTLY_CONFIRMED | MASTER INSTRUCTION — DOTS v1.3, Batch 11B Final Limited Closure Research 全 3308 行、§4–13,15,17–25 | AP-07〜10、OD-R 系、Architecture 条件、26 件の範囲、正式訂正。既存の技術的保留を解除しない |
| D | GOVERNANCE_ORIGINAL / DIRECTLY_CONFIRMED（本文） | [Portfolio_Codex_Batch11B_3_20261215_FINAL_v1_0.md](https://chatgpt.com/library?file_id=libfile_fde3_f-2a8ac8d0f9d48191bf893b0a4858946c_2aa3ae31939481919b89dabd59f0b318&account_id=personal) L83–87,125–136,1074,1223–1227、I02-A, U01, U10, U12 | 指定 SHA-256 は `857b7a76a2d352ce3bc9ae455c6c38ca201964732cd92384257e64bbccdcb581`。元 bytes での独立再算出なし。過去時点の不足と現行を区別 |
| S3 | PREVIOUS_RESEARCH / REUSED_PREVIOUS_EVIDENCE | [dots調査結果Part3_SA01_SA03_SA04_SA05(1).md](https://chatgpt.com/library?file_id=libfile_fde3_f-14448f2064d88191a1843b1be5218196_2aa3ae31939481919b89dabd59f0b318&account_id=personal) 内 SA03 L547–1150（特に L691–704、R3-03-001） | Primary Alarm、Publisher 組合せ、未供給の KMS Intent。今回 Registry は独立再照合 |
| S6 | PREVIOUS_RESEARCH / REUSED_PREVIOUS_EVIDENCE | [dots調査結果Part3_SA06(1).md](https://chatgpt.com/library?file_id=libfile_fde3_f-dcf8f0d35b848191b42eeb11fba9a9a3_2aa3ae31939481919b89dabd59f0b318&account_id=personal) L54–79,117–147,165–187,197–204,228–235,244–253 | Owner 承認の再調査版。F, PC, WS, CF, EX, X 台帳。旧 RECOVERY_FAILED 版を使わない |
| R2 | PREVIOUS_RESEARCH / REUSED_PREVIOUS_EVIDENCE | [dots調査結果Part2.md](https://chatgpt.com/library?file_id=libfile_fde3_f-cdc7ffa4f0548191b33c6a0684775c5f_2aa3ae31939481919b89dabd59f0b318&account_id=personal) RC01 L322–741、RC02 L4875–5073、RC03 L3339–3451、RC04 L2546–2672,2736–2750、RC05 L4089–4169 | 従前の型・製品境界・外部条件。環境固有の合格とは別 |
| P | GOVERNANCE_ORIGINAL / REUSED_PREVIOUS_EVIDENCE | S6 P02: AWS_Terraform_Portfolio_MASTER_POLICY_20261213_v19_1.pdf §04/04A/04B/06A, O-23, Protected Scope。F17/F18 は固定版本文 | 承認が別、Writer/非活性の原則を継承。実効権限は再認定しない |
| A | ARCHITECTURE_ORIGINAL / REUSED_PREVIOUS_EVIDENCE | S6 P05, D L1223, M §6; Portfolio_Architecture_Complete_20261212_R5.drawio p.1 と Relationship_Matrix_Option_A.csv B194/195/198 | 設計ラベルに限る。ZIP 内図面・CSV 原本の照合は本担当で未実施。§19 |
| G | FIXED_SOURCE / DIRECTLY_CONFIRMED | 固定 GitHub metadata, F/C 台帳、F17/F18 | Source 上の構造だけ。履歴や実機の検証ではない |

再調査版 dots調査結果Part3_SA02(1).md の Architecture 再選定は対象外で、ネットワークの判断は M 採用範囲と S6/R2 の局所条件のみ。過去 Batch 11A・11B-1/2、Round 1–3 統合監査、実装結果の原本を別個の権限根拠として再取得・流用しない。

## 4. Fixed Source and Version Baseline

[takayuki-ishida-engineer/aws-terraform-portfolio の指定固定 Source](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/53b654884e472e1f8029566f771d23cb9a6ff5fb)。指定 Branch 名は参照情報で、Branch HEAD の代用なし。

- [Git metadata](https://api.github.com/repos/takayuki-ishida-engineer/aws-terraform-portfolio/git/commits/53b654884e472e1f8029566f771d23cb9a6ff5fb) の commit: `53b654884e472e1f8029566f771d23cb9a6ff5fb`、parent: `3851c3f6b6ff63f216780f6247ea702ced2748ae`。
- [Git tree](https://api.github.com/repos/takayuki-ishida-engineer/aws-terraform-portfolio/git/trees/ec57a5f387478c2b1dec6aad2b5e7db07ddbd8d6?recursive=1) の tree: `ec57a5f387478c2b1dec6aad2b5e7db07ddbd8d6`、recursive entries: 2138、truncated: false。Blob SHA/Modeは§7の各Tree行と同Refの取得結果の照合。Branch名は指定入力 `claude/preimpl-option-c-20261211` として保持し、現行HEADの代用なし。
- このTreeのIDを実装環境のHEAD／Index／Worktree、現在権限やPolicy履行と同一視しない。ファイル内容SHA-256・Binding Digest・Git Blob SHAも互換ではない。

F/C は同じ固定 Tree をキーとする。現行と旧 generation は分離する。特に E067 signal-ref v1、Network Evidence v1、current Promotion v4 と historical HTTPS の契約は相互代用しない。

## 5. Existing Evidence Reused

| 調査開始時の分類 | 内訳・処理 |
|---|---|
| EXISTING_EVIDENCE_SUFFICIENT | M の決定、D の要求、S6 の 31 行・F-ID、U01・U10、R2 の公開仕様と保留理由。再検索しない |
| TARGETED_RESEARCH_NEEDED | F19 と登録先候補、実 Caller、閉集合・Digest、時系列、F01/F02/F04/F07 の共有箇所、Producer と Consumer の片側だけでは成立しない差分。§6–14 |
| NOT_RESOLVABLE_IN_CURRENT_SCOPE | 外部権威、認証、原本供給、実契約、Edition、環境・実行証跡、Writer 発効。§15–19 へ分離。公開仕様で代替しない |

S6 の 31 = 既存 24 + 外部 7。S6 表外の 09A と I02-A 差分を各 1 行加え、24 + 2 = 26。ACG-13 は 6 件一体で別管理。R2 は当時の Source・公式資料の再利用であり、新規の製品仕様判断は行わない。

## 6. Targeted Additional Research Performed

固定 Tree の該当パスを S6 と照合。F19 の全体・厳格な読取・選択時の信頼境界、関連 Catalog・O2 Root と資源、主な Catalog 検査の参照先を静的に追跡した。その他は M §15.5 の未決の差分に絞り、既存引数、関数の実呼出位置、未到達箇所、同一ファイルの順序を突合した。CI・テストのファイルは参照箇所の読取に限った。審査対象コードの import、実行、サンプル送信、入力試験は行っていない。

## 7. Evidence Register

### 7.1 管理方法

F01–F26（§11）と C1–C26（下表）は G の Evidence ID。F は S6 同番号を従前 ID とし、F13/F25/F26 の内容は REUSED_PREVIOUS_EVIDENCE、これらの Tree 情報と他の参照箇所は DIRECTLY_CONFIRMED、S6 と再突合した箇所は INDEPENDENTLY_RECONFIRMED。C は LC-01 の今回の追加参照で全て読取専用。各行の Git Blob SHA と Mode はリンクの固定 Commit に対応する。行番号は当該版の 1 始まり。§8–13 の判断は M と D の要求、F/C の事実、S3/S6/R2 の従前判断をキーで参照する。各 ID 行の外部 X は §16、関連承認は §12 に接続。事実からの判定は DERIVED_ANALYSIS、追加の閉集合・検査位置は PROPOSED_DESIGN であり、いずれも Runtime 証明ではない。

| ID | 固定 Path / permalink | Git Blob SHA | Mode | 参照目的（すべて LC-01 / I02-A） |
| --- | --- | --- | --- | --- |
| C1 | [`infra/catalog/profiles/contracts.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/profiles/contracts.json) | `5114ee4814bd319986ae0600bc93563539e2656f` | 100644 | Profile 契約 |
| C2 | [`infra/catalog/dependencies.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/dependencies.json) | `5ead0cb4374a5d46083f4a4efb60b4f4bdf69072` | 100644 | phase_edges / E067 |
| C3 | [`scripts/ci/integration_catalog.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/ci/integration_catalog.py) | `c59e770508524283a26a4f586b8dd7a141094942` | 100644 | strict_json |
| C4 | [`scripts/ci/integration_contract.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/ci/integration_contract.json) | `bc1ef7ebd754b43c73f09faaf176b5643dab37de` | 100644 | 既存限定的統合契約 |
| C5 | [`scripts/ci/main_fu_registry.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/ci/main_fu_registry.py) | `fbe8c4ef0f2fc24cf0c64db1da03df1b14122d6f` | 100644 | FU 参照 |
| C6 | [`scripts/ci/expected_counts.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/ci/expected_counts.py) | `254737fe87b5f05ca13d770743ebf7cad65c1a6d` | 100644 | 既存件数 |
| C7 | [`scripts/local-workflow/root_catalog.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/local-workflow/root_catalog.json) | `79fc50f8f32959c8dc683c59c4dabc78df909214` | 100644 | Root 対応 |
| C8 | [`infra/catalog/alerts.d/O2.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/alerts.d/O2.json) | `6cd01d80480d00cc0b235fb0e3ff0e225e3c67ce` | 100644 | O2 alerts |
| C9 | [`docs/step3/pr-o/O2/draft_alarm_event_contract.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/docs/step3/pr-o/O2/draft_alarm_event_contract.py) | `d9d85131a3e1ec0c3e7b344b167e9079041dae5e` | 100644 | 旧 Draft Alarm 参照 |
| C10 | [`infra/services/dev/ca-central-1/observability/main.tf.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/observability/main.tf.json) | `5878446e2ceceb3823f3f0232eb740dcdb421d7f` | 100644 | Root module.composition |
| C11 | [`infra/modules/observability_alarms/main.tf.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/observability_alarms/main.tf.json) | `ef5fb20f5cace8746215d86f5200eaeaa897232f` | 100644 | 候補 Alarm 2 資源 |
| C12 | [`infra/stacks/observability/main.tf.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/stacks/observability/main.tf.json) | `8a2f39cc0cc60d720cd9f8def3c4e2c3e67e3f7d` | 100644 | Stack 接続 |
| C13 | [`infra/catalog/feature_flags.d/O2.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/feature_flags.d/O2.json) | `dfdbab8ad7ec7fd0be327765c0f00509fa74d0ac` | 100644 | O2 Flag |
| C14 | [`infra/modules/context/tests/test_int00_contracts.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/context/tests/test_int00_contracts.py) | `dbb46086b6023eb4224d812080791d55cdc5b323` | 100644 | Catalog 検査の依存 |
| C15 | [`infra/services/dev/ca-central-1/observability/preimpl-observability.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/observability/preimpl-observability.tf) | `7747d8c39bd5c93e2ec007188f67b6962ce54983` | 100644 | prepared candidate 出力 |
| C16 | [`infra/catalog/telemetry.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/telemetry.json) | `14ce8be2bb58ceec665c52a3c1000bf5e8a3eb1b` | 100644 | telemetry runtime registry |
| C17 | [`infra/catalog/alerts.d/O1.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/alerts.d/O1.json) | `ea9d5855764380067d481d98b9cf3e9ccc885973` | 100644 | O1 alerts |
| C18 | [`infra/catalog/alerts.d/O4.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/alerts.d/O4.json) | `c7f91d90cde8473af8a8c091aa6b12901add9bc3` | 100644 | O4 alerts |
| C19 | [`docs/step3/qualification/main-fu-registry.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/docs/step3/qualification/main-fu-registry.json) | `7f48870bd0fab795407f783b6f9debedd3f2ad1f` | 100644 | INT 対象 |
| C20 | [`scripts/ci/main_fu_draft_inventory.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/ci/main_fu_draft_inventory.json) | `1a0733fcab61d9a00b4c79e20ea38e5cf3907f08` | 100644 | Draft Inventory |
| C21 | [`scripts/ci/test_draft_interface_binding.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/ci/test_draft_interface_binding.py) | `f72f690017637e66ac470912ec4bf5e7f083be8a` | 100644 | Binder 検査参照 |
| C22 | [`scripts/ci/integration_premerge.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/ci/integration_premerge.py) | `f8502be9c29bbcd98876d4c2add0894e32e3c8a2` | 100644 | Premerge 参照 |
| C23 | [`scripts/ci/impact_map.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/ci/impact_map.json) | `bba07e5d76c8b3d4af4409970d7ace47e2fc86bd` | 100644 | 影響対応表 |
| C24 | [`scripts/ci/draft_ci_route.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/ci/draft_ci_route.py) | `97be8d4a8a5dc9c2babc046206d1551795a7a532` | 100644 | CI 経路参照 |
| C25 | [`infra/catalog/directories.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/directories.json) | `2cc6e2cc8ced14b54ec4a6be75e88669a20e2429` | 100644 | ディレクトリ別 Root |
| C26 | [`scripts/ci/impact.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/ci/impact.py) | `3a20d3a48e1cc295d4079f5b201b7a459efa43fb` | 100644 | 影響算出参照 |

### 7.2 公式資料の継承

S6 W01–05（OFFICIAL_DOCUMENTATION / REUSED_PREVIOUS_EVIDENCE）。下記は当時の参照位置と限界。時刻例外、実 Credential、実属性を新たに承認しない。

| ID | 公式 URL | 該当箇所 | 適用限界 |
|---|---|---|---|
| W01 | [AWS CloudWatch User Guide: Alarm events and EventBridge](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/cloudwatch-and-eventbridge.html)（S6 参照時） | Alarm State Change Events／Composite例 | Tag propagationのときEventBridgeに追加Field。実AlarmのPropagation/Queue配信の保証ではない。 |
| W02 | [AWS CloudWatch User Guide: Alarm tags in action payloads](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/alarm-tags-in-notifications.html)（S6 参照時） | Statusと配送先別表現 | EventBridgeはMap、SNS/Lambdaの表現は別。ステータスには成功・タグなし・切詰め・失敗がある。どれも本Repositoryの受理拡大を自動承認しない。 |
| W03 | [AWS Secrets Manager API: GetSecretValue](https://docs.aws.amazon.com/secretsmanager/latest/apireference/API_GetSecretValue.html)（R01/R04から再利用） | VersionId・VersionStage | 同時指定時に同一Versionが必要。実Versionの失効・実効利用・Tenant認証は別。 |
| W04 | [AWS EventBridge Pipes: Encryption at rest](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-encryption-pipes.html)（R03から再利用） | KMS encryption context / key policy、U41 | `aws:pipes:arn` 対 `aws:pipe:arn` の旧報告の不一致を保持。特定Raw Keyや適用Policyを確定した証拠なし。 |
| W05 | [Terraform AWS Provider 6.72.0 - SQS Queue](https://registry.terraform.io/providers/hashicorp/aws/6.72.0/docs/resources/sqs_queue)（R03から再利用） | Server-side-encryption args | Source設定分岐の根拠。AWSの実属性/CMKとの組合せは独立Readbackで別証明。 |

## 8. Confirmed Technical Findings

### LC-01 / R3-03-001 — Primary Signal Registry Gap Determination

**G01（D L1074,1223–27、M §15.3、S3 R3-03-001、F19 全文）**。指定 Path に `signal_contracts_v1` はなく、正式 entry もない。仕様が特定する唯一の現行登録場所での不足は確定。関連 Path・別世代・Schema も次のように区別した。検索範囲外の任意の別名や外部システムの不存在までは主張しない。いずれにせよ未承認の別 Path は D を満たさない。

| ID / Evidence | 確認内容 | 意味 |
|---|---|---|
| G02 F19 L1566–90,5684–88,6747–55,7677以降、C2、F01 L190/242 | signal-ref v1 は additionalProperties=false の payload。必須 2 配列。signal_ids は 1 以上かつ各文字列に `^[a-z0-9.-]{3,80}$`、composite_alarm_arns は ARN 文字列の配列。SOURCE/OFFLINE/EMULATOR のみ、LIVE 不可。E067 observability:signals → ops-automation:dispatch。旧 SOURCE_CONTRACT_PENDING と現 NAMED_PROJECTION は別 | ID が許容型に合うことは登録・個数・実在の証明ではない。v1 payload、既存 requirements、旧 descriptor を変更しない |
| G03 C1,C8,C9,C13,C16–18,C19–20 | Profile、O1/O2/O4 alert draft（O2 には E065/E067）、telemetry runtime registry、Flag・FU・draft inventory は対象や辺・担当等の記述 | 検査した範囲で、7 属性を閉じて ID と結合する現行同等登録なし。C19 L154 の INT はファイル管理主体であり、信号の Owner とは異なる |
| G04 C10 L44, C12, C11 L39–93, C15 L417–36,445–79,509–17、F01 L1535–46,3759–85 | Root→composition→observability_alarms。Metric/Composite の candidate 2 資源、Root 出力と比較に ID literal、prepared null guard、actions disabled | 宣言された一対と意味 ID は整合。fixture、出力が null の可能性、M2a の遮断あり。D L1223 の過去「prepared 未実装」を現固定版へ転記しない |
| G05 C3 L155–67, F01 L17,46–61,78–79,345–444,875–84 | strict_json は重複 Key/不正定数を拒否。catalog() はキャッシュ。_compile は edges、versions、roots、envelope v2 / trusted context / payload validators の 6 要素。network-v1 専用再読込は signal Consumer ではない | 現読取は必要セクションを選択し、F19 最上位の未知 Key を一律拒否していない。入れ子の閉 Schema には追加不可。最上位に追加しただけでは Consumer が読まない |
| G06 C4 L1590,1629,1928、C5–7,C14 L245–310,C21–26 | 旧統合の Path・Blob 制約、Catalog のファイル集合、Scope・payload digest、Edge/件数、Binder 呼出等を参照 | C14 は旧 92 Edge 前提を含み現行 140 の判断基準ではない。既存ファイル内の別 Key は payload 自体を変えない。一方でファイル全体の hash は変わる。テスト・旧 pin・CI を修正して通過扱いにしない。外部の厳格 Reader は未確認 |

**G07 / 現行の構造と最小追加契約。** 現在の Top-level は次の 13 Key（文書順）。最上位に独立した全体 schema_version はなく、interface の version、metadata 名の世代と別である。

```text
acceptance
interface_envelope_schema
interface_envelope_v2_schema
interface_payload_schemas
interface_trusted_context_schema
interfaces
network_v1_binding_schema
network_v1_rule
network_v1_schema
network_v2_schema
requirements
status
source_binding_register
```

提案は末尾に 1 Key だけ追加。既存 13 Key の順序・内容・型を維持。新 Registry は **object（map）**、Key は文字列 `cloudwatch.composite.primary` のみ、Value は次の 7 属性すべてを持つ object、別 id 属性や version 番号は不要。下記の小文字 wire 名（特に `fu`, `r5_refs`）と map 形は D の意味を具体化した **提案** で、既存 JSON に存在するとの主張ではない。正式な採用はメイン Astra が仕様に固定し、実装者には選択させない。

| Key（出力順） | 必須型 | 値（完全一致） |
|---|---|---|
| owner | string | observability |
| phase | string | observability:signals |
| fu | string | O2 |
| kind | string | cloudwatch-composite |
| metric_resource_address | string | `module.composition.module.observability_alarms.aws_cloudwatch_metric_alarm.this["candidate"]` |
| composite_resource_address | string | `module.composition.module.observability_alarms.aws_cloudwatch_composite_alarm.this["candidate"]` |
| r5_refs | array[string] | `["B194","B195","B198"]` の順、3 件 |

登録数 1 で D と M の **登録要件のみ** を満たす。Metric は child、Suppressor は抑制、Adapter error は fault。いずれも個別 dispatchable entry ではない。外部・未知 Alarm、別の ID、空・別順の R5 配列、型変換、null、false、未知・重複・欠落フィールドは拒否。Object 比較は Key 集合と値で行い、JSON の整形順で真正性を判断しない。R5 は設計関係の参照であり metric の実値や実行を証明しない。複数信号を要求する新しい正式要件が来た場合は停止し、独自に縮小・拡張しない。

**G08 / 実 Consumer、最小同時変更。**

1. Producer は F19 を管理する INT。F01 `_anchored` では今も独立 context digest、CATALOG_PATHS の 3 Path（F19,C2,C7）、上限 4,000,000 bytes、raw と canonical の両照合、C7 固定 pin、context 自己 Digest を要する。`_bind_bundle` L4487–88,4543,4579 → profile / bind_root 以下、個別 bind の同じ信頼経路で、同一の解析済み documents[0] に上の閉登録があることを現行検査として要求する。再読込、cache の信頼、旧 hash への fallback 不可。
2. 最小案は F01 の既存現行照合内で、固定された単一の期待定義と Registry 全体を比較し、そこから得る同一の意味 ID を L1539 と L3765 の両比較で共有すること。`_compile` の同一入力にもその検査を共通適用する場合、既存 6 要素返却と Schema のまま。歴史専用比較を現行の代替にしない。現行 Catalog 提供経路で未登録なら比較成立前に遮断。`catalog()` 単独・direct helper 単独は承認にならない。欠落があれば補完ではなく既存エラーを上流へ返す。
3. F19 + F01 を同じ差分とし、既存 context の **F19 raw_sha256 と canonical_sha256 の双方、派生 context_sha256、独立 context_digest** およびこれに依存する対象世代の証跡は正式な供給者が再発行するまで不成立。F01 が新しい独立 anchor を生成する変更は不可。旧 C4 の pin を書換えない。F19 の既存 55 interfaces、53 payloads、113 source rows、C2 の 140 edges/71 predicates、C7 の 26 roots は変更禁止。Catalog 追加を理由に O1/O2/O4、Terraform、別 Schema・Profile・テストへの編集を追加しない。
4. **09A との関係**：不正な Policy/Identity を拒否するだけなら既存の literal でも可能。登録された正しい signal に一致した、と判断するには G07–08 が必須。依存する判定と登録を片側だけ完了にしない。F19 は INT、F01 は CI-INT。O-02 個別対象・目的、O-13/O-21 の Writer/責務を満たせない場合は一体保留。Alarm の Runtime、実 Publisher、KMS Intent はなお不成立。

## 9. Corrected Previous Findings

- S6 L118 の RC01-S02 は **ACG-02**。S6 L147 の RC05-N02 は F12 の **PRODUCER_CONTRACT** と F01 の **REJECTION_ONLY** の対。F19 はこの候補では参照のみだが、LC-01 では保護対象の変更候補になる。
- D の旧 Anchor 混同は現行 F01 の U01 で分離済み。KMS Domain 集約、両側 Promotion 検査、DD の Version 比較、既存 Journal を欠落とみなして作り直さない。F15 は実引数を渡しており追加変更不要。S6 の仮説と今回の除外は §11–13。
- S3 の 09 全体の保留を M の 09A 限定で切り分ける。L802–816 の Topic 80 / ARN 255 / int / Suppressor の差を維持する。既存の型を拡張せず、09B/09C を完了扱いしない。

## 10. Exact Contract and Decision Matrix

### 10.1 26-Candidate Final Eligibility Matrix

主要判定は各行 1 個。対象は「採用可能な最小部分」。複数候補間の同時変更が核心なら ATOMIC、特定の保護対象にのみ閉じた変更等で許可が主要障害なら GOVERNANCE とした。全行に Governance=CLOSED、Runtime=RUNTIME_NOT_VERIFIED、Atomic=CF 番号（§13）、External=行の X（§16）が重なる。**単独リリース可を示す行はない。**

| # | Candidate ID | ACG / Work Unit | 主要判定 | CF | 外部依存 | 独立 Source 受入条件・停止境界 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | RC01-S01 | ACG-01 / I05-B | ATOMIC_DEPENDENCY_REQUIRED | 01 | X01 | F02+F14 の Host 由来のみ。認証済み identity がなければ Read 前に停止 |
| 2 | RC01-S05 | ACG-01 / I05-B | DETERMINISTIC_REJECTION_ONLY | 01 | X01 | F14 の差分比較・既知空保持のみ。対象版不明なら更新禁止 |
| 3 | RC01-S04 | ACG-03 / I05-A | GOVERNANCE_APPROVAL_REQUIRED | 01/02 | X01 | Vendor 専用期限。GUARD-01 の変更権限が必須、共通 claim は不変 |
| 4 | RC01-S03 | ACG-04 / I05-A/B | GOVERNANCE_APPROVAL_REQUIRED | 02 | X01・X07 | F02 既存参照と本文の検査のみ。Owner/Lease と参照を共有、GUARD-01 |
| 5 | RC01-S06 | ACG-04 / I05-A/B | ATOMIC_DEPENDENCY_REQUIRED | 02 | X01・X07 | F03+F02 の取得から送信まで一つの固定版。RC01-N01 未供給時は取得前に止める |
| 6 | RC01-S07 | ACG-04 / I05-B | DETERMINISTIC_REJECTION_ONLY | 02 | X07 | F03 既存 source_names の狭化だけ。非適合 Preview も昇格不可 |
| 7 | RC01-S08 | ACG-04 / I05-B | DETERMINISTIC_REJECTION_ONLY | 02 | X03・X07 | F03 同一 ARN の拒否。独立性の肯定不可 |
| 8 | RC01-S09 | ACG-04 / I05-B | DETERMINISTIC_REJECTION_ONLY | 02 | X07 | F03 不整合の局所拒否のみ。実 Caller なし。正の接続は X07 待ち |
| 9 | RC02-S01 | ACG-05 / I06-A | DETERMINISTIC_REJECTION_ONLY | 03 | X09・X10 | F06 既存経路の拒否強化。Mapping 生成・cli 変更なし |
| 10 | RC02-S02 | ACG-06 / I06-A/B | DETERMINISTIC_NON_ACTIVATED | 03/04 | X09・X10 | F04 既存 post-build 入力を結合。Verifier の代替不可 |
| 11 | RC02-S03 | ACG-06 / I06-B/C | DETERMINISTIC_SOURCE_READY | 03 | X10 | F05 独立検査の結果処理のみ。Source/Target 両側必須 |
| 12 | RC02-S04 | ACG-07 / I06-B/C | DETERMINISTIC_NON_ACTIVATED | 04 | X10 | F04 内で既存生入力を渡す。F15 引数変更は不要 |
| 13 | RC02-N01 | ACG-07 / I06-B/C | ATOMIC_DEPENDENCY_REQUIRED | 04 | X10 | F04+F11 同時変更。historical 以外で HTTPS destination を拒否 |
| 14 | RC03-S01 | ACG-08 / I03-A | DETERMINISTIC_NON_ACTIVATED | 05 | X03；ACG09共有 | F01 既存 6 Domain と既存 document の整合のみ。未観測は BLOCKED |
| 15 | RC03-S04 | ACG-08 / I03-B/C | DETERMINISTIC_NON_ACTIVATED | 05 | X03；ACG10 | F01 の既存 Queue 経路照合のみ。Role/Policy の作成なし |
| 16 | RC03-S05 | ACG-08 / I03-B/C | DETERMINISTIC_SOURCE_READY | 05 | X03 | F08 と F09 の Producer に同じ分岐をそれぞれ適用。Writer は別 |
| 17 | RC04-S01 | ACG-10 / I04-B | DETERMINISTIC_REJECTION_ONLY | 06 | X02 | F07 CREATE 既存成功条件の絞り込み。未知結果は再送しない |
| 18 | RC04-S02 | ACG-10 / I04-B | DETERMINISTIC_REJECTION_ONLY | 06 | X02 | F07 msearch 不完全応答を拒否。空結果の認定は別 |
| 19 | RC04-S03 | ACG-10 / I04-B | ATOMIC_DEPENDENCY_REQUIRED | 05/06 | X02 | F01 の既存読出区分と F07 の Credential 契約。真正な Version なしは取得禁止 |
| 20 | RC04-S04 | ACG-10 / I04-B | DETERMINISTIC_SOURCE_READY | 06 | X02・X03 | F07 Revision 残数・Strong Read・不確定状態の遷移保護のみ |
| 21 | RC04-S05 | ACG-10 / I04-B | ATOMIC_DEPENDENCY_REQUIRED | 05/06/07 | X02；ACG08/12 | F01/F07 相互参照。同じ Baseline と Route 証跡がなければ一致を宣言しない |
| 22 | RC04-N02 | ACG-11 / I04-A/B | DETERMINISTIC_REJECTION_ONLY | 06 | X02・X03 | F07 未開始分の拒否と既存調停保持。Timestamp 契約は不変 |
| 23 | RC05-N01 | ACG-12 / I03-D | DETERMINISTIC_REJECTION_ONLY | 07 | X03 | F01 v1 の非空・配置・集合検査だけ。新しい正の経路なし |
| 24 | RC05-N02 | ACG-12 / I03-D | ATOMIC_DEPENDENCY_REQUIRED | 07 | X03 | F12 PRODUCER_CONTRACT + F01 REJECTION_ONLY。一方だけ不可 |
| 25 | RC03-S03 | ACG-09A / I02-A/B, I03-A | ATOMIC_DEPENDENCY_REQUIRED | 05 | X03, X31/X32/X34 | F01 のみの負判定は可能。登録に基づく判定は I02-A と同時。Policy 不変 |
| 26 | R3-03-001 | I02-A / I02-A | GOVERNANCE_APPROVAL_REQUIRED | 05 | X03, INT | F19 INT + F01 CI-INT の不可分変更。O-02 と Writer 確定が必要 |

| 主要判定 | 件数 |
| --- | --- |
| DETERMINISTIC_SOURCE_READY | 3 |
| DETERMINISTIC_REJECTION_ONLY | 9 |
| DETERMINISTIC_NON_ACTIVATED | 4 |
| ATOMIC_DEPENDENCY_REQUIRED | 7 |
| GOVERNANCE_APPROVAL_REQUIRED | 3 |
| EXTERNAL_CONTRACT_REQUIRED | 0 |
| ENVIRONMENT_CHECK_REQUIRED | 0 |
| ALREADY_SATISFIED | 0 |
| OWNER_DECISION_REQUIRED | 0 |
| UNVERIFIED | 0 |
| 合計 | 26 |

### 10.2 Exact Contract Register の読み方と全行適用規則

M §15.4 の 35 項目は正規化した台帳で示す。各 ID の 1–3,31–35 は §10.1、4–10,27–29 は §11 の F-ID（正確な Path/Blob/Mode/Writer）、Function/Caller、PC と §13 の CF/WS、11–26,30 は §8,§10.3–12 の同 ID 行と以下の共通規則、残依存・Stop は §12–19 に対応する。§11 の S6 行は過去の参照境界を含み、今回の差分・拒否条件を優先する。

- 記載した比較項目は該当する既存の選択枝で必須、型厳密、非 null。optional は明示した場合または既存 Schema が許す非選択枝のみ。欠落・未知・余剰・反復 Key・型違い・未確定な版は成功させない。既存の投影済み閉集合を対象とし、外部 API 全体の未知 Field を一律許容・破棄して正の結果を作らない。true/false は bool のみ。0/1・文字列・空配列・null・属性不在を同一視しない。false は指定された非活性・否定の値だけで有効。必須 ID は非空文字列で正規化・推定・部分一致禁止。
- 集合は完全な対象母集団に一致し重複なし。順序のある配列は順序も含めて一致。既存 sort 規則は維持し重複を消して救済しない。Hash は元 bytes と既存 canonical 関数の入力を区別、SHA-256 は既存の 64 桁小文字 hex、OCI prefix は別。scope、purpose、対象 ID、selection/profile、各 Producer の commit/tree/state、Consumer 世代、既存 evidence_refs と期限を同じ観測単位で一致。別 Root 間で state が同値とは限らない。現在有効かつ失効していない独立 Evidence のみ。失敗は既存の拒否・BLOCKED・未確認状態または既存調停に伝播させ、成功時でも当該比較の範囲のみ。
- 静的定数・Terraform 引数・登録文字列に固有の期限、独立 Digest、外部 Receipt、API 順序は **Not Applicable**（その入力型に存在しない）。単一 scalar の集合順序も **Not Applicable**。証明や時刻を持たない API 結果へ新 Field を足さず、必要な独立条件が別途なければ上位受入を停止。共通 Guard の解除、別 Writer の暗黙利用、partial success、主体や API の自作は全行で禁止。

### 10.3 ACG-01 — RC01-S01 / S05（PC01, CF-01）

**RC01-S01**（F14 L214–232,366–74, main；F02 L879–93,1033–59；R2 L322–352）。現状は Client が APPD_CONTROLLER_URL から origin を先に作り、Host が credentials 取得時に endpoint と application_id を比較する。CLI だけでは正式 Host は供給されない。順序は activation_gate → validate_config(require_external) → _operator による同じ TrustedVendorOperationHost → 同じ有効 Operation/Lease の _fresh → vendor=appd・api_version=25.11.0、正の整数 application_id と名称・Account・Tenant・current の対象照合 → 認証済み **Host._doc.origin だけ** を current.origin と同一性照合 → Host._endpoint と Client.origin の両方が同じ文字列を許すこと → 単一 Client への credentials → OAuth と各 Read の直前の before_read。HTTPS の DNS origin 完全一致、非標準 port、path、認証情報、query 等を受け付けず、書換えて同一化しない。環境変数、CLI、別 Host を第二の真実にしない。Host の Vendor 専用取得口と Client を対にし、汎用 credential signature や新 issuer は作らない。実版・対象入力不明なら OAuth より先に拒否。

**RC01-S05**（F14 L326–56,366–407；R2 L529–576）。build_desired の新規作成最小集合は不変。reconcile が既存 ID を独立 Inventory と照合した上で取得した有効な本人の Policy detail に限り、enabled が厳密 false、id は読取専用、name 一致。比較用と送信用を分離し、既存の意味を消す UPDATE を防ぐ。

| events 直下 | 欠落 | null | 空 list | 非空 list / 異型 / false |
|---|---|---|---|---|
| otherEvents | 追加しない | 拒否 | 比較で既知の既定値、既存更新用投影に同じ [] を保持 | 更新拒否 |
| customEvents | 追加しない | 拒否 | 同上 | 更新拒否 |
| anomalyEvents | 追加しない | 既存除外のみ | 既存除外のみ | 拒否 |

未知 Key や既定値の型違いを比較差分として PUT に流さない。既存 DEFAULTS と OMITTABLE の位置だけを例外とし、既知の空配列を新規要求へ補わない。全件確認・所有権・disabled・rate/再認証・単回送信・独立 postcondition を保持。対象 Edition の正式な書込投影が確定しない場合は変更禁止。RC01-S02 の Sonar 仕様を流用しない。

### 10.4 ACG-03 — RC01-S04（PC01/02, CF-01/02）

F02 L698–836,846–859,954–1106；R2 L470–527。対象は既存 13 操作に限定する。

| 群 | 識別子 | 数 |
|---|---|---:|
| Sonar | sonar.project.create, sonar.gate.create, sonar.condition.create, sonar.condition.update, sonar.gate.select, sonar.new-code.set | 6 |
| Sumo | sumo.cloudtrail-source.create | 1 |
| Datadog | dd.lake.subscriber.create, dd.lake.notification.create | 2 |
| AppDynamics | appd.health-rule.create, appd.health-rule.update, appd.policy.create, appd.policy.update | 4 |

現在 _observe_vendor は L988 で _until を再初期化し L1023 で一部 receipt のみ短縮。L1008 の独立 catalog expiry 検査は上限へ一括反映されない。_approve の最大 TTL 1–900 秒と共通 _check は単回 claim のまま。Vendor 限定で次の制約を追加し、共通時刻意味や Helix lifecycle を変えない。

```text
effective_until = min(同一 Operation の前回上限があればその値,
                      context.retrieved_at + 30 min, observation.valid_until,
                      authority_identity.expires_at, 全対象 catalog.expires_at,
                      必要な全 receipt.valid_until, 現 Lease 期限,
                      当該段階で成立済みの Approval / Reader / Credential /
                      Session / postcondition 認可の各独立期限)
```

既存の UTC parser と trusted clock を使用し retrieved_at ≤ context.now ≤ now、observation も過去 30 分以内、lease.issued_at ≤ now、全観測開始済み、**now < effective_until**。同値・後退・不正型・取得不能・必要期限の不明・失効は拒否。まだ存在しない Approval を refresh の JSON に作らない。権威と lease が同一 document の場合は同じ期限を用い、独立期限を仮造しない。_observe_vendor、再観測、Credential・Read・送信の前後、_claim_approved_operation 前後、postcondition 前後で同じ対象、同じ発行者・Lease ID/epoch・Reader/Writer・Subject 世代を保持。短縮のみ、refresh で延長不可。送信後は旧 current の一致を再要求せず、承認済み差分を同じ scope/generation の独立再読込で照合。期限切れ・結果不明は VERIFIED にせず再送禁止。Journal 消費の移動・複製・復活なし。

### 10.5 ACG-04 — Datadog（PC01/02、CF-02）

**RC01-S03**（F02 L862–901,979–1031；F03 L402–424；R2 L425–468）。現行は current の *_document 参照 object の canonical digest を本文 digest 集合で探す。これを、既存の Owner / Lease receipt 比較に次の 4 参照を加えた 1 回の閉照合に限定する。Stage 2 のみ notification_absence_document、target_role_document、passrole_document、secret_metadata_document が全て必要。Stage 1 に遡及させない。

- Observation/current は既存型。scope、sts_account / sts_arn / sts_user_id、lake_arn、subscriber_inventory_sha256、owned_subscriber_id / arn / role、source_pairs_sha256、tags_sha256、disjoint_source_review_sha256 と、Stage 2 の READY・未設定 endpoint・上記 4 文書・endpoint / header_name / http_method を維持。Stage 1 作成前の owned 三項目は null。非対象への転用禁止。
- F02 の vendor-operation-runtime-v1 の既存 subject、operation_id、target、consumer_commit/tree、selection_payload_sha256、profile_binding_sha256、dependency_bundle_sha256、security_observation_sha256 と owner/current/desired/action それぞれの canonical digest は不変。evidence_refs は昇順一意 1–128、documents の Key と等しく、合計 ≤64,000,000 bytes、個別 ≤4,000,000 bytes。
- 各参照は正確に evidence_ref、raw_sha256、canonical_sha256。参照ごとの原文 SHA-256 = catalog.sha256 = raw_sha256、厳格 JSON 本文の preflight.canonical = canonical_sha256。参照自体や再シリアライズ値を原文としない。Owner/Lease を含め同じ receipt_refs で再使用を拒否し、別用途に必要な検査済み inventory 等も含め過不足を照合。Subject、scope、既存 Class/VERIFIED、issuer、観測窓と最短期限、_lease.require_current の用途認証が必要。未認証・別世代・余り・矛盾は claim 前に拒否。新しい Preimage は作らない。

**RC01-S07**（F03 L93–119, subscriber_request, source_pairs；R2 L587–610）。既存非空 list の各要素を CLOUD_TRAIL_MGMT、VPC_FLOW、ROUTE53、SH_FINDINGS の文字列に限定したまま、重複検査後に CLOUD_TRAIL_MGMT ちょうど 1 件を要求。sourceVersion は各々文字列 2.0、既存の正規整列と Reader の完全比較。set 化した後の重複確認で代用不可。Preview の不足入力は既存 EXTERNAL_INPUT_REQUIRED のまま。正式契約を補完しない。

**RC01-S08**（F03 validate, compare_subscriber L168–70, inspect_subscribers, create_notification L402–425；R2 L610–624）。GetSubscriber の UUID、所有 ARN、Source、Bucket、所有者と同じ Account の完全な roleArn を比較後、Stage 2 で cfg.notification_role_arn と同一なら直ちに拒否。既存の必須入力がない場合は比較成立しない。別文字列は必要条件だけ。IAM Role Path を落とさず STS ARN を代用せず、Subscriber Role、Invocation Role、独立 Reader の各 RoleId/Trust/Owner、限定 PassRole、Target との世代別対応がないなら肯定禁止。設定値の違いだけで実体分離を認めない。

**RC01-S06**（F03 L350–67,402–440、F02 before_send L1061–73；R2 L645–700）。現在は読取後に版を確認し送信時に authority.secret_version を再参照する。変更境界は同じ _Stage、clients、独立 STS・読取・対象、READY、endpoint が null または空、absence/Role/PassRole、権威・期限有効を再確認し、取得前に正式に認証された ARN と固定 VersionId を一回だけ固定すること。RC01-N01 がなければ **Secret 取得前で停止**。承認を前倒し消費せず、同じ非秘密 Subject との非消費比較が独立に成立することが再開条件。

取得済み版を扱う場合の拒否契約：完全な同じ aws/ca-central-1/Account の ARN（F03 L102–03 の名称と末尾 6 文字）、非空白 str 32–64 の VersionId、VersionStage=AWSCURRENT の三者を指定・比較。応答は HTTPStatusCode が int 200、同じ ARN/VersionId、VersionStages は重複なし 1–20 の非空白 str（各 1–256）で AWSCURRENT 1 件、SecretBinary なし。既存 SecretString の 64 KiB、厳格単一 JSON と単一キー・可視文字制約を維持。本文・Hash・Header は出力しない。送信前も同じ固定版、同一観測/Role/対象、absence を再確認し、変更・期限切れ・再取得要求なら拒否。dispatch → before_send の既存単回 claim を維持する。

**RC01-S09**（F03 L368–399；R2 L702–741）。_compare_notification_route は **現 Stage 2 に実 Caller なし**。検査の狭化はできるが、通知作成経路へ接続する正規の全観測元はない。Rule.Arn は同 scope の完全 rule ARN、State=ENABLED、ManagedBy が非空文字列であるだけでは不十分。管理サービスと当該 Subscriber 作成結果を結ぶ独立記録が必要。EventPattern は既存厳格 JSON と承認 pattern の型込み完全一致。target_pages は 1–128、Targets は list、各 Target.Id は正規 1–64 一意、途中 NextToken は非空・一意、最終は既存終端（なし/null）。取得の連続性を証明できない場合は未確認。総 Target 1 件、完全 Arn と Invocation Role、同一 ApiDestinationArn、site 対応既存 HTTPS endpoint、POST/ACTIVE、ConnectionArn、AUTHORIZED/API_KEY、DD-API-KEY、同一 scope の Connection Secret（元 API key Secret と別）および metadata.ARN を比較。VersionIdsToStages は非空 map、各版・ラベルは S06 と同じ型/件数、AWSCURRENT は全体でちょうど 1 版、重複・曖昧な membership・競合・削除予定は拒否。成功上限は **NOTIFICATION_CREATED_UNVERIFIED**。既存 endpoint・非 READY 時の EXISTING_NOTIFICATION_REVIEW_REQUIRED は別。

**最小の共有境界**：F03（比較・版の保持）と F02（既存証拠と期限）だけが局所変更候補。F01 L1688の SECURITY_LAKE_VENDOR_ROUTE_PENDING を温存、独立 Reader、実 Key 使用、Managed Rule 対応がないまま Native 経路の承認や新しい Binder 成功結果を作らない。N01 の Subject・Approval ID・事前消費方式を新設しない。

### 10.6 ACG-05 — RC02-S01（F06 L59–80,113、R2 L4894–4918）

現行 jfrog_login は CLI の URL / provider / audience 3 引数と独立承認値を分離し、外部 Mapping がなければ github_token 前に拒否する。URL は既存小文字 DNS の HTTPS origin、provider は既存 2–63 文字制約、audience は非空、全値と username は別途認証された同一 mapping との完全一致。JWT Subject からの導出、追加の CLI 認証主張は不可。現行の --fail と jq 抽出だけでは厳密な HTTP 成功・単一 JSON の保証にならない。

既存 TLS/POST 先・Grant Type はそのまま。通信と解析の完了、Status=200、JSON Media Type、原文長と受信量一致、最大 131,072 bytes、厳格 UTF-8、単一 object、全階層重複名・不正定数・余剰値なしを要求。正の REST 全仕様ではなく拒否のための上限である。

| 既存応答 Field | 防御的な局所許容範囲（R2 L4901–4907） |
| --- | --- |
| access_token | 必須String、1〜65,536文字のASCII可視文字、空白・制御文字・改行禁止 |
| username | 必須String、[A-Za-z0-9._@+-]{1,128}、独立承認済み値と厳密一致 |
| expires_in | 存在時のみ厳密なint、bool不可、正数かつ3,600以下。実MappingのTTL制約は別途維持 |
| token_type | 存在時のみString Bearer |
| issued_token_type | 存在時のみ承認済みAccess Token Typeと一致、未確定値は拒否 |
| scope | 存在時は非空Stringかつ独立承認済みScopeとの一致が必要。比較対象を取得できない現状では当該応答を拒否 |
| その他 | 拒否。既存Pull Parserの6 Fieldを超える応答を無条件に採用しない |

未承認の Scope/Token Type は拒否。redirect、再試行、他の認証経路は追加しない。両値の全検査前は出力せず、既存の限定された masked 出力以外は不可。片側欠落や書込不明は失敗、後続利用不可。Writer、実 Group Scope、Mapping 供給は X09/X10。

### 10.7 ACG-06 — RC02-S02 / S03（PC03, CF-03/04）

| 時点 | この時点で比較可能な入力・検査 | ここでは証明しないこと |
|---|---|---|
| 1 Pre-build selection | F04 _roles/_validate_inputs → _build_security。App/Purpose、Registry、builder、reviewed commit/tree/LOCAL state、builder と repository の別 selector/snapshot、既存 E104 と条件付 E093。image-build/image-static に後段 Bundle は入れない | まだない image digest、manifest、copy 先の observation、後段 E135 を要求しない |
| 2 Post-build artifact generation | F04 _proof → _artifact_security。確定した image_ref、Registry 世代、Manifest、Provenance と既存独立 Receipt。静的比較のみ | 未発行 Receipt の補完、Tag からの推測、署名・Attestation 検証器の成立 |
| 3 Pre-promotion source evidence | F05 plan_scoped → _requests → F04 inspect_operation。Source 側の scope、source_ref、plan、選択・証跡、新旧世代を区別。Target のロケータは予定値 | 未移送先の実結果を要求してから copy を許す循環を作らない。Source 合格だけでは実行不可 |
| 4 Post-copy target evidence | 既に別途供給された Target 世代・target_ref・独立観測だけで同じ Artifact Digest を照合。Evidence 範囲/承認を Source と分離 | Target がないと両側比較は BLOCKED。取得・copy・Verifier 実行を追加しない |
| 5 Independent security verification | 同一側、同一 raw dependency bundle に対する既存 Security/Receipt 照合と Blocker 伝播。Source/Target 各側の既存チェックを維持 | OCI Referrers 完全移送、独立署名検証、全件性を仮定しない |
| 6 Admission evaluation | 別個の正式な Enforcement・対象 Cluster の検証が必要な保留境界 | 既存 OFFLINE、Trivy、存在する計画だけで Admission 成功にしない |

**RC02-S02**（F04 L453–477,565–632,664–752,806–857；F01 L4504–20,4595–4630、R2 L4932–4952）。F04 は repository_generation の Root / selector と context を照合しているが、対応する個別 Edge の Producer 世代を直接同値とまではしていない。追加は **既存の post-build 契約内**。sample-api→synthetic-app、data-workloads→dbt。operation に対応する source_ref、target_ref、その他 image_ref を選び、application_repository の結果 + @ + `sha256:[0-9a-f]{64}` と一致。doc.kind=application-artifact-observation-v1。checked_at ≤ now < valid_until、既存鮮度 30 分。Repository 記録の 6 Key は root/source_commit/source_tree/state_identity/output_selector/snapshot_raw_sha256。下記の直接世代照合を追加し、return は既存 repository_generation_sha256=digest(generation) のまま。

| Lane | 対応 Edge / Root / selector | 比較条件 |
|---|---|---|
| amazon_ecr | E056 / registry / artifact_reference_candidate.application_repositories.&lt;purpose&gt; | E056 の selector 自体は locked_repositories。比較するのは Producer 世代。Application snapshot.repository_url が当該 repository、E135 混在不可 |
| jfrog_artifactory | E135 / artifactory / artifactory_repositories_candidate.candidate.local | E056 Mirror は別に READY を維持。E135 comparisons の artifactory_host,purpose,repository,image_ref を完全一致、snapshot.local は選択 Application local Key |

オフライン Bundle/Edge の同一 Scope、Root・Commit・Tree・State（root,backend_kind=LOCAL,state_key,lineage,serial,scope,backend_identity）を一致。別 Selector の snapshot_raw_sha256 を同値強制しない。manifest_document の repository, image_ref, manifest_digest, media_type, manifest_raw_sha256 全一致、raw SHA-256 と OCI Digest の対応、schemaVersion は int 2。OCI/Docker image は config と各 layer、index/list は manifests の非空 descriptor 集合、size は int ≥0、digest と mediaType は厳格。provenance の build_commit/tree、入力にあれば build_source_commit、artifact_digest、issuer と固定 Workflow identity、署名時刻・Verification Receipt・Owner・既存 Attestation を保持。F04 の security_observation_sha256 の canonical と raw、selection/profile/bundle、同一 consumer への結合を維持。署名存在を検証成功としない。

**RC02-S03**（F05 L33,49–135,138–200、F04 L954–1020、R2 L4974–4992）。現行 _requests は別 Scope/Ref、同一 Project・Registry、DEV→STG→PROD の一段ずつ、各側の operation/security/artifact Approval と Evidence 分離を実施済み。inspect_promotion は status と false だけを見ており、失敗で片側の blocker を落とす。変更点は一度生成した Request 2 件について独立に inspect し、両結果の厳密な照合と安全な集合伝播を行うこと。

| 各側の必須条件 | 値（R2 L4979–86） |
| --- | --- |
| status | SELECTION_BOUND_OFFLINE |
| activation_permitted | 厳密な`False` |
| comparison_kind | selection-operation-offline-v4 |
| operation | 当該側の`promotion-source`または`promotion-target` |
| app、purpose | 当該Requestと一致 |
| dependency_status | BUNDLE_BOUND_OFFLINE |
| dependency_bundle_sha256 | 64桁小文字Hex |
| blockers | 既存Comparator由来の非空String List |

F04 L989–92 の edges、profile_binding_sha256、profile_sha256、selection_payload_sha256、consumer_commit/tree も当該側に一致。入力矛盾・例外・欠落・旧版・未知結果なら **BLOCKED, activation_permitted=false**。_requests 自体の失敗なら両側を生成したと偽らない。一方の比較不能時も他方の正当に得た blocker を保持。取得済み正規コードの重複なし昇順和集合（M2A_PENDING、Q3_ACTIVATION_PENDING、B10_OPERATION_AUTHORIZATION_PENDING、B11_REGISTRY_AUTH_PENDING 等を含む）を返し、例外本文・任意文字列・Command・原本を返さない。両側適合時のみ source と target および blockers 付き SELECTION_BOUND_OFFLINE。F04 L807/1010 の DEV 制約により現行比較で実際の上位環境を成功としない。execute の require_trusted_selection と拒否を維持し、既存の両側 Vulnerability 判定は重複実装しない。

### 10.8 ACG-07 — RC02-S04 / N01（PC03, CF-04）

F01 L178–83,233,4504–20,4594–4630、F04 L354–55,635–664,742,806–857,904,1007、F11 L133,169–78,188–200,225–27、F15 L59–79、F16、R2 L5022–5066。**同じ raw 経路**は obs.dependency_bundle.observation.roots.platform-addons.envelopes[eid]。F04 _operation_bundle の request.observation を _proof で再利用し、_bootstrap_security の内部引渡しに限定する。別入力や再構成 JSON を追加しない。current の各必須 Edge は BUNDLE_BOUND_OFFLINE、activation_permitted=false、READY_OFFLINE、厳格な raw bytes ≤4,000,000、SHA-256=edges[eid].envelope_raw_sha256、payload の digest=payload_sha256、同一 scope、Producer の source_commit/tree/state_identity、選択・Profile、予約参照を照合。Root ごとの State 同一性であり異なる Root 同士の同値ではない。

| ID | Producer → Consumer | 局所受入条件 |
|---|---|---|
| E055 | platform:base → platform-addons:prerequisites | cluster_name=P-eks、cluster_arn と provider の完全一致。P は project-dev |
| E056 | registry:base → platform-addons:prerequisites | Locked Mirror の payload digest と locked_mirror_document。Application Repository URL ではない |
| E057 | platform-addons:prerequisites → platform-addons:protected-bootstrap | E055 と同じ cluster_arn。bootstrap-input の自身の Producer 世代 |
| E058 | platform-addons:protected-bootstrap → platform-addons:argo-ready | admission_policies, bindings, rbac_sha256, evidence_refs の選択済み非空集合。実効権限は別 |
| E059 | platform-addons:protected-bootstrap → platform-addons:workloads | 選択時 state=READY |
| E060 | platform-addons:argo-ready → platform-addons:workloads | managed_argo 選択時 capability_arn=同じ scope の capability/ClusterName/CapabilityType/CapabilityName/UUID。cluster_arn とは別。namespace と重複なし projects、選択済み workloads 対応 |

**RC02-S04**。F04 現行では cluster ARN/issuer の prefix と E057 status・E056 digest に留まる。flux-tenancy、app と purpose は None、gitops=flux_cd、E102、Kustomize guard を保持。Scope は aws/ca-central-1/非ゼロ 12 桁 Account/DEV。cluster_identity_document.cluster_arn = E055 = E057 = `arn:aws:eks:ca-central-1:<account>:cluster/<project>-dev-eks`。E055 oidc_provider_arn は同一 Account の `arn:aws:iam::<account>:oidc-provider/oidc.eks.ca-central-1.amazonaws.com/id/[A-Za-z0-9]+` 全体に一致。固定 prefix を除いた host/path の HTTPS URL と issuer を完全比較。UID、api_endpoint_identity_sha256、owner_review_sha256 の実値は独立供給。parameters/contract/inventory/boundary の既存 Digest、各 1–1024 件の Namespace/RBAC/Policy/Protected Bootstrap、gvk/namespace/name の一意性、owner/uid/spec_sha256 と所有台帳を保持。E135・Pull Credential を混ぜず selection-bootstrap-security-offline-v1 を維持。F15 render は evidence_documents を既に渡すため **編集除外**。非活性 Guard はそのまま。

**RC02-N01**。F11 render は現在 server と repository の双方を HTTPS 判定する。current managed Argo のみ server、operation_inputs.cluster_url、observed_inputs.cluster_url を上記 EKS ARN に厳密一致させる。F04 の二つの _validate_inputs 呼出と _operation_bundle の E055/E057/058/059/060、F11 の双方の出力を同じ Commit に含める。Application.destination.server と AppProject.destinations[].server は同一 ARN。metadata.namespace と sourceNamespaces は承認済み argo_namespace（既存 argocd）、destination.namespace は許可済み専用 workload_namespace。allowed_workload_namespaces の null、余剰宛先・alias・destination.name・wildcard を拒否。repository_url と sourceRepos/repoURL だけは既存 HTTPS、userinfo/query/fragment/相対パス・wildcard 不可。Revision・Source Path、Release Lock、Manual Sync、Trivy、Kustomize、Bootstrap 分離を維持。inputs_sha256 は現行入力に対応し旧承認を流用しない。

historical v2/v3 は認められた旧 _profile_refs 形状だけ、current Security/Artifact 入力なし、evidence_documents is None の OFFLINE 比較だけで従来の HTTPS を保持。current 判定失敗から遡行しない。F16 は server の変換元ではなく読み取りのみ。実登録・RBAC は保留。

### 10.9 ACG-08 — RC03-S01 / S04 / S05（PC04, CF-05）

**文書の共有型**（F01 L3462–3513）。既存の body Key を以下に転記する。既存 schema の外に追加項目を仮定しない。表は完成 Source ではなく比較対象項目の一覧。

| kind | 既存の閉じた body 項目 |
| --- | --- |
| kms-key-v1 | key_arn alias_name key_manager key_state key_spec key_usage enabled rotation_enabled |
| kms-policy-v1 | key_arn base_policy expected_policy actual_policy statement_digests |
| sns-topic-v1 | topic_arn kms_key_arn policy subscriptions publishers |
| sqs-queue-v1 | queue_arn queue_url kms_key_arn sqs_managed_sse_enabled visibility_timeout_seconds message_retention_seconds receive_wait_time_seconds redrive_policy redrive_allow_policy policy |
| event-bus-v1 | event_bus_arn kms_key_arn policy archive_arns rule_arns |
| event-archive-v1 | archive_arn source_bus_arn kms_key_arn retention_days event_pattern state |
| dynamodb-table-v1 | table_arn table_name key_schema billing_mode sse_type kms_key_arn sse_status pitr_enabled pitr_days deletion_protection_enabled ttl_enabled ttl_attribute |
| logs-group-v1 | log_group_arn kms_key_arn retention_in_days log_group_class deletion_protection_enabled |
| sfn-workflow-v1 | state_machine_arn role_arn definition_sha256 encryption_type kms_key_arn kms_data_key_reuse_period_seconds state_machine_type status |
| iam-effective-v1 | role_arn role_id trust inline_policies attached_policies boundary_arn boundary_version boundary_document effective_allowance_receipts |
| kms-grants-v1 | key_arn grants |
| helix-network-identity-v1 | vpc_id subnet_ids security_group_ids security_group_rules route_paths_by_private_subnet |
| helix-function-v1 | function_arn execution_role_arn log_group_arn vpc_id subnet_ids security_group_ids runtime architecture timeout artifact_bucket artifact_key artifact_version artifact_sha256 environment_config_sha256 |
| helix-mapping-v1 | uuid event_source_arn function_arn state batch_size maximum_batching_window_in_seconds function_response_types maximum_concurrency |
| helix-secret-metadata-v1 | secret_arn key_arn owner_identity_sha256 current_version_id version_stages credential_purpose tenant_identity_sha256 permission_receipt_sha256 |
| helix-rule-v1 | rule_arn event_bus_arn state event_pattern targets |
| helix-transport-inventory-v1 | bus_rule_arns rule_targets_by_arn queue_consumers_by_arn sns_subscriptions_by_topic_arn redrive_sources_by_queue_arn pipe_sources_by_arn archive_replay_authorized |

info は int 1 の schema_version、scope,edge_id,selection_payload_sha256,profile_binding_sha256,consumer_commit,consumer_tree,documents。E033/E035 のみ producer_generation_sha256,consumer_state_identity,source_inventory_sha256,bindings。documents は 1–128 件の map、各参照は kind/raw_sha256/evidence_ref/document。document は schema_version=1,scope,owner_root,source_commit,source_tree,state_identity,observed_at,valid_until,kind,body。生成元と Inventory の Commit/Tree、context の state、observed_at ≤ now < valid_until、同じ evidence_ref の二重使用禁止。**L3504 の raw_sha256 は実際には digest(doc) と catalog の一致を検査する。独立した wire bytes の取得証明ではない。** 名前を変えたり他の raw/canonical 契約へ読み替えたりしない。

**RC03-S01**（F01 L1498–1590,3032–40,3541–3700,3980–84,4045–60；F10/F20 参照、R2 L3397–3422）。_source_keys の logs/data/ops/security/backup/eks-secrets、各 Key ARN は異なる同 scope の実鍵、alias/<project>-dev-kms-&lt;domain&gt;。既存 inventory の閉集合は schema_version=1,scope,selection_payload_sha256,consumer_commit,consumer_tree,notification_routes,roots。roots は選択 Root と observability/ops-automation の交差。row は root_id,source_commit,source_tree,configuration_projection,configuration_projection_sha256,resource_purposes,producer_state_identity。真正な projection と Evidence の hash、LOCAL state を確認し、次の該当分を昇順で一度だけ要求する。

| Root | 選択根拠 | Purpose と Domain |
|---|---|---|
| observability | SNS 選択 | obs.alarm-topic → ops |
| observability | 選択済み Helix adapter | obs.helix.events / processing-dlq / lifecycle → ops、obs.helix.function-logs → logs |
| ops-automation | events | ops.event-bus / event-archive / transport-dlq / notification-topic → ops |
| ops-automation | tables / readback_workflow 選択時 | ops.table.{findings,operations,analysis,idempotency} / ops.readback-workflow → ops |

他 4 Domain に通知目的を新設しない。非選択の既存消費者まで不要とみなさない。consumer 対応は E033=observability、E035=ops-automation。既存 customer_managed、kms 選択が必要。個々の Binding は resource_arn, key_domain, key_arn, resource_document, policy_document, key_metadata_document, permission_document, grants_document。各必須、他用途へ転用不可。source_inventory_sha256=digest(row)、consumer state 同一、producer_generation_sha256 は source_commit/tree,state_identity,payload_sha256 の投影。実鍵の CUSTOMER/Enabled/SYMMETRIC_DEFAULT/ENCRYPT_DECRYPT、enabled と rotation_enabled が厳密 true。

既存 Domain 集約を一度だけ使う。承認済み Base・既存 Storage/Service・追加分の既定順、Bus/Archive/Describe の既存 3 Sid、選択済み Alarm の 1 Sid、logs の B11BNotificationFunctionLogs を Domain ごとに必要な分だけ比較する。共通定義は完全一致の場合だけ 1 件。Base と Sid 衝突、重複・条件差・余分な Allow・未選択 Consumer、32,768 bytes 超、追加分の statement_digests が昇順一意でない場合は拒否。expected_policy と actual_policy の全構造一致。E033/E035 共通 (kind,key_arn) 比較は既存 body に加え owner、scope、commit/tree/state、観測世代の一致まで。使用済み Map と全入力の完全一致、同一証跡の不正流用拒否。permission_document の truthy だけでは有効権限ではない。RoleId・Trust・Boundary/所有者・Managed/Inline・Deny・Session/組織/Endpoint・Grant 完全集合を正式入力なしで判定しない。

**源流の停止**：_source_leaf L3983–84 は _notification_keys の false で **notification-effective-key-authority-required** を返し、後段 _source_consistency に到達しない場合がある。手元の証拠だけで完結する局所比較はこの拒否の前で行い、共同証拠が必要な整合は元の段階に残す。比較不能なら unavailable を残し、後段へ到達させるための許可を足さない。RC03-S02/S06/S07 の分類・Context・観測生成とは独立。

**RC03-S04**（F01 L1554–60,3796–3865,4070–4099、F08 L21–105、F21 L101–112、F24 L348–407、R2 L3218–3250,3437–51）。A=Account、Rgn=ca-central-1、P=project-dev。次は同一世代で比較する実 ARN の期待式であり観測の代用ではない。

- F=`arn:aws:events:Rgn:A:rule/P-rule-helix-forward`
- D=`arn:aws:events:Rgn:A:rule/P-eventbus-ops/P-rule-helix-dispatch`
- B=`arn:aws:events:Rgn:A:event-bus/P-eventbus-ops`
- Q=`arn:aws:sqs:Rgn:A:P-sqs-helix`
- PD=`arn:aws:sqs:Rgn:A:P-sqs-helix-dlq`
- TD=`arn:aws:sqs:Rgn:A:P-eventbus-ops-dlq`

| 項目 | Forward | Dispatch |
| --- | --- | --- |
| Rule ARN | F | D |
| EventBus | default | B |
| State | DISABLED | DISABLED |
| Target Map Key／id | helix-bus | helix-queue |
| Target ARN | B | Q |
| Role | E036の`ops_helix_bus_forward` | null |
| Rule Target DLQ | TD | TD |
| Retry | maximum_event_age_in_seconds=86400、maximum_retry_attempts=185 | 同左 |
| Input系 | input、input_path、input_transformer全null | 同左 |

Rule Map の唯一の Key と target.id も同値。両 Rule の source=aws.cloudwatch、detail-type=CloudWatch Alarm State Change、account/region は当該 singleton、resources=E067 Composite singleton、state.value は ALARM,OK,INSUFFICIENT_DATA の既存順。Forward Role は同じ A の P-role-ops-helix-bus-forward で E036 と一致、Trust の SourceAccount/F、PutEvents 先 B と一致。Dispatch は Role 欠落でなく明示 null。source_event_rule_arns は要素数だけでなく [D]、source_topic_arns=[]。実 Rule ARN、Target Map、role、すべての入力変換 null、Retry と Transport DLQ を一致。既存後段の照合を複製しない。

| Queue | 必須差分と保持条件 |
|---|---|
| Q | 185/345600/20 秒（visibility/retention/wait）、deadLetterTargetArn=PD, maxReceiveCount は int 5。events.amazonaws.com による SendMessage は D のみ、SNS Ingress なし |
| PD | retention=1209600、redrivePermission=byQueue、sourceQueueArns=[Q] のみ、EventBridge Allow なし |
| TD | F,D の transport 専用、SendMessage の許可もその二つだけ。PD と交換不可。未定義の実属性は承認済み Baseline 以外で埋めない |

三者相異、正しい ARN/URL、ops CMK、観測 managed は明示 bool false。F08 Q/PD は DenyInsecureTransport の SecureTransport 条件、F21 TD は PrincipalIsAWSService も含む既存条件。Policy の Sid・順序・対象全体、redrive の両向きと世代を比較し部分一致禁止。E138 の B・Archive・TD・Fault、E139 の Q/PD・Table/Logs/Function・IAM/Secrets・UUID と disabled Mapping（10,5,ReportBatchItemFailures,2）・Rule、全 transport inventory の consumer、Subscription、Redrive、Pipe と archive_replay_authorized=false を照合。E138 単体の E035、E138/139 同一 inventory、E139/140 同一 Function、E033/035 と同じ対応文書・鍵・所有世代。未知の default 観測は成功させない。Role/Rule/件数や Queue 設定自体は変更しない。

**RC03-S05**（F08 L16,30–49 ← F22、F09 L41 以降 ← F23、W05）。独立した二つの Producer で local.queue_sse の CMK 選択枝のみ。前者は events と処理 DLQ、後者は scheduler commands とその DLQ。Writer は各 Module ごとに別確認。Terraform true/false と null、API 未返却を混同しない。

| ケース | Terraform sqs_managed_sse_enabled / kms_master_key_id | AWS 独立観測 |
|---|---|---|
| 有効な queue_kms_key_arn 選択 | 現 false → **null**（引数を未指定扱い） / その ARN | 実 CMK が同一、managed は明示 false。欠落・null・文字列は拒否 |
| 正式に非 CMK 選択 | true / null を維持 | 既存 managed=true 契約。鍵なしと無観測を混同しない |
| 未選択・入力不完全 | Resource 生成や非 CMK fallback を追加しない | 証拠なし、不成立 |

既に修正済みの Q3、他の Queue、Key Policy、Scope、State、Schedule、Timeout は変えない。観測比較は既存対象だけで、scheduler へ新しい Evidence 型を足さない。

### 10.10 ACG-09A — RC03-S03（PC04/05, CF-05）

**対象は比較と拒否だけ。** F01 L1498–1590,1692,3552–3700,3748–85,3983–84,4045–99、C15 L417–496、F08 L305–356、F21 L108–112、F19、S3 L675–704,789–816,853,991。既存 inventory は schema_version=1、scope/selection_payload_sha256/profile_binding_sha256/consumer 世代、選択別 Root projection、通知の既存 E100/E101 アンカーを使用する。通知ルートは昇順一意で既存の sns/eventbridge のみ。S は sns が選択されていること、E は ops.events があり ops.notification-topic が生成対象であること、H は bmc_helix 選択と当該 adapter・dispatch の拘束がともに成立すること。E と eventbridge の文字列を同義に扱わない。H かつ非 E は拒否。

| Publisher 群 | S/E/H | Primary | Fault | ops Key の Alarm 用追加比較 |
|---|---|---|---|---|
| なし | 0/0/0, 0/1/0 | Topic なし | E のときのみ Topic あり、Publisher=[]、Deny のみ | 0 件、Alarm Sid なし |
| Primary のみ | 1/0/0, 1/1/0 | 一意の Composite | E のときのみ存在、空 Publisher | 1 ARN |
| Helix 障害のみ | 0/1/1 | Topic なし | 障害 4 件 | 4 ARN |
| 両方 | 1/1/1 | 一意の Composite | 別 Topic に障害 4 件 | 5 ARN、一意かつ昇順、Sid は 1 個 |

全行で欠落、余剰、重複、別 Topic/Role/世代、異なる Owner、未選択の Resource、非選択の Allow、Scope 違い、Subscriber への逆流、Metric Child/Suppressor/未知 Alarm の追加を拒否。ゼロ Publisher と Topic 自体の不存在は異なる。上表は Publisher 条件だけで、他 Edge の必須条件を解除しない。

1. E065 は既存 payload の notification_routes/log_group_arns/alarm_topic_arn と details の topic_key_arn/configuration_sha256 を完全照合。選択 E136/E137 の実ログ和集合は非空、一意、昇順。S のときだけ observability の専用 Topic・ops Key がともに必要。非 S のときは両方 **明示 null**。name は P- に続き英数・_・- の 1–220、Topic 名全体 ≤80、P-eventbus-ops と別。SNS ARN は同一 Scope・名前の実 ARN。ops.notification-topic は P-eventbus-ops 固定。
2. E067 は G07 の 1 ID、configuration_sha256、signal_id、notification_routes、metric_alarm、composite_alarm、suppressor_alarm、expected_sns_topic_arn を比較。N=設計 name は上記 P- 接頭・既存制約、N-composite の **ARN 全体 ≤255**。namespace/metric_name および dimensions の Key/Value は既存の先頭可視文字と以降の空白可 ASCII で各 1–255、dimensions は map ≤30。threshold は Terraform number のうち現行 Binder に合う厳密 int（bool/浮動小数・文字列不可）。threshold の業務値は作らない。実 Metric ARN、Sum、Period 60、EvaluationPeriods 3、GreaterThanThreshold、missing、実 Composite の ALARM(実 Metric ARN)、両方 actions_enabled=false。SNS 選択時だけ alarm_actions/ok_actions は E065 Topic 1 件、その他は []、insufficient_data_actions=[]。Suppressor は同一 Account/Region の別 Alarm、既存 name 制約 1–255、owner_receipt_sha256 が有効、wait/extension 各 60。S3 F09 の Provider v6.72.0 は該当属性が最大 1 要素の list、E067 は ARN 文字列と整数 2 項。正式に同一要素から独立に正規化できない場合は拒否。v1 へ新 Field を足さない。実際の payload は signal_ids と composite_alarm_arns 各 singleton。
3. H の障害 ARN は同一 Scope の P-alarm-helix-{dlq,backlog,errors,permanent}。先の 4 群を超えて独自の Alarm を足さない。

| Key | Metric | 統計 | 閾値 | Dimension |
|---|---|---|---:|---|
| dlq | AWS/SQS `ApproximateNumberOfMessagesVisible` | Maximum | 0 | DLQ QueueName |
| backlog | AWS/SQS `ApproximateAgeOfOldestMessage` | Maximum | 900 | Events QueueName |
| errors | AWS/Lambda `Errors` | Sum | 0 | Forwarder FunctionName |
| permanent | `P/event-integration/helix`の`PermanentFailure` | Sum | 0 | 空 |

   各 300 秒/1 回、GreaterThanThreshold、notBreaching、ALARM/OK とも Fault Topic。F08 は Primary と違い actions_enabled の明示 false がない。これは現在生成済み・稼働中を意味しない。
4. sns-topic-v1 の ARN/KMS ARN/policy/subscriptions/publishers を分離。現在 F01 は Publisher と ARN 等を比較するが Policy 本体全体は不足。C15 primary は Version 2012-10-17、Sid なしの Allow（cloudwatch.amazonaws.com、sns:Publish、当該 Topic、ArnEquals aws:SourceArn は実 Composite **単一文字列**、StringEquals aws:SourceAccount は同じ Account）、次いで Sid なしの Deny（Principal=*、sns:*、同 Topic、Bool で aws:SecureTransport と aws:PrincipalIsAWSService がともに文字列 false）。F21 Fault は H の場合だけ Allow Sid HelixDispatchOnly、SourceArn は **dlq, backlog, errors, permanent の既存順** の配列。常に Deny Sid DenyInsecureTransport。Policy 全体の比較順と Publisher/Sid 比較用の昇順は別。Fault の subscriptions は厳密 []、transport でも []。Primary は正式な許容先と独立した完全 Subscription 一覧を確定できないので、空と推定せず、余剰・不明は受理しない。Topic API だけで全 Publisher 集合を推測しない。
5. 共通 KMS 比較は §10.9 のみで、既存 B11BNotificationAlarmTopicCrypto の Sid・Principal・Action・Condition・全 ARN を既存定義と照合する。承認済み Base、Grant、実受諾の代替ではない。**F10/F20 は無変更**。既存 unavailable と notification-effective-key-authority-required を維持する。X31/X32/X34 の独立契約なしで authenticated Intent、Primary Policy 生成、実アクセスを認めない。

### 10.11 ACG-10 — Helix（PC05, CF-05/06/07）

**RC04-S01**（F07 L237–262,316,449–472,580–598；R2 L2550–66）。現 _check_bmc_response には statusCode の文字列化、position の緩い同値、未知属性を含む成功可能性がある。Generic 側にも L316 の呼出があるため、**Helix v2 CREATE の経路だけ** に限定し他の呼出の意味を変えない。HTTP は int 200、最大 65,536 bytes、単一厳格 JSON object、最上位は responseTimeStamp=正の int、statusCode=文字列「200」、statusMsg=文字列「OK」、results=長さ 1 の list の 4 項。唯一の要素は position=int 1、id=既存 _event_id の 1–256 文字（点だけの . と .. を除く）、status=文字列 SUCCESS の 3 項。部分 207、混在、型違い、余分・重複、未知成功は不成立。結果は accepted ID のみで、Claim 再読→OPEN_ACCEPTED の条件更新→独立再読必須。PATCH は別契約（L590–94 の responseTimeStamp,statusCode,statusMsg,successfullEventIds=[当該 ID]）のまま。送信後不明は Claim を戻さない。

**RC04-S02**（F07 L475–94,578,587,601–606；R2 L2575–2596）。同 Origin・別 Reader の LOGIN→SEARCH、既存 size=2、source_identifier.keyword と generation、sort/script_fields を保つ。検索隠蔽のための追加フィルタ不可。HTTP int 200、原文 ≤262,144 bytes。root status、responses の唯一の row.status は両方 strict int 200、timed_out is false。error、部分成功・省略・切捨て、unknown status は拒否。_shards は total=successful>0、failed=0、skipped は存在時 int 0..successful、矛盾する failures なし。hits.total.relation=eq、value は非負 int、hits.hits は list、結果一致は両方 1 のときのみ。_source の source_identifier、_tenant_id、_identifier、class=EVENT、期待 OPEN/CLOSED を同一 Generation、Reader Tenant、承認 ID に一致させる。欠落、0 件、多数、別 ID、timeout は照合成功にも再送理由にもならない。返却は既存 _hash([generation,ident,tenant_id,status])。Reader の全件可視性、応答版が未確定なら正常系拡張なし。

**RC04-S03**（F07 L371–94,436–47,449–483；F01 L3847–55,5456–65,5497–5501；R2 L2601–11）。現行は AWSCURRENT だけを入力にして後で VersionId を比較。Reader と Writer は同 Tenant・異なる主体・別 ARN・別目的、既存バージョン契約 v2.0/v1.0。独立 Authority の reader_version / writer_version を既存 E139 metadata と同世代に固定、VersionId は非空 str 32–64、GetSecretValue の正しい ARN、同一 VersionId と AWSCURRENT を同時要求。応答も ARN/VersionId 完全一致、VersionStages は 1–20 件の一意な str（各 1–256、AWSCURRENT は 1 回）と照合、SecretBinary 不可。既存読み取り用の閉じた二項目と Mutation 用の異なる形式を混ぜない。LOGIN の tenant_id,user_id,principal_id の全てが指定 Reader と一致。同一 Origin でのみ既存 SEARCH に使用。Permission Receipt、Tenant、Version、Rotation/失効を取得前と HTTP 前の require_current に拘束。正規 Authority 不足、別 Version・別用途なら拒否。秘密の記録、別 Stage への取替え禁止。

**RC04-S04**（F07 L497–606；R2 L2617–2648）。既存 PK=dedupe_key、SK=status 固定 lifecycle-v1、ConsistentRead=True。閉じた属性は以下のみ。nullable は明示 NULL。Table の ttl_attribute 設定とは別に、この行へ expires_at を追加しない。

```text
dedupe_key,status,revision,generation,generation_sha256,last_event_id,last_transition_state,last_transition_utc,open_transition_utc,disposition,claim_id,accepted_event_id,reconciled_event_id,reconciliation_sha256
```

revision, generation は整数または既存の整数 Decimal で 1..MAX（MAX=2^63−1）。読み込み直後に incident と open_transition_utc から generation_sha256 を再計算して既存行と照合。Proof が必要な行は reconciled_event_id=accepted_event_id、既存 _hash([generation_sha256,accepted_event_id,tenant_id,expected_status]) と完全一致。正しい hash 文字数だけでは不可。これを同じ時刻の ACK 判定より前に置く。

| 出発・状態 | 必要な余剰 revision | 既存 Proof と遷移条件 |
|---|---:|---|
| 行なし初回 ALARM、CLOSED から再 OPEN、OPEN_RECONCILED→OK | 3 | 初回は旧値 0、再 OPEN は generation も増加可能。新規前 old_revision ≤ MAX−3。CLOSE は事前の独立 OPEN 照合より前に確認 |
| OPEN_CLAIMED / CLOSE_CLAIMED | 送信直前 2 | OPEN は accepted ID も Proof も NULL、CLOSE は既存 OPEN Proof 必須。Claim 後 revision ≤ MAX−2。既存の不明 Claim は自動前進しない |
| OPEN_ACCEPTED / CLOSE_ACCEPTED | 1 | 前者の Proof は NULL、後者は既存 OPEN Proof。ACCEPTED 後 ≤ MAX−1。同じ ID・同じ遷移の読取調停だけ |
| OPEN_RECONCILED / CLOSED | 同一遷移 ACK は 0、watermark 更新 1 | 期待状態はそれぞれ OPEN/CLOSED。新たな terminal には今回の独立 Reader による単一一致が必要 |

既存 Claim、ACCEPTED、terminal の全項目 Conditional Put と直後の Strong Read の全行一致を維持。新規行は両 Key 不存在、旧行は revision,generation,generation_sha256,disposition,claim_id,last_transition_state,last_transition_utc を比較。遷移前後の prior/previous と Watermark を結合。行なし OK/INSUFFICIENT_DATA、逆行、同時刻別状態、CAS 不明、overflow は拒否。OPEN_RECONCILED→INSUFFICIENT_DATA→ALARM および CLOSED→INSUFFICIENT_DATA→OK は同 Generation の Watermark のみ。初回・再 OPEN は実 predecessor の不存在確認後だけ。Claim 移譲・TTL 解放・無断修復・Mutation 再送なし。

**RC04-S05**（F01 L5393–5514、F07 L371–94,548–578、R2 L2661–2672）。_helix_route_binding は本固定 F01 内で定義を確認したが、正式な実行 Caller の接続は証明されない。Profile/Binding 比較を通した **helix-route-security-offline-v1**、schema_version=int 1、同じ context の E033/034/035/036/065/066/067/138/139/140 と E136/137 の選択済み非空和、各 READY_OFFLINE の source_commit/source_tree/state_identity/payload_sha256/input_sha256/prerequisite_bindings_sha256 を比較。route bytes の独立 raw、canonical、同一 scope/Consumer/selection/profile/bundle/notification_inventory、既存参照三項、予約済み参照の排他、全証跡の期限を維持。E033/035 の実 Policy 文書・E139 両 metadata・E140 network の既存同一性を再構成で代替しない。

baseline は scope,route_id,tenant_identity_sha256,alarm_arn,baseline_state,baseline_transition_utc,legacy_inventory_document,owned_incident_inventory_document,observed_at,valid_until,owner_review_ref。ownership は tenant_id,route_id,writer_principal_id,reader_principal_id,reader_user_id,writer_permission_document,reader_permission_document,visibility_document,exclusive_writer_document,observed_at,valid_until。route_id=helix、Alarm は E067 実 1 件、Baseline は OK/INSUFFICIENT_DATA、UTC ASCII 実在日時 6 桁小数秒 Z の再表現一致。既存秒精度の observed_at,valid_until と baseline_transition_utc ≤ observed_at ≤ now < valid_until、丸めなし。tenant_id,reader_user_id,reader_principal_id は `[A-Za-z0-9_.:@-]{1,128}`、Writer は非空白かつ Reader と別。Tenant の digest は Baseline と E139 の両 Credential で一致し、E140 単一 Origin、実 predecessor の状態と時刻、権限・独占・Visibility を照合。旧/現 inventory の該当 incidents=[] と truthy だけで不存在を証明しない。正式入力なしは未確認、成功上限は SECURITY_BOUND_OFFLINE・activation_permitted=false。

### 10.12 ACG-11 / 12 — RC04-N02、RC05-N01 / N02

**RC04-N02**（F07 L425–28,449–67,548–606,642–698、F08、R2 L2736–48）。既存 _budget は残 ms / 1000 − 4 ≥1 だが Claim と HTTP 付近だけで、未開始 Record や Secret 取得前の全境界を覆わない。Helix 専用 handler の各 Record 着手前、事前 Lookup、Claim、Secret 取得、各 HTTP の直前で残時間を新しく得る。非 Helix の経路は変更しない。

| 値 / 位置 | 必須挙動 |
|---|---|
| 非負の厳密 int、5,000ms 未満 | 新規処理開始不可。未着手分の Claim、Secret、HTTP を行わない |
| 5,000ms ちょうど | 最低条件成立（4 秒留保後 1 秒）。他の全 Guard と直前再確認は必要 |
| 5,000ms 超 | 同じ上限・再確認。処理完了を保証しない |
| 欠落、型違い、例外、負数 | 不足と同じ。bool、浮動小数、文字列、推定値は不可 |
| 未着手が残る | 当該および全未着手の有効な messageId を既存失敗リストへ一度ずつ入力順で加え batchItemFailures の itemIdentifier とする。成功済み再掲なし。正当な ID を表現できなければ Invocation 失敗 |
| 開始後、送信有無が不明、結果受理済み | 未開始と混ぜず当該 Record の既存失敗・永続化と読取専用調停を維持。時間不足で Claim を消さない。受理済み結果の保存を新規処理開始の一律拒否で消失させない |

Lambda 30 秒、Visibility 185 秒、Window 5 秒、Batch 10、既存並列度・partial failure を維持。追加の秒数や再試行可能性を推定しない。F07 L653 の normalize が L656 の Authority 取得に先行する現状で、時刻・alarmTags 等の許容を拡大しない。

**RC05-N01**（F01 L2611–2696,2797,3703–33、R2 L4089–4129）。_o23_network は既存の Firewall ARN/Policy、対象 AZ、Private CIDR と Endpoint の一致、Direct NAT 排他を維持し、Subnet ID → {subnet_id,cidr_block,availability_zone} の非空 map、未充足なら既存 None/拒否のまま。_o23_paths の現状は subset 検査の後 Key 等値を返す。両空の論理真を除外する。既存 E118/E140 Caller は既に private の空を抑止しており、Helper の弱さを即 Runtime 漏れと評価しない。

- 既存戻り型 bool を維持し、非空の paths と private を必須化。未知 Subnet は拒否、正当な一部しかない場合は incomplete（false）、全保護 Subnet の Key 完全一致のみ true。Workload 配置の一部と Route 母集団全体を混同しない。
- Path は private/firewall/nat 各 route_table_id、nat_subnet_id、nat_gateway_id、nat_ipv4_default_target（IGW）の既存 prefix と小文字 hex 8/17 桁を維持。AZ ごとに Private Table を 1 件に固定、別 AZ に再使用しない。Private/Firewall/NAT Public の Table 集合は互いに交差なし。全 Path の IGW は VPC 内で同一。既存 AZ 内の NAT、Subnet、Firewall/Public Table 同一、AZ 間の各一意性を維持。
- availability_zone は subnet 所属、private_ipv4_default_target と nat_return_target は同じ AZ の Endpoint、firewall_ipv4_default_target は同じ NAT、nat_return_cidr は各 private CIDR、ipv6_default_route=null、alternate_egress_targets=[]。既存 digest(path)=digest(expected)、domain_inventory_sha256、route_paths_sha256、Scope を維持。E118 _o23_input は projection/None、E140 _helix_egress は fields/拒否。E140 は Function と同じ VPC/Subnets/単一 SG、同じ Host のみ。A2-S の共有 Public Multi-AZ の正の認定は **v1 では保留**。

**RC05-N02**（F12 L149–166、F19 L2991–93,4663–65、F01 L2566–2608、R2 L4142–52）。F12 は現在 evidence_ref 末尾 {0,254}、F19 は {0,127}。**F12 PRODUCER_CONTRACT + F01 REJECTION_ONLY を同一変更**。F19 の上限を広げない。review.evidence_ref は ASCII 全文 `[A-Za-z0-9][A-Za-z0-9._/-]{0,127}`。Domain は先頭の . を最大一つ除いた本文 1–253、既存小文字 DNS label 1–63、末尾英字 2–63、末尾 . / wildcard / 空・別表記を拒否。suffix_approved は先頭 . の有無に厳密 bool 一致、Literal は明示 false。各 Route の既存対象 Selector、非空 domains、重複禁止。expected が PagerDuty でも Helix 選択時はその Route 1 件・Literal 1 件、非選択時は追加不要。PagerDuty は events.pagerduty.com だけ。新しい明示承認 Field は足さず既存の o23-domain-review-v1（scope,selection_payload_sha256,route_id,selection_id,domain,suffix_approved）、OFFLINE/VERIFIED、既存参照・期限と Digest、allowed_domains/reviewed_suffixes 完全一致を維持。_o23_domains は唯一の対象 Route ID または既存 None のまま。実 Route/Firewall を変更しない。

## 11. Source / Function / Resource / Caller Mapping

### 11.1 Exact File Register

下記は **Allowlist ではない**。F-ID を介して同一 Commit の Path / Base Blob SHA / Git Mode が §10 の各 ID に対応する。S6 L54–79 の permalink と旧参照行を再利用。追加読取行は §8–10 を優先。WS は共有作業単位（§13）、候補右の /数字 は ACG。参照記載は編集と同義でない。Writer は F18 の設計候補のみ。実効資格を意味しない。

- PROTECTED_EDIT_REQUIRES_APPROVAL：特に保護・専任条件を明記すべき対象。O-02、Exact Manifest、該当専任 Writer がなければ不可。
- REQUIRED_EDIT：その局所差分を採用する場合に当該 Path が必須。CONDITIONAL_EDIT：同時条件、外部契約や特定目的・保護判断を満たした限定部分だけ。いずれも **保護解除の意味なし**。全編集候補で対象別の保護範囲適合・権限・Writer 照合は未完了。既存保護がある場合は別承認、範囲不明も停止。
- READ_ONLY_REFERENCE・EXCLUDED：編集不可。前者は比較元、後者は保留候補にのみ属す。実効保護判定はこの二者にも付与しない。

| F-ID | Exact Path | Base Blob SHA | Mode | 既存参照行 | F18 設計 Writer | 分類 / 共有単位 | Candidate / ACG（参照含む） | 対象と禁止差分 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F01 | [`scripts/ci/draft_interface_binding.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/ci/draft_interface_binding.py#L1498-L1590) | `48786dbf77ed726cef88a743c07655ed88720d88` | 100644 | 1498–1590; 2566–2696; 3462–3999; 4477–4636; 5102–5495 | CI-INT / EXCLUSIVE / main / CANDIDATE | PROTECTED_EDIT_REQUIRES_APPROVAL・WS01 | RC02-S02/06、RC02-S04/07、RC03-S01/08、RC03-S04/08、RC04-S03/10、RC04-S05/10、RC05-N01/12、RC05-N02/12、RC03-S03/09A、R3-03-001/I02-A、RC06-S01〜06/13 接点 | _anchored / notification / _o23_* / _helix_route_binding。§8 登録の照合、既存証拠の局所比較のみ。F04 側で取得できる Envelope のために共通返却型変更不可。U10 新受理禁止 |
| F02 | [`scripts/local-workflow/handoff.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/local-workflow/handoff.py#L638-L858) | `37a959abf2c87f428c6984d93c39a9c4bb6a0d3a` | 100644 | 638–858; 862–1107; 1379–1540 | GUARD-01 / EXCLUSIVE_MAIN_ONLY / main / R3_OWNER_APPROVED_FOR_PLAN | PROTECTED_EDIT_REQUIRES_APPROVAL・WS02 | RC01-S01/01、RC01-S04/03、RC01-S03/04、RC01-S06/04、RC01-S09/04、RC01-N01/04, RC01-S02/02, RC06-S01〜06/13 接点 | TrustedVendorOperationHost の Origin・4参照・期限。_JournalHost 署名・共通 Handoff と消費位置は不変 |
| F03 | [`cicd/security-lake/configure_datadog_subscriber.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/cicd/security-lake/configure_datadog_subscriber.py#L83-L117) | `678a0c3c9d8436aa7e2fdd6caade688b09ad248a` | 100644 | 83–117; 192–271; 273–439 | Exact Writer 未確定 | CONDITIONAL_EDIT・WS03 | RC01-S03/04、RC01-S06/04、RC01-S07/04、RC01-S08/04、RC01-S09/04、RC01-N01/04 | validate, compare_subscriber, read_key, create_notification, _compare_notification_route の拒否のみ。成功経路を追加しない |
| F04 | [`cicd/promotion/selection_contract.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/cicd/promotion/selection_contract.py#L296-L387) | `1a1a8a9204a18bfd679e033daf893b87057776cb` | 100644 | 296–387; 453–752; 806–1019 | Exact Writer 未確定 | CONDITIONAL_EDIT・WS04 | RC02-S02/06、RC02-S03/06、RC02-S04/07、RC02-N01/07 | _proof, _artifact_security, _bootstrap_security, _operation_bundle, _validate_inputs。世代と current ARN を束縛。旧受入・実行 Guard は不変 |
| F05 | [`cicd/promotion/promote.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/cicd/promotion/promote.py#L138-L208) | `ce4a3f332ee75d386ebb3bbdc58267180e8f0bbc` | 100644 | 138–208 | Exact Writer 未確定 | REQUIRED_EDIT・WS04 | RC02-S03/06 | inspect_promotion の v4・blocker 集合。plan と execute を変更しない |
| F06 | [`cicd/github-actions/scripts/oidc.sh`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/cicd/github-actions/scripts/oidc.sh#L59-L80) | `79997c10cd2245ac96a3cfc088842e19690bf398` | 100644 | 59–80; 113–118 | Exact Writer 未確定 | CONDITIONAL_EDIT・WS04 | RC02-S01/05 | jfrog_login 応答厳格化。現 CLI に mapping を認めない。認証 Workflow を広げない |
| F07 | [`ops/lambdas/event_forwarder/forwarder.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/ops/lambdas/event_forwarder/forwarder.py#L366-L449) | `74e3a6cd2c6553764a482395d69ca99fb379dfcd` | 100644 | 366–449; 449–609; 642–699 | PR-O / O4 / EXCLUSIVE / integration / REV6_CANDIDATE | CONDITIONAL_EDIT・WS06 | RC04-S01/10、RC04-S02/10、RC04-S03/10、RC04-S04/10、RC04-S05/10、RC04-N02/11、RC04-S06,N01/11 | Helix のみ response, _helix_readback, _get_vendor_secret, _helix_transition, _reconcile, _budget, handler。Generic・日時拡張禁止 |
| F08 | [`infra/modules/event_integration_adapter/main.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/event_integration_adapter/main.tf#L16-L119) | `4704e7cec8c9a1617d44fe8fba67f743207c2510` | 100644 | 16–119; 119–148; 288–298 | Exact Writer 未確定 | REQUIRED_EDIT・WS06 | RC03-S04/08、RC03-S05/08、RC04-S04/10、RC04-N02/11、RC03-S03/09A 参照 | local.queue_sse の CMK 枝のみ。events, dlq, Policy, Alarm(L305–356), Lambda は参照。S04/09A/N02 で変更なし |
| F09 | [`infra/modules/instance_schedule_controller/main.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/instance_schedule_controller/main.tf#L41-L88) | `a37e0092d8b9ece21893a1a50d61b33b467254a4` | 100644 | 41–88; 237–254 | Exact Writer 未確定 | REQUIRED_EDIT・WS06 | RC03-S05/08 | local.queue_sse の CMK 枝のみ。commands/dlq、Schedule の Resource/時刻を変更しない |
| F10 | [`infra/modules/kms_key/main.tf.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/kms_key/main.tf.json#L51-L61) | `f8ce1d8074d9b01b55ba2c9ef54ea0e6283fd50f` | 100644 | 51–61; 77–168 | PR-S / S1 / EXCLUSIVE / integration / CANDIDATE | READ_ONLY_REFERENCE・WS07 | RC03-S01/08、RC03-S03/09A | kms_key の既存 Base/条件/Producer 順序を参照。新 Statement・Grant・Primary Intent 作成禁止 |
| F11 | [`scripts/platform-bootstrap/render_workloads.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/platform-bootstrap/render_workloads.py#L122-L236) | `e0eb77d2a49327e5fc1db996c05d9067c9aeb558` | 100644 | 122–236; 242–273 | PR-C / C3 / EXCLUSIVE / integration / CANDIDATE | CONDITIONAL_EDIT・WS05 | RC02-N01/07 | render / render_bootstrap の server 判定のみ。repository・Namespace・Bootstrap 管理・CLI 追加禁止 |
| F12 | [`infra/services/dev/ca-central-1/network-protection/network-firewall-rule-group.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/network-protection/network-firewall-rule-group.tf#L149-L166) | `8a81feec58f1ab33984d0f6a1a6348076d7d7718` | 100644 | 149–166 | PR-S / S7 / EXCLUSIVE / integration / CANDIDATE | REQUIRED_EDIT・WS08 | RC05-N02/12 | saas_egress_contract の review.evidence_ref 上限・既存 DNS 契約。F01 と同時。経路設定変更禁止 |
| F13 | [`cicd/sonarqube/configure_project.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/cicd/sonarqube/configure_project.py#L268-L349) | `29ac5f1303ec507f7a49f4ab2d17192f7aaa0b2d` | 100644 | 268–349 | Exact Writer 未確定 | EXCLUDED・WS09 | RC01-S02/02 | Sonar assignment の版・Visibility が未確定。Reader や新しい Gate 判定を追加しない |
| F14 | [`cicd/appdynamics/configure_controller.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/cicd/appdynamics/configure_controller.py#L183-L234) | `caefd51f082fc8d31aa7bb97ac27fe33d2e926ae` | 100644 | 183–234; 340–409 | Exact Writer 未確定 | CONDITIONAL_EDIT・WS09 | RC01-S01/01、RC01-S05/01 | Client.__init__ / equivalent / reconcile。専用 Host Origin と既知空の保全、未知版 PUT 禁止 |
| F15 | [`scripts/platform-bootstrap/render_flux_tenancy.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/platform-bootstrap/render_flux_tenancy.py#L59-L127) | `377148befee40a7b6cea93a37326bef036568c32` | 100644 | 59–127 | PR-C / C3 / EXCLUSIVE / integration / CANDIDATE | READ_ONLY_REFERENCE・WS05 | RC02-S04/07 | render の evidence_documents 受渡しを確認済み。Kustomize Guard 含め差分不要 |
| F16 | [`cicd/promotion/release_lock.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/cicd/promotion/release_lock.py#L419-L504) | `9baea56fb78e3694808d2df3b5172d620105a170` | 100644 | 419–504; 635–725 | Exact Writer 未確定 | READ_ONLY_REFERENCE・WS04 | RC02-N01/07 | Release Lock と入力境界を参照。server/障害伝播のために Lock 生成を書換えない |
| F17 | [`AGENTS.md`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/AGENTS.md) | `f5fda22fc8c78bddb453b86b1359dde360608e56` | 100644 | §Governance; L704–724 | GOV / EXCLUSIVE / main / CANDIDATE | READ_ONLY_REFERENCE・WS10 | 全26 / 全対象ACG | 全候補の Governance、保護・既存 Gate。自己承認変更禁止 |
| F18 | [`infra/catalog/ownership.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/ownership.json) | `6699e321f6fa61de519726fad7dc782f547cbba2` | 100644 | writer_authority / writer_catalog.rules | INT / EXCLUSIVE / integration / CANDIDATE | READ_ONLY_REFERENCE・WS10 | 全26 / 全対象ACG | writer_authority, writer_catalog.rules は候補のみ。全候補に適用、Ownership 変更禁止 |
| F19 | [`infra/catalog/interfaces/contracts.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/interfaces/contracts.json#L2952-L3015) | `5f38760998952b373f42203e9913be0371cf1a4e` | 100644 | 2952–3015; 4624–4686 | INT / EXCLUSIVE / integration / CANDIDATE | PROTECTED_EDIT_REQUIRES_APPROVAL・WS08 | RC05-N02/12、RC03-S03/09A、R3-03-001/I02-A | INT 管理 signal_contracts_v1 のみ追加候補。G07–08 以外の E067/E118/E140/Schema 変更禁止。Network では参照のみ |
| F20 | [`infra/services/dev/ca-central-1/kms/main.tf.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/kms/main.tf.json#L32-L38) | `cb6e17de619abe03761e944402b2dc8cd97122ff` | 100644 | 32–38; 65–70; 94–97 | PR-S / S1 / EXCLUSIVE / integration / CANDIDATE | READ_ONLY_REFERENCE・WS07 | RC03-S01/08、RC03-S03/09A | KMS Root の Intent 供給境界を参照。F19 だけで供給されたとみなさない。実 Policy 変更禁止 |
| F21 | [`infra/modules/eventing/main.tf.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/eventing/main.tf.json#L43-L128) | `fcf4538f758d0bb0d416ace176696792168bf37a` | 100644 | 43–128 | PR-O / O7 / EXCLUSIVE / integration / CANDIDATE | READ_ONLY_REFERENCE・WS07 | RC03-S04/08、RC03-S03/09A, RC03-S06,S07/08 | transport Queue, SNS Policy の期待値。実 Bus・Policy・Pipes STOPPED 変更禁止 |
| F22 | [`infra/services/dev/ca-central-1/observability/preimpl-event-integration.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/observability/preimpl-event-integration.tf#L8-L87) | `4a9241e6d8e2c590a5acc846951e0eea8f6d46aa` | 100644 | 8–87 | PR-O / O1 / EXCLUSIVE / integration / CANDIDATE | READ_ONLY_REFERENCE・WS06 | RC03-S05/08 | module.event_integration_adapter.queue_kms_key_arn L48/61。Root 入力を変更しない |
| F23 | [`infra/services/dev/ca-central-1/developer-access/instance-schedule.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/developer-access/instance-schedule.tf#L20-L74) | `448ecacde62dfd1c99540269e88897e39ff160e0` | 100644 | 20–74 | PR-O / LR-DEV / EXCLUSIVE / integration / CANDIDATE | READ_ONLY_REFERENCE・WS06 | RC03-S05/08 | module.instance_schedule.queue_kms_key_arn L64/74。Module への許可継承なし |
| F24 | [`infra/services/dev/ca-central-1/ops-automation/operations-boundary.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/ops-automation/operations-boundary.tf#L255-L407) | `77bf68ef084fea52bc4e811545128af2f8110164` | 100644 | 255–407 | PR-O / O4 / EXCLUSIVE / integration / CANDIDATE | READ_ONLY_REFERENCE・WS06 | RC03-S04/08 | helix_dispatch / aws_cloudwatch_event_rule, target の既存値。M2a、実 Role/Target は変更禁止 |
| F25 | [`infra/modules/dynamodb_table/main.tf.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/dynamodb_table/main.tf.json#L39-L90) | `00b2c56fe36e070edd71432e74c2bec5ea2485cd` | 100644 | 39–90 | PR-O / O3 / EXCLUSIVE / integration / CANDIDATE | EXCLUDED・WS07 | RC03-S02,S07/08 | 既存 Table の実 Grant 分類は未供給。Resource 変更も Grant 操作もしない |
| F26 | [`infra/modules/ops_automation/main.tf.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/ops_automation/main.tf.json#L32-L36) | `baa48f1bb532eadfde6871eb526238e544499555` | 100644 | 32–36; 53–68; 92–97 | PR-O / O4 / EXCLUSIVE / integration / CANDIDATE | EXCLUDED・WS07 | RC03-S07/08 | 既存 Workflow/SFN の設定は重複変更不要。追加観測は保留 |

| 分類 | 件数 |
| --- | --- |
| PROTECTED_EDIT_REQUIRES_APPROVAL | 3 |
| CONDITIONAL_EDIT | 6 |
| READ_ONLY_REFERENCE | 10 |
| EXCLUDED | 3 |
| REQUIRED_EDIT | 4 |
| 合計 | 26 |

追加編集 Path 0。C1–C26 は全て READ_ONLY_REFERENCE。表の「Exact Writer 未確定」は F18 の照合だけで担当を帰属できない場合を指す。最寄りの Root Writer やディレクトリ名を根拠に補わない。

### 11.2 Exact Function / Caller Register

S6 31 行中の 24 行を ID で取り込み、25–26 を補った。参照側の関数も含む。実際に編集可能な境界は §10〜11.1 の狭い側を採る。端点が未接続の行は仮の運用 Caller を認定しない。

| ID / ACG | F-ID（参照を含む） | Function / Resource | 既存 Producer → Caller → Consumer / 欠落 | 既存契約から保持・補正する点 |
| --- | --- | --- | --- | --- |
| RC01-S01 / ACG-01 | F14, F02 | Client.__init__ / origin / credentials / before_read | Host既存認証済みOrigin→AppDynamics Client、CLI main → Client → reconcile | 唯一の正規HTTPS origin・同一app identityをOAuth/Readより先に照合。値なし、異型、別originやtenantは拒否。環境変数を第二のAuthorityにしない |
| RC01-S05 / ACG-01 | F14 | equivalent / reconcile / build_desired | 独立取得されたPolicy detail→reconcile→Client PUT候補 | 既存known空配列を保全、文書化されたanomalyEvents空/nullのみ狭く除外、未知追加Fieldを捨てない／Sendしない。idはRead-only、disabledと既存書込境界維持。対象版の全入力組合せは未証明 |
| RC01-S04 / ACG-03 | F02 | _observe_vendor / _approve / _fresh / _check | Context、Observation、Lease、Catalog、Approvalおよび既存発行者→Vendor HostのRead/Send/Readback Caller | 同じ操作の関連期限の最小値を保持し、同時刻は拒否。欠測や失効を再読込で延命しない。TrustedHandoffHost共通時刻意味を置換しない。Clock/失効供給はX01 |
| RC01-S03 / ACG-04 | F02, F03 | _vendor_preimage / _observe_vendor / create_notification | Stage 2の各参照書類→Vendor Host; _Stage.dispatch → before_send | 参照tupleのraw・canonicalをそれぞれ元bytes・本文に照合し、参照オブジェクトのDigestと交換しない。余分・未消費・重複・別scope/genを拒否し、型とpreimage契約を維持 |
| RC01-S06 / ACG-04 | F03, F02 | read_key / create_notification / _Stage | 既に承認済みSecret ARN・Version→Stage 2; create_notification → read_key → Dispatch | 同一不変VersionIdとAWSCURRENTを照合し、明示型のResponse Metadataと同一Versionの送信を保証する局所条件。Secret/Version不一致、未知stage形式、欠測なら拒否。Version取得後の別値再参照禁止 |
| RC01-S07 / ACG-04 | F03 | validate / subscriber_request / source_pairs | 既存Stage config→validate→Source request→readback | 正規Source一覧、管理Source CLOUD_TRAIL_MGMT必須、重複除外ではなく拒否、非空・既知値・固定Version。Terraform set化でRaw重複不存在を証明しない |
| RC01-S08 / ACG-04 | F03 | validate / compare_subscriber / create_notification | 既存Subscriber ARNとInvocation Role→validate、Stage 2 Role確認 | 同一Role ARNを拒否。型/Account/RoleId/Trust/PassRoleは役割別かつ独立、文字列差だけで実体分離を証明しない |
| RC01-S09 / ACG-04 | F03, F02 | _compare_notification_route / create_notification / after_readback | Rule/Target/ApiDestination/Connection/Secret Metadata比較候補→局所Helper、現行Stage 2経路に接続なし | 全Pageと各型・Token一意性・完全ARN・Secret Stage配列を閉検査。不鮮明なManagedByや文字列membershipを採用しない。純粋比較のみ; NOTIFICATION_CREATED_UNVERIFIED維持 |
| RC02-S01 / ACG-05 | F06 | jfrog_login / github_token / script dispatch | 独立Mapping→CLI caller→応答厳格比較→既存export; 現行CLIは3引数のみ | 独立Mappingがない限りネットワーク前拒否。応答200/JSON/有界・重複なし/型とUsername完全一致が揃うまで何もexportしない。TokenからUsernameを再構成しない。有効なMapping Injectorは未確定 |
| RC02-S02 / ACG-06 | F04, F01 | _artifact_security / _proof / _operation_bundle | 正規Registry Snapshot/Artifact Receipt→_compare→_proof→_artifact_security | App/Purpose/Registry世代・Digest・Scope・同一選択を結合、E056はMirror、E135はJFrog後工程のみ。Raw/Canonicalを混同しない。検証器署名・成果物は別Acceptance |
| RC02-S03 / ACG-06 | F05, F04 | _requests / inspect_promotion / inspect_operation / execute | 独立Source/Target Observation→_requests→各v4 comparator→inspect結果 | 両側の有効Blockerの整合集合、両側成功だけOFFLINE。一方が失敗でも他方の取得済みBlockerを残す。欠落・不明の側は成功扱いしない。execute guard不変 |
| RC02-S04 / ACG-07 | F04, F15, F01 | _bootstrap_security / _proof / render | E055 platformとE057 platform-addons→v4 Flux→_proof; E056 Mirror維持 | 両Raw Envelopeを各Producer自身のCommit/Tree/Stateと照合、Cluster ARNとOIDC issuerを同じscopeで束縛。独立UID/Endpoint/RBACは別。E135導入不可 |
| RC02-N01 / ACG-07 | F11, F04, F16 | render / render_bootstrap / _validate_inputs / _operation_bundle / release_lock | E055/E058など承認済みCluster/Namespace→Argo Render/current compare; RepositoryはHTTPS | Managed destinationの完全ARNをcurrentで双方比較し、欠落・別cluster・HTTPS destinationを受理しない。歴史互換をcurrentへ流用しない。登録とRBACは別Acceptance |
| RC03-S01 / ACG-08 | F01, F10, F20 | _notification_inventory / _notification_keys / _notification_bus_statements / KMS domain | 認証済み6-domain Inventory・Policy→E033/E035→_source_leaf | Domain単位の既存集約を利用し、全選択Purpose/各Resource DocとBase+追加Sid完全一致。余分・不足・重複拒否。Base真正性やFixture以外の発行契約は別 |
| RC03-S04 / ACG-08 | F01, F08, F21, F24 | _notification_source_input / _source_leaf / events, dlq | 既存Rule/Target/IAM/Queue/KMS/DLQ文書→E138/139→Binder比較 | 実TargetとRule・Transport/Processing DLQ識別、既存Role・Blind state無し。指定nullと欠落を区別、未承認属性および別LaneのEvidence借用は拒否 |
| RC03-S05 / ACG-08 | F08, F09, F22, F23 | local.queue_sse / aws_sqs_queue.{events,dlq,commands} | 各Rootのnullable CMK→Module設定; 独立観測はBinder | CMKありはManaged引数null、非CMK選択はtrueを維持; 観測は明示false＋実鍵、null/属性なしをfalseに扱わない。Q3既改修済みProducerは変更しない |
| RC04-S01 / ACG-10 | F07 | _helix_request CREATE | Helix POST応答→_helix_transition | 既存より狭い版付き単件成功、位置・Statusの厳密型、accepted ID。部分結果、異型、余分、重複、矛盾、未知の成否は再送せず隔離 |
| RC04-S02 / ACG-10 | F07 | _helix_readback | LOGIN後のread-only msearch→_helix_transition/_reconcile | root/nested status、Shards・Hitsの型と完全性、timeout/partial/errorは拒否。skippedを常に0と仮定しない。可視性証明のReader供給は別 |
| RC04-S03 / ACG-10 | F07, F01 | _get_vendor_secret / _helix_route / _helix_route_binding | 既存Version ARN、Reader vs Mutation取得判断→独立Credential比較 | VersionId/Stage同一、型・Stage Array厳格、Tenant/Role別。Stageだけのlookupや欠測を許さない。秘密値をEvidenceに出さない |
| RC04-S04 / ACG-10 | F07, F08 | _get_lifecycle / _put_lifecycle / _helix_transition / _reconcile | DynamoDB Strong Read（既存PK/SK）→Live lifecycle型; _helix_transition caller | 必要なRevision残数と既存generation/受理ID/Reconciliation Digestを開始前に比較。結果不明は隔離、TTL自動解放や再送なし。形式だけのDigestを採用しない |
| RC04-S05 / ACG-10 | F01, F07 | _helix_route_binding / _helix_transition | E033/034/035/036/065/066/067/138/139/140等→Helix比較→独立Baseline参照 | 時刻を正規化・種類別検査、Reader/Writer分離と同一Alarm・Tenant・Generation/期限。空Inventoryやtruthyだけを独立不存在としない |
| RC04-N02 / ACG-11 | F07, F08 | _budget / handler / _helix_transition / _helix_request | Lambda残時間→未開始SQS Recordの判定→既存部分失敗応答 | 境界不足なら未開始Recordを失敗として返し、新規Claim/秘密取得/HTTPしない。開始済みは既存調停/結果不明を維持。実Rate・Timeout・SDK・個別最大値を推定しない |
| RC05-N01 / ACG-12 | F01 | _o23_network / _o23_paths → _o23_input、_helix_egress | 既存E118/E140配置＋Path Map→PagerDuty/Helixの既存caller | 非空・完全Subset照合、同一AZ内Private Table一致/IGW一致・集合重複なしの狭い拒否強化。共有Public Multi-AZの肯定判定は未供給。経路方式選定なし |
| RC05-N02 / ACG-12 | F01, F12, F19 | _o23_domains / FQDN Allowlist Root検査 / E118・E140 | 承認済み非秘密レビュー原本→Terraform RootとBinderの双方 | 同一既存上限でRef 1–128とDNS本体1–253、型、単一Helix Literal、既存PagerDuty条件を揃える。null/欠落/未知Selector/期限/不一致はFail-closed。Role・Route変更しない |
| RC03-S03 / ACG-09A | F01, F10, F19, F20, F21, C15 | _notification_inventory / _notification_keys / _notification_source_input / _source_consistency | Root Alarm・Topic＋独立証拠 → _source_leaf → E033/035, E065/067 比較。最後の整合検査だけでは未到達 | 既存 Publisher 照合を超え、Topic 本体・Policy・用途・Subscription の欠落/矛盾は拒否。KMS Allow を作らない。 |
| R3-03-001 / I02-A | F19, F01, C8, C10–12, C15 | signal_contracts_v1（欠落）/ _anchored / _notification_inventory / _notification_source_input | INT F19 → _anchored → bind 系、C15 Root → 既存 E067。静的文字列だけ | 閉じた 1 件を固定文書で検査、D L1225 と C11/C15 に一致。E067 の形・件数・過去定義を不変。 |

### 11.3 Producer / Consumer Binding Matrix

| PC | Producer / Consumer | 実呼出と出力 | 接続上限 |
|---|---|---|---|
| PC01 | Vendor Client → TrustedVendorOperationHost | F14 `Client`/reconcile; F13 main/read_state; F03 `_Stage` dispatch | F02 before_read/credentials/before_send; Sonar all-page/独立Reader供給、正式Vendor発行主体未確定。|
| PC02 | DD Secret取得→stage別送信→独立readback | F03 `create_notification → read_key → context.dispatch`、F02 before_send → claim | F03 Notification Comparatorは局所定義。readbackに接続する真のProducer/Callerが未確定。 |
| PC03 | Profile/Root→同一Bundle→Promotion/Flux/Argo | F05 `_requests/inspect_promotion` → F04 `inspect_operation/_compare/_proof` → F01 `bind_handoff_bundle/bind_security_runtime`、F11/15 Render | 現行3引数CLIで任意Mappingを受けない。v4 raw Bundleと各Producer Envelopeを別に比較。 |
| PC04 | KMS/Queue/Rule evidence→通知の選択済みLeaf | F01 `_source_leaf` L3983 → `_notification_keys`、F22→F08、F23→F09 | F20の正式Intent供給・実Key/Policy/Grant発行元は未確定。F01 Pipes helperの実消費未確認。 |
| PC05 | CloudWatch→既存Helix制御面→Runtime handler | F24/21→F08; F07 `handler → _normalize_helix_record → _helix_transition`; F01 `_helix_route_binding` | F07はAuthority参照があるだけ。独立Issuer、実Injection、発行元、時刻/タグの現行世代を証明しない。 |
| PC06 | O-23 E118/E140 | F01 `_o23_input,_helix_egress → _o23_paths` | 独立Network readerが供給した各Laneと返り経路が必要。F12とCatalog F19は原本Ref境界を揃えるだけ。 |
| PC07 | ACG-13共有接点 | F01 `bind_elastic_detection` / F02 `TrustedHandoffHost`候補 | 新たな正のv2 dispatch、独立Schema、Worker/Decoder資格は保留。旧E113/Approval再利用で受理しない。 |

**今回の Caller 補正・実到達境界**

- PC01: F14 main L428 → Client(config) は正式 Host を渡さず、L214–220 の _operator から有効な credentials を取得する根拠にならない。L267–286 _exchange → Host.before_read。Host.bind → _observe_vendor は L959 で F01._anchored を使うため、G08 で Catalog を変更したら Vendor も新しい独立 context が必要。共通変更の影響は Signal 呼出だけではない。
- PC02: F03 trusted_context → _Stage.__init__ → F02.credentials、require_bound_clients → STS 同一性、inspect_subscribers L314 → compare_subscriber（作成後 L337/340 にも Caller）、create_notification → read_key → _Stage.dispatch → F02.before_send。authority は外部供給であり、参照される require_* の存在はその実体証明ではない。_compare_notification_route に実観測 Caller なし。
- PC03: F05.inspect_promotion → _requests → F04.inspect_operation → _compare → _operation_bundle / _proof。F04._proof から _bootstrap_security へ渡る引数に raw source がないため既存 obs の同一部分を内部で引き回す。F15.render は F04.require_trusted_selection へ既に渡す。F01 の record 自体は変えない。
- PC04/05: F01.bind_edge L520 / bind_root L726 → _dependent_source_edge L4165 → _source_profile L3429 → bind_selection_profile → _notification_inventory。L4222 の _source_leaf と L4244 の _source_consistency の間で個別結果が COMPARED でない場合、共同整合を通過したとは言えない。_helix_route_binding L5393 の外部接続は未証明。L5501–14 の実装済み Alarm/route_config_sha256/使用済み参照比較を重複させない。F07 の CREATE だけでなく別の L316 にも _check_bmc_response 呼出があるため共通の緩和・別経路への拡大は禁止。
- PC06: F01 L2797 → _o23_input (E118) と L3798 → _helix_egress (E140) は同じ _o23_network / _o23_domains / _o23_paths を使用。完全性判定と Caller 別返却を分離する。
- PC07: F01 L5327 bind_elastic_detection および F02 共通 Typed Host について、既存用途と予約済み refs を残す。今回接続を作らない。

## 12. Architecture and Governance Boundary

M §4–6、S6 L106–110、D の U01/U10、F17 L700–724、F18 L11–14。STG/PROD は設計基準、DEV は縮小構成。R5 の AZ2 省略を機能不要と読まない。共通 Module は上位環境の表現力、共通の Security、Least Privilege、Inspection、非活性を維持。現工程の DEV 26 roots、6 KMS Domain、M2a、Q3、Kustomize=false、State/Resource Identity、Writer、Approval の単回消費は不変。OD-A01〜07 は M のまま、環境値選定はしない。

| 関連採否 | 適用 | 未成立時の扱い |
|---|---|---|
| AP-07/08/09/10 | I08 登録・訂正、09A の限定、U10 保留、今回の調査。AP-10 は後続ドラフト | 仕様原本を修正した扱いにしない |
| OD-R01/02 | ACG-05〜07 の Artifact・Argo 選択 | 製品実証・登録・署名成功は別 |
| OD-R03, OD-N01/N02 | ACG-12 の A2-S は共有 Public、単一 Inline、既存 IGW、Protected Return の同一管理境界を条件付き採用。DEV 保護 1 AZ/1 NAT | Standalone State 不在・全所有・未管理排除・AZ-local 対称性・Readback 未確定。v1 比較を緩めず移行禁止 |
| OD-R04 | ACG-10/11 の Native 境界 | Scope 外の timestamp 追加受理禁止 |
| OD-R05〜08、OD-R09 | Vendor 群、Elastic 共通境界 | Vendor 正常系と Elastic v2 は独立、確認なしに連結しない |
| OD-I01/02/03 | Method C は候補、隔離 Pilot は計画だけ。実効資格の判定は SA03 | 実行・Writer 統合・承認発行なし |

**Governance Dependency Register**：GOV-1=すべての編集候補に固定 base と Exact Manifest、個別目的・Actor・Writer・Guard 保全、必要な O-02 保護変更承認。GOV-2=O-13/O-21 の Writer や責務変更は別判断。GOV-3=F01 CI-INT main と F19 INT integration と F02 GUARD-01 EXCLUSIVE_MAIN_ONLY の境界。異なる対象を一人で編集できるという意味ではない。GOV-4=未特定 Writer は owner が正確な許可を供給するまで停止。GOV-5=F17/F18 は自己承認手段にできない。F18 の CATALOG_DESIGN_ONLY と F17 の HOLD を既存実行資格と読まない。複数の既存責務を満たせない Atomic Group は一体保留。

### 他担当への依存（M §17）

| Dependency ID / Task | Candidate | 必要入力・Source | Interface / Required Condition | 欠落時の影響 / Main Astra |
|---|---|---|---|---|
| DEP-01 / SA01 LC-02 | RC05-N01/N02、RC04-S05 | M §6,OD-N01/N02、R5 の正式な環境別設計境界 | E118/E140 と将来の共有 Table 肯定は別契約。DEV 制約を共通能力にしない | 現行の拒否強化のみ。上位環境の別契約採否を統合時に決定 |
| DEP-02 / SA01 LC-02 | R3-03-001、RC03-S03 | D L1225 と R5 B194/195/198 に対する異なる正式要件の有無 | 1 ID と実 Signal 要件を分離 | 別の dispatchable 必須があれば 1 ID で全体完了禁止。差分の指示はメイン Astra |
| DEP-03 / SA03 LC-05 | 全 26、特に F01/F02/F19 | F17/18, P, §11、既存 Protected Path・Exact Manifest と有効 Writer | 変更クラス別権限、同一 Commit 条件、単一格納責務の両立 | 未確定 Path または共通変更単位を停止。OD-I03 と正式採否は別判断 |
| DEP-04 / SA01 LC-03 | Not Applicable | Config 専用入力は現在の 26 件では要求しない | Config 設計の代行・条件追加なし | 当該別担当の結論を仮定しない |

他担当の未受領回答との矛盾は未判定。既存の要求間で衝突する接点だけを記録する。

| Conflict ID / Task / ACG | Exact Source | Requirement A / B・Evidence | Options → 推奨 / Remaining Decision |
|---|---|---|---|
| CROSS-01 / LC-02・04 / 12 | F01 L2653–57 | OD-N01 共有 Public と旧 v1 AZ 間一意 | 旧検査緩和は不可。既存 v1 を維持、新しい肯定は別版保留 / 正式な将来 Readback |
| CROSS-02 / LC-01・05 / I02-A・09A | F01,F19,F18 | 同時登録・照合と別 Writer 境界（G08/GOV-3） | 明示承認された単一変更枠または一体保留。現在は後者 / SA03 と Owner の資格判断 |
| CROSS-03 / LC-02・04 / 06 | F04 L807,1010、F05 L33 | DEV 限定比較と DEV→STG→PROD 仕様 | 上位環境を装う比較は不可。現行拒否を保持 / 将来の環境契約を分離 |

## 13. Atomic Dependencies and Shared Source

### 13.1 Shared File Conflict Resolution Matrix / Atomic Change Dependency Matrix

S6 CF-01〜08 を全件継承。表の「同時」は同一変更・同一 Commit が必要な境界であり、実行命令ではない。「独立」は技術上の分離可能性で、既存 Atomic 条件を独断で解除しない。同じ関数について重複する複数の実装案を混在させない。表の S/N 省略は直前 RC の番号を継承する。

| Conflict ID / 関連候補 | Exact File Set・共通点・Producer → Consumer | 既存不変条件と競合 | 必須順序・同時変更 | 独立部分 / 一体保留・禁止状態 / 残依存 |
|---|---|---|---|---|
| CF-01 RC01-S01/S04/S05/S03、保留 S02,N01 | F02/F14、F03/F13 は Caller 接点。bind/_observe_vendor/_fresh/credentials/before_read/before_send、Host → Client | 認証済み Origin と環境値、再観測期限と単回承認 | Origin・対象固定→有効上限→Credential→Read→既存 claim→単回送信→再照合。S01 の Host/Client は同時。F02 の期限と receipt 参照は単一実装 | S05 未知拒否は独立。Host 未整合の Client、refresh 延命、別 Journal 禁止。X01、S02 版付き正常系と N01 は保留 |
| CF-02 RC01-S03/S06/S07/S08/S09、N01 | F03/F02、F01 は保留 Guard。_Stage/read_key/_vendor_preimage/dispatch、観測 → Host → Notification | 取得前の正当性と取得後に完成し得る action、実 PassRole と比較用 Role | S07→S08→S03→N01 の正式非消費確認→S06→既存 claim→独立 S09。S03/S06 の参照と版は F02/F03 を同時に固定 | S07/S08・S09 純拒否は独立。N01 なしは取得不可。未接続の S09 で VERIFIED、Secret 後の版交換不可。X01/X03/X07 |
| CF-03 RC02-S01/S02/S03、S04/N01 接点 | F06/F04/F05。Mapping→_proof/_artifact_security→_requests/inspect_promotion | 未生成物の要求による循環、移送前後の別世代、双方 blocker | §10.7 の 6 段階。v4 を受け渡す F04 と F05 の結果契約を同時固定。既存返却が十分なら F05 のみ局所修正 | F06 拒否、F05 集約は分離可能。正の移送・署名検証・Admission は一体保留。両側同じ証跡・先行 copy 不可。X09/X10 |
| CF-04 RC02-S02/S04/N01 | F04/F11、F01/F15/F16 は参照。_operation_bundle/_proof/_bootstrap_security/_validate_inputs、個別 Producer → Render | Prefix/HTTPS と current ARN、Raw と Canonical の誤同一視 | Root 別 Envelope→世代→E055/E057/issuer→E058/E059/E060→現行 Input Hash。N01 は F04+F11、S04 は内部 caller と callee 同時 | F04 既存 Raw の単一比較は独立。F15 不要。旧 HTTPS を current に混在、E056 をアプリ扱い、E135 を Flux に要求不可。X10 |
| CF-05 RC03-S01/S03/S04/S05、R3-03-001、RC04-S03/S05、保留 RC03-S02/S06/S07 | F01/F19、F08/F09、F07、参照 F10/F20/F21/F22/F23/F24/C11/C15。Inventory→_notification_keys→_source_consistency→_helix_route_binding | 同一 Domain の追加 Sid、同一 Grant、先行遮断と後段の照合 | G08→全選択 Purpose→単一 Domain 集約→Topic/Queue/Rule→共通整合→Helix。I02-A F19+F01 同時。S01/S03/S04 の同一比較部分は一つの F01 差分。Helix と同一意味のものを再定義しない | S05 二つの Producer は技術上別。局所不一致拒否のみ分離可能。未確定 Grant/Context/追加観測、09B/C は保留。unavailable 解除や Policy 拡張不可。X03/X04、X31/32/34 |
| CF-06 RC04-S01〜S05/N02、保留 S06/N01 | F07/F01、F08 参照。handler/_budget/_helix_transition/_helix_request、Ingress→Claim→独立 readback | 未開始予算と結果不明の保全、認証前 normalize、旧 Proof | 残時間→既存閉構造・認証→Baseline/Revision→Claim→版・残時間→既存処理→調停。S03/S05 世代は F01/F07 同時、S04 の全分岐を一体化 | S01/S02 応答拒否・N02 着手拒否は旧入力のまま分離可能。S06/N01 両方を保留。期限不足時の Claim 消去、時刻例外を先行受理しない。X02/X03 |
| CF-07 RC05-N01/N02、RC04-S05 | F12/F01、F19 参照。review→_o23_domains/_o23_paths→_o23_input/_helix_egress | 参照上限・Host の片側検査、共有 Public と v1 一意性 | F12/F01 を同時に狭化→配置と非空→Caller 別投影→Helix Host。旧 E118/E140 分離 | N01 補強は分離可能。N02 片側禁止。新 Schema・実経路肯定は保留。X03/X36-A/B/C |
| CF-08 RC06-S01〜S06 と上記 F01/F02 接点 | F01/F02、bind_elastic_detection/TrustedHandoffHost、既存 Binder → 既存 Handoff | OFFLINE の原本と v2、共有 Anchor・Journal・予約参照 | 共通契約が変わらないことを仕様で固定。将来の 6 件は U10 全件同時 | 今回 Elastic 独立変更 0。v1 代用、Role 先行拡張、未接続 Helper で完了する状態禁止。X08 |

### 13.2 WS01–10 / 単一 File 責務

| WS | 共有面（S6） | 今回の拘束 |
|---|---|---|
| WS01 F01 | Binder | Anchor と原本・各 Domain 比較を一つに保つ。複数候補の同一変更を重複計上しない |
| WS02 F02 | Handoff | Vendor 部分に限定。共通 Approval、Journal、Helix、Elastic へ期限意味を波及させない |
| WS03 F03 | Subscriber | 明示的な Stage 分離、未接続比較は正の完了にしない |
| WS04 F06/F04/F05/F16 | OIDC, Promotion | F04 変更は ACG-06/07 で同一責務。F16 は読取だけ |
| WS05 F11/F15 | Render | F11 だけ変更候補。F15 追加不要 |
| WS06 F07/F08/F09 | Helix / SQS | F07 は共通処理と v2 の呼出を分ける。F08/F09 は別 Module Writer。F22–24 は照合元 |
| WS07 F10/F20 | Domain Intent | 両者とも不変。F21/25/26 は参照・保留の接点 |
| WS08 F12/F19 | review / Registry | F19 の変更候補は LC-01 のみ。F12 と F01 の review 契約に Catalog 拡張不要 |
| WS09 F13/F14 | Client | F13 は保留。F14 の Host 正式経路以外は追加しない |
| WS10 F17/F18 | Governance | 読取だけ。実効 Writer をこの表から発行しない |

### 13.3 Existing Implementation Duplication Register

| ID | 固定箇所 | 除外する重複変更（S6 EX、今回の条件は §8–11） |
|---|---|---|
| EX-01 | F01 L4487/4575–4579 | U01のcontext/prerequisite Anchor分離を二重実装しない。 |
| EX-02 | F01 L3552–3698 | Domain Policy一括比較の既存部分を再作成しない。実Scope/Grant不足とは別。 |
| EX-03 | F02 L698–836 | 単一Journal/approval claim/expiryを既存Scopeと最大TTLで保持。DatadogやHelixに同等を別ファイルで重複追加しない。 |
| EX-04 | F05 L147–170 / F04 L806–857 | Source/Target参照の分離とBundle閉検査は既存。Blockerの両側伝播の不足だけを拘束する。 |
| EX-05 | F03 L350–424 | 既にVersionを取得後に比較する。取得時/送信まで不変にする差分のみ。 |
| EX-06 | F08/F09/F21/F26 / R03 | 既存のRole・Queue・別DLQ・STOPPED・Q3の暗号分岐、State Machine CMK設定を同じ意味で生成し直さない。 |
| EX-07 | F01 L2666–2696、3703–3733 | E118/E140の別Selector/Path比較が存在。Network Evidenceの空集合／上限差だけを閉じる。ルート方式改定と分ける。 |
| EX-08 | F14 L380–391 | AppDynamics known `anomalyEvents`空/null取扱いは一部既存。明示Known空配列の保持と未知Fieldの拒否を別条件にする。 |

EX-07 の補足：空集合と上限のほか、同一 AZ の Private Table、全 AZ での IGW 同一性と用途間の交差も既存判定の不足分。既存の単一 Path 検査だけでこれらを満たすとしない。

## 14. Deterministic Implementation Scope

**Independent Source Subset Register。** §10.1 の 26 行を主要判定で一回だけ再集計する。既存 Guard が保たれる理由は、対象を不正入力の棄却、既存証跡への同一性拘束、既存非活性の範囲に絞り、新たな Activation、Authority、Runtime 認証を作らないため。下表の順序は実装順ではない。

| 技術区分 | 件数 | 候補（各 ID の受入・Stop は §10） | 境界 |
| --- | --- | --- | --- |
| DETERMINISTIC_SOURCE_READY | 3 | RC02-S03, RC03-S05, RC04-S04 | 既存枝の確定差分。実行可能性へ拡張しない |
| DETERMINISTIC_REJECTION_ONLY | 9 | RC01-S05, RC01-S07, RC01-S08, RC01-S09, RC02-S01, RC04-S01, RC04-S02, RC04-N02, RC05-N01 | 既存許容の狭化だけ。受入結果を繰り上げない |
| DETERMINISTIC_NON_ACTIVATED | 4 | RC02-S02, RC02-S04, RC03-S01, RC03-S04 | 同一 Evidence の比較を追加し非活性を維持。追加の外部原本がない組合せはそのまま不成立 |
| ATOMIC_DEPENDENCY_REQUIRED | 7 | RC01-S01, RC01-S06, RC02-N01, RC04-S03, RC04-S05, RC05-N02, RC03-S03 | 単独で有効化せず CF の両端同時。片側の拒否強化だけでは当該候補完了でない |
| GOVERNANCE_APPROVAL_REQUIRED | 3 | RC01-S04, RC01-S03, R3-03-001 | 専任・保護対象の承認を別途要求。判定は実権限の取得ではない |

技術的に分離可能でも実装担当による ACG 分割判断は不可。未確認入力がある場合は該当正常系を切り離して閉じる。契約内にない独立した Field を要求する、または既存の未到達分岐を動かすことが必要になった時点で停止する。

## 15. Deferred and Excluded Scope

### 15.1 7 件の外部契約待ちと 24 件の独立性

| 保留 ID | 正式入力と解除条件 | 条件付き範囲との独立性・禁止 |
|---|---|---|
| RC01-S02 / ACG-02 | Sonar Owner が対象版・全可視性・独立一覧・Stable Gate ID を確定 | RC01-S01/S05 は AppD 限定、S04 は既存操作の共通上限のみ。Sonar 正常系不変 |
| RC01-N01 / ACG-04 | 独立 Approval 発行者が同じ Subject・原文・anchor・ID の Secret 前非消費照合を正式化 | RC01-S03/S06 は既存文書と版の不一致拒否のみ、S07–09 は純比較。Secret 取得許可・新しい Preimage は不可 |
| RC03-S02 / ACG-08 | KMS/Table Owner と独立 Reader が Grant 全件、正式 Provisioner・Principal・Operation/Constraint と対象 Table の対応を証明 | S01/09A/S04 の既存比較と S05 の引数は独立。未分類 Grant は肯定しない |
| RC03-S06 / ACG-08 | 正式な単一 Pipes Encryption Context、版・Role・Scope/時刻に合う真正観測 | 通知・Queue・S05 は Pipes key を選ばない。両候補の推測採用・STOPPED 変更禁止 |
| RC03-S07 / ACG-08 | AWS 正式 Reader と各 Owner が追加 Consumer 観測、型・投影と実 Caller を認証 | 既存 Document に対する比較だけ。偽の実観測、未供給 Consumer の欠落隠蔽禁止 |
| RC04-S06 / ACG-11 | 正規 AWS Native イベントの認証順序と限定時刻投影 | S01–05/N02 は現行時刻を変えない。正規化・タグ追加不可 |
| RC04-N01 / ACG-11 | AWS と運用主体が既存 Runtime Authority と Native 発行元を別々に保証 | 現行 Guard で拒否。Route の真正性を Event の真正性に流用しない |

他の 24 件内候補も CF-01〜07 の直接依存外では当該 7 件を参照せずに旧入力のまま狭化できる。表は 7 件を再調査・再分類するものではない。実権限・独立認証を要する範囲の完了には転用しない。

### 15.2 その他の保留

- ACG-09B 非活性型拡張、09C 実効 Key Policy、F10/F20、実 Subscription 設定、未承認 Intent は対象外。G07 は既存 I02-A の不足に限る。
- **ACG-13 / U10：RC06-S01、RC06-S02、RC06-S03、RC06-S04、RC06-S05、RC06-S06、6 件すべて一体保留。** F01/F02 の既存拒否・E113・既存 v1 と独立 v2 の境界を動かさない。局所先行 0。Schema/KQL/Decoder の再調査なし。
- 真の Artifact Verifier、OCI Referrers 全件移送、Admission Enforcement、正式な上位環境 Promotion、Argo 登録・同期、Route 管理変更、Multi-AZ 新 Schema、実 Baseline/Network 観測、料金・SDK を含む運用予算、Git Pilot、テスト・実装・CI/CD は対象外。

## 16. External / Environment / Runtime Dependencies

### 16.1 EXTERNAL_CONTRACT_REQUIRED

S6 X の採番を使用。各行の供給元が対象 Scope、版、用途、完全性、期限、失効、原本の独立性を揃え、既存 Consumer が正式に照合できるまで当該正常系は未成立。X05/X06 は共有境界だけ。

| ID | 必要入力・提供者（S6、当該 Purpose に限定） | 影響 |
|---|---|---|
| X01 | Security/Host Ownerから真正なApproval、独立Read/credential、排他、失効/期限/Journal保護と各ActionのOriginal Subject。Sonar商用Gate/全可視性、AppDynamics Origin/版、DD Secret前の非消費比較を同じAnchorで束縛。 | ACG01–04 GUARD、I05-A/B |
| X02 | BMC Tenant Ownerと独立Readerから採用版/Entitlement、POST/PATCH/msearch型、真のRuntime issuer/Reader/Writer、Ingress Event発行/Route世代、Baseline/排他・調停、Rate/SDK上限と停止境界。 | ACG10/11、I04-A/B |
| X03 | AWS resource owner・独立IAM/KMS/Network readerからTerraform Resource⇔実Scope、完全なIAM Boundary、KMS/Grant/Resource documents、KMS Policy集約、O-23独立Subnet/Route/X36-A/B/C、実Queue/AZ/Version。P04 X31〜X36との接点。 | ACG04/08/10/11/12 |
| X04 | AWS版別のPipes単一Raw Encryption Contextの権威ある契約と発行元。原本観測の完全性・非秘密入力・拒否経路を確定。実値・D1-02を推定しない（P04 X41/U41）。 | ACG08 |
| X05 | Splunk owner/vendor: Native Security Lake connector版・contract、ES normalization・readback・Retain。Raw HECと混ぜない。 | R01、I08対応のみ |
| X06 | Sumo owner/vendor: Native source/mapper/ownership/readback。補完paused配送は別、E112 disjoint。 | R02、I05-B境界 |
| X07 | DD/AWS owner: Native inbound dataset/mapping、Native Rule / Notification関連、Target/Role/Secret Version使用、独立Proofとreadback。 | ACG04、R03 |
| X08 | Elastic/AWS owner: stack固定版/actual fields、独立Baseline/Physical schema/record digest/Population/Evidence v2、Worker/Reader。v1 E113では代用不可。 | ACG13保留の共有接点 |
| X09 | JFrog owner: 版と独立Group/Identity/entitlement、Credentialに先行する認証済みMapping、厳格応答、実Publisher Proof。 | ACG05/06、I06-A/B |
| X10 | CI/Security owner: 既存CI Runner/Verifierとactual authenticated observations、Artifact immutable subject、attestation/vulnerability独立検証、pre-/post-copy側別契約、Flux/Argo実Cluster/登録/Edge identity。 | ACG05/06/07、I06-A/B/C |

09A の X31/X32/X34 は S3 下位の独立 Security/IAM/KMS、Alarm/Topic の実原本と実許可の対応に関する解除条件で、同番号の RC 候補や本表の X03 と別件として二重計上しない。実 Grant、実 Alarm の全評価、非 Fixture の KMS Root への正式な入力経路が残る。未承認データの新規投入や Public docs による代替は不可。

### 16.2 実環境・実証軸

| 分類 | 提供者と必要入力 | 欠落時の効果 |
|---|---|---|
| ENVIRONMENT_CHECK_REQUIRED / C-G | 正式管理者から現行 base、対象ファイル・Mode・単一 Writer・保護範囲・既存 execution route の適合性 | 技術確定部分も作業不可。SA03 の責任境界 |
| ENVIRONMENT_CHECK_REQUIRED / C-V | 各 Tenant/Registry/Cluster 所有者から採用版、Edition、機能・権限・正規 Endpoint・Identity の環境対応 | Vendor・JFrog・GitOps の正の動作不可 |
| ENVIRONMENT_CHECK_REQUIRED / C-A | AWS 管理者から有効な Account/Region、AZ/Subnet・実設定、Key/Queue/Topic、Catalog pin と現行 State 対応 | 実 Route、Permission、Migration、Alarm 受入不可 |
| RUNTIME_EVIDENCE_REQUIRED / R-V | 独立 Reader から同一 Generation の実応答、対象・副作用、失効と読取照合、Helix 遷移・Readback・実時間予算 | 取得済みとみなさず、配信・状態成立を宣言しない |
| RUNTIME_EVIDENCE_REQUIRED / R-C | CI と独立 Security 主体から実 Artifact、各側の全署名・検証・移送・Admission、実 Cluster と Namespace の対応 | OFFLINE と本番適合は別 |
| RUNTIME_EVIDENCE_REQUIRED / R-A | 独立 AWS Reader から全 Resource と実効 Key/Grant/Policy/Publisher/Subscription、X36 各 Lane の既存真正な経路証跡 | Runtime・Activation・Production 適格性は不成立 |

## 17. Remaining Owner Decisions

**再承認を求める技術方針 0 件。** AP-07〜10、既存の OD-R/OD-N/OD-A を変更しない。次は新規 Finding ではなく実装前に別々に満たす条件。

1. メイン Astra は G07 の厳密な wire 名・map と G08 の検査位置、同じ generation の再発行主体、§13 の Atomic 範囲を最終仕様へ固定する。正規の衝突根拠が出た場合のみ拡大せず OWNER_DECISION_REQUIRED。
2. 正式 Owner の対象別 O-02、必要に応じ O-13/O-21、実装権限と Writer については別途判断。現時点の取得件数は本調査によって増えない。OD-I03 は LC-05 の判断材料を使い Owner が決める。
3. 外部正規契約・環境資格・実観測の未成立は、Owner の一般承認だけで消せない。将来の実装者に権威選び、Schema の推定、独自の代替手順を残さない。

## 18. Acceptance Criteria Evaluation

以下は限定調査の AC。実装・環境・Runtime の合格表ではない。

| AC ID | Status | Evidence | Remaining Condition |
|---|---|---|---|
| AC-SA02-01 | SATISFIED_FOR_SOURCE_ONLY | G01–08、D L1225、F19 全文、F01/C11/C15 | 正式 Path で不足確定。登録・承認・Anchor 再発行は未実施 |
| AC-SA02-02 | SATISFIED | §10.1,11.2,14、M §10–11 | 26 件に各 1 判定。採用と別 |
| AC-SA02-03 | SATISFIED_FOR_SOURCE_ONLY | §10, §13 CF-01〜07、§15.1 | 7 件に依存する正の動作を停止したまま局所範囲を指定 |
| AC-SA02-04 | SATISFIED_FOR_SOURCE_ONLY | §8,10.9–10、F01 L3552–3700,3983–84、S3 L691–704 | 比較だけ。F10/F20 不変、X31/32/34 と Subscription 未充足 |
| AC-SA02-05 | SATISFIED_WITH_EXISTING_EVIDENCE | M §13、D U10、S6 PC07、CF-08 | 6 件一体保留、部分受入 0 |
| AC-SA02-06 | SATISFIED_FOR_SOURCE_ONLY | §13.1–2、CF-01〜08・WS01〜10 | 担当横断の同時変更資格は未発行 |
| AC-SA02-07 | SATISFIED_FOR_SOURCE_ONLY | §9,10.5–8,10.11–12,11.3,13.3 | 未接続 Helper、未到達比較、時系列を明示。実接続を主張しない |
| AC-SA02-08 | SATISFIED_FOR_SOURCE_ONLY | §7 C1–26、§11 F01–26、F18 L11–14 | 編集候補は Allowlist ではない。Writer と保護の確認は別 |
| AC-SA02-09 | SATISFIED_FOR_SOURCE_ONLY | §8,10–15 の行別条件・共通型・停止条件 | 確定部分のみを主仕様に採用。正常系の不足を実装者に委ねない |
| AC-SA02-10 | SATISFIED_WITH_EXISTING_EVIDENCE | S6 X、R2、§15–17 | 外部提供者・入力・解除条件を指定。各証拠自体は未取得 |

## 19. Errors, Limitations and Unverified Items

- **UNAVAILABLE / UNVERIFIED**：管理 ZIP AWS_Terraform_Kubernetes_Portfolio_CURRENT_20261212_R5(1).zip の 01_DESIGN 下 Architecture_01_Production_Target(1).pdf、Architecture_02_EKS_Platform_Reference.pdf、Architecture_Design_Notes_JA.md、Relationship_Matrix_Option_A.csv、External_Relationship_Retention.csv、ECR_Relationship_Retention.csv、Option_A_Functional_Flows.pdf、Technology_Selection_Matrix.csv、Portfolio_Architecture_Complete_20261212_R5.drawio の ZIP 内版について本担当は独立の原本照合なし。B194/195/198 は D/M の指定であり CSV 全体の充足認定ではない。既存の signal ID 以外の業務上の Monitoring Coverage や上位環境の要件追加を推測しない。
- D は本文照合で、指定 SHA-256 の独立検算・製品が付けた番号違い版との同一性認定はしていない。R3 再調査の S6 指定版、S3 指定合本の当該箇所を使用。旧 RECOVERY_FAILED は不使用。MASTER POLICY の該当原則は S6 P02 と M を通じた継承。過去実行ログ・原本の未確認部分を新権限や独立 Evidence にしない。
- 固定版の該当 Path・Reader を対象とした。任意の外部 Reader の unknown-field 規則、任意の別名 Registry、未公開の実 Caller、テストの実結果は未確認。C14 は履歴上の制約を含み、実行による合否確認はしていない。旧 pin との衝突を解決するための無断変更は禁止。
- 未確認の正式 Writer、権限、Lease、Approval、稼働環境、Tenant/Edition、製品の Positive Schema、独立 Evidence、Application・Network・KMS・Alarm の実体は保持した保留事項。認証・実行失敗を再現した主張ではない。静的調査で AC の判定自体を妨げる未処理候補はない。

## 20. Final Research Status and Handoff

| 状態 | 今回の到達点 |
|---|---|
| RESEARCH_COMPLETED | LC-01 / LC-04 の限定調査を終了。26 件、8 Conflict、26 File、10 AC |
| TECHNICAL_CONTRACT_DETERMINED | §8–14 の限定契約と停止条件。外部の正の動作は含まない |
| SOURCE_READY | §10.1 の局所範囲のみ。全 ACG の一括実装可を意味しない |
| IMPLEMENTATION_AUTHORIZED | いいえ。Implementation / Governance Authority CLOSED |
| SOURCE_IMPLEMENTED | 今回の実装なし |
| SOURCE_COMPLETE | いいえ。SOURCE_INCOMPLETE |
| RUNTIME_VERIFIED | いいえ。RUNTIME_NOT_VERIFIED |
| PRODUCTION_QUALIFIED | 認定なし。Activation 不可 |

本書の対象は SA02 のみ。正本は **Batch11B_FinalClosure_SA02_LC01_LC04.md**、UTF-8 without BOM。後続の統合監査・正式な採否はメイン Astra に留保する。ファイルの実共有と全担当の配布完了は本書内の技術判定と別である。

**End of SA02 / LC-01 + LC-04**
