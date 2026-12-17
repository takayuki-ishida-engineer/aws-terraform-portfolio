# Batch 11B-4 実装命令案 v1.1 ｜ NO-GO
AP-16〜20の設計承認を反映。実装命令は未発効。SA01・SA02の原本をメイン側で監査し、個別資格・格納経路・P-01・Ownerの実装許可を統合するまで送付実行禁止。技術契約v1.0を下に収録する。末尾の差分は作成案。全条項への適合性と適用性は未実証。相違を実装者に解決させない。

**技術範囲固定・実行NO-GO**　AP-11〜15、OD-I03。新規の正式な実行承認記録を受領するまで編集、認証、Commit、Push禁止。署名方式や新しいAuthorityは追加しない。旧Batchの許可は失効済み。本書だけで作業を起動しない。

## 1　固定開始点

- Repository takayuki-ishida-engineer/aws-terraform-portfolio
- Branch claude/preimpl-option-c-20261211（同名のorigin refのみ）
- Base 53b654884e472e1f8029566f771d23cb9a6ff5fb
- Parent 3851c3f6b6ff63f216780f6247ea702ced2748ae
- Tree ec57a5f387478c2b1dec6aad2b5e7db07ddbd8d6
- MASTER POLICY v19.1、Phase 02、DEVのみ。26 roots、6 KMS domains、M2a、Q3、Kustomize=false、既存Resource/State identity・Guard・Approval消費・非活性経路を維持する。

## 2　確定順序と不可分性

以下19件を順に既存Fileへ反映する。各行の両端と全行を単一Commitに含める。変更済みFileをBaseから再生成しない。1件でも不一致なら全体停止。部分Commit、担当判断による省略・追加禁止。各IDの動作は後段の同名条項を命令として適用する。行番号はBase基準。F-IDは下表、R2等の過去資料番号は出典のみで取得不要。

|順|対象|編集先|不可分条件|
|---|---|---|---|
|1|I02-A R3-03-001|F19 F01|同一登録と現行世代照合|
|2|08 RC03-S05|F08 F09|両ProducerでCMK時のmanaged引数をnullに統一|
|3|08 RC03-S01/S04、09A RC03-S03|F01|1、2のIdentityを再利用。KMS Policyは不変|
|4|12 RC05-N01/N02|F12 F01|入力と検査を同期。共有Tableを旧版で受理しない|
|5|01 RC01-S05|F14|既存の比較と更新投影のみ。Host変更なし|
|6|04 RC01-S07/S08|F03|入力と既存Stage 2の拒否だけ。Secret、Approval、通知成功判定不変|
|7|05 RC02-S01|F06|既存の認証拒否を維持。応答検査だけ|
|8|06 RC02-S02/S03|F04 F05|ArtifactとPromotionの段階を分離|
|9|07 RC02-S04/N01|F04 F11|current ARNを両端で同期。historicalは隔離|
|10|10 RC04-S01/S02/S04、11 RC04-N02|F07|既存Reader、送信後不明、Claimを保持。新規Record開始条件のみ追加|

## 3　今回の除外

26件中7件を除外。RC01-S01/S04/S03/S06はF02の非委任・Secret前Subject依存。RC01-S09は正規Callerなし。RC04-S03/S05は真正な版供給・Baselineの実接続未成立。F02は参照専用。契約の移植、別Host、新Issuerで迂回しない。

先行保留RC01-S02/N01、RC03-S02/S06/S07、RC04-S06/N01、RC06-S01〜06、09B/Cは全て変更禁止。実Alarmタグ・Timestamp拡張、外部Reader、IAM、実Policy、Route、State移行、Config専用宛先、S3 Provider構造是正、OD-A01〜07追加差分、STG/PROD Root、12A/B、テスト・文書・依存・Workflow・管理正本は対象外。

## 4　Exact File Allowlist

12件のみ。すべて既存100644。作成・削除・改名・属性変更禁止。Writer欄は既存制約であり許可ではない。

|ID|Path|Base Blob|Mode|Writer|
|---|---|---|---|---|
|F01|`scripts/ci/draft_interface_binding.py`| `48786dbf77ed726cef88a743c07655ed88720d88` |100644| CI-INT / EXCLUSIVE / main / CANDIDATE |
|F03|`cicd/security-lake/configure_datadog_subscriber.py`| `678a0c3c9d8436aa7e2fdd6caade688b09ad248a` |100644| Exact Writer 未確定 |
|F04|`cicd/promotion/selection_contract.py`| `1a1a8a9204a18bfd679e033daf893b87057776cb` |100644| Exact Writer 未確定 |
|F05|`cicd/promotion/promote.py`| `ce4a3f332ee75d386ebb3bbdc58267180e8f0bbc` |100644| Exact Writer 未確定 |
|F06|`cicd/github-actions/scripts/oidc.sh`| `79997c10cd2245ac96a3cfc088842e19690bf398` |100644| Exact Writer 未確定 |
|F07|`ops/lambdas/event_forwarder/forwarder.py`| `74e3a6cd2c6553764a482395d69ca99fb379dfcd` |100644| PR-O / O4 / EXCLUSIVE / integration / REV6_CANDIDATE |
|F08|`infra/modules/event_integration_adapter/main.tf`| `4704e7cec8c9a1617d44fe8fba67f743207c2510` |100644| Exact Writer 未確定 |
|F09|`infra/modules/instance_schedule_controller/main.tf`| `a37e0092d8b9ece21893a1a50d61b33b467254a4` |100644| Exact Writer 未確定 |
|F11|`scripts/platform-bootstrap/render_workloads.py`| `e0eb77d2a49327e5fc1db996c05d9067c9aeb558` |100644| PR-C / C3 / EXCLUSIVE / integration / CANDIDATE |
|F12|`infra/services/dev/ca-central-1/network-protection/network-firewall-rule-group.tf`| `8a81feec58f1ab33984d0f6a1a6348076d7d7718` |100644| PR-S / S7 / EXCLUSIVE / integration / CANDIDATE |
|F14|`cicd/appdynamics/configure_controller.py`| `caefd51f082fc8d31aa7bb97ac27fe33d2e926ae` |100644| Exact Writer 未確定 |
|F19|`infra/catalog/interfaces/contracts.json`| `5f38760998952b373f42203e9913be0371cf1a4e` |100644| INT / EXCLUSIVE / integration / CANDIDATE |

参照専用（存在確認以外の追加調査不要）

-  F02  `scripts/local-workflow/handoff.py`
-  F10  `infra/modules/kms_key/main.tf.json`
-  F13  `cicd/sonarqube/configure_project.py`
-  F15  `scripts/platform-bootstrap/render_flux_tenancy.py`
-  F16  `cicd/promotion/release_lock.py`
-  F17  `AGENTS.md`
-  F18  `infra/catalog/ownership.json`
-  F20  `infra/services/dev/ca-central-1/kms/main.tf.json`
-  F21  `infra/modules/eventing/main.tf.json`
-  F22  `infra/services/dev/ca-central-1/observability/preimpl-event-integration.tf`
-  F23  `infra/services/dev/ca-central-1/developer-access/instance-schedule.tf`
-  F24  `infra/services/dev/ca-central-1/ops-automation/operations-boundary.tf`
-  F25  `infra/modules/dynamodb_table/main.tf.json`
-  F26  `infra/modules/ops_automation/main.tf.json`

## 5　共通実装規則

現行の失敗戻り値・例外型と既存の厳格parserを維持し、許可されない入力は同じ失敗経路に返す。新しい外部入力・正常系・外部I/O・環境変数・CLIオプションを追加しない。未接続部分を成功にしない。以下の検査は将来のSourceの挙動であり実装中に実行しない。既存契約と不一致、未定義の正規入力が必要、実装に選択が残る場合はSTOP。不明値の補完は禁止。


- 記載した比較項目は該当する既存の選択枝で必須、型厳密、非 null。optional は明示した場合または既存 Schema が許す非選択枝のみ。欠落・未知・余剰・反復 Key・型違い・未確定な版は成功させない。既存の投影済み閉集合を対象とし、外部 API 全体の未知 Field を一律許容・破棄して正の結果を作らない。true/false は bool のみ。0/1・文字列・空配列・null・属性不在を同一視しない。false は指定された非活性・否定の値だけで有効。必須 ID は非空文字列で正規化・推定・部分一致禁止。
- 集合は完全な対象母集団に一致し重複なし。順序のある配列は順序も含めて一致。既存 sort 規則は維持し重複を消して救済しない。Hash は元 bytes と既存 canonical 関数の入力を区別、SHA-256 は既存の 64 桁小文字 hex、OCI prefix は別。scope、purpose、対象 ID、selection/profile、各 Producer の commit/tree/state、Consumer 世代、既存 evidence_refs と期限を同じ観測単位で一致。別 Root 間で state が同値とは限らない。現在有効かつ失効していない独立 Evidence のみ。失敗は既存の拒否・BLOCKED・未確認状態または既存調停に伝播させ、成功時でも当該比較の範囲のみ。
- 静的定数・Terraform 引数・登録文字列に固有の期限、独立 Digest、外部 Receipt、API 順序は **Not Applicable**（その入力型に存在しない）。単一 scalar の集合順序も **Not Applicable**。証明や時刻を持たない API 結果へ新 Field を足さず、必要な独立条件が別途なければ上位受入を停止。共通 Guard の解除、別 Writer の暗黙利用、partial success、主体や API の自作は全行で禁止。


## 6　Registry確定ブロック

F19末尾に次のmemberを1つ追加する。下記外側のobjectは追加範囲を示す。既存13キーの順序・値・型を保持。

```json
{"signal_contracts_v1":{"cloudwatch.composite.primary":{
  "owner":"observability","phase":"observability:signals","fu":"O2","kind":"cloudwatch-composite",
  "metric_resource_address":"module.composition.module.observability_alarms.aws_cloudwatch_metric_alarm.this[\"candidate\"]",
  "composite_resource_address":"module.composition.module.observability_alarms.aws_cloudwatch_composite_alarm.this[\"candidate\"]",
  "r5_refs":["B194","B195","B198"]
}}}
```

F01の現行 _anchored で既存検証後のdocuments[0]を使用。上記の固定定義を期待値としmap全体、型、ID、参照順を完全一致で検査。現行 _compile にも同じ検査を共有し返却6要素は維持。L1539とL3765のID比較を同じ固定IDに集約。旧世代の単独比較は変更しない。新規Keyを旧世代へ逆適用しない。再読込・自己発行・旧pin変更禁止。正式なF19 raw/canonical、context_sha256、独立context_digestの再発行までは新版受入れ不成立。再発行作業は対象外。

## 7　採用契約の実装命令

以下の変更後条件を既存の同名処理へ適用し、変更前の説明は照合にのみ使用する。非活性・拒否条件の記述は必須。外部証明不足時は既存拒否を維持。対象外の依存は参照だけとする。

**RC03-S05**（F08 L16,30–49 ← F22、F09 L41 以降 ← F23、W05）。独立した二つの Producer で local.queue_sse の CMK 選択枝のみ。前者は events と処理 DLQ、後者は scheduler commands とその DLQ。Writer は各 Module ごとに別確認。Terraform true/false と null、API 未返却を混同しない。

| ケース | Terraform sqs_managed_sse_enabled / kms_master_key_id | AWS 独立観測 |
|---|---|---|
| 有効な queue_kms_key_arn 選択 | 現 false → **null**（引数を未指定扱い） / その ARN | 実 CMK が同一、managed は明示 false。欠落・null・文字列は拒否 |
| 正式に非 CMK 選択 | true / null を維持 | 既存 managed=true 契約。鍵なしと無観測を混同しない |
| 未選択・入力不完全 | Resource 生成や非 CMK fallback を追加しない | 証拠なし、不成立 |

既に修正済みの Q3、他の Queue、Key Policy、Scope、State、Schedule、Timeout は変えない。観測比較は既存対象だけで、scheduler へ新しい Evidence 型を足さない。


### ACG-08 — RC03-S01 / S04（PC04, CF-05）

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



### ACG-09A — RC03-S03（PC04/05, CF-05）

**対象は比較と拒否だけ。** F01 L1498–1590,1692,3552–3700,3748–85,3983–84,4045–99、C15 L417–496、F08 L305–356、F21 L108–112、F19、S3 L675–704,789–816,853,991。既存 inventory は schema_version=1、scope/selection_payload_sha256/profile_binding_sha256/consumer 世代、選択別 Root projection、通知の既存 E100/E101 アンカーを使用する。通知ルートは昇順一意で既存の sns/eventbridge のみ。S は sns が選択されていること、E は ops.events があり ops.notification-topic が生成対象であること、H は bmc_helix 選択と当該 adapter・dispatch の拘束がともに成立すること。E と eventbridge の文字列を同義に扱わない。H かつ非 E は拒否。

| Publisher 群 | S/E/H | Primary | Fault | ops Key の Alarm 用追加比較 |
|---|---|---|---|---|
| なし | 0/0/0, 0/1/0 | Topic なし | E のときのみ Topic あり、Publisher=[]、Deny のみ | 0 件、Alarm Sid なし |
| Primary のみ | 1/0/0, 1/1/0 | 一意の Composite | E のときのみ存在、空 Publisher | 1 ARN |
| Helix 障害のみ | 0/1/1 | Topic なし | 障害 4 件 | 4 ARN |
| 両方 | 1/1/1 | 一意の Composite | 別 Topic に障害 4 件 | 5 ARN、一意かつ昇順、Sid は 1 個 |

全行で欠落、余剰、重複、別 Topic/Role/世代、異なる Owner、未選択の Resource、非選択の Allow、Scope 違い、Subscriber への逆流、Metric Child/Suppressor/未知 Alarm の追加を拒否。ゼロ Publisher と Topic 自体の不存在は異なる。上表は Publisher 条件だけで、他 Edge の必須条件を解除しない。

1. E065 は既存 payload の notification_routes/log_group_arns/alarm_topic_arn と details の topic_key_arn/configuration_sha256 を完全照合。選択 E136/E137 の実ログ和集合は非空、一意、昇順。S のときだけ observability の専用 Topic・ops Key がともに必要。非 S のときは両方 **明示 null**。name は P- に続き英数・_・- の 1–220、Topic 名全体 ≤80、P-eventbus-ops と別。SNS ARN は同一 Scope・名前の実 ARN。ops.notification-topic は P-eventbus-ops 固定。
2. E067 は 第6節の単一ID、configuration_sha256、signal_id、notification_routes、metric_alarm、composite_alarm、suppressor_alarm、expected_sns_topic_arn を比較。N=設計 name は上記 P- 接頭・既存制約、N-composite の **ARN 全体 ≤255**。namespace/metric_name および dimensions の Key/Value は既存の先頭可視文字と以降の空白可 ASCII で各 1–255、dimensions は map ≤30。threshold は Terraform number のうち現行 Binder に合う厳密 int（bool/浮動小数・文字列不可）。threshold の業務値は作らない。実 Metric ARN、Sum、Period 60、EvaluationPeriods 3、GreaterThanThreshold、missing、実 Composite の ALARM(実 Metric ARN)、両方 actions_enabled=false。SNS 選択時だけ alarm_actions/ok_actions は E065 Topic 1 件、その他は []、insufficient_data_actions=[]。Suppressor は同一 Account/Region の別 Alarm、既存 name 制約 1–255、owner_receipt_sha256 が有効、wait/extension 各 60。S3 F09 の Provider v6.72.0 は該当属性が最大 1 要素の list、E067 は ARN 文字列と整数 2 項。正式に同一要素から独立に正規化できない場合は拒否。v1 へ新 Field を足さない。実際の payload は signal_ids と composite_alarm_arns 各 singleton。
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




**RC05-N01**（F01 L2611–2696,2797,3703–33、R2 L4089–4129）。_o23_network は既存の Firewall ARN/Policy、対象 AZ、Private CIDR と Endpoint の一致、Direct NAT 排他を維持し、Subnet ID → {subnet_id,cidr_block,availability_zone} の非空 map、未充足なら既存 None/拒否のまま。_o23_paths の現状は subset 検査の後 Key 等値を返す。両空の論理真を除外する。既存 E118/E140 Caller は既に private の空を抑止しており、Helper の弱さを即 Runtime 漏れと評価しない。

- 既存戻り型 bool を維持し、非空の paths と private を必須化。未知 Subnet は拒否、正当な一部しかない場合は incomplete（false）、全保護 Subnet の Key 完全一致のみ true。Workload 配置の一部と Route 母集団全体を混同しない。
- Path は private/firewall/nat 各 route_table_id、nat_subnet_id、nat_gateway_id、nat_ipv4_default_target（IGW）の既存 prefix と小文字 hex 8/17 桁を維持。AZ ごとに Private Table を 1 件に固定、別 AZ に再使用しない。Private/Firewall/NAT Public の Table 集合は互いに交差なし。全 Path の IGW は VPC 内で同一。既存 AZ 内の NAT、Subnet、Firewall/Public Table 同一、AZ 間の各一意性を維持。
- availability_zone は subnet 所属、private_ipv4_default_target と nat_return_target は同じ AZ の Endpoint、firewall_ipv4_default_target は同じ NAT、nat_return_cidr は各 private CIDR、ipv6_default_route=null、alternate_egress_targets=[]。既存 digest(path)=digest(expected)、domain_inventory_sha256、route_paths_sha256、Scope を維持。E118 _o23_input は projection/None、E140 _helix_egress は fields/拒否。E140 は Function と同じ VPC/Subnets/単一 SG、同じ Host のみ。A2-S の共有 Public Multi-AZ の正の認定は **v1 では保留**。

**RC05-N02**（F12 L149–166、F19 L2991–93,4663–65、F01 L2566–2608、R2 L4142–52）。F12 は現在 evidence_ref 末尾 {0,254}、F19 は {0,127}。**F12 PRODUCER_CONTRACT + F01 REJECTION_ONLY を同一変更**。F19 の上限を広げない。review.evidence_ref は ASCII 全文 `[A-Za-z0-9][A-Za-z0-9._/-]{0,127}`。Domain は先頭の . を最大一つ除いた本文 1–253、既存小文字 DNS label 1–63、末尾英字 2–63、末尾 . / wildcard / 空・別表記を拒否。suffix_approved は先頭 . の有無に厳密 bool 一致、Literal は明示 false。各 Route の既存対象 Selector、非空 domains、重複禁止。expected が PagerDuty でも Helix 選択時はその Route 1 件・Literal 1 件、非選択時は追加不要。PagerDuty は events.pagerduty.com だけ。新しい明示承認 Field は足さず既存の o23-domain-review-v1（scope,selection_payload_sha256,route_id,selection_id,domain,suffix_approved）、OFFLINE/VERIFIED、既存参照・期限と Digest、allowed_domains/reviewed_suffixes 完全一致を維持。_o23_domains は唯一の対象 Route ID または既存 None のまま。実 Route/Firewall を変更しない。


**RC01-S05**（F14 L326–56,366–407；R2 L529–576）。build_desired の新規作成最小集合は不変。reconcile が既存 ID を独立 Inventory と照合した上で取得した有効な本人の Policy detail に限り、enabled が厳密 false、id は読取専用、name 一致。比較用と送信用を分離し、既存の意味を消す UPDATE を防ぐ。

| events 直下 | 欠落 | null | 空 list | 非空 list / 異型 / false |
|---|---|---|---|---|
| otherEvents | 追加しない | 拒否 | 比較で既知の既定値、既存更新用投影に同じ [] を保持 | 更新拒否 |
| customEvents | 追加しない | 拒否 | 同上 | 更新拒否 |
| anomalyEvents | 追加しない | 既存除外のみ | 既存除外のみ | 拒否 |

未知 Key や既定値の型違いを比較差分として PUT に流さない。既存 DEFAULTS と OMITTABLE の位置だけを例外とし、既知の空配列を新規要求へ補わない。全件確認・所有権・disabled・rate/再認証・単回送信・独立 postcondition を保持。対象 Edition の正式な書込投影が確定しない場合は変更禁止。RC01-S02 の Sonar 仕様を流用しない。



**RC01-S07**（F03 L93–119, subscriber_request, source_pairs；R2 L587–610）。既存非空 list の各要素を CLOUD_TRAIL_MGMT、VPC_FLOW、ROUTE53、SH_FINDINGS の文字列に限定したまま、重複検査後に CLOUD_TRAIL_MGMT ちょうど 1 件を要求。sourceVersion は各々文字列 2.0、既存の正規整列と Reader の完全比較。set 化した後の重複確認で代用不可。Preview の不足入力は既存 EXTERNAL_INPUT_REQUIRED のまま。正式契約を補完しない。

**RC01-S08**（F03 validate, compare_subscriber L168–70, inspect_subscribers, create_notification L402–425；R2 L610–624）。GetSubscriber の UUID、所有 ARN、Source、Bucket、所有者と同じ Account の完全な roleArn を比較後、Stage 2 で cfg.notification_role_arn と同一なら直ちに拒否。既存の必須入力がない場合は比較成立しない。別文字列は必要条件だけ。IAM Role Path を落とさず STS ARN を代用せず、Subscriber Role、Invocation Role、独立 Reader の各 RoleId/Trust/Owner、限定 PassRole、Target との世代別対応がないなら肯定禁止。設定値の違いだけで実体分離を認めない。



### ACG-05 — RC02-S01（F06 L59–80,113、R2 L4894–4918）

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

### ACG-06 — RC02-S02 / S03（PC03, CF-03/04）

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

### ACG-07 — RC02-S04 / N01（PC03, CF-04）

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



**RC04-S01**（F07 L237–262,316,449–472,580–598；R2 L2550–66）。現 _check_bmc_response には statusCode の文字列化、position の緩い同値、未知属性を含む成功可能性がある。Generic 側にも L316 の呼出があるため、**Helix v2 CREATE の経路だけ** に限定し他の呼出の意味を変えない。HTTP は int 200、最大 65,536 bytes、単一厳格 JSON object、最上位は responseTimeStamp=正の int、statusCode=文字列「200」、statusMsg=文字列「OK」、results=長さ 1 の list の 4 項。唯一の要素は position=int 1、id=既存 _event_id の 1–256 文字（点だけの . と .. を除く）、status=文字列 SUCCESS の 3 項。部分 207、混在、型違い、余分・重複、未知成功は不成立。結果は accepted ID のみで、Claim 再読→OPEN_ACCEPTED の条件更新→独立再読必須。PATCH は別契約（L590–94 の responseTimeStamp,statusCode,statusMsg,successfullEventIds=[当該 ID]）のまま。送信後不明は Claim を戻さない。

**RC04-S02**（F07 L475–94,578,587,601–606；R2 L2575–2596）。同 Origin・別 Reader の LOGIN→SEARCH、既存 size=2、source_identifier.keyword と generation、sort/script_fields を保つ。検索隠蔽のための追加フィルタ不可。HTTP int 200、原文 ≤262,144 bytes。root status、responses の唯一の row.status は両方 strict int 200、timed_out is false。error、部分成功・省略・切捨て、unknown status は拒否。_shards は total=successful>0、failed=0、skipped は存在時 int 0..successful、矛盾する failures なし。hits.total.relation=eq、value は非負 int、hits.hits は list、結果一致は両方 1 のときのみ。_source の source_identifier、_tenant_id、_identifier、class=EVENT、期待 OPEN/CLOSED を同一 Generation、Reader Tenant、承認 ID に一致させる。欠落、0 件、多数、別 ID、timeout は照合成功にも再送理由にもならない。返却は既存 _hash([generation,ident,tenant_id,status])。Reader の全件可視性、応答版が未確定なら正常系拡張なし。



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



## 8　採用IDの関数と呼出境界

| ID / ACG | F-ID（参照を含む） | Function / Resource | 既存 Producer → Caller → Consumer / 欠落 | 既存契約から保持・補正する点 |
| --- | --- | --- | --- | --- |

| RC01-S05 / ACG-01 | F14 | equivalent / reconcile / build_desired | 独立取得されたPolicy detail→reconcile→Client PUT候補 | 既存known空配列を保全、文書化されたanomalyEvents空/nullのみ狭く除外、未知追加Fieldを捨てない／Sendしない。idはRead-only、disabledと既存書込境界維持。対象版の全入力組合せは未証明 |
| RC01-S07 / ACG-04 | F03 | validate / subscriber_request / source_pairs | 既存Stage config→validate→Source request→readback | 正規Source一覧、管理Source CLOUD_TRAIL_MGMT必須、重複除外ではなく拒否、非空・既知値・固定Version。Terraform set化でRaw重複不存在を証明しない |
| RC01-S08 / ACG-04 | F03 | validate / compare_subscriber / create_notification | 既存Subscriber ARNとInvocation Role→validate、Stage 2 Role確認 | 同一Role ARNを拒否。型/Account/RoleId/Trust/PassRoleは役割別かつ独立、文字列差だけで実体分離を証明しない |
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
| RC04-S04 / ACG-10 | F07, F08 | _get_lifecycle / _put_lifecycle / _helix_transition / _reconcile | DynamoDB Strong Read（既存PK/SK）→Live lifecycle型; _helix_transition caller | 必要なRevision残数と既存generation/受理ID/Reconciliation Digestを開始前に比較。結果不明は隔離、TTL自動解放や再送なし。形式だけのDigestを採用しない |
| RC04-N02 / ACG-11 | F07, F08 | _budget / handler / _helix_transition / _helix_request | Lambda残時間→未開始SQS Recordの判定→既存部分失敗応答 | 境界不足なら未開始Recordを失敗として返し、新規Claim/秘密取得/HTTPしない。開始済みは既存調停/結果不明を維持。実Rate・Timeout・SDK・個別最大値を推定しない |
| RC05-N01 / ACG-12 | F01 | _o23_network / _o23_paths → _o23_input、_helix_egress | 既存E118/E140配置＋Path Map→PagerDuty/Helixの既存caller | 非空・完全Subset照合、同一AZ内Private Table一致/IGW一致・集合重複なしの狭い拒否強化。共有Public Multi-AZの肯定判定は未供給。経路方式選定なし |
| RC05-N02 / ACG-12 | F01, F12, F19 | _o23_domains / FQDN Allowlist Root検査 / E118・E140 | 承認済み非秘密レビュー原本→Terraform RootとBinderの双方 | 同一既存上限でRef 1–128とDNS本体1–253、型、単一Helix Literal、既存PagerDuty条件を揃える。null/欠落/未知Selector/期限/不一致はFail-closed。Role・Route変更しない |
| RC03-S03 / ACG-09A | F01, F10, F19, F20, F21, C15 | _notification_inventory / _notification_keys / _notification_source_input / _source_consistency | Root Alarm・Topic＋独立証拠 → _source_leaf → E033/035, E065/067 比較。最後の整合検査だけでは未到達 | 既存 Publisher 照合を超え、Topic 本体・Policy・用途・Subscription の欠落/矛盾は拒否。KMS Allow を作らない。 |
| R3-03-001 / I02-A | F19, F01, C8, C10–12, C15 | signal_contracts_v1（欠落）/ _anchored / _notification_inventory / _notification_source_input | INT F19 → _anchored → bind 系、C15 Root → 既存 E067。静的文字列だけ | 閉じた 1 件を固定文書で検査、D L1225 と C11/C15 に一致。E067 の形・件数・過去定義を不変。 |

## 9　実行契約（未発効）

- Method C。Ownerが対象1体、期限、再委譲禁止、同一Git格納者、独立Reviewerを明記。各PathのWriter/FU、目的、Branch適用根拠、O-02および該当O-13/O-21・O-25の決定、AGENTSの工程延期条件、信頼済みBaseの承認を個別に要求。規則未一致のF03/04/05/06/08/09/14は未許可。F01はmain、F07/11/12/19はintegrationの専任資格が当該Branchで同時成立すること。兼務不能なら全体停止。F02は常に除外。規則自体を変更しない。
- P-01成功と独立確認後も本番Repositoryへの別承認が必要。編集前に正式Checkout・originの取得先と格納先、指定Branch、local/remoteのBase一致、Parent/Tree、clean index/worktree/untracked、12 Blob/Mode、symlinkなし、正式Actor権限・排他・Guard・Ruleset、起動対象Workflowなし、Open PRなしを既存の許可された読取手段で確認。不明・不一致は停止。checkout変更や試験書込禁止。
- 編集後は変更範囲を静的に目視し、12 Pathのみ明示stage。差分Pathとindexの一致、余計な変更なし、Remote不変を確認。単一親Base、単一通常Commit。Author/CommitterともTakayuki Ishida <353623640+takayuki-ishida-engineer@users.noreply.github.com>を当該Commitにのみ指定。Messageは `Implement Batch 11B-4 bounded source contracts`。既存hook回避、恒久設定禁止。
- Push前にCommit SHA、Parent、Identity、12 Path、Remote、権限、PR・Triggerを再照合。通常Pushは `git push origin HEAD:refs/heads/claude/preimpl-option-c-20261211` の1回だけ。終了時に委任失効。成功後の追加照会禁止。拒否・通信不明も停止。再試行、reset、amend、rebase、force、merge、PR禁止。
- テスト、構文検査、lint、format、build、git diff --check、Terraform、CI、Runtime、認証試験、追加調査、独立監査禁止。停止時は変更を保全し、工程・不一致ID・期待値と非機密な実値・未処理範囲を報告。結果はBase、Actor、19件別実施状況、変更Path、Commit SHA、Push応答、残存障害、未検証範囲を記録。Git成功をSource全体完成としない。別主体が後日独立監査する。

## 10　機械適用用の単一差分案
発効後のみ第9節の編集前条件を満たした同一主体が実施。第2節の10段階を論理順とし、F01の1・3・4、F04の8・9は各1ファイルに統合済み。途中版を保存しない。各条項は差分の説明と制約であり別途手編集しない。下のdiffフェンス内部の先頭から最終LFまでのUTF-8原文をリポジトリ直下で git apply --index --whitespace=nowarn の標準入力に一度だけ渡す。Repo内にPatchを置かない。これで第9節の明示stageを兼ねる。部分適用・3-way・再生成・自動修復・別経路禁止。入力できない場合や不一致時は即停止。後続は第9節の操作確認と格納・報告に限定。

差分原文 SHA-256  527e45ba6fe9588caa752bdd8a0d007ea148b557b3314dbe03767a202c25773e

```diff
diff --git a/infra/catalog/interfaces/contracts.json b/infra/catalog/interfaces/contracts.json
--- a/infra/catalog/interfaces/contracts.json
+++ b/infra/catalog/interfaces/contracts.json
@@ -8189,5 +8189,20 @@
       "projection": "helix-egress-allowlist-ref",
       "input_name": "comparison_only"
     }
+  },
+  "signal_contracts_v1": {
+    "cloudwatch.composite.primary": {
+      "owner": "observability",
+      "phase": "observability:signals",
+      "fu": "O2",
+      "kind": "cloudwatch-composite",
+      "metric_resource_address": "module.composition.module.observability_alarms.aws_cloudwatch_metric_alarm.this[\"candidate\"]",
+      "composite_resource_address": "module.composition.module.observability_alarms.aws_cloudwatch_composite_alarm.this[\"candidate\"]",
+      "r5_refs": [
+        "B194",
+        "B195",
+        "B198"
+      ]
+    }
   }
 }
diff --git a/scripts/ci/draft_interface_binding.py b/scripts/ci/draft_interface_binding.py
--- a/scripts/ci/draft_interface_binding.py
+++ b/scripts/ci/draft_interface_binding.py
@@ -48,7 +48,12 @@
     return _compile(*(strict_json((ROOT / path).read_text(encoding="utf-8")) for path in CATALOG_PATHS))
 
 
+_PRIMARY_SIGNAL = "cloudwatch.composite.primary"
+_SIGNAL_REGISTRY = {'cloudwatch.composite.primary': {'owner': 'observability', 'phase': 'observability:signals', 'fu': 'O2', 'kind': 'cloudwatch-composite', 'metric_resource_address': 'module.composition.module.observability_alarms.aws_cloudwatch_metric_alarm.this["candidate"]', 'composite_resource_address': 'module.composition.module.observability_alarms.aws_cloudwatch_composite_alarm.this["candidate"]', 'r5_refs': ['B194', 'B195', 'B198']}}
+
+
 def _compile(contracts, dependencies, inventory):
+    require(contracts.get("signal_contracts_v1") == _SIGNAL_REGISTRY, "primary-signal-registry")
     payloads = {**contracts["interface_payload_schemas"],
                 "network-v1": contracts["network_v1_schema"], "network-v2": contracts["network_v2_schema"]}
     return (
@@ -1536,7 +1541,8 @@
             require((topic is not None) == ("sns" in routes), "notification-topic")
             if topic is not None:
                 observed(topic, "topic_name signal_id")
-                require(topic["signal_id"] == "cloudwatch.composite.primary" and signal is not None
+                require(topic["signal_id"] == _PRIMARY_SIGNAL and signal is not None
+                        and type(topic["topic_name"]) is str and 1 <= len(topic["topic_name"]) <= 80
                         and topic["topic_name"] != scope["project"] + "-dev-eventbus-ops", "notification-topic-owner")
                 purposes.add("obs.alarm-topic")
             if signal is not None:
@@ -1556,7 +1562,7 @@
                 observed(adapter, "delivery_mode source_topic_arns source_event_rule_arns alarm_topic_arn queue_kms_key_arn "
                          "table_kms_key_arn log_kms_key_arn destination_host secret_metadata_sha256")
                 require(adapter["delivery_mode"] == "bmc_helix_v2" and adapter["source_topic_arns"] == []
-                        and len(adapter["source_event_rule_arns"]) == 1 and signal is not None, "helix-source")
+                        and adapter["source_event_rule_arns"] == [_helix_rules(scope)[1]] and signal is not None, "helix-source")
                 purposes.update(("obs.helix.events", "obs.helix.processing-dlq", "obs.helix.lifecycle", "obs.helix.function-logs"))
         else:
             _sec_shape(conf, "operations_design ssm_runbooks")
@@ -2573,9 +2579,14 @@
                                   envelope["approval_ref"], *envelope["evidence_refs"]}
     domains, suffixes, routes = set(), set(), []
     complete = True
+    helix = "optional.bmc_helix=true"
+    require(sum(r["selection_id"] == helix for r in payload["routes"].values()) == int(helix in selected),
+            "helix-route-count")
     for route_id, route in payload["routes"].items():
         selector = route["selection_id"]
         require(selector in selected, "egress-route-selection")
+        require(route["domains"] and (selector != helix or
+                (len(route["domains"]) == 1 and not next(iter(route["domains"])).startswith("."))), "route-host")
         if selector == expected:
             routes.append(route_id)
             if expected == "optional.bmc_helix=true":
@@ -2585,6 +2596,8 @@
         for domain, review in route["domains"].items():
             ref = review["evidence_ref"]
             suffix = domain.startswith(".")
+            require(type(ref) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,127}", ref)
+                    and len(domain.removeprefix(".")) <= 253, "domain-review-bound")
             require(domain not in domains and ref not in refs and review["suffix_approved"] is suffix
                     and re.fullmatch(r"[.]?([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?[.])+[a-z]{2,63}", domain),
                     "egress-domain")
@@ -2637,6 +2650,9 @@
 
 def _o23_paths(paths, private, payload):
     require(type(paths) is dict and paths.keys() <= private.keys(), "egress-route-inventory")
+    if not private or not paths:
+        return False
+    owners, private_tables, gateways = {}, {}, set()
     by_zone = {}
     for subnet, path in paths.items():
         az = private[subnet]["availability_zone"]
@@ -2647,6 +2663,12 @@
                               ("nat_gateway_id", "nat"), ("nat_ipv4_default_target", "igw")):
             observed[field] = path[field]
             require(re.fullmatch(prefix + "-([0-9a-f]{8}|[0-9a-f]{17})", path[field]), "egress-route-id")
+        require(private_tables.setdefault(az, path["private_route_table_id"]) == path["private_route_table_id"],
+                "zone-private-table")
+        gateways.add(path["nat_ipv4_default_target"])
+        require(len(gateways) == 1, "single-igw")
+        for field in ("private_route_table_id", "firewall_route_table_id", "nat_route_table_id"):
+            require(owners.setdefault(path[field], (az, field)) == (az, field), "route-table-owner")
         require(len({v for k, v in observed.items() if k.endswith("route_table_id")}) == 3
                 and observed["nat_subnet_id"] not in private
                 and observed["nat_subnet_id"] not in payload["firewall_subnet_ids_by_az"].values(), "egress-route-tables")
@@ -3549,9 +3571,53 @@
              Action=["kms:DescribeKey"], Resource="*")]
 
 
+def _helix_rules(scope):
+    prefix = scope["project"] + "-dev"
+    rule = "arn:aws:events:ca-central-1:" + scope["account_id"] + ":rule/"
+    return (rule + prefix + "-rule-helix-forward",
+            rule + prefix + "-eventbus-ops/" + prefix + "-rule-helix-dispatch")
+
+
+def _queue_contract(body, scope, lane, helix=True):
+    prefix = scope["project"] + "-dev"
+    account = scope["account_id"]
+    name = prefix + {"Q": "-sqs-helix", "PD": "-sqs-helix-dlq", "TD": "-eventbus-ops-dlq"}[lane]
+    base = "arn:aws:sqs:ca-central-1:" + account + ":"
+    arn = base + name
+    require(body["queue_arn"] == arn and body["sqs_managed_sse_enabled"] is False
+            and body["queue_url"] == "https://sqs.ca-central-1.amazonaws.com/" + account + "/" + name,
+            "queue-identity")
+    forward, dispatch = _helix_rules(scope)
+    deny = dict(Sid="DenyInsecureTransport", Effect="Deny", Principal="*", Action="sqs:*",
+                Resource=arn, Condition={"Bool": {"aws:SecureTransport": "false"}})
+    statements = [deny]
+    q = base + prefix + "-sqs-helix"
+    if lane == "TD":
+        deny["Condition"]["Bool"]["aws:PrincipalIsAWSService"] = "false"
+        if helix:
+            statements.insert(0, dict(Sid="HelixDispatchOnly", Effect="Allow",
+                Principal={"Service": "events.amazonaws.com"}, Action="sqs:SendMessage", Resource=arn,
+                Condition={"ArnEquals": {"aws:SourceArn": [forward, dispatch]}}))
+    elif lane == "Q":
+        statements.insert(0, dict(Sid="HelixDispatchOnly", Effect="Allow",
+            Principal={"Service": "events.amazonaws.com"}, Action="sqs:SendMessage", Resource=arn,
+            Condition={"ArnEquals": {"aws:SourceArn": dispatch}}))
+        _sec_exact(body["redrive_policy"], dict(deadLetterTargetArn=q + "-dlq", maxReceiveCount=5))
+        _sec_exact([body[k] for k in ("visibility_timeout_seconds", "message_retention_seconds",
+                                     "receive_wait_time_seconds")], [185, 345600, 20])
+    else:
+        _sec_exact(body["message_retention_seconds"], 1209600)
+        _sec_exact(body["redrive_allow_policy"], dict(redrivePermission="byQueue", sourceQueueArns=[q]))
+    _sec_exact(body["policy"], dict(Version="2012-10-17", Statement=statements))
+
+
+
 def _notification_keys(info, docs, data, inventory, scope):
     root = data["consumer"]["root"]
     row = inventory["roots"][root]
+    _source_keys(data["payload"], scope)
+    require((data["consumer"]["root"] in ("observability", "ops-automation"))
+            and row["resource_purposes"] == sorted(set(row["resource_purposes"])), "notification-owner")
     require(info["producer_generation_sha256"] == digest(_subset(data, "source_commit source_tree state_identity payload_sha256"))
             and digest(info["consumer_state_identity"]) == digest(row["producer_state_identity"])
             and info["source_inventory_sha256"] == digest(row)
@@ -3568,6 +3634,7 @@
         signal = inventory["roots"]["observability"]["configuration_projection"]["observability_signal_design"]
         require(re.fullmatch(re.escape(prefix) + "-[A-Za-z0-9_-]+", signal["name"]), "alarm-name")
         alarms["obs.alarm-topic"] = [alarm_prefix + signal["name"] + "-composite"]
+        require(len(alarms["obs.alarm-topic"][0]) <= 255, "primary-alarm-size")
     if {"ops.notification-topic", "obs.helix.events"} <= selected:
         alarms["ops.notification-topic"] = sorted(alarm_prefix + prefix + "-alarm-helix-" + name
                                                    for name in ("dlq", "backlog", "errors", "permanent"))
@@ -3598,6 +3665,8 @@
         require(grants["key_arn"] == key_arn and type(grants["grants"]) is list, "consumer-key-grants")
         _sec_exact(grant_sets.setdefault(domain, grants["grants"]), grants["grants"])
         base, actual = policy["base_policy"]["Statement"], policy["actual_policy"]["Statement"]
+        require(len(json.dumps(policy["actual_policy"], ensure_ascii=False, separators=(",", ":")).encode()) <= 32768,
+                "notification-policy-size")
         require(actual[:len(base)] == base and policy["statement_digests"] == sorted({digest(s) for s in actual[len(base):]}),
                 "consumer-key-statements")
         sids = [s["Sid"] for s in actual if "Sid" in s]
@@ -3644,6 +3713,9 @@
                 "obs.helix.function-logs": ("logs-group-v1", "log_group_arn")}[purpose]
             body = read("resource", kind, root)
             require(body[field] == arn and body["kms_key_arn"] == key_arn, "consumer-resource-key")
+            if kind == "sqs-queue-v1":
+                _queue_contract(body, scope, {"obs.helix.events": "Q", "obs.helix.processing-dlq": "PD",
+                                              "ops.transport-dlq": "TD"}[purpose], "obs.helix.events" in selected)
             if kind == "logs-group-v1":
                 require(arn == "arn:aws:logs:" + regional + "log-group:/aws/lambda/" + prefix + "-lambda-helix", "consumer-logs")
                 statement = dict(Sid="B11BNotificationFunctionLogs", Effect="Allow",
@@ -3762,7 +3834,7 @@
         design = config["observability_signal_design"]
         prefix = "arn:aws:cloudwatch:ca-central-1:" + scope["account_id"] + ":alarm:"
         metric, composite, suppressor = (details[k + "_alarm"] for k in ("metric", "composite", "suppressor"))
-        signal = "cloudwatch.composite.primary"
+        signal = _PRIMARY_SIGNAL
         require(details["signal_id"] == signal and details["notification_routes"] == routes
                 and details["configuration_sha256"] == design["configuration_sha256"]
                 and design["configuration_sha256"] in hashes, "notification-config")
@@ -3808,6 +3880,7 @@
         archive = body("archive", "event-archive-v1", "ops-automation")
         dlq = body("transport_dlq", "sqs-queue-v1", "ops-automation")
         fault = body("failure_topic", "sns-topic-v1", "ops-automation")
+        _queue_contract(dlq, scope, "TD")
         require(all(item["kms_key_arn"] == payload["ops_key_arn"] for item in (bus, archive, dlq, fault))
                 and bus["event_bus_arn"] == archive["source_bus_arn"] == payload["event_bus_arn"]
                 and bus["archive_arns"] == [archive["archive_arn"]] and archive["state"] == "ENABLED"
@@ -3839,6 +3912,8 @@
                 and queue["visibility_timeout_seconds"] == 185 and queue["message_retention_seconds"] == 345600
                 and queue["receive_wait_time_seconds"] == 20 and dlq["message_retention_seconds"] == 1209600
                 and queue["redrive_policy"]["deadLetterTargetArn"] == dlq["queue_arn"], "helix-queue")
+        _queue_contract(queue, scope, "Q")
+        _queue_contract(dlq, scope, "PD")
         _sec_exact(mapping, dict(uuid=mapping["uuid"], event_source_arn=queue["queue_arn"], function_arn=function["function_arn"],
                    state="Disabled", batch_size=10, maximum_batching_window_in_seconds=5,
                    function_response_types=["ReportBatchItemFailures"], maximum_concurrency=2))
@@ -3856,6 +3931,8 @@
         for lane in ("forward", "dispatch"):
             rule = body(lane + "_rule", "helix-rule-v1", "ops-automation")
             target, = rule["targets"].values()
+            require(rule["rule_arn"] == _helix_rules(scope)[lane == "dispatch"]
+                    and set(rule["targets"]) == {target["id"]}, "helix-rule-identity")
             _sec_shape(target, "id arn role_arn dead_letter_arn retry_policy input input_path input_transformer")
             require(rule["state"] == "DISABLED" and target["id"] == ("helix-bus" if lane == "forward" else "helix-queue")
                     and target["input"] is target["input_path"] is target["input_transformer"] is None
@@ -4057,7 +4134,7 @@
             for proof in (leaves[key].get("proofs") or {}).values():
                 if proof["kind"] in ("kms-policy-v1", "kms-key-v1", "kms-grants-v1"):
                     identity = (proof["kind"], proof["body"]["key_arn"])
-                    _sec_exact(shared.setdefault(identity, proof["body"]), proof["body"])
+                    _sec_exact(shared.setdefault(identity, proof), proof)
     if "E065" in values:
         telemetry = values["E065"]
         logs = [arn for k in ("E136", "E137") if k in values for arn in values[k]["log_group_arns"]]
diff --git a/infra/modules/event_integration_adapter/main.tf b/infra/modules/event_integration_adapter/main.tf
--- a/infra/modules/event_integration_adapter/main.tf
+++ b/infra/modules/event_integration_adapter/main.tf
@@ -13,7 +13,7 @@
   base     = "${var.name_prefix}-%s-${var.purpose}"
   function = format(local.base, "lambda")
 
-  queue_sse = var.queue_kms_key_arn == null ? { sqs_managed_sse_enabled = true, kms_master_key_id = null } : { sqs_managed_sse_enabled = false, kms_master_key_id = var.queue_kms_key_arn }
+  queue_sse = var.queue_kms_key_arn == null ? { sqs_managed_sse_enabled = true, kms_master_key_id = null } : { sqs_managed_sse_enabled = null, kms_master_key_id = var.queue_kms_key_arn }
 
   tags = merge(var.tags, { service = "lambda" })
 }
diff --git a/infra/modules/instance_schedule_controller/main.tf b/infra/modules/instance_schedule_controller/main.tf
--- a/infra/modules/instance_schedule_controller/main.tf
+++ b/infra/modules/instance_schedule_controller/main.tf
@@ -38,7 +38,7 @@
     local.weekdays == "MON,TUE,WED,THU,FRI"
   )
 
-  queue_sse = var.queue_kms_key_arn == null ? { sqs_managed_sse_enabled = true, kms_master_key_id = null } : { sqs_managed_sse_enabled = false, kms_master_key_id = var.queue_kms_key_arn }
+  queue_sse = var.queue_kms_key_arn == null ? { sqs_managed_sse_enabled = true, kms_master_key_id = null } : { sqs_managed_sse_enabled = null, kms_master_key_id = var.queue_kms_key_arn }
 
   tags = merge(var.tags, { service = "schedule" })
 }
diff --git a/infra/services/dev/ca-central-1/network-protection/network-firewall-rule-group.tf b/infra/services/dev/ca-central-1/network-protection/network-firewall-rule-group.tf
--- a/infra/services/dev/ca-central-1/network-protection/network-firewall-rule-group.tf
+++ b/infra/services/dev/ca-central-1/network-protection/network-firewall-rule-group.tf
@@ -149,15 +149,20 @@
   validation {
     condition = var.saas_egress_contract == null ? true : try(
       length(local.saas_egress_routes) > 0 &&
+      length([for r in values(local.saas_egress_routes) : r if r.selection_id == "optional.bmc_helix=true"]) ==
+      (contains(local.saas_egress_selected_ids, "optional.bmc_helix=true") ? 1 : 0) &&
       alltrue([for key, route in local.saas_egress_routes :
         can(regex("^[a-z0-9][a-z0-9._-]{0,127}$", key)) &&
         contains(local.saas_egress_associations, route.selection_id) &&
         contains(local.saas_egress_selected_ids, route.selection_id) &&
         length(route.domains) > 0 &&
+        (route.selection_id != "optional.bmc_helix=true" ||
+          (length(route.domains) == 1 && !startswith(keys(route.domains)[0], "."))) &&
+        (route.selection_id != "and.pagerduty=true" || (length(route.domains) == 1 && contains(keys(route.domains), "events.pagerduty.com"))) &&
         alltrue([for domain, review in route.domains :
           can(regex("^[.]?([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?[.])+[a-z]{2,63}$", domain)) &&
           length(trimprefix(domain, ".")) <= 253 &&
-          can(regex("^[A-Za-z0-9][A-Za-z0-9._/-]{0,254}$", review.evidence_ref)) &&
+          can(regex("^[A-Za-z0-9][A-Za-z0-9._/-]{0,127}$", review.evidence_ref)) &&
           review.suffix_approved == startswith(domain, ".")
         ])
       ]), false
diff --git a/cicd/appdynamics/configure_controller.py b/cicd/appdynamics/configure_controller.py
--- a/cicd/appdynamics/configure_controller.py
+++ b/cicd/appdynamics/configure_controller.py
@@ -341,7 +341,7 @@
     require(type(actual) is type(wanted))
     if isinstance(wanted, dict):
         for key in actual.keys() - wanted.keys():
-            require(actual[key] in DEFAULTS.get(path, {}).get(key, ()))
+            require(any(type(actual[key]) is type(v) and actual[key] == v for v in DEFAULTS.get(path, {}).get(key, ())))
         same = True
         for key, value in wanted.items():
             field = f"{path}.{key}" if path else key
@@ -388,6 +388,11 @@
                 if "anomalyEvents" in events:
                     fields["events"] = {k: v for k, v in events.items() if k != "anomalyEvents"}
                 require("anomalyEvents" not in payload["events"])
+                payload = dict(payload, events=dict(payload["events"]))
+                for key in ("otherEvents", "customEvents"):
+                    if key in events:
+                        require(type(events[key]) is list and not events[key])
+                        payload["events"][key] = []
             operation = "NOOP" if equivalent(fields, payload) else "UPDATE"
         pending.append((kind, payload, number, operation))
 
diff --git a/cicd/security-lake/configure_datadog_subscriber.py b/cicd/security-lake/configure_datadog_subscriber.py
--- a/cicd/security-lake/configure_datadog_subscriber.py
+++ b/cicd/security-lake/configure_datadog_subscriber.py
@@ -93,6 +93,7 @@
     names = cfg["source_names"]
     require(type(names) is list and names and all(type(n) is str and n in SOURCES for n in names))
     require(len(names) == len(set(names)))
+    require("CLOUD_TRAIL_MGMT" in names)
     validators = {
         "site": lambda s: type(s) is str and s in HOSTS,
         "bucket_arn": lake_bucket,
@@ -409,6 +410,8 @@
     owned = cfg["owned_subscriber_id"]
     require(owned is not None)
     item = inspect_subscribers(securitylake, cfg, context=context)
+    require(role_in_account(item.get("roleArn"), cfg["scope"]["account_id"])
+            and item["roleArn"] != cfg["notification_role_arn"])
     if item.get("subscriberEndpoint") not in (None, "") or item.get("subscriberStatus") != "READY":
         return {"status": "EXISTING_NOTIFICATION_REVIEW_REQUIRED"}
     context.authority.require_fresh_notification_absence(owned)
diff --git a/cicd/github-actions/scripts/oidc.sh b/cicd/github-actions/scripts/oidc.sh
--- a/cicd/github-actions/scripts/oidc.sh
+++ b/cicd/github-actions/scripts/oidc.sh
@@ -66,15 +66,38 @@
      "${audience}" == "${approved_audience}" && "${approved_username}" =~ ^[^[:space:][:cntrl:]]+$ ]] ||
     { echo "Independent JFrog mapping required" >&2; exit 1; }
   token="$(github_token "${audience}")"
-  response="$(jq -n --arg t "${token}" --arg p "${provider}" \
+  response="$(jq -n --arg t "$token" --arg p "$provider" \
       '{grant_type:"urn:ietf:params:oauth:grant-type:token-exchange", subject_token_type:"urn:ietf:params:oauth:token-type:id_token", subject_token:$t, provider_name:$p}' \
-    | curl --fail --silent --show-error --proto '=https' --tlsv1.2 \
-        -H 'Content-Type: application/json' --data @- "${url}/access/api/v1/oidc/token")"
-  local access_token username
-  access_token="$(jq -er '.access_token' <<<"${response}")"
-  username="$(jq -er '.username | select(type == "string" and length > 0) |
-    select(all(explode[]; . > 32 and . != 127))' <<<"${response}")"
-  [[ "${username}" == "${approved_username}" ]] || { echo "JFrog identity mismatch" >&2; exit 1; }
+    | curl -q --fail --silent --show-error --proto '=https' --tlsv1.2 --max-filesize 131072 \
+        -H 'Content-Type: application/json' --data @- --write-out '\n%{http_code}\n%{size_download}\n%{content_type}' \
+        "${url}/access/api/v1/oidc/token" | python3 -I -c '
+import json,re,sys
+def reject(*args):
+    raise ValueError
+def unique(items):
+    obj=dict(items)
+    return obj if len(obj)==len(items) else reject()
+try:
+    raw,status,size,mime=sys.stdin.buffer.read(132097).rsplit(b"\n",3)
+    if status!=b"200" or size!=str(len(raw)).encode() or len(raw)>131072 or len(mime)>512:
+        reject()
+    if mime.split(b";")[0].strip().lower()!=b"application/json":
+        reject()
+    doc=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=reject)
+    if type(doc)!=dict or doc.keys()-{"username","access_token","expires_in","token_type"}:
+        reject()
+    ttl=doc.get("expires_in",1)
+    if type(ttl)!=int or not 0<ttl<=3600 or doc.get("token_type","Bearer")!="Bearer":
+        reject()
+    if not re.fullmatch("[A-Za-z0-9._@+-]{1,128}",doc["username"]) or doc["username"]!=sys.argv[1]:
+        reject()
+    if not re.fullmatch("[!-~]{1,65536}",doc["access_token"]):
+        reject()
+    print(doc["access_token"])
+except Exception:
+    sys.exit(1)
+' "$approved_username")" || exit 1
+  local access_token="$response" username="$approved_username"
   export_masked JFROG_ACCESS_TOKEN "${access_token}"
   export_masked JFROG_USERNAME "${username}"
 }
diff --git a/cicd/promotion/selection_contract.py b/cicd/promotion/selection_contract.py
--- a/cicd/promotion/selection_contract.py
+++ b/cicd/promotion/selection_contract.py
@@ -314,7 +314,23 @@
                                  artifactory_host=data["artifactory_host"])
 
 
-def _validate_inputs(data, reference, scope, op, app, purpose):
+def _eks_destination(scope):
+    check(scope["region"] == "ca-central-1" and scope["environment"] == "dev"
+          and re.fullmatch(r"[0-9]{12}", scope["account_id"]) and scope["account_id"] != "0"*12)
+    return "arn:aws:eks:ca-central-1:{account_id}:cluster/{project}-dev-eks".format(**scope)
+
+
+def _bound_payload(binder, raw, bundle, edge):
+    value = raw["roots"]["platform-addons"]["envelopes"][edge]
+    identity = bundle["edges"][edge]
+    check(identity["status"] == "READY_OFFLINE" and sha(value) == identity["envelope_raw_sha256"])
+    obj = binder._strict(value, 4_000_000)
+    check(binder.digest(obj["payload"]) == identity["payload_sha256"])
+    return obj["payload"]
+
+
+
+def _validate_inputs(data, reference, scope, op, app, purpose, current):
     _bounded(data)
     c3 = {"contract_sha256", "inventory_sha256", "boundary_sha256"}
     nullable = set()
@@ -351,7 +367,9 @@
                   and data["workload_namespace"] != data["argo_namespace"])
             for key in ("workload_namespace", "argo_namespace", "application_name"):
                 check(re.fullmatch("[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", data[key]))
-            for key in ("repository_url", "cluster_url"):
+            if current:
+                check(data["cluster_url"] == _eks_destination(scope) and data["argo_namespace"] == "argocd")
+            for key in (("repository_url",) if current else ("repository_url", "cluster_url")):
                 check(re.fullmatch(r"https://[a-z0-9.-]+(?::[0-9]+)?(?:/[A-Za-z0-9._~-]+)*/?", data[key])
                       and not {"..", "."}.intersection(data[key].split("/")))
         else:
@@ -577,6 +595,10 @@
     generation = doc["repository_generation"]
     root = _registry_generation(context, generation, doc["lane"], doc["purpose"], False)
     snapshot = documents[generation["snapshot_raw_sha256"]]
+    edge = bundle["edges"]["E056" if root == "registry" else "E135"]
+    check(edge["status"] == "READY_OFFLINE" and edge["producer"]["root"] == root
+          and all(digest(edge[k]) == digest(generation[k]) for k in ("source_commit", "source_tree", "state_identity"))
+          and generation["state_identity"]["scope"] == doc["scope"])
     if root == "registry":
         check(snapshot["repository_url"] == repository and "E135" not in bundle["comparisons"])
     else:
@@ -632,7 +654,7 @@
     return dict(repository_generation_sha256=digest(generation))
 
 
-def _bootstrap_security(binder, doc, inputs, now, bundle):
+def _bootstrap_security(binder, doc, inputs, now, bundle, raw):
     exact(doc, ("schema_version kind scope consumer_commit consumer_tree selection_payload_sha256 profile_binding_sha256 "
                 "bundle_sha256 parameters_sha256 contract_sha256 inventory_sha256 boundary_sha256 cluster_identity_document "
                 "locked_mirror_document namespace_inventory_document rbac_inventory_document policy_inventory_document "
@@ -643,8 +665,18 @@
         check(doc[k] == inputs[k])
     cluster = doc["cluster_identity_document"]
     exact(cluster, "cluster_arn cluster_uid issuer api_endpoint_identity_sha256 owner_review_sha256".split())
-    check(cluster["cluster_arn"].startswith("arn:aws:eks:{region}:{account_id}:cluster/".format(**doc["scope"]))
-          and cluster["cluster_uid"] and cluster["issuer"].startswith("https://"))
+    platform = _bound_payload(binder, raw, bundle, "E055")
+    bootstrap = _bound_payload(binder, raw, bundle, "E057")
+    scope = doc["scope"]
+    prefix = "arn:aws:iam::" + scope["account_id"] + ":oidc-provider/"
+    provider = platform["oidc_provider_arn"]
+    check(cluster["cluster_arn"] == platform["cluster_arn"] == bootstrap["cluster_arn"] == _eks_destination(scope)
+          and platform["cluster_name"] == scope["project"] + "-dev-eks"
+          and re.fullmatch(re.escape(prefix) + r"oidc\.eks\.ca-central-1\.amazonaws\.com/id/[A-Za-z0-9]+", provider)
+          and cluster["issuer"] == "https://" + provider[len(prefix):]
+          and type(cluster["cluster_uid"]) is str and cluster["cluster_uid"].strip())
+    _hex(cluster["api_endpoint_identity_sha256"])
+    _hex(cluster["owner_review_sha256"])
     check(bundle["edges"]["E057"]["status"] == "READY_OFFLINE"
           and digest(doc["locked_mirror_document"]) == bundle["edges"]["E056"]["payload_sha256"])
     owned = {}
@@ -739,7 +771,7 @@
     if build:
         subject.update(_build_security(binder, doc, context, inputs, now, parsed))
     elif bootstrap:
-        _bootstrap_security(binder, doc, inputs, now, bundle)
+        _bootstrap_security(binder, doc, inputs, now, bundle, obs["dependency_bundle"]["observation"])
     else:
         repository = application_repository(reference=reference, expected_scope=subject["scope"],
                                             purpose=subject["purpose"], artifactory_host=inputs["artifactory_host"])
@@ -854,6 +886,17 @@
                                                        repository=repo, image_ref=image))
         if operation == "promotion-source":
             check(image == repo + "@" + inputs["artifact_digest"])
+    if operation == "argo-render" and "artifact_observation" in obs:
+        platform, bootstrap, policy, ready, argo = [
+            _bound_payload(binder, raw, bundle, edge) for edge in ("E055", "E057", "E058", "E059", "E060")]
+        arn = _eks_destination(scope)
+        check(platform["cluster_arn"] == bootstrap["cluster_arn"] == inputs["cluster_url"] == arn
+              and ready["state"] == "READY" and policy["admission_policies"] and policy["bindings"]
+              and policy["evidence_refs"] and argo["namespace"] == inputs["argo_namespace"]
+              and argo["projects"] and len(argo["projects"]) == len(set(argo["projects"]))
+              and re.fullmatch(re.escape(arn.replace(":cluster/", ":capability/"))
+                  + r"/[^/\s]+/[^/\s]+/[a-fA-F0-9]{8}-(?:[a-fA-F0-9]{4}-){3}[a-fA-F0-9]{12}", argo["capability_arn"]))
+        _hex(policy["rbac_sha256"])
     return bundle
 
 
@@ -901,7 +944,7 @@
             generation = current
         check(_canonical(generation) == _canonical(current))
     actual = obs["observed_inputs"]
-    _validate_inputs(actual, reference, scope, operation, app, purpose)
+    _validate_inputs(actual, reference, scope, operation, app, purpose, "artifact_observation" in obs)
     check(actual == inputs and binder.digest(actual) == binder.digest(inputs))
     if operation in _IMAGES:
         check((inputs["build_commit"], inputs["build_tree"]) == (commit, tree))
@@ -1004,7 +1047,7 @@
             check(operation not in ("image-static", "image-build"))
         if operation_inputs is None:
             return _blocked()
-        _validate_inputs(operation_inputs, reference, expected_scope, operation, app, purpose)
+        _validate_inputs(operation_inputs, reference, expected_scope, operation, app, purpose, type(observation) is dict and "artifact_observation" in observation)
         if observation is None or (type(observation) is dict and set(observation) == _OBSERVATION_FIELDS):
             return _profile_required()
         if now is None or expected_scope["environment"] != "dev":
diff --git a/cicd/promotion/promote.py b/cicd/promotion/promote.py
--- a/cicd/promotion/promote.py
+++ b/cicd/promotion/promote.py
@@ -173,17 +173,31 @@
     """Compare each role independently without returning the commands or granting execution."""
     _, requests = _requests(source_ref, context, source_observation, target_observation, now,
               source_documents, target_documents)
-    comparisons = []
+    comparisons, blockers = [], set()
     for request in requests:
         try:
-            comparisons.append(sc.inspect_operation(**request))
-        except ValueError:
-            comparisons.append(None)
-    if not all(row and row["status"] == "SELECTION_BOUND_OFFLINE" and row["activation_permitted"] is False
-               for row in comparisons):
-        return dict(status="BLOCKED", activation_permitted=False)
-    return dict(status="SELECTION_BOUND_OFFLINE", activation_permitted=False,
+            row = sc.inspect_operation(**request)
+            obs = request["observation"]
+            if not (row["status"] == "SELECTION_BOUND_OFFLINE" and row["activation_permitted"] is False
+                    and row["comparison_kind"] == "selection-operation-offline-v4"
+                    and row["dependency_status"] == "BUNDLE_BOUND_OFFLINE"
+                    and re.fullmatch("[0-9a-f]{64}", row["dependency_bundle_sha256"])
+                    and all(row[k] == request[k] for k in ("operation", "app", "purpose"))
+                    and all(row[k] == obs[k] for k in ("consumer_commit", "consumer_tree"))
+                    and all(re.fullmatch("[0-9a-f]{64}", row[k]) for k in
+                            ("profile_binding_sha256", "profile_sha256", "selection_payload_sha256"))
+                    and row["edges"] and type(row["blockers"]) is list and row["blockers"]
+                    and all(type(v) is str and v.strip() for v in row["blockers"])):
+                continue
+            blockers.update(row["blockers"])
+            comparisons.append(row)
+        except (ValueError, KeyError, TypeError, AttributeError):
+            continue
+    if len(comparisons) != 2:
+        return dict(status="BLOCKED", activation_permitted=False, blockers=sorted(blockers))
+    return dict(status="SELECTION_BOUND_OFFLINE", activation_permitted=False, blockers=sorted(blockers),
                 source=comparisons[0], target=comparisons[1])
+
 
 
 def execute(source_ref, run=subprocess.run, *, source_observation=None, target_observation=None, now=None,
diff --git a/scripts/platform-bootstrap/render_workloads.py b/scripts/platform-bootstrap/render_workloads.py
--- a/scripts/platform-bootstrap/render_workloads.py
+++ b/scripts/platform-bootstrap/render_workloads.py
@@ -130,8 +130,8 @@
     inventory, project, _, candidate, c3 = load_contract(contract, _identity=True)
     if not all(dns_label(value) for value in (name, argo_namespace, workload_namespace)) or workload_namespace in {"default", argo_namespace} or workload_namespace.startswith("kube-"):
         raise ValueError("An exact, dedicated workload namespace and valid resource names are required")
-    if not all(https_location(value) for value in (repository, server)):
-        raise ValueError("Use exact HTTPS repository and cluster URLs without user info or patterns")
+    if not https_location(repository) or server != sc._eks_destination(expected_scope) or argo_namespace != "argocd":
+        raise ValueError("Exact repository, namespace and cluster ARN required")
     if not re.fullmatch(r"[0-9a-f]{40}", revision) or revision == "0" * 40:
         raise ValueError("An exact Git commit is required")
     parts = source_path.split("/")
@@ -194,7 +194,7 @@
             "description": "Namespace-only workloads of " + project_name + "-" + environment + "; cluster scope is bootstrap-owned.",
             "sourceRepos": [repository],
             "sourceNamespaces": [argo_namespace],
-            "destinations": [{"server": server, "namespace": n} for n in namespaces],
+            "destinations": [{"server": server, "namespace": n} for n in [workload_namespace]],
             "clusterResourceWhitelist": [],
             "clusterResourceBlacklist": [{"group": "*", "kind": "*"}],
             "namespaceResourceWhitelist": kinds_of(inventory),
diff --git a/ops/lambdas/event_forwarder/forwarder.py b/ops/lambdas/event_forwarder/forwarder.py
--- a/ops/lambdas/event_forwarder/forwarder.py
+++ b/ops/lambdas/event_forwarder/forwarder.py
@@ -423,7 +423,9 @@
 
 
 def _budget(context):
-    remaining = context.get_remaining_time_in_millis() / 1000 - 4
+    milliseconds = context.get_remaining_time_in_millis()
+    _need(type(milliseconds) is int and milliseconds >= 5000)
+    remaining = milliseconds / 1000 - 4
     _need(remaining >= 1)
     return remaining
 
@@ -467,7 +469,17 @@
     with _OPENER.open(request, timeout=min(config["timeout"], _budget(context))) as response:
         _need(response.status == 200)
         if action == "CREATE":
-            return _check_bmc_response(response)
+            doc = _strict_json(response.read(65537), 65536)
+            _need(type(response.status) is int and type(doc) is dict
+                  and set(doc) == {"responseTimeStamp", "statusCode", "statusMsg", "results"}
+                  and type(doc["responseTimeStamp"]) is int and doc["responseTimeStamp"] > 0
+                  and doc["statusCode"] == "200" and doc["statusMsg"] == "OK"
+                  and type(doc["results"]) is list and len(doc["results"]) == 1)
+            item = doc["results"][0]
+            _need(type(item) is dict and set(item) == {"position", "id", "status"}
+                  and type(item["position"]) is int and item["position"] == 1
+                  and item["status"] == "SUCCESS" and type(item["id"]) is str)
+            return _event_id(item["id"])
         limit = 262144 if action == "SEARCH" else 65536
         return _strict_json(response.read(limit+1), limit)
 
@@ -481,8 +493,14 @@
              "query":"source_identifier.keyword:" + generation}}]}},
              "sort":{"creation_time":{"order":"desc","unmapped_type":"boolean"}}, "script_fields":{}}
     result = _helix_request(transport, "SEARCH", query, context, bearer=login["json_web_token"])
+    _need(type(result) is dict and type(result["status"]) is int and result["status"] == 200
+          and "error" not in result and type(result["responses"]) is list
+          and result.get("timed_out", False) is False)
     row, = result["responses"]
     shards, hits = row["_shards"], row["hits"]
+    _need(type(row["status"]) is int and "error" not in row and type(hits["hits"]) is list
+          and type(shards.get("skipped", 0)) is int and 0 <= shards.get("skipped", 0) <= shards["successful"]
+          and shards.get("failures", []) == [])
     _need(row["status"] == 200 and row["timed_out"] is False and all(type(shards[k]) is int for k in ("total","successful","failed"))
           and shards["failed"] == 0 and shards["successful"] == shards["total"] > 0
           and hits["total"]["relation"] == "eq" and type(hits["total"]["value"]) is int and hits["total"]["value"] == 1)
@@ -507,6 +525,10 @@
               and _utc(row["open_transition_utc"]) == row["open_transition_utc"] <= row["last_transition_utc"]
               and str(uuid.UUID(row["last_event_id"])) == row["last_event_id"])
         disposition = row["disposition"]
+        if disposition in ("OPEN_CLAIMED", "CLOSE_CLAIMED"):
+            _need(row["revision"] <= 2**63 - 3)
+        if disposition in ("OPEN_ACCEPTED", "CLOSE_ACCEPTED"):
+            _need(row["revision"] <= 2**63 - 2)
         _need(disposition in ("OPEN_CLAIMED","OPEN_ACCEPTED","OPEN_RECONCILED","CLOSE_CLAIMED","CLOSE_ACCEPTED","CLOSED"))
         terminal = disposition in ("OPEN_RECONCILED","CLOSED")
         if terminal:
@@ -569,6 +591,9 @@
     opening = state == "ALARM"
     if old and (state == "INSUFFICIENT_DATA" or (opening == (old["disposition"] == "OPEN_RECONCILED"))):
         return _put_lifecycle(table, old, row)
+    _need(row["revision"] <= 2**63 - 3)
+    if opening and old:
+        _need(old["generation"] < 2**63 - 1)
     if opening:
         if old:
             authority.require_incident_free(route, event["prior"], event["previous"])
@@ -645,7 +670,20 @@
         import boto3
         table = boto3.resource("dynamodb").Table(config["dedupe_table"])
     failures = []
-    for record in event.get("Records", []):
+    records = event.get("Records", [])
+    for index_in_batch, record in enumerate(records):
+        if config.get("delivery_mode") == "bmc_helix_v2":
+            try:
+                _budget(context)
+            except Exception:
+                seen = {item["itemIdentifier"] for item in failures}
+                for pending in records[index_in_batch:]:
+                    ident = pending.get("messageId")
+                    _need(type(ident) is str and ident)
+                    if ident not in seen:
+                        failures.append({"itemIdentifier": ident})
+                        seen.add(ident)
+                break
         message_id = record.get("messageId")
         try:
             if config.get("delivery_mode") == "bmc_helix_v2":
```
