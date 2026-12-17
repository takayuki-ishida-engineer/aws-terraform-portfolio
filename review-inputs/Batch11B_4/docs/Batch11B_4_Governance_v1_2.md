# Batch 11B-4 ｜ LEVEL 3 Governance契約 確定案 v1.2

**Decision案 B11B4-GOV-1.2 ｜ DRAFT・未発効。AuthorityはOwner。実装、格納、検証、権限変更はすべて未許可。** 起案IDは承認IDを兼ねない。管理正本の変更を含まない。

## 判断の根拠

- AWS_Terraform_Portfolio_MASTER_POLICY_20261213_v19_1.md §03・§04A・§05・§06・§06A・§08。非検証工程での誘発禁止、既存証拠と操作確認の区別、責務分離、Decision単位の許可、先行実装Branchへの格納終了条件を適用。
- Owner AP-11〜20、OD-I03、直近の実装主体変更。メインが調査済みの設計とPatchを固定する。Codexの担当は指定Repoでの適用と格納に限る。Claudeは別主体の独立検証。Dots調査は終了。DotsのMethod C向けP-01は保留し、Codex用の試験にも許可証にも転用しない。
- 固定AGENTS.md（f5fda22fc8c78bddb453b86b1359dde360608e56）L20–55、382–401、594–624、660–665と、infra/catalog/ownership.json（6699e321f6fa61de519726fad7dc782f547cbba2）L11–4552。SA01 §2–7、SA02 §2–5、LC-04/05と技術契約v1.0を再利用。旧Codexの成功は新規資格・現在の保護や先端の証明にはならない。
- 固定版の識別は次のSHA-256を使用する。原本の差替え、新Base、別Actor・Branch、改訂差分には新規Decisionが必要。

| 成果物 | SHA-256 |
|---|---|
| Codex v1.2 | `ebaae84758f58a2d614317f7f139b2eb15e5acef1c8d624b9a5ab3fa97600a8f` |
| Unified Diff | `9a8008844ff3d51cc749e60b0c3dbf40bf9f537a14fdd9f7574c685e788c66ba` |
| Claude Review v1.2 | `4b4f0ce33b6debff02abe294d98f5c05fd42546ac9ae82053b7cb9d235992f3f` |

## 1　固定開始点

- Repository takayuki-ishida-engineer/aws-terraform-portfolio
- Branch claude/preimpl-option-c-20261211（同名のorigin refのみ）
- Base 53b654884e472e1f8029566f771d23cb9a6ff5fb
- Parent 3851c3f6b6ff63f216780f6247ea702ced2748ae
- Tree ec57a5f387478c2b1dec6aad2b5e7db07ddbd8d6
- MASTER POLICY v19.1、Phase 02、DEVのみ。26 roots、6 KMS domains、M2a、Q3、Kustomize=false、既存Resource/State identity・Guard・Approval消費・非活性経路を維持する。

## 2　確定順序と不可分性

以下19件を順に既存Fileへ反映する。各行の両端と全行を単一Commitに含める。変更済みFileをBaseから再生成しない。1件でも不一致なら全体停止。部分Commit、担当判断による省略・追加禁止。具体的な編集内容は固定差分のみ。行番号はBase基準。F-IDは下表、R2等の過去資料番号は出典のみで取得不要。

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

## 4　固定Manifest

既存の通常ファイル12件。結果Blobは差分の設計値であり、実装済みの証拠ではない。ファイルの作成・削除・改名・属性変更・別Pathへの移植禁止。

| ID | Path | Base Blob | Result Blob | Mode |
|---|---|---|---|---|
|F01|`scripts/ci/draft_interface_binding.py`|`48786dbf77ed726cef88a743c07655ed88720d88`|`1b21c59b255a870b83c3d24850c8718453371d4d`|100644|
|F03|`cicd/security-lake/configure_datadog_subscriber.py`|`678a0c3c9d8436aa7e2fdd6caade688b09ad248a`|`6d81f65e3a0ce096ac514704b7506e158ef1c7b7`|100644|
|F04|`cicd/promotion/selection_contract.py`|`1a1a8a9204a18bfd679e033daf893b87057776cb`|`f570fc368437b3e240bb69fb9d655260055c6e3f`|100644|
|F05|`cicd/promotion/promote.py`|`ce4a3f332ee75d386ebb3bbdc58267180e8f0bbc`|`795ed18934024d1e1ba00c1abd90de15e567be11`|100644|
|F06|`cicd/github-actions/scripts/oidc.sh`|`79997c10cd2245ac96a3cfc088842e19690bf398`|`621254b8236859ab75bf0bf68b92079998feaeab`|100644|
|F07|`ops/lambdas/event_forwarder/forwarder.py`|`74e3a6cd2c6553764a482395d69ca99fb379dfcd`|`9055ff76c223822f09c1be969ec9382d15359e92`|100644|
|F08|`infra/modules/event_integration_adapter/main.tf`|`4704e7cec8c9a1617d44fe8fba67f743207c2510`|`507e247237b3d60327b0c8bcc381a7a1668ca2a8`|100644|
|F09|`infra/modules/instance_schedule_controller/main.tf`|`a37e0092d8b9ece21893a1a50d61b33b467254a4`|`2770cfb28c225dd0ad863a427a5d9c0ddf3c3781`|100644|
|F11|`scripts/platform-bootstrap/render_workloads.py`|`e0eb77d2a49327e5fc1db996c05d9067c9aeb558`|`0761d9449e2ea09d35d0bfecff9663935339ea08`|100644|
|F12|`infra/services/dev/ca-central-1/network-protection/network-firewall-rule-group.tf`|`8a81feec58f1ab33984d0f6a1a6348076d7d7718`|`8fcdcb0b5773716c347e8d3f29320536dfec8cb8`|100644|
|F14|`cicd/appdynamics/configure_controller.py`|`caefd51f082fc8d31aa7bb97ac27fe33d2e926ae`|`1d016bbeb0d9ac14b753dd4bd9d82b0b6496f9f2`|100644|
|F19|`infra/catalog/interfaces/contracts.json`|`5f38760998952b373f42203e9913be0371cf1a4e`|`dcf525d2079823d728ded41968db1594cf9288f9`|100644|

## 5　Writer・FUと保護の個別決定案

G3は固定Ownershipの0始まり添字。431規則のうち下記5件がDIRECTORY単独一致、すべてEXCLUSIVE。FUのnullは明示値。残る7件は規則なし。候補は未適用0007の責務案を参考にしたOwner検討用。CandidateやManifest自体に権限はない。

|ID|現行／帰属案|規則Branch|変更目的の上限|個別条件|
|---|---|---|---|---|
|F01|[1] CI-INT / null|main|①③④ Binder|CI保護、INTとの兼務、O-25|
|F03|未登録 → CI-INT / null案|main案|⑥ Subscriber入力・Stage 2|IAM・Secret・通知実行不可|
|F04|未登録 → CI-INT / null案|main案|⑧⑨ 比較契約|F05/F11同期、O-25|
|F05|未登録 → CI-INT / null案|main案|⑧ Promotion判定|実移送不可|
|F06|未登録 → CI-INT / null案|main案|⑦ JFrog応答|認証経路・信頼元変更不可|
|F07|[370] PR-O / O4|integration|⑩ Helix|証明書向け除外に非該当。Claim・Reader維持|
|F08|未登録 → PR-O / null案|integration案|② Queue属性|O4継承なし、F09同期|
|F09|未登録 → PR-C / null案|integration案|② Queue属性|C3継承なし、F08同期|
|F11|[123] PR-C / C3|integration|⑨ Renderer|F04同期、O-25、生成物不可|
|F12|[52] PR-S / S7|integration|④ DEV入力|F01同期、O-23、Route/State不可|
|F14|未登録 → CI-INT / null案|main案|⑤ AppDynamics比較・更新投影|Host・外部契約変更不可|
|F19|[6] INT / null|integration|① I02-A単一登録|F01同期、O-25、独立再発行不可|

- 全12行にO-02の保護区分・目的別許可、または非該当の根拠を明記する。O-13は責務移転、O-21は登録・変更の要否を行ごとに判断。特に7件は別の有効なtrusted base根拠が存在し、既存制御が許す場合だけその根拠を採用する。登録必須なら先に別契約でOwner・統制責任者が登録とPin整合を完了する。0007の一括適用は禁止。結果的にBaseが変われば本一式を凍結し、新しいBaseで再作成する。
- 既存5件にも先行Branchでの各担当の効力、単一Codexの同時資格・兼務許容、全期間の排他を要求。責務自体は統合しない。F02 [418] GUARD-01 / EXCLUSIVE_MAIN_ONLY は常に除外。AGENTS、Ownership、Guard、Workflowを権限獲得のために変更しない。どれか1件でも不明なら全12件停止。

## 6　Ownerの決定単位と解除条件

|順|必要な決定・証拠|現状|
|---|---|---|
|1|19件・12 Path・10段階の既承認を維持し、本版の差分本体と結果Blobを固定。設計の再承認は不要。|新差分未発効|
|2|未登録7件の根拠・登録要否、5件のBranch適用・兼務、全12件の保護決定を§5の各行に結合。|有効な委任 0/12|
|3|既存先行Branchを継続できる正式根拠、AGENTSの新Branch・検証・PR・CI要件とPhase 02の矛盾を限定契約で解消。後続Phase 03静的充足、04許可後の技術検証、05 CI整合、06 Local Full CI、07 PR/対象HEAD CI、08独立レビュー・Owner判断へ明示的に延期。|未整合。規則上延期不能なら正式改訂を先行|
|4|指定Codex単一Actor、委任元・理由、実効権限、同一checkout、UTC開始・満了、再委譲不可、非発火・排他の担当と根拠、別Claude Readerと読取時点を記録。|実Actorと当日証跡が未提示|
|5|Ownerが実装、単一Commit、通常Push各1回を明示許可。承認記録にID・Authority・版・根拠・Task・§1/4/5・許可/禁止・期間・依存・終了・結果記録担当を含める。|CLOSED|
|6|Push後、別許可のClaudeがRemoteから独立読取。動的検証は別工程の環境とコマンドを別承認。|未許可|

各決定は一つの記録内で区別してもよい。包括承認で実効資格不足を解消しない。承認待ちの有効期間・Actor・証跡を架空の値で補わない。

## 7　格納・監査・失効

Codex指示§5〜8を本案に組み込む。変更単位は全12件の1回。Push拒否・通信不明・不一致・競合・失効・禁止操作リスクで保全停止。自動再試行、部分格納、PR、別Ref、強制更新、検証誘発禁止。Push応答または停止・期限到来・取消の最初の時点で委任終了。管理者が実効権限撤回を別記録。Codexは成功後の照会をせず既取得結果のみ報告。Claudeは別許可で独立証拠を収集し、メインが判定する。修正ごとに新Commitを新Baseに固定し、次の差分・承認単位で1回Pushする。

## 8　技術上の受入限界

- v1.1をそのまま使わない。SNS Policyと集合同一性、Helixの権限境界・既存Proof・時間、Promotion両側、EKSのEnvelope世代・Scopeを補った。F06は既存環境にpython3と必要なcurl機能がある場合に限る。未対応時の依存導入や弱いParserへの切替は禁止。
- v1のtransport比較では対象busのdispatch単独、対象Rule Mapのforward/dispatch二件、対象外consumerやredriveの明示空配列、E060のworkloads所属を狭い受理条件とした。正式な観測が異なる場合は拒否を維持し、仕様変更を実装者に委ねない。F19変更後の独立アンカー再発行、正式なGrant・Subscription・Verifier・Reader等は本件外。検査の追加を権限証明としない。
- 差分・結果Blobは文書上の設計値。実適用、構文、動作、CI、Git経路、実効権限、外部・Runtimeの適合は未確認。Phase 02での技術検証は禁止。Batch 11BはSOURCE_INCOMPLETE、RUNTIME_NOT_VERIFIEDのまま。
