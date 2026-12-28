# サンプル API のビルドと配備定義

[機能索引](README.md) · [main 35751afb](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/35751afb7f3a4fbc5950687b34f8c6264ab847c4)

## 設計と制約

Maven で試験時に必要な Surefire Provider と JUnit Launcher を先に取得し、オフライン検証で jar を作る。実行用イメージの固定と Kubernetes への配備は後続の別工程。jar の作成成功だけでコンテナの完成は判定できない。

## 関連する実装と仕様

- [apps/sample-api/pom.xml](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/35751afb7f3a4fbc5950687b34f8c6264ab847c4/apps/sample-api/pom.xml)
- [apps/sample-api/Dockerfile](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/35751afb7f3a4fbc5950687b34f8c6264ab847c4/apps/sample-api/Dockerfile)
- [apps/sample-api/src](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/35751afb7f3a4fbc5950687b34f8c6264ab847c4/apps/sample-api/src)
- [kubernetes/apps/sample-api](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/35751afb7f3a4fbc5950687b34f8c6264ab847c4/kubernetes/apps/sample-api)

## HTTP とデータベース

|パス|応答|
|---|---|
|`/healthz/live`|プロセスの生存を 200 で返す。|
|`/healthz/ready`|受付可能な場合は 200、準備できていない場合は 503 を返す。|
|`/metrics`|収集用にメトリクスをテキストで返す。|
|`/`|サービス名と DB 認証方式を返す。|

DB 設定は任意。指定時は IAM または Vault の動的認証を選択する。Kubernetes 側では Service、Deployment、HPA、PDB、NetworkPolicy とメッシュ設定を組み合わせる。イメージの完成には実行イメージの digest と RDS CA のチェックサムの確定が必要。

[App.java](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/35751afb7f3a4fbc5950687b34f8c6264ab847c4/apps/sample-api/src/main/java/portfolio/sampleapi/App.java) · [Config.java](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/35751afb7f3a4fbc5950687b34f8c6264ab847c4/apps/sample-api/src/main/java/portfolio/sampleapi/Config.java) · [Database.java](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/35751afb7f3a4fbc5950687b34f8c6264ab847c4/apps/sample-api/src/main/java/portfolio/sampleapi/Database.java) · [Metrics.java](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/35751afb7f3a4fbc5950687b34f8c6264ab847c4/apps/sample-api/src/main/java/portfolio/sampleapi/Metrics.java) · [SampleApiTest.java](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/35751afb7f3a4fbc5950687b34f8c6264ab847c4/apps/sample-api/src/test/java/portfolio/sampleapi/SampleApiTest.java)
