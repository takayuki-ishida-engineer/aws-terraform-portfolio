# AWS Terraform Portfolio｜機能別実装設計書

[基準コミット](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/commit/35751afb7f3a4fbc5950687b34f8c6264ab847c4)　`35751afb7f3a4fbc5950687b34f8c6264ab847c4`

Tree　`dc117e266f96e64e415cf61c5df2b85a0c799a9f`

## 読み方

業務上の機能から担当 Root を引き、呼出先、入出力、試験定義の順に確認する。リンク先はすべて上記コミットに固定した。PROD と DEV の共通処理は同じページに記載した。STG 専用 Root はこの版にない。

一覧の件数はソースにある宣言の集計。条件付きの呼出しも含む。null は変数の既定値を示し、作成の可否は validation と count、for_each で決まる。テストへのリンクは試験定義を示す。実行結果、実環境への展開、外部サービスへの接続はここでは判定しない。

## 機能索引

|機能|PROD Root|DEV Root|Stack|担当 Module|
|---|---:|---:|---:|---:|
|[構成選択と環境境界](foundation.md)|1|0|0|3|
|[Terraform State と暗号鍵](state.md)|2|2|0|3|
|[組織・人員アクセスと権限境界](access.md)|2|2|0|9|
|[VPC・名前解決・通信制御](network.md)|2|2|0|11|
|[外部公開・DNS・WAF](edge.md)|1|1|1|5|
|[REST API・認証とプライベート接続](api.md)|1|1|0|3|
|[HTTP API と Lambda](serverless.md)|1|1|1|4|
|[証明書の発行・更新・失効](pki.md)|0|0|0|4|
|[EKS・ノード・アドオンと GitOps](eks.md)|2|2|1|13|
|[EC2 サービスと稼働計画](compute.md)|1|1|0|3|
|[データベースとオブジェクト保存](storage.md)|2|1|0|4|
|[メッセージングとストリーム処理](streams.md)|1|1|1|5|
|[データレイク・DWH・検索とワークフロー](analytics.md)|1|1|1|9|
|[バックアップと隔離復旧](backup.md)|1|1|0|3|
|[監査・脅威検知と対応](security.md)|1|1|1|12|
|[監視・ログと外部通知](monitoring.md)|2|1|1|35|
|[承認付き運用・保守と費用管理](operations.md)|2|1|1|10|
|[Vault とワークロードの秘密情報](vault.md)|1|0|0|1|
|[コンテナレジストリ・成果物と配信](delivery.md)|2|1|0|4|
|[サンプル API のビルドと配備定義](application.md)|0|0|0|0|
|[CI・オフライン検証と証跡](verification.md)|0|0|0|0|
|**合計**|26|20|8|141|

## 変更時に見直す箇所

- インフラを変更した場合は、共通モジュールを参照する他機能とローカル検証の固定 Tree を確認する。
- 公開入口、証明書、認証の変更は、外部公開・API・証明書の各ページを突き合わせる。
- データの生成元や受取先を変更した場合は、ストリーム・分析・保存と復旧の契約を合わせて確認する。

[インターフェース定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/35751afb7f3a4fbc5950687b34f8c6264ab847c4/infra/catalog/interfaces/contracts.json) · [依存関係表](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/35751afb7f3a4fbc5950687b34f8c6264ab847c4/infra/catalog/dependencies.json) · [通信経路表](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/35751afb7f3a4fbc5950687b34f8c6264ab847c4/infra/catalog/network-flows.json)
