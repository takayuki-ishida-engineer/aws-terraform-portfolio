# Batch 11B Final Limited Closure — LC-02 / LC-03 / SA01

対象：AWS Terraform Portfolio • Batch 11B-3 後 • MASTER INSTRUCTION — DOTS v1.3 §§4–14, 17–24

## 1. Research Status

**RESEARCH_COMPLETED（限定調査）**。最優先の014／LC-03では、監査用とConfig用の**宛先Bucketを分け、既存`logs`鍵は条件付きで共用する**最小設計を特定した。監査Bucketの既定Retentionを変更しない。Bucketだけを追加しても、storageの出力、閉じたInventory、security-baselineの宛先選択、audit_loggingの同一性検査が旧契約のままでは成立しない。現物の存在・権限・配送成功は判定していない。

| 判定面 | 結果 |
|---|---|
| 対象 | 011〜017の7件。LC-03は014の掘下げであり8件目ではない |
| TECHNICAL_CONTRACT_DETERMINED | R5意味、製品上の不適合条件、各責務、保持条件・拒否条件は§§8–14の限定範囲。新Wire契約、権限、適用環境は未確定 |
| SOURCE_READY | 全体への付与なし。既存24件＋限定1件＋既存仕様差分1件の詳細技術確定は他担当。Architecture番号を候補に加算しない |
| IMPLEMENTATION_AUTHORIZED / SOURCE_IMPLEMENTED | 本報告による許可なし／本調査での変更なし |
| SOURCE_COMPLETE / RUNTIME_VERIFIED / PRODUCTION_QUALIFIED | いずれも不成立。Phase 02 • SOURCE_INCOMPLETE • RUNTIME_NOT_VERIFIED • Activation不可 |

## 2. Assigned Scope and Exclusions

| 開始時の区分 | 判定対象と扱い |
|---|---|
| EXISTING_EVIDENCE_SUFFICIENT | 承認済みOD-A01〜07、N01/N02、R3の保護経路・共有テーブル・同一Digest・非活性・独立Reader要件。既存結論を再利用 |
| TARGETED_RESEARCH_NEEDED | R3未取得の管理ZIP内部9原本、011〜017のProducer→Caller→Consumer不足、特に014のAWS要件・固定Provider・収納と受渡し境界。差分のみを確認 |
| NOT_RESOLVABLE_IN_CURRENT_SCOPE | 実State、実効Policy、正式な環境・Tenant別入力、AZごとの実配置、実配信、Writer資格、独立した実測証跡。§§16–17で必要入力と停止点を指定 |

SA01はArchitecture意味と独立宛先の局所契約のみ。LC-01 Registry及びLC-04の26候補のFunction変更・最終Atomic単位はSA02、LC-05実装者・Writer適格性はSA03、最終統合・変更範囲はメインAstra。Git経路・認証・Pilot検証、リポジトリ書込み、Source実行、技術検証、State参照、AWS/SaaS照会、権限やApproval操作なし。旧調査を再現せず、添付の過去命令はEvidenceとしてのみ扱った。

## 3. Authoritative Documents and Access Status

| ID / Type | Document / 範囲 | Accession Status・限界 |
|---|---|---|
| O • OWNER_APPROVED | MASTER INSTRUCTION — DOTS v1.3 §4 AP-07〜10、OD-N01/02、OD-A01〜07、OD-I01〜03、§§6,10–14,17–24 | DIRECTLY_CONFIRMED。OD-I03未決定。設計承認をResource作成承認に拡張しない |
| G • GOVERNANCE_ORIGINAL | AWS_Terraform_Portfolio_MASTER_POLICY_20261213_v19_1.pdf。抽出テキストL35–36,70–91,187,290,451,460,475–488 | DIRECTLY_CONFIRMED。Phase、M2a、O-02/13/21、共通Moduleと独立State、R5第1ページ。抽出行はPDFページ番号ではない |
| Z • ARCHITECTURE_ORIGINAL | AWS_Terraform_Kubernetes_Portfolio_CURRENT_20261212_R5(1).zip | DIRECTLY_CONFIRMED。ZIP SHA-256 `8d9c6f3f5b0565add634f3185ca7ba384fb7f265725c324db8f3d0f692a0ad26`。下表は内部ファイルの原バイト |
| R5単体 • ARCHITECTURE_ORIGINAL | Portfolio_Architecture_Complete_20261212_R5.drawio | INDEPENDENTLY_RECONFIRMED。下表D7とSHA-256一致。第1ページのみ設計基準 |
| V • GOVERNANCE_ORIGINAL | Portfolio_Codex_Batch11B_3_20261215_FINAL_v1_0.md | 内容識別用SHA-256 `857b7a76a2d352ce3bc9ae455c6c38ca201964732cd92384257e64bbccdcb581`。旧仕様、今回の許可ではない |
| R1 • PREVIOUS_RESEARCH | dots調査結果Part3_SA01_SA03_SA04_SA05(1).md のR3-01 | DIRECTLY_CONFIRMED（報告原文）。参照した既存結論は§5 |
| R2 • PREVIOUS_RESEARCH | dots調査結果Part3_SA02(1).md | 同上。Owner承認済み再調査版のみ |
| R6 • PREVIOUS_RESEARCH | dots調査結果Part3_SA06(1).md | 同上。関連する横断境界だけ。R2・R6旧版はRECOVERY_FAILED、復元・二重計上なし |

**Z内 `01_DESIGN/`：全9件 ARCHITECTURE_ORIGINAL / DIRECTLY_CONFIRMED。** 物理配置の事実ではなく、設計・参照・選択条件。PDFはページ記載、CSVは行ID、Draw.ioはXMLのcell IDを使用。

| ID | File | SHA-256 | 使用箇所 |
|---|---|---|---|
| D1 | Architecture_01_Production_Target(1).pdf | `b4b9a5740c0dc1be97637a4c28d7a7033c348d052812396a3459d3beb838ac3e` | p.1 Production Target。Multi-AZの概略 |
| D2 | Architecture_02_EKS_Platform_Reference.pdf | `a20fe7b5b08debfb1162109878e8a9fbac6ee40f88ee9fb2f34821157aa6bc93` | p.1 Cluster、LBC、Gateway、Deployment／ReplicaSetの参照図 |
| D3 | Architecture_Design_Notes_JA.md | `959c8ad85ff13f58d363cc39e2f68b39681dfc70d1a41b8ab29023d0458a86aa` | L7,20,23,26,32,34,41,45–46,69,82,91,93。独立MNG、DB、監査、通信 |
| D4 | ECR_Relationship_Retention.csv | `f541bde66004364c748b2cca361cfcafd5a85598cbd6927dc808b72400340299` | ECR-01〜04。既存ECR依存を消さない |
| D5 | External_Relationship_Retention.csv | `7e66220bb46b850227f8d51a23e66df4e6d911b7b46ffc0661a7f28d6b3397d2` | R1/R3/R5/R15。Controller API、NLB／Pod、ECR・S3、TG |
| D6 | Option_A_Functional_Flows.pdf | `ecd47a64c829cb08d659624006332911cb228a8b39636ba82704ae1f2a277e31` | pp.1–4、特にp.2のAudit/Config配送 |
| D7 | Portfolio_Architecture_Complete_20261212_R5.drawio | `1969c9bbe71b1276d9e467a75971645e5b33b77cf693b09fe768d5abb0476cb3` | p.1 AWS-Terraform — Complete target architecture、§8参照 |
| D8 | Relationship_Matrix_Option_A.csv | `8f88de8242a769db3a55459a1d68e9dc755555f39bebe213974212b25ce0c984` | B001〜315のうち§8に列挙。関係の方向と条件 |
| D9 | Technology_Selection_Matrix.csv | `a3bfd5164f550833a0a2d8e1a981244df21c5b416873565c3750a0ddea4bd7cf` | L5,10,23。Registry OR、Database OR、BMC選択 |

## 4. Fixed Source and Version Baseline

- [takayuki-ishida-engineer/aws-terraform-portfolio • 固定Commit](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/53b654884e472e1f8029566f771d23cb9a6ff5fb)：`53b654884e472e1f8029566f771d23cb9a6ff5fb`。`claude/preimpl-option-c-20261211` は文脈のみ。HEADや別Commitで置換していない。固定ツリー列挙は2,138エントリ、truncated=false。Tree SHA `ec57a5f387478c2b1dec6aad2b5e7db07ddbd8d6` と親Commit `3851c3f6b6ff63f216780f6247ea702ced2748ae` はR1再利用、§7のBlob SHA・§3のSHA-256とは別。
- A11のsecurity-baseline lockでhashicorp/aws **6.72.0**。A12 storageは`~> 6.72.0`、A21子は`>= 6.72.0, < 7.0.0`相当。storage配下の独自lockで同一patchを断定しない。§7 P列は`v6.72.0`の公表Sourceを比較基準に固定し、将来の実選択版は要入力。AWSサービス文書は版固定でない。
- 設計はSTG／PROD基準、DEVは縮小値。26 Root、6 Domain（`logs`, `data`, `ops`, `security`, `backup`, `eks-secrets`）、140 edges／55 interfacesの既存境界、Q3、M2a、Kustomize=false、単一Writer、既存Guard・Approval消費境界を維持。新環境や実値は作らない。

## 5. Existing Evidence Reused

**Existing Evidence Reuse Register**。下記はPREVIOUS_RESEARCH / REUSED_PREVIOUS_EVIDENCE。新たに直接突合した原本はD1〜9、A/B、W/Pを別記。

| 既存ID・位置 | 再利用した結論 | 今回の差分 |
|---|---|---|
| R1 S05/S06、004,011,025、C-R3-01-C | Private Clusterとzonal機能はあるが単一Coreが別に存在 | OD-A01の存続条件、ASGとScheduling責務 |
| R1 S07–10/F03、005,012,024、C-R3-01-B | cross-zone無効のNLBと単一AZ描画は不整合 | AZ集合の伝達・比較、CoverageとRuntimeの分離 |
| R1 S11/S12、006,013,026 | DB隔離とSubnet Groupは既存。fixture経路でAuroraが到達不能 | Reader条件と既存Rootの強い配置制約 |
| R1 S13/S14/F04、008,014,028、C-R3-01-D | DEV限定、Trail同一性、Default Retention衝突 | 製品仕様と実際の受渡し・Provider等の追加照合 |
| R1 S18/S19、015,016,018,021,029、C-R3-01-G | JFrog、Promotion、比較・認可を混同しない | Publisher／Reader／Promoterの互換性と非活性の比較入力 |
| R1 S16/S17、017,019,028、C-R3-01-E | DEV固定ScopeとTransportの区別 | Project・命名・Host・Tenantの束縛境界 |
| R2 RC05-N03、OD-N01/N02、X36、E118/E140（L253,281,313周辺） | A2-S条件付き、既存IGW維持、AZ-local対称性、全Route管理とState不在証明は未成立 | 011/012で対象AZとの整合だけを要求、管理方式再比較なし |
| R6 F01/02/04/05/07/08/10/16/18–22/24、WS01/02/04/06/07/08、CF03/05/07 | Binder、Handoff、Selection、Forwarder、KMS、Ownership等は共有変更境界 | 014,016,017の必要入力と衝突面のみ。候補台帳・Writerの再裁定なし |

## 6. Targeted Additional Research Performed

1. R1で間接確認に留まったD1〜9を直接読み、図の省略、OR、条件付き配送、AZ別実体を区別した。R5の単一アイコンを単一のTerraform Address、実環境の選択、実認可と解釈しない。
2. §7の固定Pathで011〜017のProducer、暗黙の固定値、入力・投影の閉集合、Caller、拒否条件を静的に追った。既存調査で十分なNetwork方式、JFrog製品一般、Helix時刻、Elasticは再調査していない。
3. 014に必要なAWS公式の宛先・権限・Object Lock、Provider該当Resourceだけを追加照合。§9の暗号化Schema相違は専用宛先の利用を直接阻害するため記録した。実コマンドや検証で成否を補っていない。

## 7. Evidence Register

凡例：表のIDを§§8–18の同一ID・Finding行と結合して読む。そこでFact、適用範囲、前回ID、Owner Decision、Candidate・ACG・X、制約を示す。判断の区別：直接要件=O/G/D、固定Sourceの事実=A/B、公式仕様=W/P、差分の帰結=DERIVED_ANALYSIS、未採用の具体化案=PROPOSED_DESIGN。行範囲は固定版の1始まり。リンクは先頭の該当箇所で、右列の別行も同一Blobに属する。

### 7.1 014および共有Path • FIXED_SOURCE / DIRECTLY_CONFIRMED

| ID | Exact Path / fixed URL | Git Blob SHA / Mode | Line・Symbol |
|---|---|---|---|
| A1 | [`infra/modules/audit_logging/main.tf.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/audit_logging/main.tf.json#L16-L32) | `8152e1836121c32be0fbc5588183accb2bc9d416` / 100644 | L16–32,39–140 prepared_configuration・Trail／Recorder／Channel／Status |
| A2 | [`infra/modules/s3_purpose_buckets/main.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/s3_purpose_buckets/main.tf#L34-L167) | `fdc6d4aa4cf9ffa531aa599aa3acb0424e173396` / 100644 | L16–22,34–167,168–341,412–497 S3各this・service_writers |
| A3 | [`infra/modules/s3_purpose_buckets/outputs.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/s3_purpose_buckets/outputs.tf#L1-L34) | `12def9280bc6ba58dc369ca35f2de92cc6104e74` / 100644 | L1–34 buckets／required_kms_key_policy_statements |
| A4 | [`infra/modules/s3_purpose_buckets/variables.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/s3_purpose_buckets/variables.tf#L47-L77) | `c4ec3e3d5b19043bb66c80fe1b0b1382e60b45d4` / 100644 | L47–77,96–173 buckets・SourceArn検査 |
| A5 | [`infra/services/dev/ca-central-1/storage/main.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/storage/main.tf#L35-L91) | `7b0d6ff0ee1c0f0ede692d31119b54c50b1e72fe` / 100644 | L35–91,96–151,197–302 s3_inventory・buckets・両reference候補 |
| A6 | [`infra/services/dev/ca-central-1/security-baseline/audit-threat-boundary.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/security-baseline/audit-threat-boundary.tf#L3-L144) | `bf19830f64f31e4717c46fb58a5c2a37688ff5b1` / 100644 | L3–144,153–210,229–322 audit_threat_design・at_audit_prepared・blockers |
| A7 | [`infra/services/dev/ca-central-1/security-baseline/main.tf.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/security-baseline/main.tf.json#L15-L20) | `97b725624256ca9a241a9e91a1cbe651f945cfef` / 100644 | L15–20,46–51 module.composition |
| A8 | [`infra/stacks/security/main.tf.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/stacks/security/main.tf.json#L23-L32) | `c76ae4c5d318f67576272ae09962abec102720eb` / 100644 | L23–32,53–57,86–95 module.audit_logging |
| A9 | [`infra/modules/kms_key/main.tf.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/kms_key/main.tf.json#L16-L29) | `f8ce1d8074d9b01b55ba2c9ef54ea0e6283fd50f` / 100644 | L16–29,73–87,125–132,170–177 storage_delivery_statements・audit_delivery_key_candidate |
| A10 | [`infra/services/dev/ca-central-1/kms/main.tf.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/kms/main.tf.json#L10-L14) | `cb6e17de619abe03761e944402b2dc8cd97122ff` / 100644 | L10–14,66–105 candidate_interfaces／candidate_resources |
| A11 | [`infra/services/dev/ca-central-1/security-baseline/.terraform.lock.hcl`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/security-baseline/.terraform.lock.hcl#L4-L7) | `8ec623b3780c4dda5764511fa1d06aea96eba3c2` / 100644 | L4–7 hashicorp/aws lock |
| A12 | [`infra/services/dev/ca-central-1/storage/versions.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/storage/versions.tf#L1-L10) | `b7966db81ffb9a856dbe394a50c1a3cd06f4467d` / 100644 | L1–10 required_providers |
| A13 | [`infra/catalog/interfaces/contracts.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/interfaces/contracts.json#L2018-L2278) | `5f38760998952b373f42203e9913be0371cf1a4e` / 100644 | L2018–2278,5740–5755,8093–8125 storage-ref／audit-delivery-ref・dependent edges |
| A14 | [`infra/catalog/ownership.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/ownership.json#L66-L85) | `6699e321f6fa61de519726fad7dc782f547cbba2` / 100644 | L27–35,66–85,407–426,518–574,4422–4430 ownership・FU／Path |
| A15 | [`scripts/ci/draft_interface_binding.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/ci/draft_interface_binding.py#L83-L97) | `48786dbf77ed726cef88a743c07655ed88720d88` / 100644 | L83–97,148–149,230–232,456–471,671–767,1594–1621,1706–1938,1997–2062,4369–4401,4477–4483,4698–4724 Binder |
| A16 | [`infra/services/dev/ca-central-1/security-baseline/operator-contract.tf.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/security-baseline/operator-contract.tf.json#L45-L56) | `7a30678fe7eab65c28ec3ab9253466a11c4f6092` / 100644 | L45–56 CMK・audit確認 |
| A17 | [`infra/services/dev/ca-central-1/storage/terraform.tfvars`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/storage/terraform.tfvars#L19) | `accd61f7d9dc747b0c13fa472ad5eacf68ef0e4e` / 100644 | L19 s3_inventory |
| A18 | [`infra/services/dev/ca-central-1/access/service-identities.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/access/service-identities.tf#L12) | `4d97200aa600a9b13759804aa77219b038d0ee47` / 100644 | L12,39,94–108,149–208 config_recorder・service_execution |
| A19 | [`infra/services/dev/ca-central-1/access/service-permissions.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/access/service-permissions.tf#L334-L388) | `667c872a64d3760c6f60530cea1a4f1704f67fea` / 100644 | L334–388 permissions／AWS_ConfigRole |
| A20 | [`scripts/local-workflow/handoff.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/local-workflow/handoff.py#L502) | `37a959abf2c87f428c6984d93c39a9c4bb6a0d3a` / 100644 | L502,1308–1322,1442,1577,1655 _request・_stage_dependent・network gate |
| A21 | [`infra/modules/s3_purpose_buckets/versions.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/s3_purpose_buckets/versions.tf#L1-L6) | `40161e2058c727e940f5a9689008a6084a961150` / 100644 | L1–6 required_providers |
| A22 | [`infra/services/dev/ca-central-1/backup/backup-boundary.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/backup/backup-boundary.tf#L13) | `c911734dbca8350ae99fc44ed7eb702c9e45fe95` / 100644 | L13,34–54,279 backup_storage_reference |
| A23 | [`infra/services/dev/ca-central-1/data-streaming/streaming-boundary.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/data-streaming/streaming-boundary.tf#L69-L87) | `41889436ce2eb99898d9dcd6cce79f630bc1f4fa` / 100644 | L69–87,235–242,409–416 streaming_storage_reference |
| A24 | [`infra/services/dev/ca-central-1/data-warehouse/warehouse-processing-boundary.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/data-warehouse/warehouse-processing-boundary.tf#L106-L123) | `23898952b2c6e870a5f10a891353d66d68159554` / 100644 | L106–123,167,357,386 warehouse_storage_reference |
| A25 | [`infra/services/dev/ca-central-1/access/main.tf.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/access/main.tf.json#L85-L95) | `b4dbf8427df97b0d4b6cba6c279e7abf4ea3e5bb` / 100644 | L85–95 identity-ref・service_identities |
| A26 | [`AGENTS.md`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/AGENTS.md#L1-L8) | `f5fda22fc8c78bddb453b86b1359dde360608e56` / 100644 | L1–8,606–611,656 既存制約 |
| A27 | [`scripts/local-workflow/root_catalog.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/local-workflow/root_catalog.json#L3) | `79fc50f8f32959c8dc683c59c4dabc78df909214` / 100644 | L3,122–130,301–310 roots |

### 7.2 011–013、015–017 • FIXED_SOURCE / DIRECTLY_CONFIRMED

| ID | Exact Path / fixed URL | Git Blob SHA / Mode | Line・Symbol |
|---|---|---|---|
| B1 | [`infra/modules/eks_platform/compute.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/eks_platform/compute.tf#L37-L58) | `a262bd9545c6bf6b16007116e564ac17bc7da368` / 100644 | L37–58 Core aws_eks_node_group.this |
| B2 | [`infra/modules/eks_zonal_node_groups/main.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/eks_zonal_node_groups/main.tf#L3-L16) | `3b2e4fc1cae65270a69a8a77295a58e5d84454d7` / 100644 | L3–16,23–54,64–109 zonal aws_eks_node_group.this |
| B3 | [`infra/services/dev/ca-central-1/platform/variables.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/platform/variables.tf#L74-L111) | `f3fc18b89b3cc63f163ea5cefc4fc69a6d912bc5` / 100644 | L74–111 subnet_keys／AZ検査 |
| B4 | [`infra/services/dev/ca-central-1/platform-addons/preimpl-eks-addons.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/platform-addons/preimpl-eks-addons.tf#L12) | `dfc6b44187cb6bf9cad081a6663c52385a8a5099` / 100644 | L12,28–85,140–185,201–231 compute_network_reference／zonal_node_groups |
| B5 | [`infra/services/dev/ca-central-1/platform/main.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/platform/main.tf#L15-L31) | `dbcf748d7e25b3666cc065da83c8710c26880aa9` / 100644 | L15–31 module.eks_platform |
| B6 | [`infra/services/dev/ca-central-1/platform/ingress.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/platform/ingress.tf#L1-L14) | `2b2dc84d3ba12fcce6d1b98f0b828428b00ac0c2` / 100644 | L1–14 module.private_ingress |
| B7 | [`infra/modules/private_ingress/main.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/private_ingress/main.tf#L1-L48) | `ac85c65ea812bff30cb421b4f2484707ede4b14d` / 100644 | L1–48 LB／TG |
| B8 | [`kubernetes/tools/common.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/kubernetes/tools/common.py#L101-L121) | `e7f923ddf605c995df7738c570cbe027fef0a5b4` / 100644 | L101–121 入力検査 |
| B9 | [`kubernetes/tools/render.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/kubernetes/tools/render.py#L25-L39) | `2109cc0797b6180c0f98f397de042146d1d3cf1c` / 100644 | L25–39,70,96,144 Helm描画 |
| B10 | [`kubernetes/tools/validate.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/kubernetes/tools/validate.py#L148-L159) | `9b0184102433feeed308ce3131b3e41c08c4fdf3` / 100644 | L137–159,217,288–315 Deployment検査 |
| B11 | [`kubernetes/platform/aws-load-balancer-controller/values.yaml`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/kubernetes/platform/aws-load-balancer-controller/values.yaml#L7) | `3a0b3338041d142f21384f3b3571f7480cd2614e` / 100644 | L7 replicaCount |
| B12 | [`infra/services/dev/ca-central-1/database/main.tf.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/database/main.tf.json#L11-L40) | `b83ef63bba8c006f7850fb0b37123a228a3ee533` / 100644 | L11–40,65–69 configuration／module.rds_postgres |
| B13 | [`infra/services/dev/ca-central-1/database/database-access.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/database/database-access.tf#L86-L149) | `bee8a577c96f82c00bb43baeecd4bde698bcd9ea` / 100644 | L86–149,159–215 aurora_placement_valid／database_configuration_candidate |
| B14 | [`infra/modules/rds_postgres/main.tf.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/rds_postgres/main.tf.json#L16-L20) | `5cd76cd5881fbfc2bb45266ecb3cc4f8214b4548` / 100644 | L16–20,25–100,109–139 fixture・Cluster／Instance／投影 |
| B15 | [`infra/services/dev/ca-central-1/artifactory/main.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/artifactory/main.tf#L89-L120) | `2be9103aa505749fa8bdf5cafe0e87b4e9ba07db` / 100644 | L89–120 OIDC Caller |
| B16 | [`infra/modules/delivery_pipeline/variables.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/delivery_pipeline/variables.tf#L170-L206) | `1a8cc71c022234c371760f9afdd5035b4a050b40` / 100644 | L170–206 application_registry |
| B17 | [`infra/modules/delivery_pipeline/promotion.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/delivery_pipeline/promotion.tf#L12-L53) | `9b97b90b6a6372f08c2244d9ebb03c988b6459a9` / 100644 | L12–53 promotion・ECR |
| B18 | [`infra/modules/delivery_pipeline/main.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/delivery_pipeline/main.tf#L97) | `4be0e2dbed743b858ccec118333dec09ff0686ef` / 100644 | L97,174,251,292–325 CodeBuild配送 |
| B19 | [`infra/modules/jfrog_platform_oidc/main.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/jfrog_platform_oidc/main.tf#L31-L102) | `24934128bc909333fcd4d45881f15b28d8763a97` / 100644 | L31–102,152–176 publish／promote／read・promote_source |
| B20 | [`infra/services/dev/ca-central-1/registry/delivery.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/registry/delivery.tf#L85-L128) | `d81aaa2fc5434cfc8fed8af81f0cfb923fefce08` / 100644 | L74–129 delivery設定 |
| B21 | [`cicd/promotion/selection_contract.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/cicd/promotion/selection_contract.py#L52) | `1a1a8a9204a18bfd679e033daf893b87057776cb` / 100644 | L52,264,296–314,806–811,1007–1033 Selectionと認可 |
| B22 | [`cicd/promotion/release_lock.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/cicd/promotion/release_lock.py#L58) | `9baea56fb78e3694808d2df3b5172d620105a170` / 100644 | L58,104–144,210,407–416,498,582–699,953 Release lock |
| B23 | [`cicd/promotion/promote.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/cicd/promotion/promote.py#L33) | `ce4a3f332ee75d386ebb3bbdc58267180e8f0bbc` / 100644 | L33,114–196 ORDER／plan_scoped／_requests／inspect_promotion |
| B24 | [`infra/services/dev/ca-central-1/ops-automation/operations-boundary.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/ops-automation/operations-boundary.tf#L348-L395) | `77bf68ef084fea52bc4e811545128af2f8110164` / 100644 | L348–395 helix_dispatch・rules |
| B25 | [`infra/modules/event_integration_adapter/variables.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/event_integration_adapter/variables.tf#L195-L222) | `8b510ba669f45f7f576eabf70622d8789b4aac03` / 100644 | L195–222 helix_route検査 |
| B26 | [`infra/modules/event_integration_adapter/main.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/event_integration_adapter/main.tf#L197-L204) | `4704e7cec8c9a1617d44fe8fba67f743207c2510` / 100644 | L197–204 HELIX_ROUTE_JSON |
| B27 | [`infra/modules/eventing/main.tf.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/eventing/main.tf.json#L36) | `fcf4538f758d0bb0d416ace176696792168bf37a` / 100644 | L36,105–112 helix |
| B28 | [`infra/modules/observability_alarms/main.tf.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/observability_alarms/main.tf.json#L32) | `ef5fb20f5cace8746215d86f5200eaeaa897232f` / 100644 | L32 prepared_configuration |
| B29 | [`infra/services/dev/ca-central-1/observability/preimpl-event-integration.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/observability/preimpl-event-integration.tf#L12-L20) | `4a9241e6d8e2c590a5acc846951e0eea8f6d46aa` / 100644 | L12–20,43–65,79–86 adapter／helix_queue_reference_candidate |
| B30 | [`ops/lambdas/event_forwarder/forwarder.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/ops/lambdas/event_forwarder/forwarder.py#L371-L396) | `74e3a6cd2c6553764a482395d69ca99fb379dfcd` / 100644 | L371–396,652 _helix_route |
| B31 | [`infra/services/dev/ca-central-1/platform/outputs.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/platform/outputs.tf#L20-L48) | `7e49c04cf05bc0334eb1a1cd1bf1230b1b398325` / 100644 | L20–48 compute_reference_candidate |
| B32 | [`infra/services/dev/ca-central-1/platform/ingress_variables.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/platform/ingress_variables.tf#L19-L25) | `bf5f24fcccbf4c84a7c153b4f56d8cf716064916` / 100644 | L19–25 ingress_additional_subnet_keys |
| B33 | [`infra/modules/private_ingress/outputs.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/private_ingress/outputs.tf#L1-L32) | `cf8f3a02b929a353a86d8b6ced5f52b132aef5c5` / 100644 | L1–32 private_ingress出力 |
| B34 | [`infra/modules/eks_platform/outputs.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/eks_platform/outputs.tf#L10) | `c12a4f969126f5bff18d9fdb795d4dd75f764997` / 100644 | L10 node_group_arn |
| B35 | [`infra/modules/eks_zonal_node_groups/variables.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/eks_zonal_node_groups/variables.tf#L71-L84) | `76436cb7d2900e70059c60a17096c6d60aa42dc1` / 100644 | L71–84 subnet条件 |
| B36 | [`infra/services/dev/ca-central-1/platform/terraform.tfvars`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/platform/terraform.tfvars#L35) | `04286176392ffb77b75d34cbac72306dd6a9c2e1` / 100644 | L35,50–59,73 DEV値 |
| B37 | [`infra/modules/eks_platform/variables.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/eks_platform/variables.tf#L83-L106) | `f4a3b4961d0a02ab66e42a4344da98600155d8dd` / 100644 | L83–106 node_group |
| B38 | [`infra/modules/eks_platform/addons.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/eks_platform/addons.tf#L23-L32) | `a348e21ed24bee87fc563a37fa6780ea973990c2` / 100644 | L23–32 CoreDNS依存 |
| B39 | [`scripts/local-workflow/k8s_runtime_input.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/local-workflow/k8s_runtime_input.py#L56-L60) | `5e3917725fe608c1c104438c2bdddde8bc4b7e06` / 100644 | L56–60,88–116,202–228 check_outputs |
| B40 | [`scripts/local-workflow/k8s_runtime.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/local-workflow/k8s_runtime.py#L212-L218) | `19d54c1acec1d5f64afd88f227089ea21983d7fb` / 100644 | L212–218 plan |
| B41 | [`infra/modules/private_ingress/variables.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/private_ingress/variables.tf#L27-L54) | `d27f4ccf0b2a3cb7807f7d7dc4857fd1a6493363` / 100644 | L27–54 subnet・TG条件 |
| B42 | [`infra/services/dev/ca-central-1/api/preimpl-rest-private-integration.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/api/preimpl-rest-private-integration.tf#L67-L98) | `b628a700190d98786981efc3bf4a1919ffaeee57` / 100644 | L67–98,148–161,178–236 VPC Link選択・storage_ref |

### 7.3 014 公式一次資料 • OFFICIAL_DOCUMENTATION

サービス仕様はサービスの制約、Policyの例はそのPrincipal・Action・対象の範囲でのみ採用する。記載例が全ての構成に必須、あるいは実環境に適用済みとは解さない。

| ID | AWS公式URL | Section・確認点 | Accession Status |
|---|---|---|---|
| W0 | [manage-delivery-channel.html](https://docs.aws.amazon.com/config/latest/developerguide/manage-delivery-channel.html) | Manage delivery channel（個数、Object Lock既定保持） | DIRECTLY_CONFIRMED |
| W1 | [s3-bucket-policy.html](https://docs.aws.amazon.com/config/latest/developerguide/s3-bucket-policy.html) | S3 permissions（Role、Service-linked role、例示Bucket Policy） | DIRECTLY_CONFIRMED |
| W2 | [s3-kms-key-policy.html](https://docs.aws.amazon.com/config/latest/developerguide/s3-kms-key-policy.html) | KMS permissions（RoleとService Principal、SourceArn） | DIRECTLY_CONFIRMED |
| W3 | [create-s3-bucket-policy-for-cloudtrail.html](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/create-s3-bucket-policy-for-cloudtrail.html) | Account trail向けS3 Bucket policy | DIRECTLY_CONFIRMED |
| W4 | [create-kms-key-policy-for-cloudtrail.html](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/create-kms-key-policy-for-cloudtrail.html) | Trail向けKey policy・S3 Bucket KeyとDecrypt | DIRECTLY_CONFIRMED |
| W5 | [object-lock.html](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html) | Object Lockの仕組み、Retention mode、Versioning、既定保持と個別保持 | DIRECTLY_CONFIRMED |
| W6 | [API_DeliveryChannel.html](https://docs.aws.amazon.com/config/latest/APIReference/API_DeliveryChannel.html) | API DeliveryChannel（name、s3BucketName、s3KeyPrefix、s3KmsKeyArn） | DIRECTLY_CONFIRMED |
| W7 | [object-lock-configure.html](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock-configure.html) | Object Lock設定補助ページ：UNAVAILABLE、判断根拠から除外 | UNAVAILABLE |

### 7.4 014 採用版比較 • OFFICIAL_PROVIDER_SCHEMA / DIRECTLY_CONFIRMED

[hashicorp/terraform-provider-aws v6.72.0](https://github.com/hashicorp/terraform-provider-aws/tree/v6.72.0) の `internal/service/` 以下。ProviderのSchemaや差分判定であり、AWS実リソースの適用結果ではない。

| ID | Path / URL | Git Blob SHA | 行・確認範囲 |
|---|---|---|---|
| P0 | [configservice/delivery_channel.go](https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/configservice/delivery_channel.go#L43) | `e236d43a6f1af4503dc3ba061b6873b1f7415842` | L43–62,91–105 name ForceNew、s3_bucket_name必須、s3_key_prefix・s3_kms_key_arn任意 |
| P1 | [configservice/configuration_recorder.go](https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/configservice/configuration_recorder.go#L47) | `84e4d299d0c8c3a916984c7de59f3236fa39e16b` | L47–50,106,148–166 Recorder名、role_arn、記録設定 |
| P2 | [configservice/configuration_recorder_status.go](https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/configservice/configuration_recorder_status.go#L39) | `ef7b34e555ad1c890bd84c7846503667d6931ffc` | L39–60 nameとis_enabledはChannelとは独立 |
| P3 | [cloudtrail/trail.go](https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/cloudtrail/trail.go#L153) | `72ca94b75e193567d9e087851aca1d04cbb5ae37` | L153,212,230–256 Trailの宛先・KMS・設定 |
| P4 | [s3/bucket.go](https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/s3/bucket.go#L91) | `de58d4d411146cb5c4a0494fe16b766f177f0c03` | L91–94,124–129 name ForceNew、Object Lock true→falseは置換条件 |
| P5 | [s3/bucket_object_lock_configuration.go](https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/s3/bucket_object_lock_configuration.go#L43) | `77265e5f8a0f959a1fa41bd59178ef04a7044bda` | L43–88 ruleとdefault_retentionの階層 |
| P6 | [s3/bucket_server_side_encryption_configuration.go](https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/s3/bucket_server_side_encryption_configuration.go#L46) | `091ae7d16084acef98768465a1736fd66cb638d5` | L46–102、特に84–92 blocked_encryption_types はrule配下 |
| P7 | [s3/bucket_ownership_controls.go](https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/s3/bucket_ownership_controls.go#L41) | `31896fc8526a69b2251f5514713e443286a718f0` | L41–55 OwnershipControls.rule |
| P8 | [s3/bucket_versioning.go](https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/s3/bucket_versioning.go#L47) | `afd35e7092c40a1509b2ee98e556a3cc4dcdc352` | L47–99 versioning_configuration |
| P9 | [s3/bucket_public_access_block.go](https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/s3/bucket_public_access_block.go#L38) | `5a632b89d97dae5214708380e9e48f00eb31087c` | L38–58 Public Access Blockの各属性 |
| P10 | [s3/bucket_policy.go](https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/s3/bucket_policy.go#L40) | `03b4e0d4614b8976d7a3e4a1c35e38bed1afde95` | L40–45 bucketとpolicy |
| P11 | [s3/bucket_lifecycle_configuration.go](https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/s3/bucket_lifecycle_configuration.go#L82) | `9a4625f1a2389f3dcb5fb07abe53a2d654994f79` | L82–135 Lifecycle rule |
| P12 | [s3/bucket_logging.go](https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/s3/bucket_logging.go#L44) | `1e2beec2ee46ea704f04612f5a404f0794a03ac6` | L44–65 bucket、target_bucket、target_prefix |
| P13 | [website/docs/r/s3_bucket_server_side_encryption_configuration.html.markdown](https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/website/docs/r/s3_bucket_server_side_encryption_configuration.html.markdown#L41-L81) | `fa50eb37edc405faaf45c039b43a0cb8391e6902` | L41–62,81、P6のrule内指定を照合（OFFICIAL_VERSIONED_SOURCE） |

## 8. Confirmed Technical Findings

### 8.1 011〜017 Architecture Traceability Matrix / R5 Requirement and Source Mapping

D8=Relationship Matrix。Tは目標関係、Cは条件付きの参照として読む。各行の実装資産を§11、ID・Stateを§12、ACG/Xを§13、環境差分を§14に同じ番号で接続する。条件付き関係の存在から利用中とは認定しない。

| Finding / OD | R5要求・種別・Relationship ID | 適用環境・既存の共通能力 | DEV縮小／意図的Guard | 不足（直接Source） |
|---|---|---|---|---|
| 011 / A01 | D1–3,D7 `rev-az2-note`, `imp-vpc-associations`。B122–124 T：同一Cluster配下でAZ別MNG→ASG→Managed Node、B073/B125は条件、B142/143は別の動的経路 | 上位の常設対象pool。B2/4/35でpurpose×AZのGroupを表現可 | B36 private1だけのCore、Clusterはprivate1/2。B4入力null | B1/3単一GroupはAZ独立にならず、B4は個々の整合であって必要AZの網羅・Coreとの排他ではない |
| 012 / A02 | D2/3/5/7 `imp-flow-0`, `dec9-api`、B056–058 V2、B059は代替、B108–114、外部R1/R3/R15。private経路選択時の各有効AZのGateway IP Target | B6/7/33/41は複数AZとTGを表現可、443→8443。B42は別のVPC Link契約 | 1 AZ/1 Replica、cross-zone=false。M2a、private-only、Admission維持 | B39がAZ集合を渡さず、B8–11で単一AZ・Replica固定。追加Subnetだけでは不可 |
| 013 / A03 | D3/7/9 `rev-db-note`, `dec9-backup`。B140/141 C、B093/206/207/302関連。RDS OR Aurora、TLS5432、Writer経路と条件付きReader | DEV RDS基本、上位Aurora選択時。B12/13にSubnet・Engine・AZ・鍵境界 | fixture専用、M2a、continuous保留 | B14 Aurora定義は存在するがfixture選別で到達不能。正式非活性経路と全参照切替が必要 |
| 014 / A04 | D3/6/7 `rev-sec-cfg`, `rev-bucket-note`, `fin-sec-audit`, `imp-s3-audit`, `imp-flow-2`。B163/164 C Trail/Config→監査目的、B165/174周辺、B291/295鍵 | 全環境で選択時。A2/4はpurpose単位の保護・個別Principalに対応 | DEV監査は未ロック既定。A1/6/8/17非活性、Q3 | 上位監査は既定保持で不可。A1/5/6/13/15の共用前提、P6階層不一致。§10 |
| 015 / A05 | D4/5/7/9 `rev-inline-or`, `imp-flow-3`, `dec9-images`。B313–315 C、B011、B135–137、ECR-01〜04、外部R5。appはECR OR JFrog | 選択時全環境。B15/19は環境別権限を表現 | DEVでBuild/Publish、Mirror別管理。B16排他・認証・閉域 | JFrog上位ReaderのB16/18/20への供給と正式Mappingが不足。B17は代替不可 |
| 016 / A06 | D7 `imp-flow-3`, `dec9-release`, `fin-gov-note`、B002/009–012/313–315は配送文脈。比較器そのものの固有Relationshipなし。承認要件とのAND | DEV→STG→PROD。B21/23は両端と順序を表現 | 非DEV現行拒否、認可未供給時も拒否 | B21とA15のDEV実行検査と共通の完全な証跡比較が未分離。単なる文字列置換は不可 |
| 017 / A07 | D7 `rev-selectn3`、D9 L23、B241 EventBridge→BMCは条件付き外部連携 | 選択時各環境。B24–30の個別Scope検査 | DEVのみ、M2a、dispatch無効、独立Reader必須 | Projectを環境名から逆算、複数箇所にDEV固定。非活性Identityと実Authorityを分離する必要 |

D1のMulti-AZ MNGという概略はD3のAZ別独立記述と合わせて読む。AZ2の詳細省略は実体省略の根拠ではない。D8 B164の`bucket-audit`は元図の論理終点をそのまま記録し、OD-A04に従い物理宛先の差分を明示する。原本に既に二つの物理Bucketが描かれているとは主張しない。

### 8.2 分類台帳（同一Findingの独立条件）

下記列名が分類値。各セルは親IDの補助条件であり、新しいSource候補ではない。後段の表も同じ7件の別軸。

| ID | COMMON_CAPABILITY_ALREADY_PRESENT | PHASE_02_COMMON_SOURCE_DELTA | PHASE_02_NON_ACTIVATED_CONTRACT | PHASE_09_ROOT_OR_OVERLAY_ONLY |
|---|---|---|---|---|
| 011 | AZ別MNG・ASG | 不要なCore複製なし。常設対象の網羅・配置検査 | Core例外と目的別許可集合 | purpose、AZ、容量・taint/toleration値 |
| 012 | NLB/TG・AZ選択 | 投影→Renderer→Validatorの一貫化 | 配置契約・Coverage判定 | Replica、eligible pool、容量 |
| 013 | DB隔離・KMS入力 | 共通入力と参照の一元化 | Aurora正規経路、fixture分離 | Engine、クラス、正式配置、保持 |
| 014 | purpose別S3・既存鍵 | 共有前提切離し、Schema適合 | 独立宛先の閉じた参照対、拒否 | mode、承認済み保持・Identity |
| 015 | OIDC・環境別Role分離 | JFrog読取と配送の接続型 | 実Entitlementなしでは選択不可 | host、repository、secret参照 |
| 016 | Scope型、隣接順、Digest | 比較と認可の分離 | 複数環境の不一致検知のみ | 承認済み環境別登録・値 |
| 017 | Helix個別検査 | 命名・Scopeの共通比較 | 実Transportと切り離した同一性 | Tenant、正式Endpoint参照 |

| ID | EXTERNAL_CONTRACT_REQUIRED | STATE_OR_ENVIRONMENT_CHECK_REQUIRED | OWNER_DECISION_REQUIRED | UNVERIFIED |
|---|---|---|---|---|
| 011 | 承認済み常設pool一覧・隔離条件 | Node/ASG・AZ・既存Address | 例外許容用途の具体リスト、移行時別承認 | Coreへの常設混在有無 |
| 012 | 正規Subnet・AZ・TG・Cluster投影 | 対応版、対象AZ、IPと容量 | 未承認のReplica／可用性値 | 各AZのHealthy Target |
| 013 | Engine/Family、HA・Reader、保持契約 | 既存データ、AZ、Class | 具体HA値、既存制約を変える場合の明示判断 | Writer・failover・TLS |
| 014 | 鍵・Role・Source・保持・証跡 | Bucket、Channel、State、有効Policy | 宛先追加、型・所有境界、切替 | 実Delivery、Policy条件一致 |
| 015 | X09/X10の正式証明 | Entitlement、閉域、対象Repo | 新規権限・構成の採否のみ | 実Pull・昇格 |
| 016 | 両端独立Generation・承認 | アカウント対応、環境登録 | 将来の実認可は別工程 | 真正な比較入力 |
| 017 | X02 Authority・Tenant | Secret世代・実エンドポイント | 実環境解禁は別工程 | 送達・再照合・期限 |

### 8.3 011：Coreと常設Group

**固定事実。** B1のON_DEMAND Groupは`subnet_keys`をまとめる一つの`aws_eks_node_group.this`。B3ではDEVを単一の`active_workload_az`かつNAT一つ、非DEVはそのAZを含む2 AZ以上かつ各AZにNATとする。これは1 GroupのSubnet検査であり、AZごとに別のASGを作る契約ではない。B38がCoreDNSをこのGroupに依存させ、B34/B31はCore ARNを公開する。B2冒頭はCoreを維持した上で常設system/stateful用を分け、動的Application WorkerはKarpenterとする。B36のDEV Coreはmin/desired/max=1/1/2。

**最小差分案。** 同一Control Planeを維持し、Coreは初期の基盤起動・許可された補助機能にだけ使う候補。依存順は配置保証ではなく、常設DNSやGatewayをCoreに依存させてAZ要件を満たした扱いにしない。対象purposeごとに承認済み必須AZ集合と`keys(subnet_ids_by_az)`を一致させる。B4のVersion、Role、Node SG、data CMK、private subnet、名前↔AZ ID、NAT、重複排除を継承し、O-23の適格経路を別途要求。B2のpurpose別Launch TemplateとAZ別MNGを利用し、ASGはEKS管理。別の`aws_autoscaling_group`、Control Plane、重複MNGは不要。常設対象は`topology.portfolio/node-pool`等の許可ラベルへの必須Affinityと、Coreを対象外にする配置検査を対にする。taintだけで許可を推定しない。起動前後のDNS・DaemonSet等の実行可能性、例外一覧、隔離根拠がなければ上位でCore存続を適合認定しない。既存Groupを分割・退役する代替は別承認。

### 8.4 012：有効AZとTarget Coverage

**固定事実。** B6は主キーと追加キーの和集合。B32の非DEV追加集合は空にもできるため複数AZが自動成立しない。B7は内部NLB、TGはIP、TCP、`use_load_balancer_configuration`、traffic-port health check。B33の複数Subnetとcross-zone情報はB39の`INGRESS_FIELDS`（interface_version, scope, target_group_arn, vpc_id, backend_target_port）に残らない。Controller側11項目の単一`active_workload_az`では復元不可。B42のVPC Link用2 AZ以上は独立した制約で、NLBの対象集合そのものではない。B9はLBC/istiod/Gatewayを一つのAZに固定し、B10 L157–158は全DeploymentでReplica 1と厳密nodeSelectorを要求する。

**最小非活性案（概念契約、既存Wireではない）。**

```text
Z = distinct AZ IDs of the exact enabled private NLB subnets
scope + VPC + cluster + target_group_arn + backend_target_port + cross_zone_enabled
+ subnet_key -> (subnet_id, AZ name, AZ ID) + purpose pool + gateway replica count
DEV: |Z| = 1, gateway replicas = 1, name(Z) = active_workload_az
STG/PROD (cross-zone off): |Z| >= 2; replicas >= |Z|; every z in Z requires an eligible pool
Runtime: for every z in Z, at least one currently healthy selected Gateway target in z
```

- B33→B39→B8で既存v1を拡張解釈せず版を分ける。承認済みNetworkと同一世代のprivate subnetから1 AZにつき1 subnet、名前とIDの全単射、VPC・SG・Cluster・TG・Port・cross-zoneを照合。未指定、重複、集合差、mapping不明、保護対象の片側だけに経路がある場合は拒否。Controllerの単一AZ値を全AZに複製しない。
- B9/B10はGateway対象を名前・Namespace・Selector・Service・TargetGroupBindingで結び、既存単一Deploymentを維持する案。上位は許可poolおよび`topology.kubernetes.io/zone`のZ対応名に対するrequired node affinity、同じGateway Podだけを選ぶ`topologySpreadConstraints`（`maxSkew=1`、`whenUnsatisfiable=DoNotSchedule`、`minDomains=|Z|`、対象ノード条件の厳密な整合）とする。採用版・Chartで表現できることは正式前提。未対応なら緩和せず停止。Replicaは正整数、autoscaleするなら下限も同条件。DEVの既存selectorを維持。LBC/istiodは同じValidatorに入るがTG宛先ではないため別の可用性基準、値未承認なら既存検査を外さない。
- Selectorの完全一致、Private Pod、Webhook失敗時拒否、既存Network Policyの単一Deploymentの一意性を検査対象に残す。PodがPendingの場合や退避・更新時の局所欠損は制約だけで防止を証明できない。RuntimeではAZ別のReady Endpointと登録IP、ポート、TG health、rollout中も必要な容量を別々に確認する。cross-zoneを有効化して欠落を隠さない。

### 8.5 013：Aurora選択式の正式な非活性経路

**固定事実。** B12 `configuration.rds_postgres` はM2a null。`selection_legacy.database_engine`との一致、`rds`なら`aurora=null`、`aurora`ならB13の`aurora_placement_valid`。B13は隔離された同一Route Table、2以上の異なるSubnet ID・AZ名・AZ ID、同一VPC・EKS Node SGを要求。`rds_postgresql` / `aurora_postgresql`別にParameter FamilyのMajorを一致させる。B14は`qualified_fixture`を通ったRDSに限定され、Cluster/Instance側も`fixture_configuration`から生成するため、上位Rootを作るだけでは到達しない。

| 対象 | 最小入力・拒否条件（PROPOSED_DESIGN） |
|---|---|
| Root | 現行fixtureと排他的なnullable prepared入力を使い、実入力nullを維持。Engine choiceとapproved scope、identifier, engine_version, instance_class, username, final_snapshot_identifier、native backupを明示。`allocated_storage`は固定Rootで必須だがAurora側で使用しないため専用型で分離、架空値を埋めない。continuousは承認まで拒否 |
| Subnet Group | エンジンやReaderの有無に関係なく上記2 AZ以上。Subnet Group/SG/Parameter Groupはdatabase_access、storage/secret keyはdata/securityの正式参照のみ。直接上書き不可 |
| Cluster | Aurora選択時だけ単一candidate。Aurora PostgreSQL、`multi_az=false`はRDSフラグとの排他であり単一AZの指示ではない。暗号化、管理パスワード、IAM認証、TLS、削除保護、最終Snapshot、整数保持1〜35日を維持。Subnet集合をWriterの配置と同一視しない |
| Instance | `instance_names:list(string)` 非空・空白名なし・重複をset変換前に拒否。`instance_azs:map(string)` のkeysは名前と完全一致、全値は承認済みSubnetのAZ内。非DEVはInstance配置そのものも異なる2 AZ以上。`instance_class`、Subnet Group、AZを同じ選択入力から得る。未指定を自動配置へ落とさない |
| Writer / Reader | 書込み可能なWriterとその接続先が必須。ReaderはR5で条件付きだが、非DEVで現行制約を保つ場合、単一Writerだけの一台案では通らない。追加のfailover対象を含む正式なHA構成が必要。名称順・set順ではWriterを固定できず、Writer/Readerの実役割、昇格後の接続成功は別証跡。具体台数、優先順位、別Read endpoint使用を決めない |
| Consumer | B14 L91,93,99,110,130等の`var.configuration`直参照を含め同一選択結果に束ねる。`database_ref`、`database_identity_candidate`、IAM resource ID、Instance ARN集合、B13 `database_connection_candidate` の整合までが一組。fixtureを許可入力へ昇格させない |

### 8.6 015：JFrogの責任分離

| 責任 | 既存能力 | 不足・共通契約 |
|---|---|---|
| Publish | B19 DEVだけ`publish`、自環境localにREAD/WRITE/ANNOTATE | 下位DEVで一度だけBuild。上位環境にPublishを生成しない。DELETE/MANAGEなし |
| Promote | B19 STG/PROD `promote`が直下環境localをREAD（`promote_source`）、自localをREAD/WRITE/ANNOTATE | 承認済み隣接ペア・同一Digest・署名とAttestation等の同一対象だけ。ECR用B17にJFrog責務を載せない |
| Reader / Cluster | B19 `read`は自local READ。clusterは選択時local/mirror READ、mirror writer別 | CodeBuild読取主体、CI検証主体、Cluster pull、昇格主体の権限を合成しない。Secret ARNだけでは正式なMappingにならない |
| CodeBuild | B16/18/20 DEV DNS host、username、scoped read_token_secret_arn、任意KMS ARN、`<project>-<env>-docker-local/` とpurpose別digest prefix | 非活性Readerは両端のscope・repo prefix・read-only Mapping・鍵を厳密照合。`synthetic-app`/`dbt`に限定、GitOps、public HTTPS不可、JFrog選択時ECR app ARN集合空・`promotion=null`・`release_verify_subjects=null`を維持し独立検証へ接続。Secret値をTerraformに渡さない |
| 供給者 | B15/19 Provider・Repository・OIDC設定候補 | X09/X10のIssuer、対象Claims、Group、実Entitlement・期限、認証済みReader、閉域到達性・検証証跡がない場合は拒否。ECR mirror等の既存関係は保持。認証失敗時に他Role・registryへ自動切替しない |

### 8.7 016：比較は許可ではない

B21 `_promotion_inputs` は`source_scope`, `target_scope`に同一project/partition/region、各account_id形式、隣接ペア、操作側のscope一致、issuer/署名、registry別refと`artifact_digest`の一致を要求する。アカウントの形式一致だけでは正当な環境対応を証明しない。B23のORDERと整合する一方、B21 `_operation_bundle` はDEV限定、`inspect_operation`は非DEVや時点不足でprofile不足扱い、`require_trusted_selection`は比較後も`B10_OPERATION_AUTHORIZATION_PENDING`で拒否する。A15のGeneration/Selection/BundleにもDEV制約がある。

共通化対象は**副作用のない同一性比較だけ**。上位値は登録済みと仮定せず、承認済み両端Scope・環境別Account対応表、Version、Purpose、Selection、Profile、Source/Target Registry Identity・Digest、署名/証明・発行者、Builder、Commit/Tree、世代、時点・有効期限、独立Observation、Blocker集合を相互照合する。飛越し、同環境、降格、別Project、既知でない環境・項目、別Artifact・再Build、部分証跡、古い世代、未認証は拒否。Registryは選択と実参照の一致、Evidenceは出所・完全性、Binderは同一世代の全依存、Handoffは承認済みWriterへの引渡しを担う。比較結果を現行認可Profile、Approval、Journal、実行Tokenとして再利用させない。既存DEV拒否ガードを外して共通化しない。

### 8.8 017：Helix環境別Identity

B29は`expected_scope`にenvironment/partition/region/account_idを渡すがprojectを含めず、B26は`name_prefix`から`-dev`を除いてprojectを復元する。B24/25/27/28/30、A18/19、A15にもDEV固有検査が分散する。Rootのnullable設計と実際に使用できる許可を区別する。

| 境界 | 固定事実と維持・一般化条件 |
|---|---|
| Scope / Name | B30 `_helix_route` v1はaws、ca-central-1、dev、非ゼロ12桁Account、project `[a-z][a-z0-9-]{0,9}`。共通比較では正式projectを独立に受け、環境はdev/stg/prodの承認集合、prefixはprojectとenvironmentの連結と完全一致。region・partitionは現行許可値を既定に保ち任意文字列へ広げない |
| ARN | 同一ScopeのSQS `<prefix>-sqs-helix`、DynamoDB `<prefix>-dynamodb-helix`、EventBridge `rule/<prefix>-eventbus-ops/<prefix>-rule-helix-dispatch`、唯一のcomposite alarm、SNS `<prefix>-eventbus-ops`。許可済み実IDとも一致が必要。table CMK=queue CMK、logs CMKは別、全て対象Account/Region。単なる正規表現一致では受理不可 |
| Origin / Reader | 厳密なDNS host一つ、HTTPS、`/events-service/api/v2.0/events`のみ。送信と読取は異なるSecret ARN、許可されたKMS参照、同一Tenantで別Reader、tenant_id/user_id/principal_id各1〜128文字、`api_version=v2.0/v1.0`、owner/visibility/baseline各receiptの64桁小文字hexと真正性を要求 |
| 役割 | B29→B25/26配線、B24 forward/dispatch、B27/28 Event／Alarm、B30 Runtime、A15 Binderが同一Scopeを比較。現行DEVの実行制約、M2a、Auth順、Baseline、Transport、Timestamp、Budget、独立Readerを維持。X02が実Authorityを供給するまで非活性。対象外modeでHelix入力残存も拒否 |

## 9. Corrected Previous Findings

| Evidence / 旧整理 | 今回の補正・設計上の帰結 |
|---|---|
| R1 011–017は当時OWNER_DECISION_REQUIRED | OD-A01〜07で方針決定済み。§17は残る具体的承認であって方針の再選定ではない。R1の候補表よりAP-08と§§10–13を優先 |
| R1 S05–09 | 既存Coreが1 Groupでも、B2のAZ別機能は実在。Gatewayの障害はReplica定数だけではなくB39の投影で既に発生。NLBのAZ、Cluster subnet、VPC Link subnet、実効Worker AZは同義でない |
| R1 S11/12 | 2 AZの対象はSubnet Groupに限られない。B13 L169の非DEV Instance配置制約はReader条件の省略を許す根拠にならない。D9で候補が示されてもRDSから自動変換しない |
| R1 S14/F04 | AWS禁止は「Object Lock有効 **かつ** 既定Retention有効」。A2は双方を同時に設定する。A1の同一Bucket/Key検査は**両方のpreparedを指定したとき**。A6が一方だけのときも監査を参照することは別問題 |
| R1 S14/F04の追加差分 A2 L71–83 × P6/P13 | `blocked_encryption_types=["SSE-C"]` がResource直下にある。比較対象版のSchemaでは`rule`の配下、`apply_server_side_encryption_by_default`と同じ階層。共通Moduleをそのまま使った適合は認定不可。値を削除せず正しい階層で保持するのが必要条件。全purposeへ作用するため保護対象の独立した変更承認が必要。静的Schema差分であり実行エラーの観測ではない |
| R1 S17–19 | JFrogの上位permissionは一部既存。DEV比較の拒否を誤実装として外さない。Helix Scopeは命名だけでなくSecret/読取・送信分離とAlarm側も横断する |

## 10. Exact Contract and Decision Matrix

### 10.1 LC-03 / 014：AWS Config Compatibility Matrix

W0「Working with the Delivery Channel」L36,43とW5のVersioning/Retentionの記述が根拠。BucketのObject Lock機能、Bucket既定保持、個別Versionの保持・Legal Hold、Lifecycleによる移行・期限は別の制御である。既定保持は新しいオブジェクトVersionに適用される。LifecycleはWORMの代替でない。

| Object Lock | Default Retention | AWS Config配送の評価 | 固定Source / 今回の扱い |
|---|---|---|---|
| 無効 | なし | W0の非対応条件に非該当。成功は別証明 | A2 `object_lock=null` が表現。独立宛先に使うプロファイル |
| 有効 | なし | W0はこの組合せまで一律禁止していない。対応保証と推論もしない | A2/A4は有効化と既定保持が連動し別表現なし。採用不要 |
| 有効 | GOVERNANCEまたはCOMPLIANCEの既定保持あり | **非対応**。日数や書込みprefixでは解消しない | A5上位監査に該当。既定保持を外さずConfigを別Bucketへ |
| 無効 | あり | 前提不整合 | 不正データとして拒否 |
| 不明 | 不明／申告だけ | 適合未確認 | 未取得をfalseに変換しない。独立したBucket読戻しまでBLOCKED |

W0ではAWSアカウント・Region当たりDelivery Channelは一つ。W6では`s3BucketName`が必須、`s3KmsKeyArn`を指定するなら宛先S3 Bucketと同一RegionのKey。Channel名の変更は削除・再作成を伴う。P0もnameがForceNew。既存Account/Regionに別Channelを足す案ではない。プロジェクトは製品上の最低条件より狭く同一Scope・同一Account・同一Region・顧客管理鍵の完全ARNを要求する。

### 10.2 DEV／STG／PRODと監査保護

A5 L96–150の**設計値**。実値・法的保持要件・稼働の証明ではない。非DEVの値があることとRootが稼働していることを区別する。

| 環境 | Audit expiration / noncurrent（日） | 既定保持 | IA / Glacier IR（日） | Config |
|---|---:|---|---|---|
| DEV | 90 / 7 | null | なし / なし | 現行は監査共用を型上表現できるが、正式作成は不可。新設計では選択時のみ独立、勝手に追加・切替しない |
| STG | 400 / 30 | GOVERNANCE 30日 | 30 / 90 | 監査共用不可。独立宛先で別途承認された保持 |
| PROD | 2557 / 90 | GOVERNANCE 365日 | 30 / 90 | 同上。DEV用の既定を流用しない |

**監査の不変条件。** `audit` purpose・既存Identity・防御的Lifecycle・Versioning・Object Lock・既定保持、BucketOwnerEnforced、Public Access Block四属性、logs SSE-KMS、SSE-C禁止、TLS制約、Access Logs、限定Trail Source、既存Readerを維持。A1 L39–69のmulti-region account trail、global service events、log file validation、preparedではReadWriteType=Allのmanagement events、`is_organization_trail=false`を変えない。`enable_logging=false`は現行非活性条件。これをログ取得済み、組織Trail、Data Events有効と扱わない。既存実Trailの停止指示でもない。

### 10.3 Config Destination Decision Matrix

| 案 | 既存設定との整合 | 判断 |
|---|---|---|
| audit共用、prefixのみ独立 | 既定RetentionはBucketの保護。prefixで独立しない。DEVでもOD-A04の独立化にならない | 不採用 |
| auditから既定保持を外す／短縮、Object Lockを無効化 | 保護低下、短縮だけなら非対応のまま。P4の置換・W5の不可逆性とも衝突 | 禁止 |
| `access-logs` | A4 L89–94,143–149のSSE-S3専用ログ受け。Configのlogs CMKとは異なる | 再利用不可 |
| `delivery-failures` | logs CMKが同じでもFirehose失敗用途・prefix/Role・Lifetime・選択が独立、そもそも任意 | 再利用不可 |
| `app-data`, `data-raw/processed/artifacts`, `mtls-truststore` | data/security Domainと固有Reader/Writer・保持責任。混用は最小権限に反する | 再利用不可 |
| 既存の外部専用宛先が正式に証明された場合 | 既存モードの正規記録、所有者・保持・配送・暗号化・鍵・実Identity、State重複排除が必要 | 現資料に該当確証なし。存在を仮定しない。再作成・自動取込なし |
| 既存storage Rootで同一Moduleに専用purposeを一つ追加 | A4のキー・writer型を再利用。監査Bucketと別、logs鍵は条件付き共用、追加Rootなし | **OD-A04を満たす最小案**。以下`config-delivery`は提案する論理キーで実Bucket名・承認済みIDではない |

### 10.4 Minimum Resource and Policy Contract（PROPOSED_DESIGN）

既存`module.s3_purpose_buckets["inventory"]`の内側に限定し、別Module・新Root・別Policy Writerは置かない。A17のnull、非選択時の無生成を維持。正式なcreate判断、専用宛先の承認、Service source、専用保持値、同世代の鍵と入出力契約が全てそろった場合だけ選択可能にする。Source ARNの存在だけで自動生成しない。以下は選択時に対応する**8つの管理Address**の内訳であり、8個のBucketや承認件数ではない。すべてA2の`.this["config-delivery"]`、親は上記Module。

| # | Resource / 公式Schema | 所有・必要値・拒否条件 |
|---|---|---|
| 1 | `aws_s3_bucket` P4 | storage。別purposeで一意・同一Scope、`force_destroy=false`、`prevent_destroy=true`、`object_lock_enabled=false`。既存名の再利用・衝突は拒否 |
| 2 | `aws_s3_bucket_ownership_controls` P7 | BucketOwnerEnforced。個別Bucket ACLリソースを追加しない |
| 3 | `aws_s3_bucket_public_access_block` P9 | block_public_acls、block_public_policy、ignore_public_acls、restrict_public_bucketsを全てtrue |
| 4 | `aws_s3_bucket_server_side_encryption_configuration` P6/P13 | `aws:kms`、同一logs Key ARN、Bucket Key有効、SSE-C禁止を`rule`内で維持。A2の階層差分は前提条件 |
| 5 | `aws_s3_bucket_versioning` P8 | Enabled。既定保持なしとVersioning無効は別 |
| 6 | `aws_s3_bucket_lifecycle_configuration` P11 | 専用の承認済みexpiration/noncurrent/abort/transition。A4既定のnoncurrent 90・abort 7を正式承認と扱わない。未供給時は該当構成を拒否 |
| 7 | `aws_s3_bucket_logging` P12 | 別の既存`access-logs`への`config-delivery/`。受側に追加される限定許可を同一変更境界で扱い、自己記録・循環禁止 |
| 8 | `aws_s3_bucket_policy` P10 | `data.aws_iam_policy_document.this`を単一のPolicyに集約。Config専用service writer、writer Roleの汎用列は空。未承認Readerなし、CloudTrail grantなし |

`aws_s3_bucket_object_lock_configuration.this`は対象外、`eventbridge=false`のため`aws_s3_bucket_notification.this`も増やさない。新規のBackup tier、failure delivery、汎用ACL・Writer・SNS・Channel追加、別鍵は最小案に含めない。Access Logs受側PolicyのStatementとソース集合の変化、列挙順によるSid変化は同一AddressでもPolicy差分。A2 L466–496に従い既存全sourceが保存され、追加分だけが専用prefixに限定されることを比較する。

### 10.5 Principal / Action / Resource / Condition

記号：A=承認済み同一Account、R=対象Region、T=正規のAccount Trail ARN、C=`arn:aws:config:<R>:<A>:*`、BA=監査Bucket ARN、BC=専用Bucket ARN、K=同一Regionのlogs key。下記に実名・実アカウントは含めない。空の`s3_key_prefix`を前提とする。AWSの要件・例と既存プロジェクトの追加条件を別列に分けた。

| 対象 / 根拠 | Principal・Action | Resource | 適用する条件と限界 |
|---|---|---|---|
| Config S3 bucket確認 W1/A2 | `config.amazonaws.com`、`s3:GetBucketAcl`、`s3:ListBucket` | BCのみ | W1でSourceAccountによる制限。A2はStringEquals `aws:SourceAccount=A`、ArnLike `aws:SourceArn=C`。ListBucketはHeadBucket確認に対応し、書込権限と別 |
| Config S3配信 W1/A2/A4 | 同Service Principal、`s3:PutObject` | `BC/AWSLogs/<A>/Config/*` のみ | 上記Source二条件＋StringEquals `s3:x-amz-acl=bucket-owner-full-control`。Bucket権限には当該ヘッダ条件を混ぜない。BA側に新規Config権限を付けない |
| Config カスタムIAM Role W1/W2/A18/A19 | 指定されたRecorder Role、信頼先は`config.amazonaws.com`の`sts:AssumeRole`。対象への配信・確認権限と記録対象の参照権限は別 | Trustは該当Role。配信はBCの限定Path、確認はBC、鍵はK | 同一Accountでは指定Roleによる配送を見落とさない。Roleの実効S3/KMS権限と境界を個別に提出。Service向けSource条件をRoleへ機械転写しない。`AWS_ConfigRole`の記載だけでは配信証明にならない |
| Config KMS W2/A9 | 選択したIAM Role、または`config.amazonaws.com`。`kms:Decrypt`、`kms:GenerateDataKey` | KのKey policy内の`Resource="*"`（当該Key）。Role側Identity policyで全鍵許可にしない | Service分はStringEquals SourceAccount=A、ArnLike SourceArn=C。W2のService-linked Role経路はService Principalが必要。Role向けStatementと共用しない |
| CloudTrail確認 W3/A2 | `cloudtrail.amazonaws.com`、`s3:GetBucketAcl` | BA | 公式の個別SourceArnによる制限。既存A2はArnEquals TとSourceAccount=A。ConfigのListBucketを移さない |
| CloudTrail書込み W3/A2 | 同Service Principal、`s3:PutObject` | `BA/AWSLogs/<A>/*` | 上記とACLヘッダ一致。組織用Pathなし。A6の`CloudTrail/`検索用prefixと許可範囲を取り違えず、検証用Digest出力も保護 |
| CloudTrail KMS W4/A9 | `cloudtrail.amazonaws.com`、`kms:GenerateDataKey*` | KのKey policy内`*` | A9はStringEquals SourceArn=T、StringLike `kms:EncryptionContext:aws:cloudtrail:arn` に対象Account・Trail名固定、Region部分のみワイルドカード。Configにこのcontextを要求しない |
| CloudTrail KMSの他処理 W4/A9 | `kms:DescribeKey`と`kms:Decrypt`は生成と別Statement。既存B08B2はService Principal・SourceArn=T | Kのみ | W4のBucket Key利用時の既存Bucketでの作成・更新に必要なDecryptと、ログ・Digest ReaderのDecryptは別の主体・用途。実呼出主体別の不足は正式確認、Readerに一括付与しない |
| S3 server access logs A2/A4 | 既存`logging.s3.amazonaws.com`、`s3:PutObject` | 既存受側ARNの`/config-delivery/*` | 既存のSourceAccountと正確なSourceArn=BC。これは既存設計でありConfig自身の配信許可ではない |

**重要な保留点。** W1のService Principal用SourceArn例の末尾表記と、W2で明記された`:*`を同一の逐語例として扱わない。A4 L125、A6 L5、A9 L80は`:*`形式を用いる。ここではAの固定制約を保持し、AWSの呼出しで受ける値・Actionごとの成立は正式なPolicy観測まで未認定とする。独自のChannel名を使ったARN、Config固有の未根拠なEncryption Context、未確認Condition、Hardcoded実Accountは作らない。

W1のRole経路、W2の再試行時のService Principal、Service-linked Role時の配送は区別する。RoleのHeadBucketでAccessDeniedがあっても配信可否は別判定。サービス固有の再試行を根拠に自分でActorや権限を差し替えない。選択経路と必要な各Principalの正式証明がなければBLOCKED。A2 L171–341の`aws:SecureTransport`、`s3:TlsVersion`（1.2未満拒否）、別KMS Key・非KMS指定・片方だけの暗号化ヘッダに対するDeny、ヘッダ未指定時のBucket既定暗号化を保つ。個別AllowだけでこれらのDenyや組織・Endpoint条件が解消したとは言えない。

### 10.6 KMS・IAMと6 Domainの境界

- **同じKeyを継続できる条件（DERIVED_ANALYSIS）**：W2/W4/W6に両サービスのため別鍵を必須とする根拠はない。Kが同一Account/Region・承認済み顧客管理鍵、両宛先とChannel/Trailで同じ正規ARN、サービス別Statement・context・Reader・Role分離、所有者・無効化/保持・監査要件が両立し、全consumerの実効Policyが裏付けられる場合に限る。Bucket分離は、Key分離と同義でない。現在のA1では同一Key検査を維持し、両方選択時の**同一Bucket要件だけ**を独立Identity検査へ置き換える案。
- **別Keyの検討が必要な条件**：宛先と鍵のRegion不一致、承認された暗号境界・Reader・鍵管理者・廃止時期の競合、不可分な広域復号権限や組織制約により両立不能な場合。現設計の`keys["logs"]`が単一である以上、別Keyを自動生成したり別Domainへ移すことは不可。6 Domain内の多鍵化も新型・Alias・Policy・所有の再承認が必要であり今回対象外。
- A9 `B08B2TrailGenerate/Describe/Decrypt`と`B08B2Config`は分離済みの候補。予約Sid衝突や既存Policy欠落を拒否し、別DeliveryのStatementを保持。A3の`required_kms_key_policy_statements`は両者共通の`GenerateDataKey* / DescribeKey`だけの不完全なlegacy出力で、ConfigのDecryptや正規Source条件を満たさない。Key policyへ転用禁止。A9/A10のfixture・null条件を解除しない。
- A18で`service_execution["config_recorder"]`候補はService Principal・Account・ArnLike Sourceを信頼条件にする。A19はマネージド権限の候補・未確定のまま。A1が形式上認める標準Service-linked RoleとカスタムRoleのどちらを使うかは、許可されたIdentity提供者が明示する。自動代替はない。

### 10.7 受渡しの最小論理契約

次は提案上の型と不変式。新しいWire名、Schema Version番号、Edge ID、実装Patchではない。既存名をそのまま取れる項目と、追加の専用projectionを分ける。

```text
共同識別: scope(project,environment,partition,account_id,region)
        + producer snapshot / state_identity / selection / profile / consumer commit-tree
既存 audit: bucket_name:string, bucket_arn:string, encryption:kms, kms_key_arn:string,
        object_lock:null|{mode:string,days:integer}, trail_arns:list(string),
        config_source_arns:[], s3_key_prefix:""     [専用化後]
専用 config destination（選択時のみ）:
        purpose:固定の専用キー, bucket_name:string, bucket_arn:string,
        encryption:kms, kms_key_arn:string, s3_key_prefix:"",
        object_lock_enabled:false, object_lock_default_retention:false,
        config_source_arns:[C], trail_arns:[]
共通拘束: status=BLOCKED; activation_permitted=false
        BC != BA; name(BC) != name(BA); ARN(name)一致; key(BC)=key(BA)=K
        全purposeのbucket_name / bucket_arn重複なし; 未知・欠落・旧版との混在を拒否
```

1. **選択・Producer。** A5の`s3_inventory`に対する独立した承認済み選択、保持条件、Config sourceを受ける。A4 `service_writers`はConfigだけ、prefix空、同一Scopeに正規化した一意なCのみ。`audit`にはTrailのみ。選択なしでConfig grantを残さず、旧形式の実配送を黙って剥奪することも禁止する。移行が必要なら停止。A5 L245のlegacy `security-baseline.audit_logging.config_channel_bucket`も、専用宛先がなければ未束縛として扱い、auditへのfallbackをなくす。
2. **閉集合。** A13の`storage-ref`はKMS map 6〜7、buckets 7〜8かつ許可されたキー名のみ。A15 L1723–1743も`audit`ほか固定6＋optional `delivery-failures`＋`access-logs`の正確な集合。A13の`audit-delivery-ref`も閉じたauditである。単にmapに専用キーを追加するだけでは旧7/8件の範囲内でも通らない。新しい**同時承認された版**で選択時だけKMS mapに専用purpose→logsを1つ、bucketsに同purposeを1つ加え、合計7/8・8/9とする案。failureの有無と独立。旧版を黙って拡張しない。
3. **Binder。** 同一のE107/E108の責任を維持する版管理案。A15 `_storage_group`が要求するsource_commit/tree、state_identity、selection_payload_sha256、profile_binding_sha256、consumer_commit/treeの全一致、異なるEvidence参照、Scope、auditのname/ARN、failureの鍵整合に加え、BCと専用詳細の一致、logs domain、Sourceの排他を照合する。片側欠落、異世代、選択外の余剰、旧版のaudit-onlyでConfigを主張した場合は両方拒否。`READY_OFFLINE`は実運用の許可ではない。E109–111・E132には既存Schemaを破壊した全量を流さず、承認済み版別投影または全Consumer同時対応が必要。関連BinderとHandoffの承認がなければ旧版のまま停止。
4. **Consumer。** A6の`at_create_trail`はBA、`at_create_config`はBCだけを参照する。`at_locked`を監査の状態とConfig宛先の判定に分離。`CONFIG_DESTINATION_OBJECT_LOCK_DEFAULT_RETENTION_UNSUPPORTED`は選択したConfig宛先の既定保持が真のときに限定し、不明や旧版は別の入力不足として拒否。監査がロックされているだけで未選択Configを誤判定しない。`at_audit_prepared.config`のbucket_name/arn、key_arn、source_arn、object_lock_default_retentionを同じ検証済みBCから構成する。`false`の定数注入は禁止。A16の`bound`も選択対象の入力・鍵・Roleごとに判定し、既存BA＋KだけではConfigをBOUND扱いにしない。
5. **両サービスの組合せ。** A6の9 mode正確集合・existingの証跡・CSPM依存を維持。両方createでは別Bucket、同一K、互いのSource集合なし。TrailのみcreateならBAのみを使いConfig Resourceを生成しない。ConfigのみcreateでもBCのみを使用し、既存監査Inventoryとの非衝突を照合する。existingは外部証明と独立した実読戻しの対象で同じ資産を再生成しない。disabledは該当create値・配送権限を自動追加せず、CSPM createならConfig disabled不可。nullは非活性。既存の他用途のgrantはこの判定で除去しない。
6. **Stack・Module。** A7→A8→A1で`prepared_configuration`の排他・nullを維持。設計上の環境比較のみdev/stg/prodへ一般化、現行の実行認可は拡張しない。Name、Key、SourceArn、Account、Role、Global type指定、Bucket名↔ARN、Default Retention拒否は各層で一貫。変更が必要な場合はStack型も同時対象。既存synthetic fixture条件は独立保持。Recorderは`all_supported=true`、`include_global_resource_types`を明示、`CONTINUOUS`。Delivery ChannelはRecorderを参照し`s3_bucket_name`と`s3_kms_key_arn`を正規化した専用宛先から取る。StatusはChannelに依存し`is_enabled=false`。Trailの`enable_logging=false`も維持。既存Channelの配送先変更は行わない。

## 11. Source / Function / Resource / Caller Mapping

### 11.1 Exact Path／Function／Resource Register と Producer／Consumer／Caller Register

§7.1–7.2のA/BはPathの一意な外部キー。行ごとに実際の呼出しと、型の上では対応しても正式に接続されていないものを区別する。

| 親ID | Producer / Existing Function・Resource | Existing Caller → Consumer | 成立範囲／接続不足 |
|---|---|---|---|
| 011 | B1/34 `aws_eks_node_group.this`→`node_group_arn`、B31 `compute_reference_candidate` | B5 `module.eks_platform`、B38 CoreDNS依存。B4 `compute_reference`＋`compute_network_reference`→`module.zonal_node_groups`→B2 | B2 `aws_launch_template.this`はpurposeごと、MNGはAZごと。B4 `zonal_node_groups_candidate`あり。nullのため実配備証明なし |
| 012 | B6 `module.private_ingress`→B7 `aws_lb.this`, `aws_lb_target_group.gateway`→B33 `private_ingress` | B39 `check_outputs`→B8 `metadata`、B40 `plan`→B9 `render`／B10 `verify`, `verify_np2b_bundle`。別Consumer B42 | runtime入力は5項目だけ、DEV用。B11の値だけ変えてもB10不一致。B42はnetwork v2・private ingress v1依存 |
| 013 | B12 `configuration.rds_postgres`、B13 `module.database_access["candidate"]`、`database_key_ref`→`database_configuration_candidate` | B12 `module.rds_postgres`→B14 `qualified_fixture`／`fixture_configuration`→`aws_db_instance.this` または `aws_rds_cluster.aurora`／`aws_rds_cluster_instance.aurora`→B13出力 | 選択条件はRoot、資産とIdentity出力は子。fixture以外の経路が欠ける |
| 015 | B15 `module.artifactory_repositories`のrepository_keys→`module.jfrog_platform_oidc`→B19 `platform_permission.promote_source`・Identity Mapping候補 | B20 `module.delivery`→B16 `application_registry`、B18 `aws_iam_role_policy.deploy`／`aws_codebuild_project.deploy`。B17は別のECR側 | 上位の正式な読取Mappingを自動投入する接続ではない。RoleやBuild用OIDCを読取Secretの代用にしない |
| 016 | B22 `validate_one`, `scoped_lock`, `_release_inputs`、B23 `plan_scoped`, `_requests`, `inspect_promotion` | B21 `validate_selection_reference`, `_roles`, `_promotion_inputs`, `inspect_operation`, `_operation_bundle`, `require_trusted_selection`。A15 `_generation_identity`, `bind_selection_profile`, `_bind_bundle`。A20 `_request`は受渡し境界 | 実行側のDEV限定を維持。比較専用の非DEV完結経路は未成立。認可呼出しを増やさない |
| 017 | B29 `module.event_integration_adapter["helix"]`、`helix_queue_reference_candidate`、B24 `helix_dispatch`、B27/28のイベント・アラーム | B25 `helix_route`＋destination→B26 `HELIX_ROUTE_JSON`→B30 `_helix_route`（L652の呼出し）。A15 `_sec_service`、A18/19はIAM接点 | 候補の出力・Rule・Runtimeの入力を同一視しない。正式な依存世代・認可まで未接続 |

### 11.2 014：Root間とRoot内の実際の受渡し

| Producer / Anchor | Interface / Caller | Consumer / 判定 |
|---|---|---|
| A10 `candidate_interfaces.produced.key-ref.value`、A9 `key_ref` | A15 E134、A13 L8115付近、A20 `_stage_dependent` | storage:base `s3_inventory.key_ref`。鍵のIdentityであって配信許可ではない。A20 L1316で`key_ref failure_delivery trail_arns config_source_arns access`が既知構造 |
| A5 `local.buckets`・`module.s3_purpose_buckets["inventory"]`、A2/A3 | A5 `s3_inventory.consumer_bindings` | L244/245ではTrailとConfigの両方にaudit名を出すlegacy表示。受渡しの承認・実環境の接続ではない |
| A5 `storage_reference_candidate` | A13 `storage-ref`→A15 E107、`bind_root`, `_inventory_payload`, `_storage_projection`, `_storage_edge` | storage:base → security-baseline:storage-bound、A6 `security_storage_reference`。全bucket・domain・failureを検査。B10等Kubernetes処理とは別 |
| A5 `audit_delivery_reference_candidate` | A13 `audit-delivery-ref`→A15 E108、`_audit_payload`, `_storage_group` | 同Root対、A6 `audit_storage_reference`。現行は`audit`だけ。`config_destination_compatible`は設定上のlock null判定のみ |
| A10 `candidate_resources.kms_key.audit_delivery_key_candidate`由来のA9出力 | A15 E025は`key-ref`・`comparison_only`。`logs`の鍵・Alias・Trail/Config Source一覧の専用投影とは異なる | A6 `audit_key_reference.logs`。E025を根拠に自動配線済みとは認定不可。正式な専用入力と独立Key Policy証明が必要 |
| A18 `service_identity_reference_candidate.identity_ref`、A19 `aws_iam_role_policy_attachment.config_inventory`、A25 | A15 E026は`identity-ref`・`comparison_only`。A6 L92–105のroles mapとpermission_boundary_arn | `security_identity_reference.roles[recorder_role_key]`。A19 L347でconfig_recorderは汎用inline対象外。正式なRole・境界・配信権限は別に必要 |
| A6 `operator_inputs.service_modes`＋`audit_threat_design`、`at_audit_prepared`→`at_prepared` | A7 `module.composition` L46–51→A8 `module.audit_logging` L53–57 | A1 `prepared_configuration`→`at_trail_instances`／`at_config_instances`。既存のnull Guardの下では作成されない。fixtureではTrailのみが別経路 |
| A1 `aws_cloudtrail.this`、`aws_config_configuration_recorder.this`→`aws_config_delivery_channel.this`→`aws_config_configuration_recorder_status.this` | A1 `audit_resources_candidate`→A8 `audit_threat_resources_candidate` | A6 `audit_threat_reference_candidate`とA16 operator metadata。実行不可、Policy readback待ち |
| A6 `audit_service_reference_candidate` | A15 E112 `_audit_service`、L2029–2030でE107/E108のaudit参照 | external-services:audit-bound向けTrailのみ。Configを流用しない。Security Lakeとのbucket重複排除も維持。E113/v2には拡張しない |
| A5 `storage_reference_candidate`他の消費 | A15 E109/E110/E111/E132、A22/A23/A24/B42 | backup / data-streaming / data-warehouse / API origin。既存v1と目的別用途を維持、専用BucketをBackup対象、業務sink、truststoreへ自動追加しない |

A6現行は`at_locked`を監査の`object_lock!=null`または監査の互換性falseから求め、L193–209でDEVのみ・同一logsと許可Sourceを要求し、L239–245で監査名・ARN・保持をConfigへ再投影する。L286はConfig選択外にもlock由来Blockerが現れ得る。A1 L32だけを変えてもこのCaller側の共用は消えない。A20を通す入力Shape変更は別の保護対象であり、勝手な手入力・remote State読取りで欠落を補わない。

## 12. Architecture and Governance Boundary

### 12.1 State and Resource Identity Impact

下表は静的なAddressの影響。実State有無・差分・無停止性・置換の有無そのものはENVIRONMENT_CHECK_REQUIRED。

| ID | 維持すべきIdentity / Address | 変更・停止条件 |
|---|---|---|
| 011 | `module.eks_platform.aws_eks_node_group.this`、Core ARN、`module.zonal_node_groups[purpose].aws_eks_node_group.this[AZ]`。同一Cluster | 配置比較だけで既存キーを変えない。未選択poolの実体化は新Address。Coreをfor_eachへ変換、purpose/AZ改名、Subnet再割当、既存Group退役ならState・置換・容量の別審査 |
| 012 | 単一`module.private_ingress.aws_lb.this`、`aws_lb_target_group.gateway`、Listener、既存Service/Deployment/TGB名 | 契約追加だけなら移動不要。新Subnet、実Pod更新、TG/Selector変更、AZごとのDeployment分割は別影響。分割案を前提にしない |
| 013 | `module.rds_postgres.aws_db_instance.this["candidate"]`、`aws_rds_cluster.aurora["candidate"]`、`aws_rds_cluster_instance.aurora[name]` | 非活性型のみで変化なし。実RDSとAuroraは別Identity。既存データのあるEngine切替、Identifier/名前キー変更は新資産・移行・復元・保全の別計画。自動State moveなし |
| 014 | `module.s3_purpose_buckets["inventory"].aws_s3_bucket.this["audit"]`を含む全既存purpose、`module.composition.module.audit_logging`配下の全`this["candidate"]`、`logs` KeyとRoleを維持 | 選択時のみ§10.4の新規8 Address想定。監査とログ受側Policyの内容変更は別承認。既存Channelがあれば新Channel追加禁止。P0で宛先/keyはnameと異なりForceNew指定ではないが切替成否は未確認 |
| 015 | JFrog local/mirror、グループとMapping、`module.delivery`配下のCodeBuild・IAM、ECR独立 | 比較型では既存Address変更不要。新環境のRepo、Provider変更、Role付与、既存Mapping置換は外部Inventoryと承認が必要 |
| 016 | 既存Profile、Digest対象、Evidence ID、Release履歴、Approval・Journal | 純比較ではState移動不要。Schema世代変更でDigest/Subjectが変わる場合、既存署名・承認の転用不可 |
| 017 | purpose=helix、既存Queue、Table、Bus、Rule、Alarm、Secret参照とEndpoint | 比較だけで改名しない。実環境・名称・ARN変更は別資産やPolicy/Secret世代の変更となり得る。DEVから流用しない |

**014の置換・移行境界。** P4ではBucket名変更やObject Lock true→falseに置換条件がある。A2のprevent_destroyを外さない。別目的の追加だけで監査履歴のコピー・削除・移行は不要。既存Configオブジェクトが監査Bucketにあれば保護したまま従前のReader/保持/検索性を管理し、履歴集約・監査Bucket退役・名称変更・外部資産引継ぎが必要な場合だけ独立した保持・証跡・移行承認へ戻す。Channel改名はW6/P0で別作成を伴うため行わない。既存配送を変更するなら旧宛先の権限整理、履歴の参照、切替期間の欠落防止と独立した読戻しの計画が必要。今は実施禁止。

### 12.2 Writer Ownership（適格性評価ではない）

- A14 L407–426,518–574ではPR-SのS1=kms_key／kms、S2=access、S3=audit_logging／security-baseline／stacks/securityはEXCLUSIVEの候補。Bucket Policyはstorage、Key Policyはkms、Roleはaccess、Recorder/Channelはsecurity-baselineを論理的な単一責任境界とする。これらはWriterを新たに指名するものではない。
- A14 L66–85の`infra/modules/s3_secure_bucket`は`infra/modules/s3_purpose_buckets`と別Path。現物storageのWriterを隣接名から推認できない。`infra/catalog/interfaces`はINT EXCLUSIVE。A15はR6のCI-INT境界を参照し、A20はA14 L4422–4430のGUARD-01、EXCLUSIVE_MAIN_ONLY、plan段階。AGENTS、Ownership、正式Writer指定とProtected Source個別承認がそろわない限り変更不可。
- 26 Root構成（A27）は現行のstorage/security-baseline/kms/accessを利用して維持可能。Root間の独立State、最小権限・単一Writerは維持する。実装経路が未確認でも設計比較は可能だが、OD-I01のMethod CやOD-I02の計画承認をWriter資格・操作許可に変換しない。最終判断はLC-05とメインAstra。

## 13. Atomic Dependencies and Shared Source

### 13.1 Existing ACG／X Contract Mapping

| ID | 既存ACG・候補との重なり | X接点・共有Source | 26件の外側に残るもの |
|---|---|---|---|
| 011 | ACG-12 RC05-N01/N02のAZ適格性、ACG-07 Cluster Identityは前提に限る | X03/X36、B1–5,B31/34 | Core用途分離・常設Coverageの追加契約。RouteやClusterの移管なし |
| 012 | ACG-12のNetwork証跡、ACG-07 RC02-S04/N01の宛先Identityと隣接 | X03/X36、X10、B6–11,B33,B39–42 | AZ配置・Runtime Input版・Renderer/Validatorの契約。既存候補でTarget可用性は成立しない |
| 013 | ACG-08 RC03-S01の鍵Consumer Inventoryに接するだけ | X03、B12–14 | 非活性DB Engine分岐。鍵台帳に含めて完了扱いにしない |
| 014 | ACG-08 RC03-S01、ACG-04 RC01-S07のTrail management、ACG-03の期限と接する。ACG-09AはAlarm比較だけ | X03/X31、X01、X06とE112、X07はTrailを利用。A1–20 | 専用目的、Provider構造、版別両投影・Role接続は別途の変更対象決定が必要。実効Key Policyの一括変更ではない |
| 015 | ACG-05 RC02-S01応答拒否、ACG-06 RC02-S02/S03、ACG-07 RC02-S04/N01 | X09/X10、B15–20、B21–23 | 上位Delivery Reader/Entitlementは認証応答の拒否だけでは得られない |
| 016 | ACG-06 RC02-S02/S03、ACG-07 RC02-S04/N01、ACG-03 RC01-S03 | X01/X09/X10、A15/20,B21–23 | 現行非DEV拒否部分は重複計上しない。将来環境の独立比較と認可は別 |
| 017 | ACG-10 RC04-S01〜05、ACG-11 RC04-N02、ACG-08 RC03-S04/S05、ACG-09A RC03-S03、I02-AはAlarm識別の接点 | X02/X03/X01、B24–30,A15/18/19 | Scope一般化はPOST、msearch、時刻認証、実Authorityの実装許諾にならない |

R6 L244–253のX区分を継承する。X01は全体の信頼境界、X02はHelix、X03はAWS、X04はPipesのRaw keyでConfigの根拠にはしない。X05 Splunk、X06 Sumo、X07 Datadog、X08 ElasticのNative接続を変更しない。E112のTrail限定・E113保留を維持。X09はJFrog正式Mapping、X10は独立検証・配送。AP-08の38件=24局所＋7外部待ち＋1限定＋6一体保留。詳細対象上限は24＋RC03-S03の09Aのみ1＋既存I02-A差分R3-03-001の1=26件。09Bは条件付き、09C対象外。RC01-S02はACG-02、RC01-S03はACG-03。外部待ち7件とACG-13の6件の解除なし。**SA01が付与する新規正式候補IDは0**。7件を26件へ無断包含せず、必要差分だけメインAstraが別枠の採否・範囲を判定する。

### 13.2 担当間の依存台帳

| Dependency ID | Related Task / Candidate | Exact Input Required・Source | Interface / Required Condition | Impact if Missing | Main Astra Integration Decision Needed |
|---|---|---|---|---|---|
| DEP-A | LC-04 / RC05-N01,N02・RC02-N01 | R2 X36、B4/33/39/42の正規Subnet↔AZ・Cluster/TG世代 | network v2、private_ingress、適格保護AZの完全一致 | 011/012の上位配置判定不可 | 既存Network証跡の適用範囲と新配置投影 |
| DEP-B | LC-04 / RC03-S01・RC01-S07 | A5/9/10/13/15の完全なlogs consumer、両Storage参照、Trail Identity | E107/108同版・同一世代、E112限定、E134・E025/026の責務区分 | 014を片側だけ実装不可 | 専用目的の版移行範囲、他Consumer互換・保護対象 |
| DEP-C | LC-04 / RC02-S01〜04,N01 | B15–23,A15/20の両端Identity・現行拒否結果、署名と独立観測 | Selection/Purpose・同一Digest・Blockerが全消費側で一致 | 015/016は比較のみ、認可不可 | 従来候補の拒否範囲と将来比較を区分 |
| DEP-D | LC-01/04 / I02-A・RC03-S03・RC04-S01〜05,N02 | B24–30の単一Alarm、正規Producer、Route・Reader Scope | 正式Signal Identityと同一世代、ACG-09A比較のみ | 017の正式結合不可 | Registry仕様はSA02。Scope境界との整合のみ統合 |
| DEP-E | LC-05 / 全共有Path | A14/26とR6、特にA2/5/13/15/20の正式Writer・保護対象承認 | 単一責任、変更単位ごとの正規認可 | 仕様が定まっても書込み不可 | 実装者・計画・例外はSA03結果で決定 |

### 13.3 衝突台帳

他担当の結論は未参照。以下は**既存Evidenceと承認要求の接点**で、担当間の回答を推定したものではない。

| Conflict ID / Task / ACG | Exact Source・Evidence | Requirement A ↔ B | Resolution Options / Recommended Resolution | Remaining Decision |
|---|---|---|---|---|
| CF-A / LC-02,04 / 12 | D3,B1–4,B39 | Core跨AZ・単一AZ入力 ↔ AZ独立・Target Coverage | Core移行ではなく役割限定＋既存zonal、版別配置を推奨 | 例外用途・正式AZと容量 |
| CF-B / LC-03,04 / 08 | D8 B164,A1/5/6,W0 | 監査同一Bucket ↔ 既定保持保護 | 弱体化不可。別物理宛先・同一K条件付き | 追加Resource、切替、Policy承認 |
| CF-C / LC-03,04,05 / 08 | A2 L74,P6/P13,A14 | SSE-C拒否維持 ↔ 設定階層が採用版と不一致 | 防御削除不可。rule内の同値指定を別途承認対象にする | 全purpose範囲とWriter |
| CF-D / LC-03,04 / 08 | A13,A15,A20 | 専用purpose追加 ↔ 旧版閉集合・保護Writer | 旧版の暗黙変更不可。両参照同時版管理と互換projectionを推奨 | 正式Schema・承認単位 |
| CF-E / LC-02,04 / 05–07,10–11 | B16/21/24–30,A15 | 将来Scope比較 ↔ DEV実行拒否 | 実Guard解除不可。判定のみ分離 | 正式Mapping、独立Authority |

## 14. Deterministic Implementation Scope

### Shared Module Capability Register / Phase 02／Phase 09 Separation Matrix

変更新設を許可する表ではない。将来の実装担当に判断を委ねず、右端が欠けた範囲を明示的に除外するための境界である。

| Finding | Phase 02：値なしで確定できる共通契約 | Phase 09：Root／Variables／Overlayのみの具体値 | 停止条件 |
|---|---|---|---|
| 011 | 既存zonal再利用、Coreを対象外にする必須配置、全対象AZ照合。Core分割なし | 目的別許可pool、Subnet、AZ、容量、Labelとtaint、同一Cluster | Core用途が隔離できない、常設対象が未承認、Address変更 |
| 012 | §8.4の入力・描画・検査を一組で非活性。DEVの既存1/1を維持 | 対象AZとSubnet、Gateway数、PDB/更新容量、Controller/istiodの別値 | AZ、対応版、Target、Scheduling拘束不明。Validatorのみ緩和不可 |
| 013 | §8.5の型・排他・出力。非DEVの2種類のAZ検査維持 | RDS/Auroraの承認選択、Family、鍵、保持、各Instance名/配置・実数 | 実データのある切替、未承認Reader省略、fixture代用不可 |
| 014 | §10.4–7の独立宛先、同一鍵条件、選択・拒否、投影一貫性、Provider構造の是正条件 | 専用保持・mode・正規Source・鍵/Role・実Identity、個別環境での適用は別承認 | 既存Channel未確定、RoleやWriter不足、旧版混在、既存監査の弱体化 |
| 015 | ReaderとPromoterの分離、閉域・排他、未供給時拒否 | 対象環境専用のRepo、entitlement、Mapping、鍵参照、閉域経路 | ECR代用、汎用Role、未認証のMapping |
| 016 | 順序・同一Digest・両端同一性・証跡比較と拒否のみ | 実際の環境登録・正式Identity・Profile配布 | 実AuthorizationやApprovalへの暗黙昇格 |
| 017 | Project/Environmentを独立入力にしたScope比較、全経路で命名・Reader整合 | 各環境のHost・Tenant・Secret参照、AlarmとQueue対応 | X02未供給、Baseline・時刻・排他・送受分離不足 |

014の最小変更は、①既存防御とProvider階層を整合、②専用purpose・保持・Policy・出力をstorageで一貫化、③Catalog・Binderと両端の版を一致、④security-baseline/Stack/Moduleで宛先を分離して候補・拒否理由まで整合、⑤必要なKMS・IAMの正規入力のみに束縛、という**論理的に閉じた集合**。段階ごとに実行・配備する指示ではない。一箇所だけ成立しても完成認定しない。A20の既知構造変更、A9の実効Policy追記、A18/19の権限追加は承認なしにこの集合へ含めない。既存入力だけでは必要値を運べないなら成立は保留。変更対象ファイルの最終列挙・Atomic順序・書込権限をここで確定しない。

## 15. Deferred and Excluded Scope

- 011〜017で非DEVを表現できることと、非DEVのRoot・実値・登録・Deployを行うことは別。実ノード増設、NAT/Firewall/IGW/Route変更、Cross-AZ fallback、実DB切替、既存Bucket・既存Policy更新、Config/Trail有効化、Secrets取得、Vendor連携、実Promotionは禁止範囲。
- A2-SはShared Public Route Table、既存IGW default、Protected Returnを同じinline管理へ置く条件付き方針のみ。Standalone State不存在・全所有・未管理除外・Identity維持・対称経路・正式Binder/Readback・Writer承認がそろうまで変更しない。DEVは1保護AZ/1 NAT。R5との新たな管理方式の矛盾は本範囲で確認していない。
- ACG-09Cの実効KMS Policy、未承認Domain、外部待ち7件、Elastic ACG-13の6件、Pilot、実装Patch、テスト、CI/CD、Publication、Batch 12A/12Bは対象外。既存Specの過去の承認やFixtureを今回の権限に読み替えない。

## 16. External / Environment / Runtime Dependencies

### 16.1 Remaining External Inputs

| 種別 / ID | 正式な提供者 | 必要な非秘密入力・解除条件 | 欠落時のSource影響 |
|---|---|---|---|
| EXTERNAL_CONTRACT_REQUIRED 011/012 | Platform／Network Owner、独立Network Reader（X03/X36） | 承認済み常設purposeと例外、Cluster、AZ名・ID対応、private subnet、Worker、NLB・TG、対応Kubernetes/Chart、AZ-local保護と容量 | 既存zonal能力まで。Coverage判定・上位配置は未束縛 |
| EXTERNAL_CONTRACT_REQUIRED 013 | Database・Security・Backup Owner | 選択とFamily、許可AZ、暗号鍵とSG、HA/昇格目標、保持、Reader要否、移行の有無 | 型と拒否のみ。Class・台数やdummy値で埋めない |
| EXTERNAL_CONTRACT_REQUIRED 014 | Storage／Compliance Owner | 区分、保持・消去基準、既存履歴、専用目的、ログ・Reader、対象Channel、各service mode、所有・変更境界 | 既定値で専用宛先を生成しない |
| EXTERNAL_CONTRACT_REQUIRED 014 | IAM/KMS/Security Owner、独立Reader（X03/X31） | customer-managed logs KeyとAlias・世代、全Grant/Key Policy・境界、正規Role種別、Recorder信頼・配送権限、完全なTrail/Config Source | E025/026の比較だけで完成にしない。同一鍵成立とRole実効性を保留 |
| EXTERNAL_CONTRACT_REQUIRED 014/016 | Interface・Authority Owner（X01） | 正式Schema、署名・Issuer、Selection、Consumerの原本識別、現行性、失効、完全性、独立した受領条件 | E107/108の両方を閉じる。新規権限なし |
| EXTERNAL_CONTRACT_REQUIRED 015/016 | JFrog・CI/Security Owner（X09/X10） | 実製品版・Provider・Repository、Group/Mapping・期限、同一Digest・Artifactと署名/証明の独立観測、両端Release履歴 | 代替権限禁止。比較成功・配送・昇格不可 |
| EXTERNAL_CONTRACT_REQUIRED 017 | BMC Tenant Owner・独立Reader（X02） | 実版、Endpoint/Entitlement、Reader/Writer、Scope、Baseline、発行元、排他・調停、期限・処理上限 | 非活性の同一性比較のみ。実Authorityと送信は保留 |

### 16.2 014 Formal Evidenceの最低単位

以下は必要証跡の定義であり、読戻しの実行や新しいAPI呼出し指示ではない。各行に対象Scope、source/consumer Commit・Tree、State identity/世代、観測時刻・失効時刻、独立Reader・Issuer、原本のDigest・証跡参照、採用Version、完全性・選択条件、既存承認Subjectとの一致が必要。非秘密のメタデータのみ。構成・OFFLINE・実観測を混在させない。

| 区分 | 証跡・比較項目 | 合格の必要条件 |
|---|---|---|
| ENVIRONMENT_CHECK_REQUIRED | 正式な既存資産台帳、Account/Region別Channel・RecorderとTrail、既存Bucket・Reader・Role・Key、WriterとState管理範囲 | 一意、既存管理と非衝突、無断置換なし。存在不明を不存在と扱わない |
| ENVIRONMENT_CHECK_REQUIRED | A11/12/21の実選択版、承認された入力版、E107/108・E134・Key/Identityの由来 | 固定比較版との対応、閉集合・世代・Scopeの完全一致、未登録Pathなし |
| RUNTIME_EVIDENCE_REQUIRED | S3のBA/BCそれぞれの所有、Region、Versioning、Object Lock有効状態と既定mode/日数、Lifecycle、暗号化鍵、Bucket Key、SSE-C、ログ、BOE、Public Access Block、Bucket Policy | 監査保持の後退なし、別物理Bucket、BCに既定保持なし、意図しない読み書きや暗号化例外なし |
| RUNTIME_EVIDENCE_REQUIRED | Key Policy・Grant・IAM Trust・Attached/Inline・Boundary・組織/Endpoint・失効条件、実Service呼出しのPrincipal、SourceArn/Account、対象ARN、暗号化context | 役割別に必要最小範囲が成立。拒否の隠蔽、資料にないConditionの推測、Actor違いなし |
| RUNTIME_EVIDENCE_REQUIRED | Channelの唯一性、正規宛先・KMS、RecorderのRole、記録範囲、Global指定、Status、配送結果と対象オブジェクトVersion・暗号化・時刻・Scope | 正式に選択した履歴・Snapshot等について配送側と宛先側が一致。Statusのみ、空のBucket、fixture、CLI例、再試行見込みでは不可 |
| RUNTIME_EVIDENCE_REQUIRED | CloudTrailのAccount、multi-region、global、管理イベント、ログ検証、ログ/Digest実配送、鍵、保持、保存済み履歴と独立Reader | 変更前後の保護、履歴連続性、可読性に後退なし。Configの成功で代用しない |

**他のRuntime残件。** 011/012はASG別実Subnet、Node・Pod・Endpoint・Target Healthと障害時容量、013は実Writer/Reader、TLS、鍵、Backup・昇格時接続、015/016はRegistry両端とAdmissionまでの同一Digest・独立署名証明、017は正式な送信・独立readback・認証順と照合の実績。いずれも未取得であり、この調査で取得しない。

## 17. Remaining Owner Decisions

承認済みOD-A01〜07を再質問しない。以下は判断の発生条件で、実装担当の裁量としない。既に正式資料で供給されている値はその原本を使い、空白を推定で埋めない。

| 親ID | Owner／メインAstraに残す事項 | 判断がない場合 |
|---|---|---|
| 011/012 | Core例外用途の明示、目的別数・更新中の可用性目標、新投影版、例外的に既存Addressへ影響する場合の独立承認 | DEV維持、上位値・移行なし |
| 013 | 既存2 AZ制約内のHA・保持・Reader・昇格条件、実データ移行時の別承認。単一Instance例外は変更要求がある場合だけ | 条件を緩めず非活性 |
| 014 | 専用purpose名・Resource追加、環境別Retention/Lifecycle・既存履歴、Role種別、鍵共用の正式根拠、旧版との移行境界、Provider構造是正、両参照Schema、対象Path・Writer、実切替の個別許可 | 監査不変。Configを共用へ戻さずBLOCKED |
| 015/016/017 | X09/X10/X02の正規契約と環境別対応、将来の認可段階・例外が必要な場合のOwner判断 | 未登録環境・代替Role・実Authorityを許可しない |
| 全件 | 既存26件に含まれない差分の個別スコープ化、Protected Source・Writer・実装認可。OD-I03はLC-05後の別判断 | 本報告は調査成果物のみ |

## 18. Acceptance Criteria Evaluation

| AC ID | Status | Evidence | Remaining Condition |
|---|---|---|---|
| AC-SA01-01 | SATISFIED | §§8,10–14。011〜017の7/7、014はLC-03と同一 | 実装採否は別 |
| AC-SA01-02 | SATISFIED | §§3,5,7。D1–9直接確認とR1/R2/R6既存Evidenceを分離 | 図・設計を実環境証明にしない |
| AC-SA01-03 | SATISFIED_FOR_SOURCE_ONLY | §§8.2,11,14。zonal能力と配置値、DB型と値などを分離 | 上位Root・実配置は未供給 |
| AC-SA01-04 | SATISFIED | W0–6、A1/2/5/6、P0/4–6/13、§§9–10 | 実Delivery・Header/Policyの成立は未証明 |
| AC-SA01-05 | SATISFIED_FOR_SOURCE_ONLY | §10.2–7。監査不変、専用purpose、8 Addressの最小設計 | Resource追加・保持値・Policyと切替は未承認 |
| AC-SA01-06 | SATISFIED_FOR_SOURCE_ONLY | §§11–13、A14/26/27。26 Root、6 Domain、Address、Writerの影響を特定 | State・Writer資格は未認定 |
| AC-SA01-07 | SATISFIED_WITH_EXISTING_EVIDENCE | O AP-08、R6、§§13,15。26件の接点・別枠・保留を分離 | 最終的な変更対象はメインAstraが決定 |
| AC-SA01-08 | SATISFIED | §§13.2–3,16–17。正式入力、提供者、停止条件、残判断 | 外部入力・Governanceの供給自体は未完了 |

評価数8件＝SATISFIED 4、SATISFIED_FOR_SOURCE_ONLY 3、SATISFIED_WITH_EXISTING_EVIDENCE 1。判定対象は**限定調査の必須出力**。実施承認や実運用の合格件数ではない。

## 19. Errors, Limitations and Unverified Items

- 管理ZIP内の必須9原本は取得済み。D8の配送先と専用化後の物理対応は本報告での設計差分で、図や台帳は変更していない。R3-02/06旧版は扱わない。R3-01の他担当部分を新たな調査範囲にしない。
- W7の補助ページは取得不能。W0/W5の明記により禁止の積条件と既定保持の区別は可能だが、ロック有効・既定なしの動作保証はしない。W1/W2のSourceArn表記差は§10.5に保持。P6で確認した構造相違は静的所見。実際のProviderによる成否、環境別選択版、AWS側挙動はUNVERIFIED。
- Batch 11A、11B-1/2、過去Round 1/2の個々の実装・統合監査原本、OD-R01〜09の全原議、Protected Source個別承認・Approved Writer Rulesの全版はこの限定調査で独立再取得していない。必要部分はO/G、固定Source、R1/R2/R6の適用済み条件まで。特に既存保護Pathの追加許可、実装者の適格性、旧承認の継承を原本未確認のまま認定しない。
- §16の既存State、実資産・経路・実効IAM/KMS・正式な外部契約・実配送は本範囲外。未確認を成功／不存在に換算しない。新規Schemaや設定例は提案のまま。実承認、Implementation Authority、Governance Authorityの解除を伴わない。

## 20. Final Research Status and Handoff

**RESEARCH_COMPLETED — SA01 / LC-02・LC-03**。011〜017の7件とAC 8件を収録。014は監査Bucketの保持条件を維持した独立宛先と既存logs鍵の条件付き共用を軸に、成立に必要な受渡し・権限・保護・未確定入力を示した。既存26件への追加採用、実装、State操作、Activationの決定ではない。

引渡対象：`Batch11B_FinalClosure_SA01_LC02_LC03.md`（独立Markdown、UTF-8 without BOM）。成果物共有の成否はファイルの実受領で判定する。最終統合先はメインAstra。**SOURCE_INCOMPLETE / RUNTIME_NOT_VERIFIED / Implementation Authority CLOSED / Governance Authority CLOSED**。

<!-- END SA01 LC-02 LC-03 -->
