# Phase 04 R3 再検証結果（fix2）

- 作成: 2026-12-28T23:51:27+00:00
- fix2（R3）: HEAD `07b715ce75a464a651bd4e4dc990446152ae6fa5` / Tree `e9759b0acf6bb0454aec9aae5364126c4827f375` / Base `35751afb7f3a4fbc5950687b34f8c6264ab847c4` / 開始 2026-12-28T23:42:54+00:00 / 終了 2026-12-28T23:51:27+00:00
- 計画・範囲データの識別値: `03fde6c6037d7784d3cc2c93ff4acf7d85dc9e2ca67efbc2d45bdceeee3718a7`
- 今回の対象 12 ID: 成功 10、失敗 2
- 引継ぎ 53 ID: 再実行していない。根拠は証跡Commit `e7cd62507e820faedcfc6ab6c0ec07e9bfd905f7` の `Phase04/verification/fix1/RESULT.csv`
- 今回の対象がすべて成功: **いいえ**
- これはローカルのオフライン結果です。GitHubの必須CI、独立レビュー、Owner承認の代わりにはなりません。

## 今回の対象

| 検証ID | 内容 | 結果 | 秒 | 試行 | 実行 | 対象ファイル | 理由 |
|---|---|---|---:|---:|---|---|---|
| CI-format | Terraform書式 | 成功 | 4.3 | 1 | fix2 |  |  |
| CI-hygiene | ローカル専用ファイルの非追跡確認 | 成功 | 0.2 | 1 | fix2 |  |  |
| CI-ci_policy | CI方針・Workflow安全性・秘密情報・実操作ガード・P1 Trust | 成功 | 247.5 | 1 | fix2 |  |  |
| CI-committed_values | DEV確定値・ローカル手順の事前検査・backend例 | 成功 | 247.3 | 1 | fix2 |  |  |
| CI-closure | CI閉包と整合記録の照合 | 失敗 | 1.2 | 1 | fix2 |  | exit 1 in CI-closure（既知） |
| IC-GATE | 登録簿の履歴・固定値・網羅・件数 | 成功 | 2.8 | 1 | fix2 |  |  |
| IC-PY | 登録済みPython試験 | 失敗 | 31.0 | 1 | fix2 | 27（残り48は引継ぎ） | exit 1 in IC-PY |
| IC-TF | 登録済みTerraform mock（第二Scope・ゲート・読取検査を含む） | 成功 | 232.1 | 1 | fix2 | 32（残り172は引継ぎ） |  |
| ADD-PY-INT00 | CI未実行のPython試験 test_int00_contracts.py | 成功 | 0.6 | 1 | fix2 |  |  |
| ADD-ENTRY | 公式入口 run.py <root> offline-mock の動作 | 成功 | 24.3 | 1 | fix2 |  |  |
| LIM-COGNITO | Cognito公開サインイン用ドメインが閉じたままであること | 成功 |  | 1 | fix2 |  | 根拠 9 ケース |
| LIM-CATALOG | 引渡しカタログ未完成の間、実入力を有効化しないこと | 成功 |  | 1 | fix2 |  | 根拠 22 ケース |

## 成功以外の詳細

### CI-closure（失敗）

- 期待: 終了コード0とCI_CLOSURE_DIFFの出力。GPG固定値の照合を含む
- 実際: exit 1 in CI-closure
- ログ: `logs/CI-closure.attempt1.log`
- 既知: 整合記録がまだR3のrun.pyを登録していない。Closure更新後に成功する見込み

```text
##### CI-closure 2026-12-28T23:47:16+00:00
CI closure refused: closure_source_pin:scripts/local-workflow/run.py
```

- 原因: 既知のため調査しない

### IC-PY（失敗）

- 期待: 全ケース成功、スキップ0、件数一致
- 実際: exit 1 in IC-PY
- ログ: `logs/IC-PY.attempt1.log`
- 失敗ケース: `IC-PY::cicd/contracts/test_reuse.py::ReuseTests.test_committed_source_agrees（prod-python: fail）`
- 失敗ケース: `IC-PY::scripts/ci/test_dependency_proposal.py::RealTreeTest.test_the_closure_rules_reproduce_the_committed_contract（prod-python: fail）`

```text

LOCAL_CASE=["RunTest.test_only_an_approved_recovery_goes_back", "pass"]

LOCAL_CASE=["RunTest.test_the_committed_switch_stops_before_anything_is_read", "start"]

LOCAL_CASE=["RunTest.test_the_committed_switch_stops_before_anything_is_read", "pass"]

LOCAL_CASE=["RunTest.test_the_same_run_gives_the_same_set", "start"]

LOCAL_CASE=["RunTest.test_the_same_run_gives_the_same_set", "pass"]

LOCAL_CASE=["RunTest.test_the_tool_has_no_way_out_of_the_process", "start"]

LOCAL_CASE=["RunTest.test_the_tool_has_no_way_out_of_the_process", "pass"]

LOCAL_CASE=["RunTest.test_what_is_no_candidate_prepares_nothing", "start"]

LOCAL_CASE=["RunTest.test_what_is_no_candidate_prepares_nothing", "pass"]
test_the_closure_rules_reproduce_the_committed_contract (registered_fu_ci.RealTreeTest.test_the_closure_rules_reproduce_the_committed_contract) ... FAIL
test_a_changed_base_stops (registered_fu_ci.RunTest.test_a_changed_base_stops) ... ok
test_a_sentence_that_a_person_has_read_does_not_stop (registered_fu_ci.RunTest.test_a_sentence_that_a_person_has_read_does_not_stop) ... ok
test_an_answer_that_was_not_read_holds_only_its_dependency (registered_fu_ci.RunTest.test_an_answer_that_was_not_read_holds_only_its_dependency) ... ok
test_an_earlier_decision_is_not_used_again (registered_fu_ci.RunTest.test_an_earlier_decision_is_not_used_again) ... ok
test_an_excluded_dependency_is_not_proposed (registered_fu_ci.RunTest.test_an_excluded_dependency_is_not_proposed) ... ok
test_an_incomplete_set_is_not_prepared (registered_fu_ci.RunTest.test_an_incomplete_set_is_not_prepared) ... ok
test_an_open_failed_or_unclear_proposal_stops (registered_fu_ci.RunTest.test_an_open_failed_or_unclear_proposal_stops) ... ok
test_one_complete_set (registered_fu_ci.RunTest.test_one_complete_set) ... ok
test_only_a_complete_and_fresh_history_is_an_answer (registered_fu_ci.RunTest.test_only_a_complete_and_fresh_history_is_an_answer)
An empty list from a read that failed or ended early must never look like "no earlier attempt". ... ok
test_only_an_approved_recovery_goes_back (registered_fu_ci.RunTest.test_only_an_approved_recovery_goes_back) ... ok
test_the_committed_switch_stops_before_anything_is_read (registered_fu_ci.RunTest.test_the_committed_switch_stops_before_anything_is_read) ... ok
test_the_same_run_gives_the_same_set (registered_fu_ci.RunTest.test_the_same_run_gives_the_same_set) ... ok
test_the_tool_has_no_way_out_of_the_process (registered_fu_ci.RunTest.test_the_tool_has_no_way_out_of_the_process) ... ok
test_what_is_no_candidate_prepares_nothing (registered_fu_ci.RunTest.test_what_is_no_candidate_prepares_nothing) ... ok

======================================================================
FAIL: test_the_closure_rules_reproduce_the_committed_contract (registered_fu_ci.RealTreeTest.test_the_closure_rules_reproduce_the_committed_contract)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "<WORK>/runs/fix2/w/U-ic-py/ws/scripts/ci/test_dependency_proposal.py", line 259, in test_the_closure_rules_reproduce_the_committed_contract
    self.assertEqual(found, {key: value for key, value in old.items() if key not in ("decision", "security_record")})
AssertionError: {'bas[14419 chars]y': 'ca0342fd60f5d33d4f8ded84e33810810432e1c8'[114166 chars]e.'}} != {'bas[14419 chars]y': 'a3038e7d07f42507c686d46a7df627c63cb2417a'[114166 chars]e.'}}
Diff is 217277 characters long. Set self.maxDiff to None to see it.

----------------------------------------------------------------------
Ran 15 tests in 0.510s

FAILED (failures=1)
Integration contracts failed closed: fu_test_outcome

Traceback (most recent call last):
  File "<PACKAGE>/adapters/ic.py", line 327, in <module>
    {"gate": gate, "fu": fu, "_fu": fu_child, "fu-tf": fu_tf, "py": py, "_py": py_child, "tf": tf,
  File "<PACKAGE>/adapters/ic.py", line 243, in py_child
    prod.run_python(ROOT, path, rows_of("register")[path], observe=recorder())
  File "<WORK>/runs/fix2/w/U-ic-py/ws/scripts/ci/prod_source_tests.py", line 417, in run_python
    raise CatalogError("prod_python_outcome:" + path)
integration_catalog.CatalogError: prod_python_outcome:scripts/ci/test_dependency_proposal.py

2 unit(s) failed
```

- 原因: 問題報告書 `PROBLEMS.md` に記入する（この自動生成ファイルは編集しない）

## 引き継いだ検証

| 検証ID | 以前の結果 | 実行 | 再実行しない理由 |
|---|---|---|---|
| CI-provider_cache | 成功 | first | DEVのRoot・Moduleの依存閉包に変更がない |
| CI-storage_after_cleanup | 成功 | first | DEVのRoot・Moduleの依存閉包に変更がない |
| CI-dev | 成功 | first | DEVのRoot・Moduleの依存閉包に変更がない |
| CI-storage_after_first_init | 成功 | first | DEVのRoot・Moduleの依存閉包に変更がない |
| CI-root_integration | 成功 | first | DEVのRoot・Moduleの依存閉包に変更がない |
| CI-storage_final | 成功 | first | DEVのRoot・Moduleの依存閉包に変更がない |
| CI-network | 成功 | first | DEVのRoot・Moduleの依存閉包に変更がない |
| CI-platform | 成功 | first | DEVのRoot・Moduleの依存閉包に変更がない |
| CI-eks_platform | 成功 | first | DEVのRoot・Moduleの依存閉包に変更がない |
| CI-private_ingress | 成功 | first | DEVのRoot・Moduleの依存閉包に変更がない |
| CI-vpc | 成功 | first | DEVのRoot・Moduleの依存閉包に変更がない |
| CI-secrets | 成功 | first | DEVのRoot・Moduleの依存閉包に変更がない |
| CI-cloudwatch_logs | 成功 | first | DEVのRoot・Moduleの依存閉包に変更がない |
| CI-account_policies | 成功 | first | 対象のSource・工程本文・固定資材に変更がない |
| CI-iam | 成功 | first | 対象のSource・工程本文・固定資材に変更がない |
| CI-reference | 成功 | first | 対象のSource・工程本文・固定資材に変更がない |
| CI-self_tests | 成功 | first | 対象のSource・工程本文・固定資材に変更がない |
| CI-lambda_workload | 成功 | first | 対象のSource・工程本文・固定資材に変更がない |
| CI-toolkit | 成功 | first | 対象のSource・工程本文・固定資材に変更がない |
| CI-artifact_bucket | 成功 | first | DEVのRoot・Moduleの依存閉包に変更がない |
| CI-http_api | 成功 | first | DEVのRoot・Moduleの依存閉包に変更がない |
| CI-r1_r2_guards | 成功 | first | 対象のSource・工程本文・固定資材に変更がない |
| CI-kubernetes_runtime | 成功 | first | 固定ロックと自前の試験入力だけを読み、変更した30ファイルを読まない |
| CI-kubernetes_runtime_plan | 成功 | first | 固定ロックと自前の試験入力だけを読み、変更した30ファイルを読まない |
| CI-kubernetes_runtime_apply | 成功 | first | 固定ロックと自前の試験入力だけを読み、変更した30ファイルを読まない |
| CI-kubernetes_certificates | 成功 | first | 固定ロックと自前の試験入力だけを読み、変更した30ファイルを読まない |
| CI-image_mirror | 成功 | first | 固定ロックと自前の試験入力だけを読み、変更した30ファイルを読まない |
| CI-cognito | 成功 | first | DEVのRoot・Moduleの依存閉包に変更がない |
| CI-api | 成功 | first | DEVのRoot・Moduleの依存閉包に変更がない |
| CI-rest_core | 成功 | first | DEVのRoot・Moduleの依存閉包に変更がない |
| CI-tfstate | 成功 | first | DEVのRoot・Moduleの依存閉包に変更がない |
| CI-registry | 成功 | first | DEVのRoot・Moduleの依存閉包に変更がない |
| CI-developer_access | 成功 | first | DEVのRoot・Moduleの依存閉包に変更がない |
| CI-storage_after_modules | 成功 | first | DEVのRoot・Moduleの依存閉包に変更がない |
| CI-terraform | 成功 | fix1 | 対象のSource・工程本文・固定資材に変更がない |
| OC-1 | 成功 | first | Emulator契約と証跡台帳に変更がない |
| OC-2 | 成功 | first | Emulator契約と証跡台帳に変更がない |
| OC-3 | 成功 | first | Emulator契約と証跡台帳に変更がない |
| OC-4 | 成功 | first | Emulator契約と証跡台帳に変更がない |
| IC-FU | 成功 | fix1 | FU登録と読取り対象に変更がない |
| IC-FU-TF | 成功 | first | FU登録と読取り対象に変更がない |
| ADD-TF | 成功 | fix1 | 15ファイルの依存閉包に変更がない |
| ADD-PY-O1 | 成功 | fix1 | 読取り対象に変更がない |
| ADD-PY-S2 | 成功 | fix1 | 読取り対象に変更がない |
| ADD-PY-S4 | 成功 | fix1 | 読取り対象に変更がない |
| ADD-PY-S6A | 成功 | fix1 | 読取り対象に変更がない |
| ADD-PY-S6B | 成功 | fix1 | 読取り対象に変更がない |
| ADD-PROM-1 | 成功 | first | 読取り対象に変更がない |
| ADD-PROM-2 | 成功 | first | 読取り対象に変更がない |
| ADD-JAVA-1 | 成功 | fix1 | 読取り対象に変更がない |
| ADD-JAVA-2 | 成功 | fix1 | 読取り対象に変更がない |
| ADD-STATIC23 | 成功 | first | 読取り対象に変更がない |
| LIM-MWAA | 成功 | fix1 | 根拠の試験と読取り対象に変更がない |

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
