# Phase 04 R3追加是正 再検証結果（fix3）

- 作成: 2026-12-29T00:30:41+00:00
- fix3（R3追加是正）: HEAD `4e41ceff5fa37c3cc4c2a3e2fde3d0d7c9a80169` / Tree `9d611d5384c6f37a340405a79638b481552b442b` / Base `35751afb7f3a4fbc5950687b34f8c6264ab847c4` / 開始 2026-12-29T00:27:07+00:00 / 終了 2026-12-29T00:30:41+00:00
- 計画・範囲データの識別値: `26bee38379f4db1eb402fd0ac7fdc6eeca47c6d3a74d69c6c03818116c43aa42`
- 今回の対象 7 ID: 成功 4、未実施 3
- 引継ぎ 58 ID: 再実行していない。根拠は証跡Commit `dc158afffa3219bc7d7dc6f843a3427176f5cbb6` の `Phase04/verification/fix2/RESULT.csv`
- 今回の対象がすべて成功: **いいえ**
- Closure更新前に実行する対象がすべて成功: **はい**（Closureを読む検証は更新後に実行する）
- これはローカルのオフライン結果です。GitHubの必須CI、独立レビュー、Owner承認の代わりにはなりません。

## 今回の対象

| 検証ID | 内容 | 結果 | 秒 | 試行 | 実行 | 対象ファイル | 理由 |
|---|---|---|---:|---:|---|---|---|
| CI-ci_policy | CI方針・Workflow安全性・秘密情報・実操作ガード・P1 Trust | 未実施 |  |  |  |  | Closure更新後に実行する |
| CI-committed_values | DEV確定値・ローカル手順の事前検査・backend例 | 成功 | 213.1 | 1 | fix3 |  |  |
| CI-closure | CI閉包と整合記録の照合 | 未実施 |  |  |  |  | Closure更新後に実行する |
| IC-GATE | 登録簿の履歴・固定値・網羅・件数 | 未実施 |  |  |  |  | Closure更新後に実行する |
| IC-PY | 登録済みPython試験 | 成功 | 20.7 | 1 | fix3 | 5（残り70は引継ぎ） | 残り 1 ファイルはClosure更新後に実行する |
| ADD-PY-INT00 | CI未実行のPython試験 test_int00_contracts.py | 成功 | 0.3 | 1 | fix3 |  |  |
| ADD-ENTRY | 公式入口 run.py <root> offline-mock の動作 | 成功 | 15.8 | 1 | fix3 |  |  |

## 成功以外の詳細

## 引き継いだ検証

| 検証ID | 以前の結果 | 実行 | 再実行しない理由 |
|---|---|---|---|
| CI-provider_cache | 成功 | first | 以前の合格を継続。DEVのRoot・Moduleの依存閉包に変更がない |
| CI-storage_after_cleanup | 成功 | first | 以前の合格を継続。DEVのRoot・Moduleの依存閉包に変更がない |
| CI-dev | 成功 | first | 以前の合格を継続。DEVのRoot・Moduleの依存閉包に変更がない |
| CI-storage_after_first_init | 成功 | first | 以前の合格を継続。DEVのRoot・Moduleの依存閉包に変更がない |
| CI-root_integration | 成功 | first | 以前の合格を継続。DEVのRoot・Moduleの依存閉包に変更がない |
| CI-storage_final | 成功 | first | 以前の合格を継続。DEVのRoot・Moduleの依存閉包に変更がない |
| CI-format | 成功 | fix2 | fix2で成功。追加是正の2ファイルを読まない |
| CI-hygiene | 成功 | fix2 | fix2で成功。追加是正の2ファイルを読まない |
| CI-network | 成功 | first | 以前の合格を継続。DEVのRoot・Moduleの依存閉包に変更がない |
| CI-platform | 成功 | first | 以前の合格を継続。DEVのRoot・Moduleの依存閉包に変更がない |
| CI-eks_platform | 成功 | first | 以前の合格を継続。DEVのRoot・Moduleの依存閉包に変更がない |
| CI-private_ingress | 成功 | first | 以前の合格を継続。DEVのRoot・Moduleの依存閉包に変更がない |
| CI-vpc | 成功 | first | 以前の合格を継続。DEVのRoot・Moduleの依存閉包に変更がない |
| CI-secrets | 成功 | first | 以前の合格を継続。DEVのRoot・Moduleの依存閉包に変更がない |
| CI-cloudwatch_logs | 成功 | first | 以前の合格を継続。DEVのRoot・Moduleの依存閉包に変更がない |
| CI-account_policies | 成功 | first | 以前の合格を継続。対象のSource・工程本文・固定資材に変更がない |
| CI-iam | 成功 | first | 以前の合格を継続。対象のSource・工程本文・固定資材に変更がない |
| CI-reference | 成功 | first | 以前の合格を継続。対象のSource・工程本文・固定資材に変更がない |
| CI-self_tests | 成功 | first | 以前の合格を継続。対象のSource・工程本文・固定資材に変更がない |
| CI-lambda_workload | 成功 | first | 以前の合格を継続。対象のSource・工程本文・固定資材に変更がない |
| CI-toolkit | 成功 | first | 以前の合格を継続。対象のSource・工程本文・固定資材に変更がない |
| CI-artifact_bucket | 成功 | first | 以前の合格を継続。DEVのRoot・Moduleの依存閉包に変更がない |
| CI-http_api | 成功 | first | 以前の合格を継続。DEVのRoot・Moduleの依存閉包に変更がない |
| CI-r1_r2_guards | 成功 | first | 以前の合格を継続。対象のSource・工程本文・固定資材に変更がない |
| CI-kubernetes_runtime | 成功 | first | 以前の合格を継続。固定ロックと自前の試験入力だけを読み、変更した30ファイルを読まない |
| CI-kubernetes_runtime_plan | 成功 | first | 以前の合格を継続。固定ロックと自前の試験入力だけを読み、変更した30ファイルを読まない |
| CI-kubernetes_runtime_apply | 成功 | first | 以前の合格を継続。固定ロックと自前の試験入力だけを読み、変更した30ファイルを読まない |
| CI-kubernetes_certificates | 成功 | first | 以前の合格を継続。固定ロックと自前の試験入力だけを読み、変更した30ファイルを読まない |
| CI-image_mirror | 成功 | first | 以前の合格を継続。固定ロックと自前の試験入力だけを読み、変更した30ファイルを読まない |
| CI-cognito | 成功 | first | 以前の合格を継続。DEVのRoot・Moduleの依存閉包に変更がない |
| CI-api | 成功 | first | 以前の合格を継続。DEVのRoot・Moduleの依存閉包に変更がない |
| CI-rest_core | 成功 | first | 以前の合格を継続。DEVのRoot・Moduleの依存閉包に変更がない |
| CI-tfstate | 成功 | first | 以前の合格を継続。DEVのRoot・Moduleの依存閉包に変更がない |
| CI-registry | 成功 | first | 以前の合格を継続。DEVのRoot・Moduleの依存閉包に変更がない |
| CI-developer_access | 成功 | first | 以前の合格を継続。DEVのRoot・Moduleの依存閉包に変更がない |
| CI-storage_after_modules | 成功 | first | 以前の合格を継続。DEVのRoot・Moduleの依存閉包に変更がない |
| CI-terraform | 成功 | fix1 | 以前の合格を継続。対象のSource・工程本文・固定資材に変更がない |
| OC-1 | 成功 | first | 以前の合格を継続。Emulator契約と証跡台帳に変更がない |
| OC-2 | 成功 | first | 以前の合格を継続。Emulator契約と証跡台帳に変更がない |
| OC-3 | 成功 | first | 以前の合格を継続。Emulator契約と証跡台帳に変更がない |
| OC-4 | 成功 | first | 以前の合格を継続。Emulator契約と証跡台帳に変更がない |
| IC-FU | 成功 | fix1 | 以前の合格を継続。FU登録と読取り対象に変更がない |
| IC-FU-TF | 成功 | first | 以前の合格を継続。FU登録と読取り対象に変更がない |
| IC-TF | 成功 | fix2 | fix2で成功。追加是正の2ファイルを読まない |
| ADD-TF | 成功 | fix1 | 以前の合格を継続。15ファイルの依存閉包に変更がない |
| ADD-PY-O1 | 成功 | fix1 | 以前の合格を継続。読取り対象に変更がない |
| ADD-PY-S2 | 成功 | fix1 | 以前の合格を継続。読取り対象に変更がない |
| ADD-PY-S4 | 成功 | fix1 | 以前の合格を継続。読取り対象に変更がない |
| ADD-PY-S6A | 成功 | fix1 | 以前の合格を継続。読取り対象に変更がない |
| ADD-PY-S6B | 成功 | fix1 | 以前の合格を継続。読取り対象に変更がない |
| ADD-PROM-1 | 成功 | first | 以前の合格を継続。読取り対象に変更がない |
| ADD-PROM-2 | 成功 | first | 以前の合格を継続。読取り対象に変更がない |
| ADD-JAVA-1 | 成功 | fix1 | 以前の合格を継続。読取り対象に変更がない |
| ADD-JAVA-2 | 成功 | fix1 | 以前の合格を継続。読取り対象に変更がない |
| ADD-STATIC23 | 成功 | first | 以前の合格を継続。読取り対象に変更がない |
| LIM-COGNITO | 成功 | fix2 | fix2で成功。追加是正の2ファイルを読まない |
| LIM-MWAA | 成功 | fix1 | 以前の合格を継続。根拠の試験と読取り対象に変更がない |
| LIM-CATALOG | 成功 | fix2 | fix2で成功。追加是正の2ファイルを読まない |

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
