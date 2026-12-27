# 変更内容と引継ぎ　P0303-B01-01

## 作業の境界

Ownerの個別委任に基づき、対象をB-01の調査、独自の技術判断、先行ソース・試験原稿・文書、対象限定のstage、commit、指定ブランチへの通常Push、GitHub読戻しと証跡保存に限定した。以前のローカル限定指示や添付中の一般的な手順を今回の停止条件に転用していない。管理正本の恒久変更、追加票の発行、21hの採用、解除、実行許可は含まない。PM・Ownerの追加事前承認とClaudeの事前審査は今回の先行作業に限る免除。独立審査済みとの記録は作成していない。

- 先行ブランチの作業コピーを維持し、同一GitリポジトリでB-01用の専用worktreeを作成した。旧予約を流用せず、実行者はCodex単独。開始前のローカル状態・リモート参照・他worktree・Gitロックと未完了PRを確認した。リポジトリ外の予約を網羅的に確認できる中央台帳は確認していない。今回限りの排他範囲は [最終予約](git/final-scope.json) の15ファイル。基準移動・競合・取消・読戻し終了で失効。
- `infra/catalog/ownership.json` は設計上の担当表。data、warehouseのRoot・stack・moduleとその試験・READMEはPR-A、artifact一覧はPR-O、PROD試験登録簿はCI-INT、共通文書はGOVの設計担当。後二者の該当パスはmainに同じWriter割当がなく、開始点の先行版にある。Ownerの本件の変更選定・実装委任に基づく専用ブランチ上のソースに限った。正式Writer登録、mainやintegrationでの書込権、採用後の権限を主張しない。
- [初期記録](git/reservation.json) と[試験パス変更](git/scope.json) と最終予約を時系列で保持した。実効の停止条件を閉じたまま扱うため、新規2フィクスチャは `tests/gated/` 配下の案をやめ、作成前に `tests/` 直下へ確定した。AGENTS.md L89–91に合わせ、既存READMEのない2ディレクトリに、既定値・固定条件・出力を記すファイルを追加予約した。既存fixtureや凍結試験は変更していない。
- ClaudeのPreToolUse設定とGitのネイティブhookは別に確認した。Codexの編集ではClaudeのフックが自動実行されたとは扱わず、対象パスとGit操作について登録済みGuardによる分類を個別に取得。予約パスはすべて `none`（拒否・確認要求の出力なし）。許可の根拠はOwnerの指示。Guardの自己試験や書込み再現、git apply、設定変更、保護解除はしていない。PR01を含む24コミットと証跡は保持した。
- Gitサービスの既定Codex識別子をこのcommitのプロセス内で使用し、個人の識別子や永続的なGit設定は変更していない。提出資料と調査用作業ファイルはすべてworktree外。本件に伴う有料実行や追加費用は発生させていない。

## T09で反映した防御

|境界|変更前と変更後|
|---|---|
|ジョブ入力|`data/dags/data_jobs.py`。ファイルと環境変数が揃わない場合に停止。両方ない場合のみ無登録。ファイル種別・サイズ、SHA-256、重複キー・名前・種別、型、dbtとの所有重複、SQL列とチェックサム、Spark契約を照合。候補の読取りを登録と分離し、正しい入力でもHOLD中は自動登録を拒否。暗黙のboto3クライアント生成を削除した。|
|両形式の分離|`data/dags/mwaa_delivery_policy_v2.py` で明示schemaと一方の入力だけを選ぶ。従来のv1コード・呼出し・旧試験を保持。v2は[9件の配置](source/objects9.csv)を完全一致で照合。Code 5、独立したJobConfig、Packageの7件だけが世代別DAG prefix内。Trustとrequirementsは外側。試験とビルド側ツールを配布しない。|
|独立した認可|設定値のハッシュを設定自身から認可しない。独立して固定された入力からquality、migration、sparkの順に生成する。監査・実行・Glue・Spark・dbt Podと4 Writerの兼務を拒否。SQL全文と配列境界、Redshiftの対象workgroup、Glue対象、Sparkの版付きhandoffを照合。|
|Trust|`render_mwaa_startup_v2.py`。独立したTrustと既存のdbt pin、対象E071・ソース、期限を照合して起動用バイト列だけを返す。古い変数を消し、時刻範囲内でのみprivate pin、既存3変数と承認済みジョブハッシュを設定。失敗時も消去。出力スクリプトは発行・実行していない。|
|S3/IAM|配布用の共通2拒否と4主体×3拒否を組み立て、TLS拒否を別に維持。主体、効果、操作、Resource／NotResource、条件と順序、4主体のidentity policy、読取範囲、サイズを照合。現行オブジェクト読取はDAG内の7件、版指定は9件の各VersionIdに限定。外部供給物は4主体の書込集合外。|
|Root・stack・module|PRODの `mwaa_delivery_v2` を既存v1と分離。stack、moduleで `delivery_v2` として同じ審査材料を渡す設計。各層の非null禁止を維持し、実リソース、ロール、許可や既存v1へ結線しない。対象・世代・Airflow・Python・build・各ダイジェストとrelease、plan、ownerの一致を扱い、moduleでキー、版、規則、保護・期限と読戻しを照合する。DEVのRootに変更はない。|
|配布物・運用|`ops/lambdas/artifacts.json` にv2 releaseとstartupの待機項目を追加。実値とハッシュはnull。既存workflow-filesとworkflow-requirementsは維持。`docs/data-services.md` とRoot・module READMEに手順と保留条件を明記。|

## セルフレビューで修正した点

1. 既存のv1から条件を落としてv2へ変換せず、選択器と独立入口を分離した。データ入力を一行ずつ登録する処理も外した。外部の認可済みセットと全行を比較するまでは候補としても扱わない。
2. 版の形式一致だけで通さず、Sparkの別成果物のkey・VersionId・hashと役割を関連付けた。起動用原稿の有効期間を生成時と起動時の双方で扱い、DBT実行用ロールを含めて兼務を拒否した。
3. 14という件数だけでは条件や効果の変更を発見できないため、ポリシー全体を再構成して比較する。旧版を広く読めないよう版指定読取も個別に限定。旧workerが一つでも残る、import未確認、既存の稼働状態に差がある場合は停止を維持する。これらは実行結果を伴わないソースの再読と編集。

## 試験原稿と影響

[ケース一覧](source/test_handoff.csv) にDAG-01〜15に対応するPython 15件と、Rootとmodule各2件のTerraform原稿を収録した。後者は合成入力で既定の無効状態と不完全な入力の拒否を対象にする。ゲートを開けた実環境用プランや、実効ポリシーの証明は含まない。登録簿 `tests/prod-source-tests.json` は257ファイル・1,549件から260ファイル・1,568件。既存ID・登録順・静的専用欄は維持。これは[宣言数](source/test-inventory.json)である。実行件数の代用には使わない。

- 旧85ファイルは [frozen85.csv](source/frozen85.csv) に開始・終了時のmode、blob、SHA-256を記録。`tests/expected-counts.json`、INT-00、外部条件台帳（blocker_contracts 9件）、Writer台帳、Guard、保護設定とCIファイルは無変更。[主な保存対象](source/preserved.csv)と[添付14件](source/bindings14.csv)を参照。
- `scripts/ci/impact_map.json` の既存 `prod-delivery-and-operations`、`prod-source-boundary`、data-warehouse Root・stackの登録を静的に参照。データDAG、配布物定義、登録簿は既存のintegration_contracts対象。影響判定を実行していない。後続審査ではFull対象として扱う必要性を確認し、Impactの実行をFull完了と混同しない。
- **NOT EXECUTED**　Python試験・インポート、Terraform各種操作、構文確認、Lint、検索型スキャン、依存導入、`git diff --check`、ローカルCI、GitHubワークフロー、AWS／EKS／SaaS実操作、切替、Activation、デプロイ。Guard分類、明示されたGit識別値・差分・保護・トリガーの読取り、公開資料の照合、提出ファイルのハッシュ取得だけを行った。実行時の正しさ・安全性・互換性は未確認。

## 残る制約・停止条件・復旧

- 事前の独立した署名者・世代・失効照会、真のLockとその全推移依存、対象AWSビルド、署名、審査原本、データ所有者の許可、SQLの妥当性や実効権限は外部証拠が必要。現在の比較処理は渡されたバイト列と独立ピンの整合を扱う。発行主体の真正性や全パッケージの固定を判定しない。合成fixtureの値に採用権はない。
- `data_jobs.run` には既存オフライン試験用の明示的なクライアント引数が残る。手動で未承認の入力や実クライアントを渡す使い方は許可されない。直接呼出しのできる既存の `data_operations.py` はアクセス制御機構として使えない。特に既存のSparkヘルパーは `--manifest` を渡すが、warehouse側は版固定したファイルの引渡しと `--contract`、`--reviewed-sha256` を求める。今回の審査用契約では座標まで照合した。実際のステージング、引渡し、実行ロールの証明とアダプターは未結線。運用への昇格は不可。
- 旧版との混在、同時書込み、非承認オブジェクト、依存差異、更新中の旧worker、審査や証跡の失効、読戻し欠落では停止。IAMのキー限定だけでは承認済みバイトの保持を保証できない。将来は未同期の世代で作成、書込遮断、外部供給・外部バケット所有者による全件照合を経てから切替を判断する。
- 復旧も全体単位。既存DAGの停止・実行中／待機中処理の排出、外部から固定したschedulerと全worker、9物件、設定、DAG集合、依存、版、期限の再照合が必要。`stopped_fleet` は直接のrollbackを拒否し、一致しても `HOLD` のみを返す。古い世代を戻す場合は現時点の脆弱性、失効、承認有効性を新規審査する。適格な候補がなければ停止を維持。リポジトリ上の撤回は、別決裁に基づく新規の取消commitで扱う。今回の履歴は書き換えない。
- 後続はPMの最終判断、[受領候補](01_B01_Receipt_Candidate.md)の不足解消、追加票・独立審査・21hの扱いと対象別の検証許可。正式な受入、PR、Merge、実行許可は範囲外。未確認のB-01を他の独立作業へ一律に拡大していない。
