# Research Round 3 — R3-06 / SA06
## 1. Execution Status
`RESEARCH_COMPLETED_WITH_OPEN_CONTRACTS`（SA06の読取専用再調査）。第3回の旧SA06成果物は `RECOVERY_FAILED`。本書はOwnerが今回のみ承認した再調査の成果物であり、旧報告原文を回収・復元したものではない。ほかの担当の採否・再評価は行っていない。固定Sourceのみ照合し、成果物のMarkdown以外は変更しない。Phase 02 / Batch 11B: `SOURCE_INCOMPLETE`。Runtime: `RUNTIME_NOT_VERIFIED`。Implementation/Governance Authority: `CLOSED`。実装、テスト、CI、Git更新、実環境照会、承認消費、移行なし。

## 2. Assigned Scope
I08の31候補 / 11 ACGを対象。ACG-01〜08・10〜12。ACG-09（RC03-S03）・ACG-13（RC06-S01〜S06）は共有Source/Interface/Dependencyの接点のみ、保留のまま。アーキテクチャ全体、Route管理方式の採否、Primary SNS個別契約、Elastic詳細、実装経路の能力調査はそれぞれ他担当。ここでは実装担当を割り当てず、将来のファイル単一Writerに必要な境界のみ提示する。

## 3. Reference Documents and Source Access
| ID | Source / URL・位置 | 取得区分 | 証明対象と限界 |
|---|---|---|---|
| P01 | [MASTER INSTRUCTION — DOTS v1.2](https://chatgpt.com/library?file_id=libfile_fde3_f-acfc545dad7081918466a03703f5eecb_2aa3ae31939481919b89dabd59f0b318&account_id=personal) 全1677行、§3–8、14–18 | 取得済み、Owner再添付 | 固定基準、AP-04/05/06・OD-R01〜09/OD-N01/02の適用、31+7候補数。権限発行や旧報告回収の証明ではない。 |
| P02 | [AWS_Terraform_Portfolio_MASTER_POLICY_20261213_v19_1.pdf](https://chatgpt.com/library?file_id=libfile_fde3_f-a519df15c9bc8191a0c2a5da23c2b87f_2aa3ae31939481919b89dabd59f0b318&account_id=personal) §04/04A/04B/06A、O-23、Protected Scope（PDF抽出L396–426、L457–475） | 取得済み | 別承認、単一Writer、非活性、DEVでもFail-closed。個別許可・実構成は証明しない。 |
| P03 | [Batch 11B-3 FINAL v1.0](https://chatgpt.com/library?file_id=libfile_fde3_f-2a8ac8d0f9d48191bf893b0a4858946c_2aa3ae31939481919b89dabd59f0b318&account_id=personal) §4–6 / Appendix A–D、Part II | 取得済み | 20単位、15 Findings、X01〜10、現行Candidateの親仕様。文書の指定SHA-256は `857b7a76a2d352ce3bc9ae455c6c38ca201964732cd92384257e64bbccdcb581`（原本bytesで再計算していない）。旧実装許可は継承しない。 |
| P04 | [dots調査結果Part2.md](https://chatgpt.com/library?file_id=libfile_fde3_f-cdc7ffa4f0548191b33c6a0684775c5f_2aa3ae31939481919b89dabd59f0b318&account_id=personal) 全5321行、各RC01〜06 | 取得・前回Evidence再利用 | 既存候補の局所契約と外部依存。公式再確認済みと混同しない。 |
| P05 | [Portfolio_Architecture_Complete_20261212_R5.drawio](https://chatgpt.com/library?file_id=libfile_fde3_f-949c122800608191b078ae8be57e6c7d_2aa3ae31939481919b89dabd59f0b318&account_id=personal) page 1 “AWS-Terraform — Complete target architecture”；AZ1 L17、NAT L271、AZ2 L364 | page 1現物参照＋P01 | 目標配置とOwnerの読み方。実Cardinality、State/AZ ID・有効な対称経路とは別。 |
| P06 | [AWS_Terraform_Kubernetes_Portfolio_CURRENT_20261212_R5(1).zip](https://chatgpt.com/library?file_id=libfile_fde3_f-adaf79dd7d6c81918cf944dd452f1d9d_2aa3ae31939481919b89dabd59f0b318&account_id=personal) | メタデータ取得・原文未取得 | ZIP内容はテキスト取得不可。下記9点はZIP内原本を未確認。P01とP05に依存しない固定Source比較は継続。 |
| P07 | 第1回担当報告／統合監査、第2回実行指示・統合監査／I08評価 | 既存P01・P03・P04の引継ぎによる再利用、統合監査原文の個別再取得なし | 既存採否・CR対応の出典を分離。前段の個別受入や原本一致を新たに認定しない。 |
| P08 | Batch 11B-3 Codex実行結果 | 固定コミットとP03から差分・前提を照合、独立実行ログ未取得 | 15 changed files（GitHubコミットファイル一覧）自体はSource情報。実行・成功・現在権限の証拠ではない。 |

P06の未取得原本：`01_DESIGN/Architecture_01_Production_Target(1).pdf`、`Architecture_02_EKS_Platform_Reference.pdf`、`Architecture_Design_Notes_JA.md`、`Relationship_Matrix_Option_A.csv`、`External_Relationship_Retention.csv`、`ECR_Relationship_Retention.csv`、`Option_A_Functional_Flows.pdf`、`Technology_Selection_Matrix.csv`、`Portfolio_Architecture_Complete_20261212_R5.drawio` のZIP内版。影響は、設計図以外の正式Flow／Relationship／製品選択・Retentionの強い結合主張ができないこと。各Fileの正確なZIP内入力、実装時のEnvironment別Root/Overlay/Manifest契約は別途照合対象。

## 4. Fixed Commit Verification
- [Git metadata](https://api.github.com/repos/takayuki-ishida-engineer/aws-terraform-portfolio/git/commits/53b654884e472e1f8029566f771d23cb9a6ff5fb) の commit: `53b654884e472e1f8029566f771d23cb9a6ff5fb`、parent: `3851c3f6b6ff63f216780f6247ea702ced2748ae`。
- [Git tree](https://api.github.com/repos/takayuki-ishida-engineer/aws-terraform-portfolio/git/trees/ec57a5f387478c2b1dec6aad2b5e7db07ddbd8d6?recursive=1) の tree: `ec57a5f387478c2b1dec6aad2b5e7db07ddbd8d6`、recursive entries: 2138、truncated: false。Blob SHA/Modeは§7の各Tree行と同Refの取得結果の照合。Branch名は指定入力 `claude/preimpl-option-c-20261211` として保持し、現行HEADの代用なし。
- このTreeのIDを実装環境のHEAD／Index／Worktree、現在権限やPolicy履行と同一視しない。ファイル内容SHA-256・Binding Digest・Git Blob SHAも互換ではない。

## 5. Reused Previous Evidence
| ID | P04位置（行） | 再利用事項（独立実測ではない） |
|---|---|---|
| R01 | 79–249, 254–828, 895–903 | RC01 AppDynamics/Sonar/Vendor Host/DDの型、呼出順、役割・期限・Visibility。不明な商用API/Reader・外部契約は保持。 |
| R02 | 4558–4561, 4875–5079, 5133–5139 | RC02 JFrog、Artifact、Promotion、E055/E057、Argo。Attestationの存在とPolicy成功を置換しない。 |
| R03 | 3054–3068, 3339–3505, 3602–3608, 3666–3702 | RC03 KMS、Grant、SQS、Pipes等。U31／U41の独立未確定を保持。 |
| R04 | 2449–2457, 2470–2750, 2859–2876 | RC04 Helix版・意味・入力・Runtime予算。正式Tenant実契約は未確認。 |
| R05 | 4089–4169, 4175以降、4322–4327 | RC05非空・Placement・Domain型、X36、C01/02/03/06、R00/R01〜R23。 |
| R06 | 1130–1135, 1949–2039, 2240–2246 | RC06の共有TrustedHandoffHost/Binder、E113とDetection comparator分離。担当範囲外のScopeは再調査せず。 |

## 6. Newly Investigated Delta
| ID | Delta | Evidence | なぜ実装担当に独自判断を残すか |
|---|---|---|---|
| I08-D01 | CORRECTED | F01 L4487,4543,4575–4579 | `context_anchor`と`prerequisite_anchor`はすでに分離。P03旧指摘のまま再実装してはならない。すべてのCallerにRuntime Proof成立という意味ではない。 |
| I08-D02 | REFINED | F01 L3552–3698 / F10 / F20 | Domain Policy集合比較は既に一部存在。新規集約器ではなく、各Purpose・実Docの供給とDomain集合の差分だけを固定する。ACG-09のPrimary意図はここで確定しない。 |
| I08-D03 | REFINED | F02 L698–836,954–1080 / F03 L350–424 | Stage 2のSecret取得認可、VersionId、Approval非消費、最終Subjectの確定、単回claimを別段階として照合する契約が不足。裸のCallbackや新しいJournalでは置換できない。 |
| I08-D04 | REFINED | F04 L635–664,806–857 / F05 L138–208 / F11 L122–236 | Promotion両側のRef分離は既実装。Blockerの妥当な両側伝播のみ再設計候補。Bootstrap readbackは各Producer世代を混ぜない。Argo ARN変更はcurrentの両側に限定する。 |
| I08-D05 | CONFIRMED | F07 L366–427,642–662 / W01–02 | CloudWatch EventBridgeのタグ伝播でDetail追加Fieldが生じ得る。Source閉集合はこれを許容しない。タグ設定の存在だけでタグ伝播実効値を推定しない。 |
| I08-D06 | REFINED | F01 L2611–2696,3703–3733 / F12 / P01 §5 | 空Private/Pathsを比較成功にしない。既存AZ間Public Table条件はそのまま残し、目標の共有/分離構成選定・正のMulti-AZ Proofを独断で解決しない。 |
| I08-D07 | CONFIRMED | F01 L3516–3538および同Path全域の参照検索、F21 | `_pipe_key_context`の定義はあるが当該ファイル内の実呼出は見つからない。Repo全体で絶対未使用とは主張しない。未承認Raw contextに正の結果を与えない。 |
| I08-D08 | REFINED | F01 L5154–5392 / F02の既存Host / R06 | Elastic v1比較/Transportはv2 Evidence authorityではない。ProviderやDecoderに同じ文書利用許可を推定しない。共有Digest・Profileに別規則を追加しない。 |

## 7. Evidence Register / Exact Path・Blob・Mode
F01〜F26はすべて固定Commit Source。表の位置は調査した関数・契約の代表位置。各パスへのリンクは固定Refのみ。下記の取得は実Callerが実稼働した、Writer権限・Vendor契約が実在した、という証拠ではない。候補に関係する機能は§10/11のF-IDから追える。

| ID | Exact Path・URL | Base Git Blob SHA | Git Mode | Evidence位置（行または構造） | 取得 |
|---|---|---|---|---|---|
| F01 | [`scripts/ci/draft_interface_binding.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/ci/draft_interface_binding.py#L1498-L1590) | `48786dbf77ed726cef88a743c07655ed88720d88` | 100644 | 1498–1590; 2566–2696; 3462–3999; 4477–4636; 5102–5495 | 固定Tree/取得Blob一致 |
| F02 | [`scripts/local-workflow/handoff.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/local-workflow/handoff.py#L638-L858) | `37a959abf2c87f428c6984d93c39a9c4bb6a0d3a` | 100644 | 638–858; 862–1107; 1379–1540 | 固定Tree/取得Blob一致 |
| F03 | [`cicd/security-lake/configure_datadog_subscriber.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/cicd/security-lake/configure_datadog_subscriber.py#L83-L117) | `678a0c3c9d8436aa7e2fdd6caade688b09ad248a` | 100644 | 83–117; 192–271; 273–439 | 固定Tree/取得Blob一致 |
| F04 | [`cicd/promotion/selection_contract.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/cicd/promotion/selection_contract.py#L296-L387) | `1a1a8a9204a18bfd679e033daf893b87057776cb` | 100644 | 296–387; 453–752; 806–1019 | 固定Tree/取得Blob一致 |
| F05 | [`cicd/promotion/promote.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/cicd/promotion/promote.py#L138-L208) | `ce4a3f332ee75d386ebb3bbdc58267180e8f0bbc` | 100644 | 138–208 | 固定Tree/取得Blob一致 |
| F06 | [`cicd/github-actions/scripts/oidc.sh`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/cicd/github-actions/scripts/oidc.sh#L59-L80) | `79997c10cd2245ac96a3cfc088842e19690bf398` | 100644 | 59–80; 113–118 | 固定Tree/取得Blob一致 |
| F07 | [`ops/lambdas/event_forwarder/forwarder.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/ops/lambdas/event_forwarder/forwarder.py#L366-L449) | `74e3a6cd2c6553764a482395d69ca99fb379dfcd` | 100644 | 366–449; 449–609; 642–699 | 固定Tree/取得Blob一致 |
| F08 | [`infra/modules/event_integration_adapter/main.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/event_integration_adapter/main.tf#L16-L119) | `4704e7cec8c9a1617d44fe8fba67f743207c2510` | 100644 | 16–119; 119–148; 288–298 | 固定Tree/取得Blob一致 |
| F09 | [`infra/modules/instance_schedule_controller/main.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/instance_schedule_controller/main.tf#L41-L88) | `a37e0092d8b9ece21893a1a50d61b33b467254a4` | 100644 | 41–88; 237–254 | 固定Tree/取得Blob一致 |
| F10 | [`infra/modules/kms_key/main.tf.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/kms_key/main.tf.json#L51-L61) | `f8ce1d8074d9b01b55ba2c9ef54ea0e6283fd50f` | 100644 | 51–61; 77–168 | 固定Tree/取得Blob一致 |
| F11 | [`scripts/platform-bootstrap/render_workloads.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/platform-bootstrap/render_workloads.py#L122-L236) | `e0eb77d2a49327e5fc1db996c05d9067c9aeb558` | 100644 | 122–236; 242–273 | 固定Tree/取得Blob一致 |
| F12 | [`infra/services/dev/ca-central-1/network-protection/network-firewall-rule-group.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/network-protection/network-firewall-rule-group.tf#L149-L166) | `8a81feec58f1ab33984d0f6a1a6348076d7d7718` | 100644 | 149–166 | 固定Tree/取得Blob一致 |
| F13 | [`cicd/sonarqube/configure_project.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/cicd/sonarqube/configure_project.py#L268-L349) | `29ac5f1303ec507f7a49f4ab2d17192f7aaa0b2d` | 100644 | 268–349 | 固定Tree/取得Blob一致 |
| F14 | [`cicd/appdynamics/configure_controller.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/cicd/appdynamics/configure_controller.py#L183-L234) | `caefd51f082fc8d31aa7bb97ac27fe33d2e926ae` | 100644 | 183–234; 340–409 | 固定Tree/取得Blob一致 |
| F15 | [`scripts/platform-bootstrap/render_flux_tenancy.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/platform-bootstrap/render_flux_tenancy.py#L59-L127) | `377148befee40a7b6cea93a37326bef036568c32` | 100644 | 59–127 | 固定Tree/取得Blob一致 |
| F16 | [`cicd/promotion/release_lock.py`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/cicd/promotion/release_lock.py#L419-L504) | `9baea56fb78e3694808d2df3b5172d620105a170` | 100644 | 419–504; 635–725 | 固定Tree/取得Blob一致 |
| F17 | [`AGENTS.md`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/AGENTS.md) | `f5fda22fc8c78bddb453b86b1359dde360608e56` | 100644 | §Governance; L704–724 | 固定Tree/取得Blob一致 |
| F18 | [`infra/catalog/ownership.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/ownership.json) | `6699e321f6fa61de519726fad7dc782f547cbba2` | 100644 | writer_authority / writer_catalog.rules | 固定Tree/取得Blob一致 |
| F19 | [`infra/catalog/interfaces/contracts.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/interfaces/contracts.json#L2952-L3015) | `5f38760998952b373f42203e9913be0371cf1a4e` | 100644 | 2952–3015; 4624–4686 | 固定Tree/取得Blob一致 |
| F20 | [`infra/services/dev/ca-central-1/kms/main.tf.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/kms/main.tf.json#L32-L38) | `cb6e17de619abe03761e944402b2dc8cd97122ff` | 100644 | 32–38; 65–70; 94–97 | 固定Tree/取得Blob一致 |
| F21 | [`infra/modules/eventing/main.tf.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/eventing/main.tf.json#L43-L128) | `fcf4538f758d0bb0d416ace176696792168bf37a` | 100644 | 43–128 | 固定Tree/取得Blob一致 |
| F22 | [`infra/services/dev/ca-central-1/observability/preimpl-event-integration.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/observability/preimpl-event-integration.tf#L8-L87) | `4a9241e6d8e2c590a5acc846951e0eea8f6d46aa` | 100644 | 8–87 | 固定Tree/取得Blob一致 |
| F23 | [`infra/services/dev/ca-central-1/developer-access/instance-schedule.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/developer-access/instance-schedule.tf#L20-L74) | `448ecacde62dfd1c99540269e88897e39ff160e0` | 100644 | 20–74 | 固定Tree/取得Blob一致 |
| F24 | [`infra/services/dev/ca-central-1/ops-automation/operations-boundary.tf`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/ops-automation/operations-boundary.tf#L255-L407) | `77bf68ef084fea52bc4e811545128af2f8110164` | 100644 | 255–407 | 固定Tree/取得Blob一致 |
| F25 | [`infra/modules/dynamodb_table/main.tf.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/dynamodb_table/main.tf.json#L39-L90) | `00b2c56fe36e070edd71432e74c2bec5ea2485cd` | 100644 | 39–90 | 固定Tree/取得Blob一致 |
| F26 | [`infra/modules/ops_automation/main.tf.json`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/ops_automation/main.tf.json#L32-L36) | `baa48f1bb532eadfde6871eb526238e544499555` | 100644 | 32–36; 53–68; 92–97 | 固定Tree/取得Blob一致 |

| ID | Official primary source / version | 位置 | 証明できる／できない |
|---|---|---|---|
| W01 | [AWS CloudWatch User Guide: Alarm events and EventBridge](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/cloudwatch-and-eventbridge.html)（公開現行文書、独立再参照） | Alarm State Change Events／Composite例 | Tag propagationのときEventBridgeに追加Field。実AlarmのPropagation/Queue配信の保証ではない。 |
| W02 | [AWS CloudWatch User Guide: Alarm tags in action payloads](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/alarm-tags-in-notifications.html)（公開現行文書、独立再参照） | Statusと配送先別表現 | EventBridgeはMap、SNS/Lambdaの表現は別。ステータスには成功・タグなし・切詰め・失敗がある。どれも本Repositoryの受理拡大を自動承認しない。 |
| W03 | [AWS Secrets Manager API: GetSecretValue](https://docs.aws.amazon.com/secretsmanager/latest/apireference/API_GetSecretValue.html)（R01/R04から再利用） | VersionId・VersionStage | 同時指定時に同一Versionが必要。実Versionの失効・実効利用・Tenant認証は別。 |
| W04 | [AWS EventBridge Pipes: Encryption at rest](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-encryption-pipes.html)（R03から再利用） | KMS encryption context / key policy、U41 | `aws:pipes:arn` 対 `aws:pipe:arn` の旧報告の不一致を保持。特定Raw Keyや適用Policyを確定した証拠なし。 |
| W05 | [Terraform AWS Provider 6.72.0 - SQS Queue](https://registry.terraform.io/providers/hashicorp/aws/6.72.0/docs/resources/sqs_queue)（R03から再利用） | Server-side-encryption args | Source設定分岐の根拠。AWSの実属性/CMKとの組合せは独立Readbackで別証明。 |

## 8. Technical Findings
**H01 — Vendor Host / Approval / Digest (ACG-01/02/03/04; I05-A/B).** F02は`_observe_vendor`でScope/Lease/Owner、`before_read`/credential/送信直前を検査し、Journalは`_claim_approved_operation`に収束する。単回Namespace・有効期間・同一Scope・失敗/不明時隔離を維持。任意ReadはMutating Approvalを消費しない。AppDynamicsのOrigin二重入力を統一するには、Verified Host Originの受渡しを唯一にし、Client側の環境値で上書きしない。既存政策比較ではKnown空と未知Fieldを同一視しない。SonarのPage Helperの定義は実Caller/独立全可視性を証明せず、商用対象版の総数・列挙・Gate identityとAuthority接続が別。RawとCanonicalの具体比較契約も、単に`*_sha256`の名前が付いたことでは決まらない。

**H02 — Datadog境界 (ACG-04).** Stage 1はSecret clientなし。Stage 2では`CreateSubscriberNotification`直前のStage別主体/Role/PassRole/独立不在と、`read_key`前の認可順を分ける。F03ではAWSCURRENTを指定後にVersionを比較し、送信パラメータでAuthority Versionを再参照する。値を先に固定し、比較途中の世代交代を肯定しない局所契約が必要。F02の単回claimはSend側に残す。まだ供給されていない状態で非消費の明示Approvalを受け入れたと見なさず、最終Subjectがいつ非秘密情報のみで確定するかを既存発行元に明示させる。HelperだけのNotification比較改訂をNative SIEMや`NOTIFICATION_CREATED_UNVERIFIED`脱却と見なさない。

**H03 — CI/Promotion/GitOps (ACG-05/06/07).** JFrogは独立Mappingのない現行CLI経路の拒否を維持。実行環境での注入は未確立。全検査終了まで認証情報を出力せず、Responseから不足するUsernameを推定しない。Promotionは両側同一生Bundle再Binding、別Approval/Evidenceを守り、両側v4 の安全な既取得Blockersを保持する。E056はMirror、E135はJFrog後工程のみ。E055とE057はそれぞれのProducer世代のEnvelopeに直接一致させる。Argo Renderでは同一exact Cluster ARNをcurrentの比較と出力で共有するが、Helm/Sync/RBACやCluster登録の作業は不要・禁止。v2/v3の歴史比較から権限を継承しない。

**H04 — KMS/Queue/Pipes (ACG-08).** Domain単位の既存集約を使い、選択された全Purposeの追加差分と完全なPolicy/Grant/Permission/Evidenceを一度ずつ比較する。別Domain/Scope/世代、余分なSid/Permission、未分類Grantは拒否/保留。No Fixture as proof、追加Writerなし。QueueのSource `null` と、独立観測の明示Boolean `false` と、属性の不存在を独立に判定する。Pipesは単一の認証済みRaw contextの承認がなければ停止のまま。Round 2のAMP Raw Contextの不一致（U31）も本作業からの推定で解決しない。

**H05 — Helix API/生存状態 (ACG-10).** POST成功とPATCH成功は別型、msearchは完全性・Visibilityとは別。Reader/Writer Credential・Route E139/E140・Baselineの現在世代・Durable Revision・一意結果を連結する。Tenant/Rate/独立Retentionや実観測がないまま空件/異型値から既存レコード不存在を認定しない。Event Adapter/Forwarder/Binderの順序には同型要件があっても、共通Handoffの全Reader認可を拡張しない。

**H06 — Helix Native/Processing budget (ACG-11).** Native例外の適用は、対象Native Event固有のIngress認証より後。一般Parser、任意Vendor、保存日時、`body.time`へ拡大しない。F07の現在はNormalizerが先（L653）、`context.helix_route_authority`取得が後（L656）。独立供給が未成立。CloudWatch tags追加はW01/W02と閉集合の明示差分。未知のTag情報でReader/認証/Route/selectorを決定しない。Deadline不足では未開始Recordに対して既存部分失敗だけを返す局所拒否候補。30秒完了、実設定に関する保証は別。

**H07 — Network Evidence (ACG-12).** F01の`_o23_paths`は現在非空を明示要求せず、単純なキー集合比較で終わる。(\varnothing,\varnothing) を正のEvidenceと認定しない型/集合境界をCaller双方で守る。E118/PagerDuty と E140/Helix は別Scope・Subject・独立証明。Ref上限／FQDN限定／不明値拒否を既存Catalogに合わせ、実Route/Firewall/SaaS/NAT操作は行わない。

**H08 — Architecture差分.** v1のAZ間Public Table一意条件と、将来の共有Public Tableを含む複数案は正の比較について別契約。SA02の結論を推測しない。DEV1保護AZ/1NATを比較しつつ、STG/PRODに将来必要な複数AZ・AZ-local returnの機能を共通Moduleから切り落とさない。KMS/Vendor/Promotionの既存DEV比較を根拠に、上位環境のRoot/Policy/Guardを作らない。

## 9. Architecture and Policy Consistency
- P01 §5/P02 O-23/P05のSTG/PROD目標を共通能力評価の基準にし、DEV縮小はRoot/Variables/Overlay/既存入力契約で保持する。非選択先へ作らず、失敗時の直接NAT・代替Credential・Selector/Guard緩和を認めない。Vendor managed配送とVPC Workload egressを別とする。
- 26-root、6 KMS Domain、M2a、Q3、Kustomize=false、既存State/Resource Identity/Writer/非活性Workflowを保全。新しいAcceptanceを既存ProofのLabel・Raw Hash・Scopeで偽装しない。
- OD-R01/R02（Artifact/Argo）、R03（Route方針・現時点の方式非確定）、R04（Native Timestamp限定）、R05〜R08（既存外部Vendor割当/境界）、R09（Elastic OFFLINE）を再承認しない。P03より新しいP01 §4のOD-N01/N02は設計再評価であり、構成変更や環境操作の許可ではない。
- O-02は変更対象Protected Pathと目的の個別承認、O-13/O-21はWriter/Ownership変更の別判断（P02 §06A、承認境界）。AGENTS.mdとCatalogを許可の自己発行に用いない。未取得のOrigin、Tenant、Principal、Evidence、Scope/Versionを仮入力で補わない。

## 10. Exact Source Contract — 31-Candidate Implementation Readiness Matrix
F-IDは§7のExact Path / Base Blob / Modeを指す。行のSymbol/Callerは§7の固定位置と対応し、関連読取Pathを含む（表記だけで将来の書込みを承認しない）。Sは `SOURCE_READY` の属性付き部分、Xは `EXTERNAL_CONTRACT_REQUIRED`。Sはその局所条件に新規技術判断が不要な範囲だけ。候補全体、複数ファイルのAtomic Group、実装権限は未成立。§13の外部/環境/実測が残っているため**そのまま実装開始可能なACGは0**。

| Candidate | ACG | Exact Paths | Existing Function / Resource | Producer → Consumer / Actual caller or gap | Required Change / Type / Success・Failure | Class | Dependency |
|---|---|---|---|---|---|---|---|
| RC01-S01 | 01 | F14, F02 | Client.__init__ / origin / credentials / before_read | Host既存認証済みOrigin→AppDynamics Client、CLI main → Client → reconcile | 唯一の正規HTTPS origin・同一app identityをOAuth/Readより先に照合。値なし、異型、別originやtenantは拒否。環境変数を第二のAuthorityにしない | S/CONDITIONAL_SOURCE_SCOPE | H01、X01 |
| RC01-S02 | 01 | F13, F02 | _selected_assignments / _compare_assignments / read_state | Sonar API→Reader独立集合→Client; main → read_state/reconcile（Helperの実接続は未証明） | 版付きpage/paging/total、厳密bool選択、昇順かつ一意のProject、全可視性・独立集合と完全一致。空結果は全件可視・空の独立証明が必要。商用対象版の応答とStable Gate IDが未供給 | X | H01、X01 |
| RC01-S03 | 04 | F02, F03 | _vendor_preimage / _observe_vendor / create_notification | Stage 2の各参照書類→Vendor Host; _Stage.dispatch → before_send | 参照tupleのraw・canonicalをそれぞれ元bytes・本文に照合し、参照オブジェクトのDigestと交換しない。余分・未消費・重複・別scope/genを拒否し、型とpreimage契約を維持 | S/CONSUMER_CONTRACT | H01・H02、X01・X07 |
| RC01-S04 | 03 | F02 | _observe_vendor / _approve / _fresh / _check | Context、Observation、Lease、Catalog、Approvalおよび既存発行者→Vendor HostのRead/Send/Readback Caller | 同じ操作の関連期限の最小値を保持し、同時刻は拒否。欠測や失効を再読込で延命しない。TrustedHandoffHost共通時刻意味を置換しない。Clock/失効供給はX01 | S/LOCAL_LOGIC | H01、X01 |
| RC01-S05 | 01 | F14 | equivalent / reconcile / build_desired | 独立取得されたPolicy detail→reconcile→Client PUT候補 | 既存known空配列を保全、文書化されたanomalyEvents空/nullのみ狭く除外、未知追加Fieldを捨てない／Sendしない。idはRead-only、disabledと既存書込境界維持。対象版の全入力組合せは未証明 | S/CONDITIONAL_SOURCE_SCOPE | H01、X01 |
| RC01-S06 | 04 | F03, F02 | read_key / create_notification / _Stage | 既に承認済みSecret ARN・Version→Stage 2; create_notification → read_key → Dispatch | 同一不変VersionIdとAWSCURRENTを照合し、明示型のResponse Metadataと同一Versionの送信を保証する局所条件。Secret/Version不一致、未知stage形式、欠測なら拒否。Version取得後の別値再参照禁止 | S/LOCAL_LOGIC | H01・H02、X01・X07 |
| RC01-S07 | 04 | F03 | validate / subscriber_request / source_pairs | 既存Stage config→validate→Source request→readback | 正規Source一覧、管理Source CLOUD_TRAIL_MGMT必須、重複除外ではなく拒否、非空・既知値・固定Version。Terraform set化でRaw重複不存在を証明しない | S/LOCAL_LOGIC | H02、X07 |
| RC01-S08 | 04 | F03 | validate / compare_subscriber / create_notification | 既存Subscriber ARNとInvocation Role→validate、Stage 2 Role確認 | 同一Role ARNを拒否。型/Account/RoleId/Trust/PassRoleは役割別かつ独立、文字列差だけで実体分離を証明しない | S/REJECTION_ONLY | H02、X03・X07 |
| RC01-S09 | 04 | F03, F02 | _compare_notification_route / create_notification / after_readback | Rule/Target/ApiDestination/Connection/Secret Metadata比較候補→局所Helper、現行Stage 2経路に接続なし | 全Pageと各型・Token一意性・完全ARN・Secret Stage配列を閉検査。不鮮明なManagedByや文字列membershipを採用しない。純粋比較のみ; NOTIFICATION_CREATED_UNVERIFIED維持 | S/REJECTION_ONLY | H01・H02、X07 |
| RC01-N01 | 04 | F03, F02 | read_key / _Stage.dispatch / before_send / _claim_approved_operation | 独立既存Approval→Secret前非消費確認→送信時claim/再検査 | 同一原文・anchor・ID・Subjectを現行技術でどうSecret前に比較するか未固定。最終SubjectがSecret以後に完成する場合は発行者/順序/非秘密Preimageを先に確定。別Approvalや早期消費禁止 | X | H01・H02、X01・X07 |
| RC02-S01 | 05 | F06 | jfrog_login / github_token / script dispatch | 独立Mapping→CLI caller→応答厳格比較→既存export; 現行CLIは3引数のみ | 独立Mappingがない限りネットワーク前拒否。応答200/JSON/有界・重複なし/型とUsername完全一致が揃うまで何もexportしない。TokenからUsernameを再構成しない。有効なMapping Injectorは未確定 | S/REJECTION_ONLY | H03、X09・X10 |
| RC02-S02 | 06 | F04, F01 | _artifact_security / _proof / _operation_bundle | 正規Registry Snapshot/Artifact Receipt→_compare→_proof→_artifact_security | App/Purpose/Registry世代・Digest・Scope・同一選択を結合、E056はMirror、E135はJFrog後工程のみ。Raw/Canonicalを混同しない。検証器署名・成果物は別Acceptance | S/NON_ACTIVATED_BINDING | H03、X09・X10 |
| RC02-S03 | 06 | F05, F04 | _requests / inspect_promotion / inspect_operation / execute | 独立Source/Target Observation→_requests→各v4 comparator→inspect結果 | 両側の有効Blockerの整合集合、両側成功だけOFFLINE。一方が失敗でも他方の取得済みBlockerを残す。欠落・不明の側は成功扱いしない。execute guard不変 | S/LOCAL_LOGIC | H03、X10 |
| RC02-S04 | 07 | F04, F15, F01 | _bootstrap_security / _proof / render | E055 platformとE057 platform-addons→v4 Flux→_proof; E056 Mirror維持 | 両Raw Envelopeを各Producer自身のCommit/Tree/Stateと照合、Cluster ARNとOIDC issuerを同じscopeで束縛。独立UID/Endpoint/RBACは別。E135導入不可 | S/NON_ACTIVATED_BINDING | H03、X10 |
| RC02-N01 | 07 | F11, F04, F16 | render / render_bootstrap / _validate_inputs / _operation_bundle / release_lock | E055/E058など承認済みCluster/Namespace→Argo Render/current compare; RepositoryはHTTPS | Managed destinationの完全ARNをcurrentで双方比較し、欠落・別cluster・HTTPS destinationを受理しない。歴史互換をcurrentへ流用しない。登録とRBACは別Acceptance | S/CONDITIONAL_SOURCE_SCOPE | H03、X10 |
| RC03-S01 | 08 | F01, F10, F20 | _notification_inventory / _notification_keys / _notification_bus_statements / KMS domain | 認証済み6-domain Inventory・Policy→E033/E035→_source_leaf | Domain単位の既存集約を利用し、全選択Purpose/各Resource DocとBase+追加Sid完全一致。余分・不足・重複拒否。Base真正性やFixture以外の発行契約は別 | S/CONDITIONAL_SOURCE_SCOPE | H04、X03；ACG09共有 |
| RC03-S02 | 08 | F01, F25 | _notification_keys / aws_dynamodb_table.ops | 一覧化済み実GrantとTable inventory→_source_leaf の KMS proof | Grant型/一意ID/正しいConstraint種別・全Table完全coverageの局所比較は可能。Provisioner/操作集合/正規Grantクラスと全ページの独立契約が未確定。権限に変更を加えない | X | H04、X03 |
| RC03-S04 | 08 | F01, F08, F21, F24 | _notification_source_input / _source_leaf / events, dlq | 既存Rule/Target/IAM/Queue/KMS/DLQ文書→E138/139→Binder比較 | 実TargetとRule・Transport/Processing DLQ識別、既存Role・Blind state無し。指定nullと欠落を区別、未承認属性および別LaneのEvidence借用は拒否 | S/NON_ACTIVATED_BINDING | H04・H05、X03；ACG10 |
| RC03-S05 | 08 | F08, F09, F22, F23 | local.queue_sse / aws_sqs_queue.{events,dlq,commands} | 各Rootのnullable CMK→Module設定; 独立観測はBinder | CMKありはManaged引数null、非CMK選択はtrueを維持; 観測は明示false＋実鍵、null/属性なしをfalseに扱わない。Q3既改修済みProducerは変更しない | S/LOCAL_LOGIC | H04、X03 |
| RC03-S06 | 08 | F01, F21 | _pipe_key_context / aws_pipes_pipe | 真正KMS CloudTrail文書→既存pure Helper; Producer/実Caller未確立 | 承認済み単一Raw key/同一Scope・Role・Window・Pipeの観測だけ。無承認、両key、別context/別Route拒否。既存STOPPED維持。公式文言の差からkeyを選ばない | X | H04、X03・X04 |
| RC03-S07 | 08 | F01, F21, F25, F26 | _NOTIFICATION_DOCUMENTS / _notification_documents / _notification_keys | 独立Archive/Table/SFN/Logs観測→既存閉Document→E033/E035 | 既存型・別用途principal/null境界は維持。追加観測の実Owner・Payload生成・実Callerと各正式Projectionが未確定。定義だけのFieldをEvidenceと認定しない | X | H04、X03 |
| RC04-S01 | 10 | F07 | _helix_request CREATE | Helix POST応答→_helix_transition | 既存より狭い版付き単件成功、位置・Statusの厳密型、accepted ID。部分結果、異型、余分、重複、矛盾、未知の成否は再送せず隔離 | S/REJECTION_ONLY | H05、X02 |
| RC04-S02 | 10 | F07 | _helix_readback | LOGIN後のread-only msearch→_helix_transition/_reconcile | root/nested status、Shards・Hitsの型と完全性、timeout/partial/errorは拒否。skippedを常に0と仮定しない。可視性証明のReader供給は別 | S/REJECTION_ONLY | H05、X02 |
| RC04-S03 | 10 | F07, F01 | _get_vendor_secret / _helix_route / _helix_route_binding | 既存Version ARN、Reader vs Mutation取得判断→独立Credential比較 | VersionId/Stage同一、型・Stage Array厳格、Tenant/Role別。Stageだけのlookupや欠測を許さない。秘密値をEvidenceに出さない | S/LOCAL_LOGIC | H05、X02 |
| RC04-S04 | 10 | F07, F08 | _get_lifecycle / _put_lifecycle / _helix_transition / _reconcile | DynamoDB Strong Read（既存PK/SK）→Live lifecycle型; _helix_transition caller | 必要なRevision残数と既存generation/受理ID/Reconciliation Digestを開始前に比較。結果不明は隔離、TTL自動解放や再送なし。形式だけのDigestを採用しない | S/LOCAL_LOGIC | H05、X02・X03 |
| RC04-S05 | 10 | F01, F07 | _helix_route_binding / _helix_transition | E033/034/035/036/065/066/067/138/139/140等→Helix比較→独立Baseline参照 | 時刻を正規化・種類別検査、Reader/Writer分離と同一Alarm・Tenant・Generation/期限。空Inventoryやtruthyだけを独立不存在としない | S/CONSUMER_CONTRACT | H05、X02；ACG08/12 |
| RC04-S06 | 11 | F07 | _utc / _normalize_helix_record / handler | Native CloudWatch→既存SQS Envelope→専用Normalizer; handlerは現在後段でAuthority取得 | Native時刻だけの例外。_utc共通/Envelope/保存/Digestの仕様拡張なし。INGRESS前の例外は拒否。真正なEvent発行と実Auth injectionが未確定 | X | H06、X02・X03 |
| RC04-N01 | 11 | F07 | handler / _helix_route / _normalize_helix_record | Runtime運用主体→既存Current Route認可+Native発行証明→Normalizer | 既存Route資格とEvent真正性を区別。権限供給または非機密契約がなければ許容分岐なし。新規Issuer・Fixture・環境変数オーバーライド・共通比較緩和なし | X | H06、X02 |
| RC04-N02 | 11 | F07, F08 | _budget / handler / _helix_transition / _helix_request | Lambda残時間→未開始SQS Recordの判定→既存部分失敗応答 | 境界不足なら未開始Recordを失敗として返し、新規Claim/秘密取得/HTTPしない。開始済みは既存調停/結果不明を維持。実Rate・Timeout・SDK・個別最大値を推定しない | S/REJECTION_ONLY | H06、X02・X03 |
| RC05-N01 | 12 | F01 | _o23_network / _o23_paths → _o23_input、_helix_egress | 既存E118/E140配置＋Path Map→PagerDuty/Helixの既存caller | 非空・完全Subset照合、同一AZ内Private Table一致/IGW一致・集合重複なしの狭い拒否強化。共有Public Multi-AZの肯定判定は未供給。経路方式選定なし | S/REJECTION_ONLY | H07・H08、X03 |
| RC05-N02 | 12 | F01, F12, F19 | _o23_domains / FQDN Allowlist Root検査 / E118・E140 | 承認済み非秘密レビュー原本→Terraform RootとBinderの双方 | 同一既存上限でRef 1–128とDNS本体1–253、型、単一Helix Literal、既存PagerDuty条件を揃える。null/欠落/未知Selector/期限/不一致はFail-closed。Role・Route変更しない | S/REJECTION_ONLY | H07、X03 |

**全行共通の入力類型と除外処理**（個別の明示例外は表・F参照）:
- Requiredは存在と型を別々に確認。String/ARN/Ref/Scopeは既存の完全一致。必須Field欠落、`null`、空文字、数値/Booleanの混在を許可値へ既定補完しない。明示的な `false` だけをBoolean falseとして扱い、`== 0`、欠落、`null`、文字列との暗黙等価で判定しない。
- 明示例外: RC01-S05の承認されたAppDynamics特定既知配列の扱い、RC03-S05のSource CMK分岐 `null`／AWS観測の明示 `false`、RC05-N01の既存IPv6 Default明示 `null` とAlternate Targets明示空配列。不要・未知・重複フィールドは仕様上許可されたものを除き比較成功にしない。CloudWatchタグ例は受入を拡張しない。
- Host/Vendor成功はScope/Origin/Lease/認証済みReader/Writer/有効期限が一致し、非消費Readと単回Claimの境界が証明された場合のみ（H01/H02）。全体批准や実API呼出の許可ではない。Stream/Queue/Binderの各拒否は既存BLOCKED／既存例外の範囲。Runtime失敗結果・不明結果は既存隔離・再調停。
- Existing Guards: H01/H02はF02のScope/lease/認証/Journal、H03はProtected Workflow・current v4・M2a/Q3、H04は閉じた用途・Adapter/Pipes停止、H05/H06はOwner Route・INGRESS・独立Visibility・世代・同一結果、H07/H08はO-23・M2a・既存Path/Digest/Selector。これらを各行のGuard/除外境界とする。
- Digest: 原文BytesとCanonical JSONを使い分ける。既存 `digest` は非ASCII保持、キー昇順、区切り固定、非有限値禁止のUTF-8 JSONにSHA-256。文書参照と文書本文のハッシュは別。既存Digest Preimage、非機密・秘密非出力、原文hashと発行者独立性を維持。

```text
source-qualified subset ≠ approved implementation ≠ effective writer ≠ runtime verification
selected producer + exact consumer/caller + matching generation + independent evidence
unknown / missing / expired / wrong route  → keep existing rejection or hold only the affected lane
```

## 11. Producer / Consumer / Caller Mapping — cross-file boundaries
| ID | Boundary | Actual source caller | Evidence・未接続 |
|---|---|---|---|
| PC01 | Vendor Client → TrustedVendorOperationHost | F14 `Client`/reconcile; F13 main/read_state; F03 `_Stage` dispatch | F02 before_read/credentials/before_send; Sonar all-page/独立Reader供給、正式Vendor発行主体未確定。|
| PC02 | DD Secret取得→stage別送信→独立readback | F03 `create_notification → read_key → context.dispatch`、F02 before_send → claim | F03 Notification Comparatorは局所定義。readbackに接続する真のProducer/Callerが未確定。 |
| PC03 | Profile/Root→同一Bundle→Promotion/Flux/Argo | F05 `_requests/inspect_promotion` → F04 `inspect_operation/_compare/_proof` → F01 `bind_handoff_bundle/bind_security_runtime`、F11/15 Render | 現行3引数CLIで任意Mappingを受けない。v4 raw Bundleと各Producer Envelopeを別に比較。 |
| PC04 | KMS/Queue/Rule evidence→通知の選択済みLeaf | F01 `_source_leaf` L3983 → `_notification_keys`、F22→F08、F23→F09 | F20の正式Intent供給・実Key/Policy/Grant発行元は未確定。F01 Pipes helperの実消費未確認。 |
| PC05 | CloudWatch→既存Helix制御面→Runtime handler | F24/21→F08; F07 `handler → _normalize_helix_record → _helix_transition`; F01 `_helix_route_binding` | F07はAuthority参照があるだけ。独立Issuer、実Injection、発行元、時刻/タグの現行世代を証明しない。 |
| PC06 | O-23 E118/E140 | F01 `_o23_input,_helix_egress → _o23_paths` | 独立Network readerが供給した各Laneと返り経路が必要。F12とCatalog F19は原本Ref境界を揃えるだけ。 |
| PC07 | ACG-13共有接点 | F01 `bind_elastic_detection` / F02 `TrustedHandoffHost`候補 | 新たな正のv2 dispatch、独立Schema、Worker/Decoder資格は保留。旧E113/Approval再利用で受理しない。 |

## 12. Shared Source and Ownership — single-writer file set proposal
下表のWriterは固定Catalogの設計分類か、分離を維持する提案であり、実装担当の割当ではない。パスがCatalogの明示境界に一致しない場合は未承認のまま。Owner/Writer/Branch実効性・C02が揃うまで変更なし。§10の既存Writerは各F-IDから該当グループを引く。

| File set | Affecting ACG / 重複領域 | 保全・将来の単一Writer境界 |
|---|---|---|
| WS01 F01 Binder | 06/07/08/10/12、09/13保留接点。通知Document/Proof、Profile digest/Scope、Network、Helix/Elastic comparator | `scripts/ci` CI-INT、EXCLUSIVE、FU null、main CANDIDATE。関数別契約を先に合意して単一File Writer。共通Entry Point/Digest/Edge countsを個別担当が複製しない。 |
| WS02 F02 Handoff | 01/02/03/04、13保留接点。Vendor Preimage/Secret、TrustedHandoffHost、_JournalHost/claim | GUARD-01 `EXCLUSIVE_MAIN_ONLY`・承認対象はPlan。Vendor局所の追加制約を共通Journal/TrustedHandoffHost全体へ波及させない。共通消費・記録を分離実装しない。 |
| WS03 F03 DD | 04（S03/S06〜09/N01） | Subscriber/Notificationの責務、Stage/役割、既存Writerを保全。同Pathの厳密Catalog個別Match未確認、正式対象Manifestが必要。 |
| WS04 F06/F04/F05/F16 | 05/06/07。OIDC、Selection/Artifact/Promotion/Release | F06/F04/F05/F16は目的ごとにMain Astraが既存実効Writerを確認して各Fileへ1体。B11の旧パス許可やFlow名から委譲を推定しない。F04は2 ACG共通変更。 |
| WS05 F11/F15 | 07 Renderers | PR-C/C3 EXCLUSIVE integration（設計候補）。同一Fileを複数担当に分配しない。F15の既存引数/Callerに不足が確定した場合のみ。 |
| WS06 F07/F08/F09 | 08/10/11。Helix/SQS/Lambda lifecycle、Deadline/Batch partial failure | F07 PR-O/O4 EXCLUSIVE integration（REV6候補）。F08/F09はModule個別Writerが未確定でRoot許可を継承しない。現行Terraform/機能を変更しない。 |
| WS07 F10/F20 | 08、09共有。Source intent/Domain/key proof | F10 PR-S/S1 EXCLUSIVE integration、設計対象。F20はRoot Writerを別途確認。ACG-09の認証済みPrimary Input欠落を仮Fieldで補わない。 |
| WS08 F12/F19 | 12。FQDN契約のproducer/consumer、保護Catalog | F12 PR-S/S7 EXCLUSIVE integration。F19 INT EXCLUSIVE integration。F19は今回参照のみで上限やInterfaceを広げない。 |
| WS09 F13/F14 | 01/02/03。Vendor ClientとHostの対 | 既存Vendor Writerの権限を独立確認、含まれるだけで実効許可なし。F02の方式とExact Origin/Callerを同時合意。 |
| WS10 F17/F18 | Governance/protected references | GOV（F17）とINT（F18）CANDIDATE。編集対象外。Groupを開くためにPolicy、AGENTS、CatalogやGuardを書き替えない。 |

**最小追加Pathの条件付き候補**（未承認。既存31の変更対象外を勝手に増やさない）:
- `scripts/platform-bootstrap/render_flux_tenancy.py`（F15）は `render → require_trusted_selection` で現行Callerから必須Raw Document Setを渡せないことが手順で確定した時に限り追加。PR-C/C3候補。未接続Helperを許容する目的やCompare緩和には用いない。
- `infra/services/dev/ca-central-1/kms/main.tf.json`（F20）は認証済みIntentを既存Module契約へ渡すため実Caller変更が不可避の時だけ候補。KMS Rootの実効Writer要確認、ACG-09保留。
- F16はArgo exact-ARN current inputs/approvalの一致が既存呼出で保てない場合だけ候補。同値を既存呼出で保持できるなら参照のみ。F19（Catalog）やF17/F18の変更で不整合を隠さない。

## 13. Dependency and Conflict Register — Atomic change dependency matrix
| Conflict | Related Task / ACG | Shared source / interface | Conflicting requirement / required Main Astra decision |
|---|---|---|---|
| CF-01 | 01–04 | F02/F03/F13/F14、Origin/visibility/digest/Approval | 非消費読取と既存送信時単回claimを同時に維持。Secret前の確定Subjectと同一原本のAnchor時系列を指定。共通Handoffまで期限/claimを拡大しない。 |
| CF-02 | 04 S03/S06–09/N01、08 | F02/F03、Role/Approval/Version/Secret Metadata | DD readback、実使用、Role/PassRole、独立参照に同一世代。取得のための認可とMutation Approvalを区分。未供給時は動作をつながない。 |
| CF-03 | 05→06/07 | F04/F05/F06、current v4、E056/E135 | Build前に将来Artifactを必要とさせない。Promotion source/targetのpre-/post-copyを別段階化する正式契約なし。既存Blocker・実行拒否維持。 |
| CF-04 | 06/07、I01/B | F01/F04/F11/F15/F16、E055/E056/E057/E058、Digest | 正しいProducer世代を保全し、Argo currentのexact ARNをProducer/Consumerで一致。歴史層のHTTPSを新しい受入へ流用しない。 |
| CF-05 | 08/09/10 | F01/F08/F10/F20、E033/E035/E065/E067/E138〜140 | 同一Domain Policy/GrantとResource集合を別担当で再生成しない。Primary発行契約が保留でも狭いKMS/Queue比較のみ独立可能。 |
| CF-06 | 10/11、03/12接点 | F07/F08/F01、Native Timestamp/Route/Queue/Deadline | 構造検査→既存正式Ingress認証→許可されたLocal変換を分離。Runtime注入/タグSchema/予算外部入力が未確定、共通時刻/Authorityを広げない。 |
| CF-07 | 12→SA02、10 | F01/F12/F19、E118/E140 | 拒否強化のみ先行。共有Public Multi-AZの正のProofと独立読取を外部契約に残し、Route方式を確定しない。 |
| CF-08 | 13→SA04、08/10/12接点 | F01/F02、OFFLINE Evidence、E113/v2、Handoff | 新v2 dispatch/Approval/Decoderは保留。Digest/拒否/文書ScopeでHelix/KMS/Networkの現行契約を壊さない。 |

Atomic release条件：上表各行を関係Fileの正確なManifest、承認済みtyped Producer、実Caller（または非接続が明記された局所比較）に固定してから判断する。Local-only変更を束ねても、Xが未成立のACGに完全実装のラベルを付けない。

## 14. Classification Ledger
母集団A＝§10の31行（前回と同じID、集約後の追加計上なし）。母集団B＝未確定事項の独立Acceptance 16行（§16のX01〜X10、C01〜C06は別表。§16のRuntimeと未確認表は重複防止のため母集団Bと分離）。以下は重複に注意して母集団A/Bごとに件数を管理した。

| Class | A: Candidate comparison | B: Independent register |
|---|---:|---:|
| ALREADY_SATISFIED | 0 | 0 |
| SOURCE_READY | 24 | 0 |
| OWNER_DECISION_REQUIRED | 0 | 0 |
| EXTERNAL_CONTRACT_REQUIRED | 7 | 10 |
| ENVIRONMENT_CHECK_REQUIRED | 0 | 6 |
| RUNTIME_EVIDENCE_REQUIRED | 0 | 0 |
| UNVERIFIED | 0 | 0 |
| 計 | 31 | 16 |

AのX 7件＝RC01-S02/N01、RC03-S02/S06/S07、RC04-S06/N01。残24件はS、付帯属性は行の通り。ACG-09/13の保留7候補は分母外。§6の差分、重複除外、共有Conflict、歴史Findings、追加のRuntime/未確認は独立の報告であり同じ候補を再計上しない。
- 既存ID⇔再調査IDは§10で全件同一。旧Stable/改訂値の保存、局所Scopeしか引継がない。Aの24は静的局所範囲を `REFINED`、X7はEntry Point/正式入力・供給の条件に対して `BLOCKED`。追加ローカル候補 0。ACG-09の1件・13の6件は `DEFERRED`（依存検査のみ）。

## 15. Implementation-ready Scope / Existing Implementation Duplication
| Duplication ID | Source | 既存処理・今後除外する重複 |
|---|---|---|
| EX-01 | F01 L4487/4575–4579 | U01のcontext/prerequisite Anchor分離を二重実装しない。 |
| EX-02 | F01 L3552–3698 | Domain Policy一括比較の既存部分を再作成しない。実Scope/Grant不足とは別。 |
| EX-03 | F02 L698–836 | 単一Journal/approval claim/expiryを既存Scopeと最大TTLで保持。DatadogやHelixに同等を別ファイルで重複追加しない。 |
| EX-04 | F05 L147–170 / F04 L806–857 | Source/Target参照の分離とBundle閉検査は既存。Blockerの両側伝播の不足だけを拘束する。 |
| EX-05 | F03 L350–424 | 既にVersionを取得後に比較する。取得時/送信まで不変にする差分のみ。 |
| EX-06 | F08/F09/F21/F26 / R03 | 既存のRole・Queue・別DLQ・STOPPED・Q3の暗号分岐、State Machine CMK設定を同じ意味で生成し直さない。 |
| EX-07 | F01 L2666–2696、3703–3733 | E118/E140の別Selector/Path比較が存在。Network Evidenceの空集合／上限差だけを閉じる。ルート方式改定と分ける。 |
| EX-08 | F14 L380–391 | AppDynamics known `anomalyEvents`空/null取扱いは一部既存。明示Known空配列の保持と未知Fieldの拒否を別条件にする。 |

S 24件に対して、Read-onlyで定義できた境界は§10に記載。実装担当に残してはいけない未決定事項を§13/16/17へ隔離した。将来の実装起案時に既存Writer・対象Blob・Guard・Purpose・除外を個別許可に含める。ここでのコードブロックは受入の概念であり、テスト、コード、Patch、実環境作業ではない。

## 16. Deferred / External / Environment / Runtime Scope — Missing Specification Register
以下X01〜X10はP03の全体IDを保持し、局所調査のX31等と混同しない。

| ID | 未確定の仕様・Producer/発行元（受入条件） | 影響 |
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

| ID | 共通確認（次回承認された環境のみ） | 個別項目を維持する理由 |
|---|---|---|
| C01 | 対象CheckoutのHEAD/Tree/Parent/Origin、Local/Remote一致、Worktree/Index/Untracked、適用AGENTSとBranch Actor、PR/Triggerを照合 | 固定Commit確認と現在環境は別。旧run受領やbranch名は実効状態でない。 |
| C02 | Exact Path/Purpose/Blob/Mode/Role/Writer/FU/Protected Scopeと新しい承認を照合 | F02 GUARD-01、F01 CI-INT、F10 PR-S/S1、F12 S7、F07 PR-O/O4、F11/15 PR-C/C3を個別保持。DD/JFrog/PromotionとQ2 Moduleは正式Writerが必要。 |
| C03 | 既存認証済みHost/Runner/Reader・Approval・Credential Provider・Clock/lease・Cleanup・実Callerを照合 | Sonar全Visibility、DD Stage1/2、JFrog Mapping、CI Verifier、Helix Runtime 注入、Pipes/Network独立Readerは代替不可。同じAdapterがあっても権限相同なし。 |
| C04 | Worker/Host隔離、実Actor、OS/ABI、固定起動条件は書面を対象 | Elastic Decoder HostはSA04接点のみ。起動しない。既存検証器と同一適格性を推定しない。 |
| C05 | 実Artifact Hash/Size/署名/Provenance/License/SBOM/ABI/Advisoryの確認境界 | CI資材とElastic Wheelは別。公開メタデータ・Source versionを実Artifact承認に使わない。 |
| C06 | 承認済み非秘密入力（版・Schema・Peer Identity・Generation・Scope・期限・Owner Manifest） | 製品別Vendor、Helix min-time/SDK、AWS Providerに紐付くRaw Projection、Route/Firewallの正式値、CI/Elastic installed fieldsの各明細を維持。 |

独立Runtime明細（今回すべて `RUNTIME_EVIDENCE_REQUIRED`、A/B件数とは別記・6行）:
1. RT-01: AppDynamics/Sonar/DDを含む各Vendorの実独立Reader/Remote Writer/Visibility/Stage Approval・Revocation、正しいScope/GenerationとNo-op非消費。
2. RT-02: Effective KMS/IAM/Grant/Resource (E033/E035)、Transport/Queue/Role/Dead-letter (E138/E139) について独立実観察。STOPPEDは未実行側を保つ制御であり正のProofではない。
3. RT-03: CloudWatch Event本物・Tag propagation・実Era、Helix Tenant/Readback、Revision/順序/Deadline・未開始Record、曖昧結果の調停。
4. RT-04: CI/JFrog exact Reader/Entitlement、署名・Attestation/Vulnerability、実Cluster/RBAC/Namespaceと各Producer世代。Versionのみでは証明なし。
5. RT-05: R00および選択済みR01–R23を独立readback、同一世代、Scope/AZ/往復/No fallbackで証明。現時点未測定。
6. RT-06: ACG-13共有上の独立Elastic Population/Schema/Digest/ReaderおよびWorker資格は別。正のEvidence v2・LIVE合格なし。

**歴史トレーサビリティ・20 Work Unitsを保持**（P03§4/5/Part IIの関連を置換しない）:

| Unit | 本担当との関係／Disposition |
|---|---|
| I01-A | F01 profile/registry異義を維持、Anchor既実装。全Catalog再監査は範囲外。 |
| I01-B | 現行版選択/BundleのCI、Helix/Storageの共有接点。選択・raw/identity保全。 |
| I02-A | E065/E067/E066、E136–140、PrimaryはACG09の必要な接点のみ。 |
| I02-B | Companion/Context同世代、Flat Bindingを保全。 |
| I03-A | ACG08のKMS Scope・完全資源集合、Grant未確定。 |
| I03-B | ACG08のSQS/Pipes/CMK/Archive/State Machine、非活性。 |
| I03-C | ACG08/10のTransport、E138/E139、既存別DLQ。 |
| I03-D | ACG12 E140/O-23、他Laneを代用しない。 |
| I04-A | ACG10/11 Native transport/型と例外の局所境界。 |
| I04-B | ACG10/11 Baseline、Reconciliation、独立Readback/Deadline。 |
| I05-A | ACG01/03/04 Handoff/Writer/Journal、単回claim維持。 |
| I05-B | ACG01/02/04のAppD/Sonar/DD。Sumo補完は別保留。 |
| I06-A | ACG05/06 pre-build、E104/E093と後工程分離を保持。 |
| I06-B | ACG06/07 Artifact、Promotion両側、Bootstrap。 |
| I06-C | ACG07 Argo/Flux Renderer/Release LockのCallerとGuard。 |
| I07-A | ACG13共有参照のみ、既存保留を維持。 |
| I08 | 本書、31の局所範囲と依存を判定、完全Sourceとしない。 |
| R01 | X05 Native保留、補完Logと区別。 |
| R02 | X06 Native保留、既存補完の別境界。 |
| R03 | X07 Native保留、DD Stage 1/2を独立比較。 |

| Historical Finding | P03の主Unit | 本調査で維持する接点 |
|---|---|---|
| B11B-T01 | I01, I02-A | EX-01、閉Profile/Telem。 |
| B11B-T02 | I02-A/B, I03-C | CF-05、E138/E139とCompanion。 |
| B11B-T03 | I02-A, I03-A/B/C | CF-05、KMS/Grant/SQS/Pipes、X03/X04。 |
| B11B-V01 | R01 | X05。 |
| B11B-V02 | I07-A | CF-08、X08。 |
| B11B-V03 | I05-B, R02 | X06、補完とNativeは別。 |
| B11B-V04 | I05-B, R03 | CF-02、X07。 |
| B11B-V05 | I03-C/D, I04-A/B | CF-05/06/07、X02/X03。 |
| B11B-V06 | I03-D, I05-A | CF-01/07、X01/X03。 |
| B11B-A01 | I05-A/B | RC01-S02、X01。 |
| B11B-A02 | I05-A/B | RC01-S01/S05、X01。 |
| B11B-A03 | I05-A/B | RC01-S03/S04/S06/N01、X01/X07。 |
| B11B-C01 | I01-B, I06-B | CF-03/04、v4/Artifact。 |
| B11B-C02 | I06-A/B | RC02-S01/S02/S03、X09/X10。 |
| B11B-C03 | I06-C | RC02-S04/N01、F04/F11/F15/F16。 |

## 17. Owner Decisions Required
新規正式Owner Decisionは起案・採決しない。残る判断候補は、(1) File単位のWriter・Protected Scope/Exact File Manifestを採用/承認するか (O-02/O-13/O-21条件付き、CF-01〜08)、(2) OD-N01の既存評価が確定した後に、別版Multi-AZ証明の互換と保留の解除範囲を承認するか、(3) Native alarm tagsの既存閉契約変更が必要と確定した場合、対象ルート・版・受入拒否条件を独立Decisionにするか。いずれもここでは外部原本/正式入力と実担当境界が先。OD-R01〜09の再承認や新規Authorityは求めない。候補数/状態の正式再分類、他担当との結論差の解消はMain Astra。

## 18. Acceptance Criteria Evaluation
- 31/31の候補ID・11/11のACG・保留2 ACGの共有接点を網羅。F-IDでExact Path、Base Blob、Mode、Scope、Function/Caller（なければ欠落）を記録。
- 31/31について、新設の技術判断・現物契約・実接続が必要な部分と、根拠のある局所差分を分離。Full ACGの実装開始・Runtime受入は0。追加候補は0。20元Work Units、15歴史Findings、外部契約X01〜X10、環境C01〜C06を保持。
- Fileの競合・個別Writer証明・Atomic change依存を記録した。別個のVendor/Runtime/Network Evidenceの不明は埋めない。必要技術条件の未決は§10/13/16/17。未調査の他担当領域を全体合格とはしない。

## 19. Errors, Limitations and Unverified Items
- 再添付のMaster原文を確認後、今回の作業を実施。以前の参照障害は新添付により解消。旧報告の回収成功とは扱わない。
- 未検証の不足はP06 ZIP内9資料、P07統合監査原本、P08実行ログ、指定SHA-256の原本全Byte、Sonar/Helix/Q3等の実採用版とAuthority供給、Pipes/AMP Rawの正式決定、多数の環境固有値。EKS/Network/SaaS/CIの実現物を照会していない。
- State、Branch HEAD、Token/Permission/秘密値、実行時モデル・使用量、CI、Apply、Git更新、変更権限・承認消費は制約に従い未照会／未実行。
- 説明・比較が Source 完了や Runtime 合格を意味しない。新しいSDK、Dependency、Reader/Writer、Evidence Event等は追加していない。

## 20. Final Research Status
R3-06の再調査は `RESEARCH_COMPLETED_WITH_OPEN_CONTRACTS`。第3回SA06は範囲内の局所差分24件を属性つきで記録し、7件の外部契約待ちを維持。共有Writerと各Pathの将来の許可は未成立。Implementation Authority `CLOSED`、Governance Authority `CLOSED`、Phase 02 `SOURCE_INCOMPLETE`、`RUNTIME_NOT_VERIFIED`、Activation `NOT_PERMITTED`。これらを `SOURCE_IMPLEMENTED`、`SOURCE_COMPLETE`、`RUNTIME_VERIFIED`、`PRODUCTION_QUALIFIED` とみなさない。
