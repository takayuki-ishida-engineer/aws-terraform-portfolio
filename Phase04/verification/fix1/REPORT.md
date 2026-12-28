# Phase 04 検証結果（first + fix1）

- 作成: 2026-12-28T17:25:02+00:00
- first（全体）: HEAD `56c279229f909396e5d6ec8851717ed6e4bd586f` / Tree `accc21abf0d46094cd337281ff78c3044b0aa62f` / Base `56c279229f909396e5d6ec8851717ed6e4bd586f` / 開始 2026-12-28T10:08:09+00:00 / 終了 2026-12-28T10:50:33+00:00
- fix1（再検証）: HEAD `3514d0f1eb8bb51f498ec3f0e30fdccd938a78d9` / Tree `dc117e266f96e64e415cf61c5df2b85a0c799a9f` / Base `56c279229f909396e5d6ec8851717ed6e4bd586f` / 開始 2026-12-28T17:19:32+00:00 / 終了 2026-12-28T17:24:54+00:00
- 計画データ SHA-256: `7b28f2d95056e9c125406a74808a4231787c3715c319b54196ce26a74d91620a`
- 件数: 成功 65
- 全項目成功: **はい**
- これはローカルのオフライン結果です。GitHubの必須CI、独立レビュー、Owner承認の代わりにはなりません。

| 検証ID | 内容 | 結果 | 秒 | 試行 | 実行 | 理由 |
|---|---|---|---:|---:|---|---|
| CI-provider_cache | Provider領域と計測器の準備 | 成功 | 0.3 | 1 | first |  |
| CI-storage_after_cleanup | 保存領域の計測（初期） | 成功 | 0.3 | 1 | first |  |
| CI-dev | DEV serverless-api Rootのinit・validate・lock | 成功 | 9.7 | 1 | first |  |
| CI-storage_after_first_init | 最初のinit後のProvider共有計測 | 成功 | 0.1 | 1 | first |  |
| CI-root_integration | DEV serverless-api Rootの結合plan・必須入力・mutation | 成功 | 85.6 | 1 | first |  |
| CI-storage_final | 保存領域の最終計測 | 成功 | 0.2 | 1 | first |  |
| CI-format | Terraform書式 | 成功 | 5.8 | 1 | first |  |
| CI-hygiene | ローカル専用ファイルの非追跡確認 | 成功 | 0.4 | 1 | first |  |
| CI-ci_policy | CI方針・Workflow安全性・秘密情報・実操作ガード・P1 Trust | 成功 | 237.2 | 1 | fix1 |  |
| CI-network | DEV network Root | 成功 | 89.8 | 1 | first |  |
| CI-platform | DEV platform Root（EKS） | 成功 | 219.5 | 1 | first |  |
| CI-eks_platform | EKS module | 成功 | 173.5 | 1 | first |  |
| CI-private_ingress | Private Ingress module | 成功 | 116.5 | 1 | first |  |
| CI-vpc | VPC module | 成功 | 65.1 | 1 | first |  |
| CI-secrets | Secrets Manager module | 成功 | 41.6 | 1 | first |  |
| CI-cloudwatch_logs | CloudWatch Logs module | 成功 | 61.4 | 1 | first |  |
| CI-account_policies | アカウント別IAM policy module | 成功 | 32.4 | 1 | first |  |
| CI-iam | IAM module | 成功 | 52.8 | 1 | first |  |
| CI-reference | 生成IAM policyと公式認可リファレンスの照合 | 成功 | 5.8 | 1 | first |  |
| CI-self_tests | 認可チェッカーの負例 | 成功 | 0.1 | 1 | first |  |
| CI-lambda_workload | Lambda workload moduleと実行policy | 成功 | 140.9 | 1 | first |  |
| CI-toolkit | AWS policy検証ツールのオフライン試験 | 成功 | 11.3 | 1 | first |  |
| CI-artifact_bucket | S3 artifact bucket module | 成功 | 54.2 | 1 | first |  |
| CI-http_api | HTTP API module | 成功 | 114.9 | 1 | first |  |
| CI-r1_r2_guards | R1・R2の所有と移動ガード | 成功 | 0.2 | 1 | first |  |
| CI-kubernetes_runtime | Kubernetes runtimeの描画・schema・TLS・RBAC・mutation | 成功 | 83.7 | 1 | first |  |
| CI-kubernetes_runtime_plan | Kubernetes runtimeの入力・offline plan・receipt・拒否 | 成功 | 593.7 | 1 | first |  |
| CI-kubernetes_runtime_apply | Kubernetes runtimeの参照専用statusと模擬apply | 成功 | 306.6 | 1 | first |  |
| CI-kubernetes_certificates | DEV証明書スクリプト | 成功 | 18.6 | 1 | first |  |
| CI-image_mirror | Private ECR image mirrorスクリプト | 成功 | 48.2 | 1 | first |  |
| CI-cognito | Cognito module | 成功 | 233.4 | 1 | first |  |
| CI-api | DEV api Root | 成功 | 69.4 | 1 | first |  |
| CI-rest_core | REST API moduleと拡張契約 | 成功 | 110.4 | 1 | first |  |
| CI-tfstate | DEV State bucket moduleとRoot | 成功 | 44.3 | 1 | first |  |
| CI-registry | DEV ECR registry moduleとRoot | 成功 | 53.5 | 1 | first |  |
| CI-developer_access | Developer access moduleとRoot | 成功 | 64.9 | 1 | first |  |
| CI-committed_values | DEV確定値・ローカル手順の事前検査・backend例 | 成功 | 229.7 | 1 | fix1 |  |
| CI-storage_after_modules | 22構成のProvider共有 | 成功 | 72.7 | 1 | first |  |
| CI-terraform | Terraform公式導入手順（署名・GPG固定値） | 成功 | 9.0 | 1 | fix1 |  |
| CI-closure | CI閉包と整合記録の照合 | 成功 | 3.7 | 1 | fix1 |  |
| OC-1 | Emulator安全制御の契約試験 | 成功 | 6.7 | 1 | first |  |
| OC-2 | Emulatorリハーサルの契約試験 | 成功 | 4.3 | 1 | first |  |
| OC-3 | 証跡台帳の収集試験 | 成功 | 8.8 | 1 | first |  |
| OC-4 | 証跡台帳の整合 | 成功 | 0.3 | 1 | first |  |
| IC-GATE | 登録簿の履歴・固定値・網羅・件数 | 成功 | 3.1 | 1 | fix1 |  |
| IC-FU | FU登録27件のカタログ・Python・現行入力 | 成功 | 33.3 | 1 | fix1 |  |
| IC-FU-TF | FU登録のTerraform mock | 成功 | 335.3 | 1 | first |  |
| IC-PY | 登録済みPython試験 | 成功 | 64.3 | 1 | fix1 |  |
| IC-TF | 登録済みTerraform mock（第二Scope・ゲート・読取検査を含む） | 成功 | 18.4 | 1 | fix1 |  |
| ADD-TF | CI未実行のTerraform mock（DEV 13 Root・Backup Q2R・INT-00） | 成功 | 15.1 | 1 | fix1 |  |
| ADD-PY-O1 | CI未実行のPython試験 test_trace_egress.py | 成功 | 0.3 | 1 | fix1 |  |
| ADD-PY-S2 | CI未実行のPython試験 test_identity_center_prerequisite.py | 成功 | 0.3 | 1 | fix1 |  |
| ADD-PY-S4 | CI未実行のPython試験 test_control_readback.py | 成功 | 0.2 | 1 | fix1 |  |
| ADD-PY-S6A | CI未実行のPython試験 test_certificate_parameter.py | 成功 | 0.2 | 1 | fix1 |  |
| ADD-PY-S6B | CI未実行のPython試験 test_origin_client_pki.py | 成功 | 0.7 | 1 | fix1 |  |
| ADD-PY-INT00 | CI未実行のPython試験 test_int00_contracts.py | 成功 | 0.5 | 1 | fix1 |  |
| ADD-PROM-1 | Prometheus警報規則（リポジトリの4期待） | 成功 | 0.6 | 1 | first |  |
| ADD-PROM-2 | Prometheus警報規則（収集器停止・復旧の11期待） | 成功 | 0.5 | 1 | first |  |
| ADD-JAVA-1 | sample-apiのDockerfileと同じ順のオフラインbuild | 成功 | 13.6 | 1 | fix1 |  |
| ADD-JAVA-2 | sample-apiの機能試験（Surefire Providerを補った依存） | 成功 | 15.5 | 1 | fix1 |  |
| ADD-STATIC23 | Vendor Provider用fixture 23件の静的検査（実行ではない） | 成功 | 0.7 | 1 | first |  |
| ADD-ENTRY | 公式入口 run.py <root> offline-mock の動作 | 成功 | 18.5 | 1 | fix1 |  |
| LIM-COGNITO | Cognito公開サインイン用ドメインが閉じたままであること | 成功 |  | 1 | fix1 | 根拠 9 ケース |
| LIM-MWAA | MWAA配布が保留条件どおり拒否されること | 成功 |  | 1 | fix1 | 根拠 33 ケース |
| LIM-CATALOG | 引渡しカタログ未完成の間、実入力を有効化しないこと | 成功 |  | 1 | fix1 | 根拠 22 ケース |

## 成功以外の詳細

## このパッケージでは実行しない項目

- G-checkout: CI工程 checkout — GitHub上のcheckout。ローカルは同じcommitの履歴付き複製で代替
- G-trigger: CI工程 trigger — GitHubイベント・PR・HEADの照合
- G-disk_cleanup: CI工程 disk_cleanup — GitHub runner専用の削除処理
- G-integration_contracts: CI工程 integration_contracts — IC-*がID単位で全範囲を実行
- G-summary: CI工程 summary — GitHubの結果表
- G-PR: PRイベントに結び付く経路（差分登録・Impact・P1の保護名簿） — GitHubのPRイベントが必要。最新PR HEADの必須CIで確認する
- G-VENDOR: Vendor Provider用fixture 23件の実行 — 約14種のProviderに承認済みlockがない。供給網の承認後に対象とする（ADD-STATIC23は静的検査のみ）
- G-MWAA: MWAAの実行環境での配布 — 修正済みruntimeと依存制約の確認待ち（PR #145の保留条件）
- G-CATALOG: 引渡しの実入力による成功経路 — 登録カタログが未完成。完成と採用の決定後に正例を作る
- G-DBT: dbt imageの入力照合 — 承認済みwheelがない
- G-IMAGE: sample-api等のimage build — runtime image digestとRDS CAの固定値がREQUIREDの置き場所のまま。Dockerが必要
- G-EMULATOR: AWS Emulatorリハーサル — Ownerの起動だけが認められる。今回は不要（対象機能の契約はOC-1〜4で確認）
- G-AWS: 実AWSでのplan・apply・権限・通信 — 禁止事項。オフライン結果から推定しない
