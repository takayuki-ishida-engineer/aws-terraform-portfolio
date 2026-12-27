# B-01 調査・実装報告　P0303-B01-01

**専用ブランチへの先行ソースのCommit・通常Pushと読戻しは完了。推奨判定は「問題あり」、B-01の正式解除はHOLD。** 最終判断はPMに委ねる。管理環境に実際に脆弱性が残っているかは証拠不足。今回のソースは利用・配布を許可しない。

## GitHubと変更の確定値

|項目|読戻し結果|
|---|---|
|対象|[codex/phase03-03-b01](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/codex/phase03-03-b01)|
|開始・唯一の親|`12eca54f7b904f36a8ac710db088307539dab2cc`|
|開始Tree|`5a17030e64418a357273f1e0b4b054ff6f7b86e4`|
|全追加Commit（1件）|[a9343d561e68fcabc3fdc9478e9b9abe3a95a261](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/commit/a9343d561e68fcabc3fdc9478e9b9abe3a95a261)　data: harden MWAA job inputs and keep v2 delivery on hold|
|ローカル最終HEAD|`a9343d561e68fcabc3fdc9478e9b9abe3a95a261`|
|GitHub HEAD|`a9343d561e68fcabc3fdc9478e9b9abe3a95a261`　一致|
|ローカル最終Tree|`23b359cbb6fc1a2b6239cd2fe1ae5b00bbcf917f`|
|GitHub Tree|`23b359cbb6fc1a2b6239cd2fe1ae5b00bbcf917f`　一致|
|変更量|追加9、変更6、削除0。計15ファイル、+1,379行、−26行。予約外の変更なし。|
|事前候補との比較|Treeと完全差分のバイト列は一致。凍結85件のblobはすべて同じ。|
|Push前|2026-12-27T06:03:01Z。有効Workflow 7件、対象Push・create起動条件なし、未完了PRなし。|
|Push|2026-12-27T06:03:03Z。通常Pushの終了値 0。明示ref 1本のみ。|
|最終読戻し|2026-12-27T06:03:08Z。GitHubの再帰Treeは省略なし。全2,254ファイルのパス・mode・種類・GitオブジェクトIDがローカルと一致。|
|既存履歴と作業ツリー|起点までの24件を順序通り維持。mainは `761eeaaa94d0c35d9e06d40b3822e0f339b7d364`、先行ブランチは開始値のまま。作業ツリーはクリーン。|
|GitHubでの観測|対象ブランチのPR 0件。読戻し時のActionsはブランチ条件 0件、最終HEAD条件 0件。判定はこの時点に限定。|

### 何を是正したか

- ジョブ入力の重複・不完全配布・設定差し替えを拒否し、暗黙のサービス接続と自動登録を停止。既存v1の3ファイル・3主体・11規則は維持した。
- PROD用v2の審査経路を独立させ、9オブジェクト、4主体、14拒否規則と別のTLS拒否、独立した信頼情報、版指定読取、世代切替・停止条件を実装。Root、stack、moduleは未解除のため非null入力を拒否。実効IAMやAWSへの結線はない。
- Python 15件とTerraform 4件の試験原稿を登録。事前審査は今回のOwner特例で免除。試験、構文検査、Lint、スキャン、Terraform、CI、実環境、Activation、デプロイは **NOT EXECUTED**。PR作成、Merge、Force Pushは実施していない。

### 判断理由と未解消事項

[調査記録](02_Investigation.md) の上流3.3.1比較構成はAirflow関係58件とurllib3の3件に版該当。うちCritical／Highの評価があるのは34件。AWS公開BOMでのAirflow関係42件はこの58件と重複する。AWS提供版の個別修正を確認できず、3.4.1も当該地域の管理版として確定できない。既知2件だけの修正では解除できない。

[受領候補](01_B01_Receipt_Candidate.md) は未受領の別紙。AUD-90のCVE原一覧、AWS管理ビルド・適用日・既存環境更新要否、同一構成のLockとライセンス・真正性、独立審査・隔離試験が残る。実際のジョブ権限、Spark引渡し、同期前の書込遮断、全worker確認と21hの判断も残る。[実装・引継ぎ](03_Implementation.md) に根拠と停止・復旧条件を記載した。

## 提出物の読み方

- [累積完全差分](git/complete.diff) は開始commitから最終HEADまでのfull-index・binary形式、98,100 bytes。SHA-256 `ec296658156672bb308f15b3bf3b4a63e32c513997728756bb2837e9c519cd4d`。
- [増分Git bundle](git/P0303-B01-01.incremental.bundle) は開始commitを前提とする当該refだけの増分。SHA-256 `ccc0f663734dd618e015f7451f00f7517a66f5a461b62194df18b1eaeec0f6b0`。ヘッダーと参照先を読戻した。復元操作は未実施。
- [各ファイルの前後識別値](git/files.csv)、[全追加commit](git/added_commits.csv)、[着手前](git/baseline.json)、[Writer範囲](git/final-scope.json)、[候補](git/candidate.json)、[commit後](git/committed.json)、[Push前](git/before_push.json)、[Push結果](git/push.json)、[GitHub読戻し](git/github.json)。
- [資料受領識別値](source/intake.json)、[参照元14件](source/bindings14.csv)、[配布境界9件](source/objects9.csv)、[凍結85件](source/frozen85.csv)、[試験引継ぎ](source/test_handoff.csv)。新規テストは未実行。PR05以降の設計上の担当と正式Writer権限は区別した。
- [公開資料](public/sources.csv)、[版とCVE別の範囲](public/CVE_by_package.csv)、[優先照会](public/CVE_priority.csv)、[パッケージ差](public/packages.csv)、[配布元ハッシュ](public/published_files.csv)、[集計](public/summary.json)。
- [SHA256SUMS.txt](SHA256SUMS.txt) は自身を除く全収録ファイルを対象とする。ZIP全体のSHA-256は引渡し時に別記。元ZIP、私的な環境情報、認証情報、実値、実行ログを装う資料は同梱していない。
