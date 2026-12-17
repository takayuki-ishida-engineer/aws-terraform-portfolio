# Batch 11B-4｜実装前独立静的レビュー SA01

**AWS Notification・KMS・Network・Binder**　｜　Patch v1.2　｜　判定：**CORRECTION_REQUIRED**

## 1. Executive Summary

担当7件のうち、指定差分の静的条件を満たすものは3件、修正が必要なものは4件。最優先は、KMS Policy の重複検査で別 Domain の Statement を参照する新規の誤りと、同じ ops Key の Grant 全集合を Consumer ごとに異なる集合へ固定してしまう既存の矛盾である。前者は入力順で検査対象が変わり、後者は正しい共同証跡を用意しても解消しない。

指摘は **HIGH 2件、MEDIUM 5件**。いずれも指定された比較契約に関するもの。実効権限の受理、AWS での動作、誤配信を実証したものではない。現状の Authority 不足による拒否は仕様どおりであり、これを解除して後続処理へ進める修正は認められない。静的な不一致だけで差戻しを判断できる。

## 2. Scope and Evidence

- 取得・判定者：SA01。作成者の変更後 Blob や他担当の判定を根拠にせず、指定パッチ本文と GitHub 上の固定 Commit の文書を読み比べた。観測基準時刻：2026-12-17 01:09:33 UTC（レビュー中）。接続済み GitHub の読取、指定資料の原文参照のみ。Git 保管者や Writer 資格の証明ではない。
- Repository：[takayuki-ishida-engineer/aws-terraform-portfolio](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio)。指定 Branch：`claude/preimpl-option-c-20261211`。固定 [Commit 53b654884e472e1f8029566f771d23cb9a6ff5fb](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/commit/53b654884e472e1f8029566f771d23cb9a6ff5fb)、Tree `ec57a5f387478c2b1dec6aad2b5e7db07ddbd8d6`。可変の Branch 先端や別世代を比較元にしていない。
- P = `Batch11B_4_v1_2.patch` の原文行。指示書指定 SHA-256：`9a8008844ff3d51cc749e60b0c3dbf40bf9f537a14fdd9f7574c685e788c66ba`、61,211 bytes。表示テキストを使用し、元バイトの SHA-256 を再計算していない。変更後 Blob は設計値であり、本判定には使用しない。
- 基準：MASTER INSTRUCTION — DOTS v1.3 §§3–6・9–12、承認済み MASTER POLICY v19.1 L14–28、T = `Batch11B_4_Technical_v1_0.md` L1–39・73–224・371–381、C = `Batch11B_4_Claude_Review_v1_2.md` L16–39・61–80・86–227。T/C は指示書が名指した資料を参照。C の Push 後限定要件は今回の対象外。L は固定版の行、P は差分ファイル先頭からの行であり、適用後の行番号ではない。
- 範囲：論理 Step 1–4、19件中 SA01 の7件。SA02 の Selection／Artifact は F01 の引渡しのみに限定。SA03 は共有する F08 と Helix の境界に限定。

### 対象の固定 Source と Diff Context

|ID / Exact Path（固定版）|取得した Base Blob（100644）|差分と突合した箇所|
|---|---|---|
|F19 [infra/catalog/interfaces/contracts.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/interfaces/contracts.json)|`5f38760998952b373f42203e9913be0371cf1a4e`|L8189–8193 ↔ P5–25、最終 member の閉じ括弧と追加位置|
|F01 [scripts/ci/draft_interface_binding.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/ci/draft_interface_binding.py)|`48786dbf77ed726cef88a743c07655ed88720d88`|L48–61、1508–1590、2573–2663、3549–3699、3753–3864、4057–4099 ↔ P30–433|
|F08 [infra/modules/event_integration_adapter/main.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/event_integration_adapter/main.tf)|`4704e7cec8c9a1617d44fe8fba67f743207c2510`|L13–19 ↔ P438–446、queue_sse|
|F09 [infra/modules/instance_schedule_controller/main.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/instance_schedule_controller/main.tf)|`a37e0092d8b9ece21893a1a50d61b33b467254a4`|L38–44 ↔ P451–459、queue_sse|
|F12 [infra/services/dev/ca-central-1/network-protection/network-firewall-rule-group.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/network-protection/network-firewall-rule-group.tf)|`8a81feec58f1ab33984d0f6a1a6348076d7d7718`|L149–163 ↔ P464–485、validation / try|

これらの Base 側ハンクに明らかな文脈ずれは見当たらない。照合は目視であり、パッチの適用性や構文検査の成功を意味しない。

関連参照（行は本文に記載、すべて同じ Commit）：

- F04：[cicd/promotion/selection_contract.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/cicd/promotion/selection_contract.py)
- F10：[infra/modules/kms_key/main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/kms_key/main.tf.json)
- F20：[infra/services/dev/ca-central-1/kms/main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/kms/main.tf.json)
- F21：[infra/modules/eventing/main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/eventing/main.tf.json)
- F22：[infra/services/dev/ca-central-1/observability/preimpl-event-integration.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/observability/preimpl-event-integration.tf)
- F23：[infra/services/dev/ca-central-1/developer-access/instance-schedule.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/developer-access/instance-schedule.tf)
- F24：[infra/services/dev/ca-central-1/ops-automation/operations-boundary.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/ops-automation/operations-boundary.tf)
- OBS：[infra/services/dev/ca-central-1/observability/preimpl-observability.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/observability/preimpl-observability.tf)
- ALM：[infra/modules/observability_alarms/main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/observability_alarms/main.tf.json)
- EVA：[infra/modules/event_integration_adapter/variables.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/event_integration_adapter/variables.tf)
- SCH：[infra/modules/instance_schedule_controller/variables.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/instance_schedule_controller/variables.tf)

## 3. Candidate Coverage Matrix

判定は承認済みの限定変更に対する静的適合のみ。PASS は実環境受入、実装承認または外部証明の完了を意味しない。

|Candidate|静的判定|対象・根拠|指摘・境界|
|---|---|---|---|
|R3-03-001|PASS|F19 P5–25、F01 P30–42・56・321。単一登録、同じ比較関数、既存6要素を維持|正式な再発行は BLOCKED_EXTERNAL|
|RC03-S01|FAIL|F01 P218–306・397–402。6 Domain、Binding、Policy、Grant、E033/035|A01–A03。権限不足の拒否自体は維持|
|RC03-S03|FAIL|F01 P43–95・147–173・280–289・307–338。SNS と E065/067|A04。独立した Primary Subscription は BLOCKED_EXTERNAL|
|RC03-S04|FAIL|F01 P177–214・270–276・334–433。Q/PD/TD、F/D、Transport|A05–A06。共同証明は早期停止の後段|
|RC03-S05|PASS|F08 P438–446、F09 P451–459。CMK 分岐だけ null 化、既存の4 Queue が使用|Provider・AWS 観測は UNVERIFIED|
|RC05-N01|PASS|F01 P120–142。空、部分集合、同一 AZ、異なる AZ、Table 役割、IGW を比較|v1 で共有 Public Multi-AZ は不成立のまま|
|RC05-N02|FAIL|F01 P96–119、F12 P464–485、F19 L2952–3024・4630–4696。Ref・DNS 長と選択条件は改善|A07。Producer と Binder の重複・件数判定が異なる|

## 4. File and Function Review

### 4.1 F19 / F01：Registry、Catalog、既存証跡

F19 の既存13キーの値・順序を変えず、`source_binding_register` の外側に第14キー `signal_contracts_v1` を置く。固定 ID は `cloudwatch.composite.primary` のみ。owner=observability、phase=observability:signals、fu=O2、kind=cloudwatch-composite、2つの resource address は `module.composition.module.observability_alarms` 配下の Metric と Composite 各 `this["candidate"]`。`r5_refs` は B194 → B195 → B198。P10–23 と P34–39 の7項目が一致し、文字列・配列・map の全体比較により別 ID、欠け、余分、参照順違いを拒否する。F19 L1566–1590 の E067 signal-ref は変更せず、singleton は F01 L3784 の値比較で要求する。

F01 L46–61、345–378。`catalog()` は既存の3文書を、`_anchored` は raw/canonical の確認を終えた `documents` を同じ `_compile` に渡す。新規ファイル読込や別発行器は不要。引数、戻り値6要素、schema の compile 対象は不変。140 edges / 55 interfaces / 53 payload schemas / 113 register entries / 26 roots、既存の root pin と register 比較（L2945–2973）は変更なし。L188・190 の旧記載より L235–245 の現行投影が優先されるため、E065/067 を一律 SOURCE_CONTRACT_PENDING と読まない。

新 F19 を旧 Context で扱うと raw/canonical anchor が一致しない。逆に旧 F19 を新 `_compile` へ渡せば登録欠落で拒否される。新しい F19 の両 hash、自己参照を除く `context_sha256`、独立 `context_digest` と当該世代に拘束される証跡の正式供給までは新版受入不可。既存の旧版単独比較や旧 pin に登録を追加・再発行する変更ではない。非アンカーの `catalog()` 側にも比較がかかるため、F01 単独更新は不可。

### 4.2 F01：比較の順序と到達性

|入口・既存 Caller|差分後に照合する入力と出力|到達性・停止境界|
|---|---|---|
|`bind_selection_profile` L1650–1701 → `_notification_inventory` L1498–1590|v2 のみ。profile と inventory の独立した raw、canonical、scope、selection、consumer commit/tree、対象 Root、LOCAL state、projection と Evidence、昇順一意 purpose を照合|P47・56–73・82・90–92。H なら eventbridge と実際の両 Consumer が必要。`_helix_rules(scope)[1]` は D。欠落・型違いは拒否または既存 unsupported。v1 へ v2 入力を追加しない|
|`_dependent_source_edge` → `_source_leaf` L3868–4007 → `_notification_documents` → `_notification_keys`|現行 E033/035 のみ key_consumer_readback。`_source_keys(payload,scope)`、`_topic_contract(body,scope,primary,sources)`、`_queue_contract(body,scope,lane,helix)` を個別に使用|比較可能な値は拒否前に検査する。L3615・3638・3663・3700 の unavailable が残ると L3983–3984 で `notification-effective-key-authority-required`|
|`_source_leaf` L3985–3994 → `_notification_source_input` L3736–3865|E065/067、E136/137、E138/139/140。H 時 E138 は `_fault_sources`、Topic、TD、E139 は Q・PD、`_helix_rules` を再利用。Queue helper の既定値 true は H 必須枝だけで使用|個別 leaf の局所比較と fields digest は実際に呼ぶ構造。E138/139 は transport_readback 必須。H の選択確認が先。E140 は専用 egress へ分岐|
|`_source_companions` L2993–3009、グループ L4182–4251 → `_source_consistency` L4045–4099|E065: 選択ログ＋S 時 E033。E138 単体でも E035。非 H の E067 は E065/066＋ログ＋S 時 E033。H の E067/E139 はログ＋E033/034/035/036/065/066/067/138/139/140 から自分を除外|個別の BLOCKED があっても別 leaf は比較可能。必要な leaf が全て揃い、BLOCKED がなく、記録の状態も適合するときだけ後段へ進む。P402・410–414・422–430 を現行 Authority 下の成功証明に数えない|
|E118 `_o23_input` L2666–2696、E140 `_helix_egress` L3703–3733|いずれも `_o23_network`、`_o23_domains`、`_o23_paths` を通る|前者は projection / None、後者は fields / 拒否。単独の E118 は L530–531・2922–2942 の E117 との組を解除しない|

`_notification_documents`（L3462–3513）は info の版・世代と1–128文書、参照の一意性、owner、commit/tree/state、観測期間、kind 別 body のキーを確認する。L3504 の `raw_sha256` は `digest(doc)` と Evidence Catalog の値を比較しており wire bytes の独立取得証明ではない。外側の `_lake_document`（L2073–2079）の bytes 照合とは別。`_sec_shape` はキー集合しか見ず、`_sec_exact` は digest 比較（L4667–4672）。ネストの値まで一律検証済みとはいえない。

### 4.3 KMS と通知の分離

L1719–1720・3032–3040 と P221–229 で同 Account・ca-central-1 の異なる UUID 形式の実鍵 ARN 6本と `alias/<project>-dev-kms-<domain>` を比較する。選択された obs.alarm-topic、Helix の events / processing-dlq / lifecycle、ops の event-bus / event-archive / transport-dlq / notification-topic、4 Table と readback-workflow は ops。obs.helix.function-logs のみ logs。data、security、backup、eks-secrets に通知目的を増やさない。customer_managed・kms 選択、E033=observability / E035=ops-automation、producer generation、consumer state、inventory row digest、鍵属性 CUSTOMER / Enabled / SYMMETRIC_DEFAULT / ENCRYPT_DECRYPT、enabled と rotation_enabled の true を維持。

Base → 既存の追加を含む該当 Domain → BusCrypto / ArchiveCrypto / BusDescribe → 選択した Alarm 用1 Sid の順。logs には B11BNotificationFunctionLogs。Bus/Archive で同じ Sid は定義全体を照合して共用する。L3541–3549、3627–3629、3647–3653、3668–3685、F10 L121–142。P258–269 は Version・Statement 型、compact JSON を UTF-8 化した32,768 bytes 上限、追加分 digest 昇順一意と既存 Sid 衝突検査を併用。実際の発行 bytes や承認済み Base そのものを保証しない。F10 の既存 Alarm 生成は Fault 4件を前提とし、Primary を追加発行しない。F20 L32–38 の null 固定も維持する。比較用の期待値と Policy の発行権限は別である。

### 4.4 SNS・Alarm：Publisher 全条件

S=sns 選択、E=ops.events から Fault Topic が生成対象、H=選択済み Helix と adapter・dispatch の拘束。E は eventbridge という文字列そのものではない。P43–95・147–173・235–242・280–289・307–338、F01 L3561–3573・3674–3680。

|S/E/H|Primary Topic|Fault Topic|ops の Alarm 比較|
|---|---|---|---|
|0/0/0|なし|なし|0、Sid なし|
|0/1/0|なし|あり、Deny のみ、空 Publisher|0、Sid なし|
|1/0/0|Composite 1|なし|1、1 Sid|
|1/1/0|Composite 1|あり、Deny のみ、空 Publisher|1、1 Sid|
|0/1/1|なし|障害4|4、1 Sid|
|1/1/1|Composite 1|別 Topic に障害4|5、1 Sid|
|0/0/1・1/0/1|不成立|H に必要な ops.notification-topic がない|拒否|

- Primary は Pfx=`<project>-dev` とし Pfx- に英数・_・- の1–220文字、全長80以下で Pfx-eventbus-ops と別。OBS L440–496 の Sid なし Allow（CloudWatch、sns:Publish、同 Account、Composite SourceArn は単一文字列）→ Sid なし Deny（SecureTransport / PrincipalIsAWSService がいずれも文字列 false）と完全比較。Subscription は list 型まで。正規の全購読先がないため空を決め打ちせず、L3663 の停止が必須。
- Fault は F21 L108–112 の H 時だけ Allow Sid `HelixDispatchOnly`、SourceArn は dlq、backlog、errors、permanent の順。常に Deny Sid `DenyInsecureTransport`。Policy 配列順と、別に昇順へ揃える publishers・KMS 条件を区別。subscriptions は Topic と Transport の両方で []。F08 L305–356 は DLQ Visible / Maximum / 0、Events Oldest / Maximum / 900、Lambda Errors / Sum / 0、PermanentFailure / Sum / 0。順に DLQ 名、Events 名、Function 名、空の Dimension。各 300 秒・1回、GreaterThanThreshold、notBreaching、Fault へ ALARM/OK。Primary と同じ明示 false はない。実観測を意味しない。
- E065（L3749–3758・4061–4069、P307–315）は routes、ログ、Topic、選択時の configuration hash を比較する。S なしは Topic と Key とも明示 null。E136/137 の選択ログは非空かつ重複なしの昇順和集合。S 時は E033.ops、E067 があればその期待 Topic と突合する。非 S 時の configuration hash は既存 Evidence 集合への所属までで、未選択の Topic 設計を参照しない。
- E067（L3759–3785、P316–333）は signal_id、configuration、routes、Metric・Composite・Suppressor、singleton payload を比較。P67–73 の可視先頭 ASCII、残り空白可、1–255、dimensions 最大30、threshold は bool を除く int、Composite ARN 全長255以下。ALM L39–88 の Sum / 60秒 / 3回 / GreaterThanThreshold / missing、実 Metric ARN の ALARM 式、双方 actions_enabled=false、S 時のみ Alarm/OK が単一 Topic、insufficient は []、wait/extension 各60、所有証跡を要求。Provider 側の suppressor 集合から同じ1要素を正式に正規化したことはこの比較では証明できない。

### 4.5 SQS・EventBridge・Helix

|用途|Producer と Binding|差分で要求する値|
|---|---|---|
|Q|F08 L38–50・63–91、E033/E139|Pfx-sqs-helix、185/345600/20、PD へ int 5、D のみ SendMessage、SNS Ingress なし|
|PD|F08 L30–36・53–57・93–106、E033/E139|Q の名前に -dlq、1209600、byQueue [Q]、Deny のみ|
|TD|F21 L64–72・101–105、E035/E138|Pfx-eventbus-ops-dlq、H 時のみ [F,D] 順で SendMessage、処理用と別。Deny は SecureTransport に PrincipalIsAWSService 条件も含む|

- P184–214 は ARN・URL・明示 bool false と Policy 全体を照合。Key は呼出側 L3646・3811・3834–3837 と L4072–4081。F08 L16 と F09 L41 は CMK 選択時だけ managed 引数を false から **null** にし、同じ ARN を保持。正式な非 CMK は true/null のまま。F22 L42–63 → F08 events / dlq、F23 L33–76 → F09 commands / dlq L48–70。Root の未選択に新規生成や fallback はない。汎用の max_receive_count は EVA L147–154 で既定5、Binder は Helix の int 5 として比較。scheduler に独自証跡を追加せず Q3、スケジュール、タイムアウトも変えない。
- F24 L348–407、P177–181・334–396。F は default の Pfx-rule-helix-forward、唯一の `helix-bus` → B（Pfx-eventbus-ops）、同 Account の Pfx-role-ops-helix-bus-forward。D は B の Pfx-rule-helix-dispatch、唯一の `helix-queue` → Q、role はキー存在かつ null。両方 DISABLED、Map key=id、DLQ は TD、retry は 86400/185、input / input_path / input_transformer は明示 null。E139 の局所検査と、L4088–4099 の E036 role、E067 Composite singleton、aws.cloudwatch / CloudWatch Alarm State Change、Account/Region と ALARM → OK → INSUFFICIENT_DATA の共同照合を区別。
- Forward Role の Trust（SourceAccount、F）および PutEvents の対象 B は別の既存 `_sec_service` L4698–4759 と L5143–5147・5406–5415 の security 経路にある。E139 forwarder_role は Lambda 実行 Role で、Forward Rule の Role とは別。後者の ARN 文字列だけで Trust を承認しない。
- E138 の Bus・Archive・TD・Fault 各文書と E035、E139 の Q・PD・Table・Logs と E033 は P410–414・422–430 で同じ文書が1件あることを要求。E138/139 の Transport、E139/140 の Function の完全比較は維持。E139 は L3823–3864 と P365–376 で Function、Table、Logs、Role、2種の Secret metadata、UUID、Disabled / 10 / 5 / ReportBatchItemFailures / 2、Replay false を確認する。Metadata の一致や AWSCURRENT の存在は実効権限・Role 分離・各 Secret の真正性を証明しない。

### 4.6 O-23：経路と Domain

- F01 L2611–2663 と P120–142。既存 Firewall / Policy、Direct NAT 排他、CIDR 正規性・非重複、AZ と Endpoint 集合を維持する。未知 Subnet は拒否、どちらかが空なら false、整合する部分集合は false、非空の全件一致でのみ true。rtb / subnet / nat / igw は既存小文字 hex 8 または17桁。AZ ごとの Private Table が一意、Table ID の所有者が (AZ,役割) に固定され、Private / Firewall / NAT Public の交差や別 AZ への再利用を拒否。NAT・Subnet・Firewall/Public Table の既存 AZ 内一致と AZ 間一意、全体の単一 IGW、同 AZ Endpoint への往復、NAT、戻り CIDR、IPv6 null、代替経路 []、path digest を保持。共有 Public Table を使う複数 AZ の肯定は v1 の範囲外。
- E118 は配置 Subnet を部分集合としても全経路を比較し、domain_inventory_sha256、route_paths_sha256 を保持する。E140 は同 VPC、Function と同じ Subnets、単一 SG、同じ Host、全経路を要求する。`_o23_network` 自体を空入力で肯定する変更はなく、両 Caller が非空条件を保持。
- F12 L149–166 と P464–485、F01 L2566–2608 と P96–119。Evidence Ref は英数先頭＋許可文字0–127、DNS 本体は先頭の点を最大1個除いて253文字まで、ラベル1–63・末尾英字2–63。末尾点、wildcard、大文字、空は禁止。先頭点と suffix_approved が一致し、Literal は false。Helix 選択なら期待先が PagerDuty でも1 Route・1 Literal、非選択なら0。PagerDuty は events.pagerduty.com のみ。F01 は F19 schema と選択集合、F12 は既存の対象リストと選択の両方へ拘束。F01 は承認・既存証跡との参照衝突、OFFLINE / VERIFIED・期限・scope・selection・route・domain・suffix の subject digest と allowed_domains / reviewed_suffixes を照合し、完全かつ一意な対象 Route ID か None を返す。

## 5. Findings Register

全指摘のシナリオは固定 Source の条件をたどった静的な説明である。入力の生成・投入、動作再現、実行検証は行っていない。Blocking は今回の静的適合判定に対するもの。

### A01｜Domain ごとの重複検査が最後の Binding を参照する

- **Finding ID** A01 · **Severity** HIGH · **Candidate ID** RC03-S01 · **Confidence** 高 · **Blocking / Non-blocking** Blocking
- **Exact Path** `scripts/ci/draft_interface_binding.py`
- **Base Source Line** L3574、3600–3604、3681–3685。**Patch Hunk** `@@ -3681,6 +3809,7 @@` P290–297。**Function / Class / Resource** `_notification_keys`。
- **Expected Contract** T150・371。各 Domain の実際の全 Statement を、その Domain の Base と追加分について重複なく検査する。
- **Actual Proposed Behavior** P294 の `actual` は直前の purpose ループで最後に代入されたリスト。Domain ループでは `base` と `expected` のみを更新する。未定義とは限らず、別 Domain の値を使うことが問題。
- **Concrete Failure Scenario** E033 に ops と logs があり最後が logs の場合、ops の比較中も logs を検査する。ops の Base に Sid のない同一文が重複し expected / actual にそのまま含まれると、この重複と既存 Sid 検査の双方で検出できない。
- **Evidence** L3603 は Sid のある文だけを収集。L3683 は Base を複製し、L3684–3685 の全体一致だけでは Base 内の反復を排除しない。P294 の追加は入力順依存。
- **Required Correction** Domain ループの冒頭で `actual = policy["actual_policy"]["Statement"]` を再束縛するか、その式を直接使う。重複した文を削除して通さない。
- **Related Candidate / Dependency** RC03-S03、ops・logs、E033/035。Authority 停止は残す。

### A02｜共有 Key の Grant 集合を相互に両立しない局所集合へ限定

- **Finding ID** A02 · **Severity** HIGH · **Candidate ID** RC03-S01 · **Confidence** 高 · **Blocking / Non-blocking** Blocking
- **Exact Path** `scripts/ci/draft_interface_binding.py`
- **Base Source Line** L1554–1560、1576–1578、3552–3562、3605–3615、3686–3698、3974–3977、4053–4060。**Patch Hunk** `@@ -3584,6 +3697,10 @@` P243–252、`@@ -3688,6 +3817,8 @@` P298–306、`@@ -4057,7 +4225,7 @@` P397–402。**Function / Class / Resource** `_notification_keys`、`_source_consistency`。
- **Expected Contract** T148–152・183。共通の同じ Key に属する Grant 全集合を同じ観測世代で比較し、正しい共有証跡と Consumer の担当範囲を両立させる。
- **Actual Proposed Behavior** `selected` は全 Root の和集合だが、`tables` は当該 Consumer の bindings だけから作られる。各 Grant の対象をこの集合だけに限定し、最後に covered の一致を要求する。共同比較は同じ Key の grants 文書全体が等しいことを要求する。局所限定は既存で、提案でも残る。
- **Concrete Failure Scenario** H 選択で E033 は Pfx-dynamodb-helix、E035 は E066 が要求する ops-findings / operations / analysis / idempotency の4 Table を扱う。同じ ops 鍵について全5 Table を含む観測は双方で相手側の Table を拒否し、局所別に切った観測は共同文書一致を満たせない。
- **Evidence** E033 の `tables["ops"]` と E035 のそれは共通要素を持たない。L3694 の所属条件と L3698 の完全一致、P402 の同一文書比較はこの条件では同時に成立しない。F24 L355–362、F08 L119–120。現状は後段より前に停止する。
- **Required Correction** 既存 Inventory の選択済み両 Root から Domain ごとの対象名を導出し、局所 Binding の resource 照合と鍵全体の対象照合を分ける。正式な全 Grant・Provisioner・操作の供給がない間は unavailable のままとし、局所リストを全体の代用にしない。
- **Related Candidate / Dependency** RC03-S04、E033/035/066/139、X31/X32/X34。新たな権限生成は対象外。

### A03｜Grant ID の型と permission 文書の用途拘束が不足

- **Finding ID** A03 · **Severity** MEDIUM · **Candidate ID** RC03-S01 · **Confidence** 高 · **Blocking / Non-blocking** Blocking
- **Exact Path** `scripts/ci/draft_interface_binding.py`
- **Base Source Line** L3483–3513、3583–3588、3664–3667、3687–3699。**Patch Hunk** `@@ -3584,6 +3697,10 @@` P243–252、`@@ -3688,6 +3817,8 @@` P298–306。**Function / Class / Resource** `_notification_keys.read` と Grant ループ。
- **Expected Contract** T78–80・148–152。必須 ID は非空文字列。同一証跡を許可なく別用途に転用しない。正式な権限証明がなければ受理しない。
- **Actual Proposed Behavior** operations の型と重複は改善するが、grant_id と grantee_principal は truthy 判定。constraints の外側は値だけを展開する。permission は `read` の外で kind と receipts の truthy を調べるだけで、同じ参照を用途ごとに再利用しても `used` は集合なので検出しない。
- **Concrete Failure Scenario** 数値の正の grant_id は既存の非空・未出現条件を満たす。また、2用途に同じ permission_document を指した場合、参照されない別文書がなければ used のキー集合は変化しない。
- **Evidence** P249–250 の再利用拒否は resource 限定。L3498 は文書登録内の evidence_ref 重複を検出するが、同じ登録を複数の Binding が読む回数は検出しない。これだけで実効権限が成立したとは判定しない。
- **Required Correction** 個々の必須 ID を文字列として検査し、permission の用途・参照を追跡する。明示された共同利用以外は拒否。根拠がない Constraint 種別、Role/Boundary、Grant 内容は推定せず、正式な照合不能として停止を維持。
- **Related Candidate / Dependency** E033/035、外部権限証跡。共通 Key metadata / Policy / Grant の正式な同一文書比較は別扱い。

### A04｜E067 Suppressor 名と障害 Publisher の独立性を完全には拘束しない

- **Finding ID** A04 · **Severity** MEDIUM · **Candidate ID** RC03-S03 · **Confidence** 高（局所条件差） · **Blocking / Non-blocking** Blocking
- **Exact Path** `scripts/ci/draft_interface_binding.py`
- **Base Source Line** L1542–1559、3571–3573、3776–3784。**Patch Hunk** `@@ -1536,14 +1542,24 @@` P67–73、`@@ -3549,14 +3584,91 @@` P171–173、`@@ -3774,6 +3907,8 @@` P325–333。**Function / Class / Resource** `_notification_inventory`、`_fault_sources`、`_notification_source_input`。
- **Expected Contract** T198–202。既存名制約、同一 scope の独立した Suppressor、Metric Child / Suppressor を Publisher に含めない。
- **Actual Proposed Behavior** P329 は文字列長1–255のみ。Base の prefix・設計値との一致・所有者 hash・Primary 2名との非一致だけでは OBS L430 の文字種を拘束しない。H 時の4つの障害 ARN と Metric / Suppressor ARN の非交差条件もない。
- **Concrete Failure Scenario** 空白を含む Suppressor 名は OBS の正規表現を満たさないが、同じ値の設計と E067 の名前・ARN 比較では除外されない。別の例では、H 時に Suppressor が Pfx-alarm-helix-dlq なら自身が Fault の4 Publisher の一つとなるが、Primary 2名との照合だけでは判別できない。
- **Evidence** OBS L425–435 の `[A-Za-z0-9_.-]{1,255}`、F08 L341–355 の Alarm 名、P171–173、L3777–3779。Publisher の件数が正しくても役割の非交差は独立条件である。
- **Required Correction** 同じ文字種と長さを fullmatch で照合する。H 時は既存 helper の4 ARN と Metric・Suppressor の非交差を設計値が揃う段階で要求し、E067 で照合する設計と結び付ける。未知の新しい Alarm 定義を作らない。
- **Related Candidate / Dependency** R3-03-001、RC03-S01、E067、E138、OBS、F08。

### A05｜Queue の追加 Redrive と未確定属性を照合し切れない

- **Finding ID** A05 · **Severity** MEDIUM · **Candidate ID** RC03-S04 · **Confidence** 高 · **Blocking / Non-blocking** Blocking
- **Exact Path** `scripts/ci/draft_interface_binding.py`
- **Base Source Line** L3466、3510、3640–3646、3801–3818、3835–3846。**Patch Hunk** `@@ -3549,14 +3584,91 @@` P184–214、`@@ -3644,6 +3766,9 @@` P274–276、P347–348・365–373。**Function / Class / Resource** `_queue_contract`、`_notification_source_input`。
- **Expected Contract** T177–183・372。Q → PD の両方向、TD の輸送専用性、未承認の既定値を成功としない。
- **Actual Proposed Behavior** Q の redrive_policy と PD の redrive_allow_policy は厳密。Q の redrive_allow_policy、PD の redrive_policy、TD の両方は照合しない。PD の visibility/wait や TD の未定義属性も body キーの存在だけでは判定できない。
- **Concrete Failure Scenario** PD が Q のみを許容し、同時に PD 自身に別宛先への redrive_policy が記録された場合、PD の受入元一覧 [Q] と Policy は正しいまま。対象3 Queue の受入元だけを調べても、その追加の送り先は分からない。
- **Evidence** P208–214、P347・367、L3845–3846。F08 L30–57 と F21 L64–72 は当該の追加設定を定義していない。未指定を null、空または既知の実値と推定できない。
- **Required Correction** 既存の承認済み比較対象について送り側と受け側の矛盾を拒否し、定義されていない観測値は正式 Baseline がない限り未確認として停止する。全体の KMS ブロックを属性検査の代用にしない。
- **Related Candidate / Dependency** RC03-S05、E033/035/138/139、F08・F21。実リソースや既定値の変更は不要。

### A06｜Transport Inventory のネストした対象集合が閉じていない

- **Finding ID** A06 · **Severity** MEDIUM · **Candidate ID** RC03-S04 · **Confidence** 高 · **Blocking / Non-blocking** Blocking
- **Exact Path** `scripts/ci/draft_interface_binding.py`
- **Base Source Line** L1571–1575、3479、3510、3801–3818、3845–3846、3863、4086。**Patch Hunk** `@@ -3808,13 +3943,24 @@` P334–358、`@@ -3839,6 +3985,15 @@` P361–376、P431。**Function / Class / Resource** `_notification_source_input`、`_source_consistency`。
- **Expected Contract** T78–80・135・183。Transport の Consumer、Subscription、Redrive、Pipe、Replay の型および対象全体を同一世代で照合する。
- **Actual Proposed Behavior** rule_targets_by_arn のキーは F/D に固定する一方、他の map は対象キーへの部分アクセスまたは Pipe の values に Q/PD/TD がないことを確認するのみ。Pipe の各値が ARN であることや、非選択の記録がないことは確認していない。
- **Concrete Failure Scenario** 設計の events.pipe が null でも、Pipe map に null の要素が残った同一文書を E138/139 が参照すれば、対象 Queue ARN の不在条件も同一文書の条件も満たす。未確定の要素が「該当なし」と区別されない。
- **Evidence** L1573–1574、P358・368・370、L4086。同じ文書の完全一致は、その内容の母集団の正しさまでは検査しない。
- **Required Correction** 対象を既存選択と正規の観測範囲に結び付け、各 map の対象キー、要素型、重複・余分・欠落を照合する。対象外記録を含むか決定できないときは除外して成功させず、比較不能として停止。
- **Related Candidate / Dependency** E138/139、ops.events、F21・F24、RC03-S01。

### A07｜F12 で Route 横断の重複・最大件数を落とせない

- **Finding ID** A07 · **Severity** MEDIUM · **Candidate ID** RC05-N02 · **Confidence** 高 · **Blocking / Non-blocking** Blocking
- **Exact Path** `infra/services/dev/ca-central-1/network-protection/network-firewall-rule-group.tf`、`scripts/ci/draft_interface_binding.py`、参照 `infra/catalog/interfaces/contracts.json`
- **Base Source Line** F12 L74–82・149–171・219–226・330–332、F01 L2571–2608、F19 L2980–3024・4652–4696。**Patch Hunk** F12 `@@ -149,15 +149,20 @@` P464–485、F01 `@@ -2573,9 +2592,14 @@` P96–110・`@@ -2585,6 +2609,8 @@` P111–119。**Function / Class / Resource** `saas_egress_contract.validation`、`local.saas_egress_domains`、`_o23_domains`。
- **Expected Contract** T79・224・379。既存の正規 Selector・件数・一意な Domain と参照を Producer と Binder で揃える。集合変換による重複の救済は禁止。
- **Actual Proposed Behavior** F12 は個別の domains map を検査してから toset(flatten(...)) で投影する。全 Route 間の domain または evidence_ref の重複を事前に検査せず、F19 の上限（128 Routes、128 Domains/Route、allowed_domains 256）も当該 validation にない。F01 は先出の Domain / Ref を拒否する。
- **Concrete Failure Scenario** 選択された2 Route が別々の有効な Domain に同じ review.evidence_ref を指定した場合、F12 の個別条件は両方成立するが、F01 L2588 は2件目を拒否。同一 Domain の反復も F12 の集合変換だけでは検出されない。M2a の null 制約下では実際に適用できるという意味ではない。
- **Evidence** P468–483、F12 L171・219–226 と F01 L2588–2592・2606。F19 の2 schema は Ref 上限だけでなく件数も制限する。
- **Required Correction** F12 で集合化より前の全 Domain リストと全 Ref リストの各長さを一意化後と比較し、既存 schema の各上限を同じ段階で拒否する。Binder の予約済み Ref、証跡期限、subject 照合は維持する。
- **Related Candidate / Dependency** RC05-N01、E118/E140。F19 の許容範囲は拡張しない。

## 6. Cross-file Dependencies

|境界|静的な影響|
|---|---|
|F19 / F01 → SA02 F04 Selection|F04 L913–925 で `bind_selection_profile` を再利用。F01 の新しい Registry は current の Anchor 前提を変え、v2 の通知 Inventory が不一致なら profile も成立しない。既存署名・引数・戻り値に新規項目を要求しない。historical に v2 の現行 Inventory を補完しない|
|F01 → SA02 F04 Artifact / Bootstrap|F04 L836–857・931–939 は raw observation を `bind_handoff_bundle` に渡し BUNDLE_BOUND_OFFLINE と profile 世代一致を要求。F01 L4477–4519・4594–4630 の個別 Producer 世代、envelope_raw_sha256、payload_sha256、comparisons[E135] は形を変えない。P601–610・634–639・656–669・676–690 が消費する既存 Edge 境界を維持。E056 Mirror と E135 選択時のみの JFrog 比較を交換しない。Anchor 不整合や選択された通知依存の停止は上流のままで、Artifact 証明に転用できない。SA02 の実装全体の判定ではない|
|F08 / F01 → Helix|Queue 暗号化の引数変更だけで、Function 設定、Mapping、処理順や再送の権限は変わらない。L5406–5445・5456–5475・5497–5514 では別途 bundle、security、全 Edge 世代、独立証跡と権限、Baseline の拘束を経る。A02・A05・A06 はこの前段で扱う|
|F12 / F19 / F01|F12 は未活性の Producer、F19 は2経路の schema、F01 は最終的な受領拒否。A07 を F19 の許容範囲拡張で解消しない。E118 対 E117、E140 対 E139 の対象と世代を混ぜない|

## 7. Security and Regression Assessment

- **静的な構造**：該当する追加行のインデント、対応する括弧、JSON の member 位置、HCL の validation 内の参照に、目視で明白な構文欠陥は認めない。F01 の json / re は L12・14、require / digest は L32–39、_sec_exact は L4667 に既存。追加 helper 4種は同一モジュールの関数から呼ばれ、`_helix_rules(scope)[lane == "dispatch"]` は既存の forward / dispatch 2枝の順と対応する。新しい必須引数を既存公開関数へ足していない。A01 は未定義 Import ではなく変数の参照範囲の誤り。
- **失敗経路**：必須キーの欠落、範囲外値、予期しない型は require、既存の `_boundary`（L304–313）、各 BLOCKED 経路または Terraform の try(..., false) で扱う。キー参照を先に行う箇所では汎用 BindingError になり得る。異常系の全組合せを実行確認したものではない。
- **防御境界**：新規 I/O、資格情報、実 Policy Writer、Approval 消費、実 Route 変更、取得先追加を担当差分に認めない。F12 L28–31・45–46・81–82、F20 L32–38、F22 L42–50、F24 L348–354、OBS L420–423・448–451、ALM L27–34 の非活性条件を変更しない。`activation_permitted=false` の意味は不変。欠落した Authority のために止まることは今回の欠陥に数えていない。
- **互換性**：F01 L1500・4675–4689 の既存 `_sec_limits` は map key の文字種を P70 の一般ラベル制約より先に狭める。例えば空白を含む Dimension key は OBS L433–435 の正規表現だけなら適合しても Binder では拒否される。これは既存 Guard で、新規の緩和や全 Terraform 入力の受理を前提としない。F12 の型制約後の bool 一致も、変換前の入力が JSON 厳密 bool だったことの独立証明ではない。

## 8. Remaining Unverified Items

|分類|未確定事項・処置|
|---|---|
|EXTERNAL_CONTRACT_REQUIRED / BLOCKED_EXTERNAL|新 F19 の正式な raw/canonical Anchor、Context と独立 digest。旧証跡の再利用・自己発行不可|
|EXTERNAL_CONTRACT_REQUIRED / BLOCKED_EXTERNAL|X31/X32/X34 の独立した Base・鍵、全 Grant、RoleId / Trust / Boundary、Managed / Inline、Deny、Session / 組織 / Endpoint、承認済み Intent。Primary Subscription・Publisher 全体の独立観測。単一 Topic API、truthy receipt、設定文字列から確定しない|
|EXTERNAL_CONTRACT_REQUIRED / BLOCKED_EXTERNAL|Provider v6.72.0 の suppressor 構造の正式な1要素からの正規化、未定義 Queue 属性と発行時の実サイズの正式な基準、権威ある Transport 全体。未観測を false / [] と仮定しない|
|UNVERIFIED|実際の CMK・managed 属性、Rule・Target・Queue・配信・購読、AZ / Route 所有者、実 Firewall / NAT / IGW ならびに共有 Public の複数 AZ 経路。静的な形の比較から存在・到達性を認定しない|
|UNVERIFIED|元 Patch の bytes からの独立 SHA-256、適用可否、構文・Import、Provider 解釈、全 Caller の実行結果、実行時例外。検証操作は禁止のため未実施|

## 9. Acceptance Criteria Evaluation

### 9.1 Git 格納判定（Push 後専用）

対象12行はすべて **NOT_APPLICABLE_PREIMPLEMENTATION**。確定した変更後 Commit・Tree・結果 Blob・mode・親一覧・変更集合・Message・Author/Committer・Actor・Push・無発火・排他・期限・PR や権限終了を検査していない。SA01 以外の Path の掲載は設計上の格納対象の区別のみ。

|ID|Path|格納判定|
|---|---|---|
|F01|`scripts/ci/draft_interface_binding.py`|NOT_APPLICABLE_PREIMPLEMENTATION|
|F03|`cicd/security-lake/configure_datadog_subscriber.py`|NOT_APPLICABLE_PREIMPLEMENTATION|
|F04|`cicd/promotion/selection_contract.py`|NOT_APPLICABLE_PREIMPLEMENTATION|
|F05|`cicd/promotion/promote.py`|NOT_APPLICABLE_PREIMPLEMENTATION|
|F06|`cicd/github-actions/scripts/oidc.sh`|NOT_APPLICABLE_PREIMPLEMENTATION|
|F07|`ops/lambdas/event_forwarder/forwarder.py`|NOT_APPLICABLE_PREIMPLEMENTATION|
|F08|`infra/modules/event_integration_adapter/main.tf`|NOT_APPLICABLE_PREIMPLEMENTATION|
|F09|`infra/modules/instance_schedule_controller/main.tf`|NOT_APPLICABLE_PREIMPLEMENTATION|
|F11|`scripts/platform-bootstrap/render_workloads.py`|NOT_APPLICABLE_PREIMPLEMENTATION|
|F12|`infra/services/dev/ca-central-1/network-protection/network-firewall-rule-group.tf`|NOT_APPLICABLE_PREIMPLEMENTATION|
|F14|`cicd/appdynamics/configure_controller.py`|NOT_APPLICABLE_PREIMPLEMENTATION|
|F19|`infra/catalog/interfaces/contracts.json`|NOT_APPLICABLE_PREIMPLEMENTATION|

### 9.2 技術判定と実行検証

- 19件の技術判定のうち担当7件は §3 で個別評価。SA02 の5件および SA03 の7件は各独立報告の対象であり、SA01 では代行評価しない。
- 指示書§6 の重点1–3 は §4.1、4 は §§4.2–4.3 と A01–A03、5–7 は §4.4 と A04、8–10 は §4.5 と A05–A06、11–12 は §§4.2・6–8、13–14 は §4.6 と A07、15 は §§4.2・7 で扱った。
- Git 格納と独立の静的適合は **FAIL**。実行検証は **UNVERIFIED（未実施）**。適用、Git 書込み、Checkout・Clone・Fetch、テスト、構文確認、Lint、Import、技術検証スクリプト、Terraform、実環境操作、外部技術調査、設定・権限変更を行っていない。作成対象はこの独立報告のみ。

## 10. Final Recommendation

**CORRECTION_REQUIRED**。A01 の Domain 参照と A02 の Grant 母集団を先に是正し、A03–A07 の既存入力で判断できる条件を揃える。正式な入力を必要とする箇所は拒否を保持する。判定は SA01 の静的適合だけに限定し、部分実装や変更後 Blob の受入を勧めない。Phase 02、SOURCE_INCOMPLETE、RUNTIME_NOT_VERIFIED、Implementation / Governance Authority CLOSED、Activation 不許可を維持する。
