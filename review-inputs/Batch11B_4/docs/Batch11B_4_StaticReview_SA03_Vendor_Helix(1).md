# Batch 11B-4 独立実装前静的レビュー｜SA03 Vendor, Datadog and Helix Lifecycle

## 1. Executive Summary

**最終判定：CORRECTION_REQUIRED。** 担当7件のうち、提案差分の局所仕様は3件が PASS、3件が FAIL、1件が UNVERIFIED。実行可否や実サービスへの受入判定とは異なる。

Helix で修正を要する点は、CREATE の未確定応答を恒久拒否として記録する回帰、残時間不足時の部分失敗応答で成功済み ID を除外できない境界、同時刻分岐で不成立の遷移を除外できない既存の条件漏れ。最後の点は今回の差分で新設されたものではない。msearch は root の timeout 指標の必須性が解決するまで適合認定しない。既存の外部 Authority 不足を新たな実装欠陥には数えていない。重複 Mutation の成立、実 Tenant での障害、実行成功はいずれも認定しない。

## 2. Scope and Evidence

- 読取者：SA03。実装者の説明や他担当の結論を証拠に代用せず、添付原文、参照された承認済み基準、GitHub の固定オブジェクトを読取専用で対照。観測時点：2026-12-17 01:10 UTC。独立性はこの静的判読に限り、外部の監査主体や本番 Reader の独立性を意味しない。
- Repository：[takayuki-ishida-engineer/aws-terraform-portfolio](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/53b654884e472e1f8029566f771d23cb9a6ff5fb)。指定 Branch：`claude/preimpl-option-c-20261211`。比較基点は Branch の現在値ではなく [Base Commit](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/commit/53b654884e472e1f8029566f771d23cb9a6ff5fb) `53b654884e472e1f8029566f771d23cb9a6ff5fb`、Tree `ec57a5f387478c2b1dec6aad2b5e7db07ddbd8d6`、Base の親 `3851c3f6b6ff63f216780f6247ea702ced2748ae`。固定 Commit、Tree、各 Path の Base 本文を GitHub 読取経路で参照。作業ツリーなし。
- **P**：添付 `Batch11B_4_v1_2(1).patch`（指示上の原名 `Batch11B_4_v1_2.patch`）。指定値 61,211 bytes、SHA-256 `9a8008844ff3d51cc749e60b0c3dbf40bf9f537a14fdd9f7574c685e788c66ba`。再計算値ではない。P 番号は差分原文の行、F 番号の L は変更前 Source の行。変更後 Blob は設計値であり、適用成功や正しさの証拠に使っていない。
- **T**：`Batch11B_4_Technical_v1_0.md` L75–80、227–241、319–354。**C**：`Batch11B_4_Claude_Review_v1_2.md` L47–72、78–83、230–244、322–357、365–367、376–379。参照指定された両文書の技術基準を使用。今回の DOTS v1.3 §§3–5、8–12 を優先し、C の Push 後条件は適用外。MASTER POLICY v19.1（MD L14–16、68–73、198–204）の非検証・単一 Writer・承認・曖昧結果調停境界を維持。

|対象・Base 固定リンク|Base Blob（100644）|P 行、Base → 提案の hunk 開始行|
|---|---|---|
|[F03 cicd/security-lake/configure_datadog_subscriber.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/cicd/security-lake/configure_datadog_subscriber.py#L83-L170)|`678a0c3c9d8436aa7e2fdd6caade688b09ad248a`|P511–531：93→93、409→410|
|[F07 ops/lambdas/event_forwarder/forwarder.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/ops/lambdas/event_forwarder/forwarder.py#L402-L606)|`74e3a6cd2c6553764a482395d69ca99fb379dfcd`|P824–966：423→423、458→460、481→495、507→530、546→573、569→603、576→613、645→682|
|[F14 cicd/appdynamics/configure_controller.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/cicd/appdynamics/configure_controller.py#L326-L409)|`caefd51f082fc8d31aa7bb97ac27fe33d2e926ae`|P486–510：341→341、388→388|

3ファイル12 hunk の削除行・前後文脈は Base の該当箇所と目視で一致。変更された式、内包表記、分岐のインデント、ローカル変数の束縛、既存 import、関数参照に明白な構文欠陥・未定義参照は認めない。署名の変更、独立した未接続 Helper、新しい外部 I/O・設定項目なし。適用・構文検査をしたという意味ではない。呼出関係は下記の固定 Source 上の参照で評価し、未提示の動的呼出元までは保証しない。

## 3. Candidate Coverage Matrix

|Candidate / ACG|担当範囲の静的適合|根拠・留保|
|---|---|---|
|RC01-S05 / 01|PASS|F14 P495、503–508。既存 Policy の既知空配列を守り、新規作成には補わない。実 Edition は別契約。|
|RC01-S07 / 04|PASS|F03 P516–519。管理 Source が厳密に1件、他は任意・既知・一意、要求と読取の版を一致。|
|RC01-S08 / 04|PASS|F03 P524–531。所有確認後、同一 ARN を Stage 2 で拒否。RoleId 等の実体は未証明。|
|RC04-S01 / 10|FAIL|F07 P853–866。成功形は契約どおりだが失敗の例外・計測が変化。SA03-01。|
|RC04-S02 / 10|UNVERIFIED|F07 P874–887。必須の status と単件照合を強化。root timeout 欠落時の扱いは SA03-04。|
|RC04-S04 / 10|FAIL|F07 P892–944。Proof と残 revision 検査は改善。同時刻の遷移条件は SA03-03。|
|RC04-N02 / 11|FAIL|F07 P833–851、903、939–942、950–963。残時間の数値境界は適合。部分応答の ID 管理は SA03-02。|

全19件のうち SA03 の7件のみ技術判定。SA01 の7件（R3-03-001、RC03-S01/S03/S04/S05、RC05-N01/N02）、SA02 の5件（RC02-S01/S02/S03/S04/N01）は割当外。F01/F08 は Helix 接続条件だけを参照し、他担当の受入判断は行わない。

## 4. File and Function Review

### 4.1 F14｜重点1–3：AppDynamics

- L146–170、314–324、359–390：`policy → build_desired → reconcile`。最小 POST は id なし、enabled=false、events は healthRuleEvents のみ。Application と各 Inventory の名前・ID・所有設定を照合し、既存 detail は `identity` で正の id・名前・enabled is False を検査。id を比較・書込対象にしない。新規と既存を混ぜない。
- L326–356、381–392、P490–509：既存 Policy だけで events の辞書を検査。anomalyEvents は不在なら何もしない。null/[] は比較対象から外して送らず、false・非空・異型は拒否。otherEvents と customEvents は各々、不在なら追加しない。既存 [] のみ payload と events を複製した上で同じ空 list として保持する。null・false・非空・異型は PUT 前に拒否。元の desired を変更しない。
- `equivalent` は再帰的に型・配列長・順序・値を照合。未知の余剰 Key は指定位置の DEFAULTS に型も値も一致しなければ拒否。欠落例外は OMITTABLE 限定。未知値を UPDATE の差分として流さない。P495 は共通比較に及ぶが既存既定値の位置や許容値は拡張しない。
- L245–311、391–409：全件 pending を作った後、NOOP 以外の最初の1件に限り Inventory 再確認、Client.resource、本人確認、GET 詳細再比較、Host の postcondition へ進む。更新時に送った空配列が後続 GET で欠落すれば成功にならない。rate・再認証・送信前 body digest・単回条件・非活性は不変。正式版で書込投影が未確定なら実行不可。

### 4.2 F03｜重点4–5：Datadog

- L24、83–149、161–170、P515–522：`preview` と `subscriber_request` は `validate` を経由。非空 list、各要素は CLOUD_TRAIL_MGMT / VPC_FLOW / ROUTE53 / SH_FINDINGS の厳密文字列。生の長さと一意件数を比較してから管理 Source の存在を要求するため、管理 Source はちょうど1件。形式が成立し外部値のみ不足なら EXTERNAL_INPUT_REQUIRED のまま。既存例示設定 `cicd/security-lake/datadog-subscriber-config.example.json` L10–19 は入力例にすぎない。
- L122–170、273–347：要求を名前順に並べ、sourceVersion は各々文字列 `2.0`。読取の `source_pairs` は構造・文字列・ペア重複を追加前に検査。関数単体では別版を許すが、所有対象は一覧と詳細の両方で期待集合と完全照合するため別版・余剰版は不可。他者は非交差かつ Authority 条件を別途要求。Stage 1 の作成を Notification 成立としない。
- L72–73、101–112、179–233、273–319、402–440、P523–531：Stage 2 の `create_notification` は stage・client・scope・所有 UUID を拘束。Inventory 全ページ、同一 Account/Region の Subscriber ARN、Principal、Access、Sources、Bucket、Tags、所有 Role を照合した後に Role ARN を比較。パスを保持した IAM ARN に限定し STS 不可。同一 ARN は既存通知のレビュー分岐や Secret 読取より前に拒否。別 ARN でも READY、通知不存在、Target と PassRole が必要。再取得した item の全体一致と再承認後だけ dispatch、返却は NOTIFICATION_CREATED_UNVERIFIED。実体の独立性を文字列差で証明しない。

### 4.3 F07｜重点6–8：Helix 応答

- L237–262、287–319、333–358、431–472、582–598、P839–868：`handler → _helix_transition → _helix_request(CREATE)` の専用分岐。Generic の `deliver` は L295–296 で Helix を拒否し、L316 に残る構文上の呼出や共通 `_check_bmc_response` は不変。HTTP の厳密 int 200 検査は同じ Helix helper の全 action にかかる。207 は Base でも L468 で停止。Generic と PagerDuty には適用しない。
- CREATE は上限+1 の読取、65,536 bytes 上限、UTF-8・重複 Key・不正数を含む既存厳格 JSON。正の整数 responseTimeStamp、文字列「200」「OK」、1件の results だけ。項目は int 1 の position、SUCCESS、`_event_id` の既存文字集合・1〜256文字・「.」「..」除外。bool の 1、数値の statusCode、混在、余分な Key は不受理。戻り値は accepted ID だけ。CLOSE は PATCH の別契約 `successfullEventIds == [accepted]` を保持。拒否時の経路差は SA03-01。
- L371–396、436–494、578、587、601–606、P870–887：同一 Origin、別 Reader の LOGIN 後 tenant/user/principal を照合。SEARCH は size=2、source_identifier.keyword と generation、sort、script_fields を保持し、結果を隠す状態フィルタなし。HTTP int 200、上限262,144 bytes。root と唯一の row は status が厳密 int 200。row.timed_out は明示 false。error/errors/failures の存在、partial/is_partial/truncated/terminated_early の明示された非 false は拒否。
- Shards は total=successful>0、failed=0、厳密 int、skipped は存在時 int かつ 0〜successful。shards.failures は不在か [] のみ。hits.total は relation=eq、int value=1、hits.hits は list で展開も1件のみ。0件・複数・別 Generation・別 Tenant・別 ID・異なる class/status は調停にならない。EVENT と OPEN/CLOSED が一致したときだけ `_hash([generation,ident,tenant_id,status])` を返す。root 欠落の論点は SA03-04。

### 4.4 F07｜重点9–14、18：ライフサイクル

F07 L497–606、P888–944。PK=dedupe_key、SK=status（lifecycle-v1）。閉じた14属性は両 Key、revision、generation、generation_sha256、last_event_id、last_transition_state、last_transition_utc、open_transition_utc、disposition、claim_id、accepted_event_id、reconciled_event_id、reconciliation_sha256。nullable は属性省略でなく明示 NULL。expires_at は追加しない。両カウンタは整数または整数値の Decimal で 1〜M、M=2^63−1。

|読取状態|Proof と時系列の処理|必要な revision|
|---|---|---|
|行なし|ALARM のみ。Authority の predecessor 不存在が条件。OK・INSUFFICIENT_DATA は拒否。|旧値0から Claim、Accepted、Terminal で +3|
|OPEN_CLAIMED / OPEN_ACCEPTED|前者の accepted ID は NULL、後者は有効 ID。両者の reconciled ID・Proof は NULL。既存 Claim は進めず、Accepted は同時刻・同状態・同一イベント ID で読取調停のみ。|Claim ≤ M−2、Accepted ≤ M−1|
|CLOSE_CLAIMED / CLOSE_ACCEPTED|accepted と reconciled の ID 一致、既存 OPEN Proof が必要。Claim は再送不可、Accepted は CLOSED 読取調停だけ。|同上|
|OPEN_RECONCILED / CLOSED|claim_id は NULL。各 OPEN / CLOSED Proof を要求。同一時刻異状態・逆行は拒否。後続は直前状態と時刻を Watermark に一致させる。|同一遷移 ACK +0、Watermark +1、再 OPEN / CLOSE +3|

- L546–566、P903–924：scope、Alarm、Reader Tenant の incident と open_transition_utc から生成した generation_sha256 を比較。必要行は generation_sha256・accepted_event_id・tenant_id・期待状態から Proof を再計算し、同時刻 ACK より前に一致を要求。形式だけの Digest を採用しない。同時刻の prior 条件は SA03-03。
- L567–581、P925–944：OPEN_RECONCILED → INSUFFICIENT_DATA → ALARM と CLOSED → INSUFFICIENT_DATA → OK は同じ世代の Watermark のみ。新 Claim は new_revision=old+1 ≤ M−2、従って old ≤ M−3。CLOSE 事前 OPEN 照合の前に判定。再 OPEN は generation < M と実 predecessor 不存在を要求。Watermark は L530 の +1 上限を適用。M での同一遷移 ACK に不要な加算なし。
- L529–541、578–606：新規行は両 Key 不存在。既存行の CAS は revision、generation、generation_sha256、disposition、claim_id、last_transition_state、last_transition_utc の7条件。全属性を条件式に含むという意味ではない。全行の Put 直後に ConsistentRead=True で全項目一致を要求。CLOSE は Claim の前後で OPEN を独立照合し Claim 再読後に PATCH。CREATE/CLOSE の受理後は Claim 再読、Accepted 保存、独立調停の単一一致、Terminal 保存の順。応答不明・CAS 不明で Claim を消さず、同一 Claim に対する再送経路を新設していない。

### 4.5 F07｜重点15–18：時間境界と部分失敗

- L425–428、642–664、P828–838、945–966：Helix Record ごとに着手直前の残 ms を再取得。4,999 は不成立、5,000 は4秒留保後の1秒、5,001 以上でも完了保証ではない。bool、浮動小数、文字列、負値、欠落、取得例外では開始しない。後続の既存 route、normalize、INGRESS Authority の順序は維持。時刻や Alarm の属性は緩和していない。
- L449–467、549、579–581、P843–851、903、939–942：最初の Strong Lookup 前、Claim Put 直前、Reader/Writer Secret 取得前、各 HTTP open の timeout 算出時に個別再確認。SEARCH は LOGIN の bearer を使用。送信後 L595–598 の受理結果保存を開始前の不足判定で一律に止めない。Claim 後の不足は既存失敗・Claim 保持に戻す。SDK 自身の所要時間や内部再試行の上限は証明しない。
- 正当で一意な ID の場合、開始前不足で当該 Record 以降を入力順に既存失敗列へ加え、未着手内の反復 ID は抑止。未着手の無効 ID は外側に例外が伝播。開始済み分との境界は SA03-02。非 Helix は同じ順序で既存処理へ進み、新しい残時間拒否を受けない。

## 5. Findings Register

以下は Source 上の分岐条件の説明であり、送信・実行・再現試験の結果ではない。

### SA03-01｜未確定 CREATE が恒久拒否の指標に変わる

|項目|記録|
|---|---|
|Finding ID / Severity / Candidate ID|SA03-01 / MEDIUM / RC04-S01|
|Exact Path|`ops/lambdas/event_forwarder/forwarder.py`|
|Base Source Line / Patch Hunk|L237–262、333–348、467–472、690–698。P839 `@@ -458,16 +460,28 @@`、P853–866|
|Function / Class / Resource|`_helix_request` CREATE、`_check_bmc_response`、`handler`、F08 の permanent Alarm|
|Expected Contract|T75、319、C78、322。成功を厳格化しても、既存の失敗例外・戻り経路を維持し、未確定を明示拒否と区別する。|
|Actual Proposed Behavior|旧 helper では未確定に RetryLater。新分岐の `_need` は Permanent、JSON デコード例外も RetryLater に変換されず、handler の一般例外側へ入る。|
|Concrete Failure Scenario|HTTP int 200、正当な JSON object だが results が空で明示 FAILURE なし。旧 L256–261 は RetryLater、新 P861 は Permanent。上限超過も旧 L243–244 と新 L347 で異なる。|
|Evidence|L690–697 は RetryLater と PermanentFailure を別々に記録。F08 L198、330–355 は PermanentFailure の Sum > 0 を300秒・1期間で評価する設計。SQS 失敗返却と Claim 保持は共通であり、直接再送や実発報の主張ではない。|
|Required Correction|専用 CREATE の一度の読取・厳格な成功条件は維持し、旧経路で未確定だった上限超過・対象デコード失敗・確認不能を RetryLater に戻す。明示 FAILURE 等の既存拒否を一律 RetryLater にしない。Generic helper や Claim を変更しない。|
|Related Candidate / Dependency|RC04-S04、RC04-N02、F08 `infra/modules/event_integration_adapter/main.tf`|
|Confidence / Blocking|高 / Blocking（失敗経路の回帰）|

### SA03-02｜開始済みと未着手をまたぐ ID の整合が取れない

|項目|記録|
|---|---|
|Finding ID / Severity / Candidate ID|SA03-02 / MEDIUM / RC04-N02|
|Exact Path|`ops/lambdas/event_forwarder/forwarder.py`|
|Base Source Line / Patch Hunk|L402–405、642–664、690–698。P945 `@@ -645,7 +682,20 @@`、P950–963|
|Function / Class / Resource|`handler`、`_normalize_helix_record`、batchItemFailures|
|Expected Contract|T351–352、C354–355。既存失敗と未着手分を正当な ID で重複なく入力順に表現。成功済み再掲なし。表現不能なら Invocation 失敗。|
|Actual Proposed Behavior|seen の初期値は failures だけで成功済み ID を追跡しない。妥当性・重複の点検は未着手 suffix に限られ、既存失敗列自体は補正されない。|
|Concrete Failure Scenario|先頭の ID A が成功し、次の未着手 A、B の前で4,999ms なら A、B を失敗として追加。別例として、開始済みの ID 欠落が normalize で失敗すると、既存 catch が None を追加し、次の不足分岐でも無効な ID が残りうる。|
|Evidence|P956 の集合に成功記録なし。L649、653、663–664、694–698 は成功後 continue、例外時に元の message_id を無検査で追加。実 SQS での反復頻度は不明。|
|Required Correction|Helix に限定し開始済みを含む全 ID の妥当性・状態を管理する。表現できる失敗は最初の順で一度だけ。成功と未着手が同一 ID で区別不能、または ID 不正なら黙って捨てず Invocation 失敗にする。送信済みの永続化と Claim は保持。|
|Related Candidate / Dependency|RC04-S04、F08 ReportBatchItemFailures|
|Confidence / Blocking|分岐の挙動は高、実入力頻度は未確認 / Blocking（境界条件）|

### SA03-03｜同時刻の早期 return が遷移の成立条件を飛ばす

|項目|記録|
|---|---|
|Finding ID / Severity / Candidate ID|SA03-03 / MEDIUM / RC04-S04|
|Exact Path|`ops/lambdas/event_forwarder/forwarder.py`|
|Base Source Line / Patch Hunk|L415–422、553–567、601–606。P899 `@@ -546,18 +573,25 @@`、P914–924|
|Function / Class / Resource|`_normalize_helix_record`、`_helix_transition`、`_reconcile`|
|Expected Contract|T337–340、C340–343。ACCEPTED からの読取調停は同じ ID・同じ遷移だけ。Terminal ACK も同一遷移が前提。|
|Actual Proposed Behavior|同時刻の ACCEPTED で新たにイベント ID を照合するが、旧 L566 の `event["prior"] != state` は同時刻分岐より後。Terminal の ACK も先に return する。既存の漏れが残る。|
|Concrete Failure Scenario|OPEN_ACCEPTED 行と現在の時刻・ALARM・イベント ID が一致しても、previousState が以前の時刻の ALARM なら、新規時には拒否する ALARM → ALARM となる。normalize は値域と earlier 判定だけで通り、同時刻側は読取調停に進める。Terminal ならそのまま ACK できる。|
|Evidence|L415–421 は状態の相異を見ない。P914–920 の return は旧 L566 より先。読取調停には別途 Reader 一致が必要で、Mutation 再送ではない。|
|Required Correction|既存の prior と current の相異検査を同時刻 ACK・調停より前にも適用する。既存の ID・Proof 検査を維持。14属性に過去の predecessor 全体はなく、完全な再構築や新属性追加は行わない。|
|Related Candidate / Dependency|RC04-S02、CloudWatch State Change の previousState、既存 Watermark|
|Confidence / Blocking|検査順序は高。「同じ遷移」の最低条件を既存 L566 とする判定 / Blocking（既存漏れの残存）|

### SA03-04｜msearch root の timeout 不在を false と扱える根拠が未確定

|項目|記録|
|---|---|
|Finding ID / Severity / Candidate ID|SA03-04 / UNVERIFIED / RC04-S02|
|Exact Path|`ops/lambdas/event_forwarder/forwarder.py`|
|Base Source Line / Patch Hunk|L475–494、601–606。P870 `@@ -481,8 +495,17 @@`、P874–887|
|Function / Class / Resource|`_helix_readback`、msearch root / row|
|Expected Contract|T78、321、C81、324。必須の false は不在と区別。root と row の status は必須。timed_out is false の対象が row だけか両階層かを承認済み投影で区別する必要がある。|
|Actual Proposed Behavior|`result.get("timed_out", False) is False` で root は欠落可能。row は添字で必須。partial 等は両階層で存在時にのみ false を要求。|
|Concrete Failure Scenario|root に status=200、responses 1件、timed_out 不在、row.timed_out=false かつ他条件が全て一致すると Proof を返す。root でも明示 false が必須なら欠落を誤受理する。row だけが必須ならこのケースは欠陥でない。|
|Evidence|P876 と旧 L486 の非対称性。T321 は skipped の任意性を明記する一方、timed_out の各階層での必須性は分記していない。実応答版を推測しない。|
|Required Correction|対象版の承認済み投影で必須階層を確定する。root 必須なら添字と is False で欠落を拒否。任意なら不在の許容根拠と存在時の厳密条件を明記。未確定のまま必須項目の新設や正常系の拡張はしない。|
|Related Candidate / Dependency|RC04-S04、独立 Reader の版・可視性契約|
|Confidence / Blocking|分岐の挙動は高、必須階層は未確定 / 当該比較の PASS 判定を保留。確定欠陥には算入しない。|

## 6. Cross-file Dependencies

固定 SHA は §2 と同じ。以下は呼出・受渡し境界に限った参照。

|依存|影響|
|---|---|
|[F02 scripts/local-workflow/handoff.py L1052–1106](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/local-workflow/handoff.py#L1052-L1106) ↔ F14 / F03|AppDynamics は 25.11.0 の版制約、Inventory、認可対象・送信パラメータ・期限・独立 postcondition を照合。[] を維持した PUT は旧本文と digest が異なり得る。旧承認の流用不可。Datadog の Stage、Scope、操作主体は別途拘束し、比較に合っただけで Host の承認を作らない。|
|[F08 infra/modules/event_integration_adapter/main.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/event_integration_adapter/main.tf#L183-L206) L119–149、183–206、288–298、330–355 ↔ F07|Table の PK/SK と TTL 設定は個別行の TTL 付与義務とは別。forwarder.handler、ARM64、30秒、HELIX_ROUTE_JSON、10件、5秒、並列度2、ReportBatchItemFailures、Helix mapping 無効を維持。P442–443 は CMK 時の引数変更で有効化ではない。PermanentFailure の意味は SA03-01 に直結。|
|[F01 scripts/ci/draft_interface_binding.py L3830–3855](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/ci/draft_interface_binding.py#L3830-L3855)、P361–396 ↔ F08 / F07|Python 3.13、ARM64、30秒、Queue Visibility 185秒、Disabled、Batch・Window・Concurrency と失敗応答が対応。Q と処理 DLQ、Forward と Dispatch の対象、別 Secret・同一 Tenant の条件は F07 の独立資格要件を置換しない。Rule 無効を維持。|
|F07 呼出境界|既存 `ops/lambdas/event_forwarder/test_forwarder.py` L82–114 の handler 呼出形は変更不要。呼出例を読んだだけで実行結果ではない。Helix の専用経路から Generic の Claim/TTL 解放へ遷移させない。|

## 7. Security and Regression Assessment

- 既存 Guard：F14 activation_gate、F03 gate と TrustedVendorOperationHost、F07 DEV 固定 scope・正規 route・独立 Authority・Reader/Writer の Secret 分離、F08 Disabled を解除する差分なし。F07 L653 の normalize が L656 の Authority 取得に先行する点も不変。
- Fail-closed：未知の既存 Policy 属性、管理 Source 不在、同一 Role、非単件・異型の CREATE 成功、矛盾する Shards、誤った世代・Proof、残 revision 不足の拒否を確認。受理後の保存と独立照合は別。秘密値や bearer を新しく外部出力する変更は見当たらない。
- 回帰・残存条件：SA03-01 と 02 は失敗の分類・表現が問題。SA03-03 は既存条件の適用漏れ。SA03-04 は応答版の条件が確定していない。形式的な比較一致を Authority と解釈せず、根拠のない CRITICAL / HIGH は付けない。

## 8. Remaining Unverified Items

|区分|未確定事項と受入境界|
|---|---|
|EXTERNAL_CONTRACT_REQUIRED / BLOCKED_EXTERNAL：RC01-S05|対象 Edition の正式な PUT 投影、空配列の書込・再読仕様、実 Inventory・独立所有・承認済み本文・実 postcondition。版文字列だけで書込可としない。|
|EXTERNAL_CONTRACT_REQUIRED / BLOCKED_EXTERNAL：RC01-S07 / S08|実 Subscriber、対象 Source と Bucket、両 Role および Reader の RoleId・Trust・Owner、世代別 Target・限定 PassRole、Secret 版、有効な承認・排他。文字列差は必要条件のみ。|
|EXTERNAL_CONTRACT_REQUIRED / BLOCKED_EXTERNAL：RC04 系|実 Tenant/API 版、同一 Origin と資格分離、正規 Authority、全件可視性、独立 baseline・predecessor 不存在、競合排除、実際の HTTP/SDK 遅延・残予算。既存提供不足であり差分起因の新規失敗ではない。|
|UNVERIFIED：静的判読の限界|root timed_out と各 partial 指標の版別省略可否、errors/failures の空配列が root/row に存在する正常形の有無、同時刻 Terminal に別 UUID を許すか、保存されない前遷移の完全同一性。L588 の送信前 Claim 再読には個別の再計時がなく、T343 の「事前 Lookup」が初回以外の Claim 再読も含むかは未確定。送信後の保存と混同しない。|
|未実施|Patch 適用・適用可否検査、Git 変更・Checkout・Clone・Fetch、構文検査・Import・テスト・Lint・Build・検証スクリプト、Terraform・CI/CD、AWS/EKS/SaaS 操作、Secret/資格取得、Activation、承認消費、一般 Web 技術調査、設計変更はいずれも実施していない。|

## 9. Acceptance Criteria Evaluation

|軸|判定|
|---|---|
|固定 Source と提案の文脈|PASS（担当ファイルの目視照合のみ）。未適用。変更後 Blob・実格納の一致を含まない。|
|静的仕様|7/7 判定、重点18項目を §4.1–4.5 で評価。PASS 3 / FAIL 3 / UNVERIFIED 1。外部契約の成立は別軸。|
|実行検証|UNVERIFIED。今回禁止。|
|実装・運用承認|付与なし。19候補・12既存ファイル・10論理手順・単一 Atomic Commit は設計前提であり、実施事実ではない。|

C §5 の Push 後の Remote Ref、親・履歴、格納変更集合、Result Blob・Mode、Commit メタデータ、認証主体・Writer・期限・非発火・PR 等は、今回の指示 §3 により以下すべて適用外。

|File|格納判定|
|---|---|
|F01|NOT_APPLICABLE_PREIMPLEMENTATION|
|F03|NOT_APPLICABLE_PREIMPLEMENTATION|
|F04|NOT_APPLICABLE_PREIMPLEMENTATION|
|F05|NOT_APPLICABLE_PREIMPLEMENTATION|
|F06|NOT_APPLICABLE_PREIMPLEMENTATION|
|F07|NOT_APPLICABLE_PREIMPLEMENTATION|
|F08|NOT_APPLICABLE_PREIMPLEMENTATION|
|F09|NOT_APPLICABLE_PREIMPLEMENTATION|
|F11|NOT_APPLICABLE_PREIMPLEMENTATION|
|F12|NOT_APPLICABLE_PREIMPLEMENTATION|
|F14|NOT_APPLICABLE_PREIMPLEMENTATION|
|F19|NOT_APPLICABLE_PREIMPLEMENTATION|

## 10. Final Recommendation

**CORRECTION_REQUIRED**。F07 の未確定応答の例外区分、バッチ全体の失敗 ID の表現、同時刻遷移の成立条件を最小範囲で修正対象とする。msearch の必須階層は既存の承認済み契約に照らして確定するまで保留。F03・F14 の局所 PASS を実サービスの受入や実装許可に拡大しない。Source、Patch、権限および非活性状態は変更していない。
