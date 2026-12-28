# Phase 04 検証結果（first）

- 作成: 2026-12-28T10:50:33+00:00
- first（全体）: HEAD `56c279229f909396e5d6ec8851717ed6e4bd586f` / Tree `accc21abf0d46094cd337281ff78c3044b0aa62f` / Base `56c279229f909396e5d6ec8851717ed6e4bd586f` / 開始 2026-12-28T10:08:09+00:00 / 終了 2026-12-28T10:50:33+00:00
- 計画データ SHA-256: `d84da362dad6262978bd8817560839b651b83e01fccbed84bddac4adf0803916`
- 件数: 失敗 10、実行不能 3、成功 52
- 全項目成功: **いいえ**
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
| CI-ci_policy | CI方針・Workflow安全性・秘密情報・実操作ガード・P1 Trust | 失敗 | 94.1 | 1 | first | exit 1 in ci_policy |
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
| CI-committed_values | DEV確定値・ローカル手順の事前検査・backend例 | 成功 | 318.3 | 1 | first |  |
| CI-storage_after_modules | 22構成のProvider共有 | 成功 | 72.7 | 1 | first |  |
| CI-terraform | Terraform公式導入手順（署名・GPG固定値） | 失敗 | 0.6 | 1 | first | exit 1 in terraform |
| CI-closure | CI閉包と整合記録の照合 | 実行不能 | 0.8 | 1 | first | machine condition: CI closure refused: unqualified_executable:/usr/bin/gpg |
| OC-1 | Emulator安全制御の契約試験 | 成功 | 6.7 | 1 | first |  |
| OC-2 | Emulatorリハーサルの契約試験 | 成功 | 4.3 | 1 | first |  |
| OC-3 | 証跡台帳の収集試験 | 成功 | 8.8 | 1 | first |  |
| OC-4 | 証跡台帳の整合 | 成功 | 0.3 | 1 | first |  |
| IC-GATE | 登録簿の履歴・固定値・網羅・件数 | 成功 | 3.3 | 1 | first |  |
| IC-FU | FU登録27件のカタログ・Python・現行入力 | 成功 | 36.1 | 1 | first |  |
| IC-FU-TF | FU登録のTerraform mock | 成功 | 335.3 | 1 | first |  |
| IC-PY | 登録済みPython試験 | 失敗 | 63.6 | 1 | first | exit 1 in IC-PY |
| IC-TF | 登録済みTerraform mock（第二Scope・ゲート・読取検査を含む） | 成功 | 835.5 | 1 | first |  |
| ADD-TF | CI未実行のTerraform mock（DEV 13 Root・Backup Q2R・INT-00） | 失敗 | 73.3 | 1 | first | exit 1 in ADD-TF |
| ADD-PY-O1 | CI未実行のPython試験 test_trace_egress.py | 失敗 | 0.2 | 1 | first | exit 1 in ADD-PY-O1 |
| ADD-PY-S2 | CI未実行のPython試験 test_identity_center_prerequisite.py | 失敗 | 0.2 | 1 | first | exit 1 in ADD-PY-S2 |
| ADD-PY-S4 | CI未実行のPython試験 test_control_readback.py | 失敗 | 0.5 | 1 | first | exit 1 in ADD-PY-S4 |
| ADD-PY-S6A | CI未実行のPython試験 test_certificate_parameter.py | 失敗 | 0.2 | 1 | first | exit 1 in ADD-PY-S6A |
| ADD-PY-S6B | CI未実行のPython試験 test_origin_client_pki.py | 失敗 | 0.2 | 1 | first | exit 1 in ADD-PY-S6B |
| ADD-PY-INT00 | CI未実行のPython試験 test_int00_contracts.py | 成功 | 0.6 | 1 | first |  |
| ADD-PROM-1 | Prometheus警報規則（リポジトリの4期待） | 成功 | 0.6 | 1 | first |  |
| ADD-PROM-2 | Prometheus警報規則（収集器停止・復旧の11期待） | 成功 | 0.5 | 1 | first |  |
| ADD-JAVA-1 | sample-apiのDockerfileと同じ順のオフラインbuild | 実行不能 |  |  | first | supply:maven: RuntimeError: JDK 21 or later is missing (setup.sh installs it) |
| ADD-JAVA-2 | sample-apiの機能試験（Surefire Providerを補った依存） | 実行不能 |  |  | first | supply:maven: RuntimeError: JDK 21 or later is missing (setup.sh installs it) |
| ADD-STATIC23 | Vendor Provider用fixture 23件の静的検査（実行ではない） | 成功 | 0.7 | 1 | first |  |
| ADD-ENTRY | 公式入口 run.py <root> offline-mock の動作 | 失敗 | 0.2 | 1 | first | exit 2 in ADD-ENTRY |
| LIM-COGNITO | Cognito公開サインイン用ドメインが閉じたままであること | 成功 |  | 1 | first | 根拠 9 ケース |
| LIM-MWAA | MWAA配布が保留条件どおり拒否されること | 成功 |  | 1 | first | 根拠 33 ケース |
| LIM-CATALOG | 引渡しカタログ未完成の間、実入力を有効化しないこと | 成功 |  | 1 | first | 根拠 22 ケース |

## 成功以外の詳細

### CI-ci_policy（失敗）

- 期待: CI工程の本文が終了コード0（件数・mutation検出は本文が照合）
- 実際: exit 1 in ci_policy
- ログ: `logs/CI-ci_policy.attempt1.log`

```text
    self.fragments = integration_catalog.base_fragments(None, self.head, self.mapping, counts)
                     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/tmp/p04/runs/first/w/U-ci_policy/ws/scripts/ci/integration_catalog.py", line 683, in base_fragments
    require(not documents, "unregistered_fragment_before_trusted_catalog")
  File "/tmp/p04/runs/first/w/U-ci_policy/ws/scripts/ci/integration_catalog.py", line 16, in require
    raise CatalogError(message)
integration_catalog.CatalogError: unregistered_fragment_before_trusted_catalog

The above exception was the direct cause of the following exception:

Traceback (most recent call last):
  File "/tmp/p04/runs/first/w/U-ci_policy/ws/scripts/ci/test_ci.py", line 2390, in test_unmapped_and_oversized_changes_fail_closed
    probe_coverage(impact)
  File "/tmp/p04/runs/first/w/U-ci_policy/ws/scripts/ci/test_ci.py", line 1585, in probe_coverage
    rows = impact.repository_analysis().fragments["registrations"] if all_paths() & tree().fileset else None
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/tmp/p04/runs/first/w/U-ci_policy/ws/scripts/ci/impact.py", line 1196, in repository_analysis
    return Analysis(Tree())
           ^^^^^^^^^^^^^^^^
  File "/tmp/p04/runs/first/w/U-ci_policy/ws/scripts/ci/impact.py", line 514, in __init__
    self.check_map()
  File "/tmp/p04/runs/first/w/U-ci_policy/ws/scripts/ci/impact.py", line 578, in check_map
    raise ImpactError("expected_counts_invalid:" + str(error)) from error
impact.ImpactError: expected_counts_invalid:unregistered_fragment_before_trusted_catalog

======================================================================
ERROR: test_each_guard_mutation_is_detected (test_ci.MutationTests.test_each_guard_mutation_is_detected)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "/tmp/p04/runs/first/w/U-ci_policy/ws/scripts/ci/impact.py", line 576, in check_map
    self.fragments = integration_catalog.base_fragments(None, self.head, self.mapping, counts)
                     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/tmp/p04/runs/first/w/U-ci_policy/ws/scripts/ci/integration_catalog.py", line 683, in base_fragments
    require(not documents, "unregistered_fragment_before_trusted_catalog")
  File "/tmp/p04/runs/first/w/U-ci_policy/ws/scripts/ci/integration_catalog.py", line 16, in require
    raise CatalogError(message)
integration_catalog.CatalogError: unregistered_fragment_before_trusted_catalog

The above exception was the direct cause of the following exception:

Traceback (most recent call last):
  File "/tmp/p04/runs/first/w/U-ci_policy/ws/scripts/ci/test_ci.py", line 2657, in test_each_guard_mutation_is_detected
    probe(module)
  File "/tmp/p04/runs/first/w/U-ci_policy/ws/scripts/ci/test_ci.py", line 1585, in probe_coverage
    rows = impact.repository_analysis().fragments["registrations"] if all_paths() & tree().fileset else None
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/tmp/p04/runs/first/w/U-ci_policy/ws/scripts/ci/impact.py", line 1196, in repository_analysis
    return Analysis(Tree())
           ^^^^^^^^^^^^^^^^
  File "/tmp/p04/runs/first/w/U-ci_policy/ws/scripts/ci/impact.py", line 514, in __init__
    self.check_map()
  File "/tmp/p04/runs/first/w/U-ci_policy/ws/scripts/ci/impact.py", line 578, in check_map
    raise ImpactError("expected_counts_invalid:" + str(error)) from error
impact.ImpactError: expected_counts_invalid:unregistered_fragment_before_trusted_catalog

----------------------------------------------------------------------
Ran 75 tests in 93.401s

FAILED (errors=3)
CI policy tooling tests failed, skipped or changed the reviewed counts.
```

- 原因: 問題報告書 `PROBLEMS.md` に記入する（この自動生成ファイルは編集しない）

### CI-terraform（失敗）

- 期待: CI工程の本文が終了コード0。GPG実体がCIの固定値と違う環境では実行不能
- 実際: exit 1 in terraform
- ログ: `logs/CI-terraform.attempt1.log`

```text
##### terraform 2026-12-28T10:43:10+00:00
Terraform provenance refused: unqualified_platform
```

- 原因: 問題報告書 `PROBLEMS.md` に記入する（この自動生成ファイルは編集しない）

### CI-closure（実行不能）

- 期待: 終了コード0とCI_CLOSURE_DIFFの出力。GPG等の実体が固定値と違う環境では実行不能
- 実際: machine condition: CI closure refused: unqualified_executable:/usr/bin/gpg
- ログ: `logs/CI-closure.attempt1.log`

```text
##### CI-closure 2026-12-28T10:43:10+00:00
CI closure refused: unqualified_executable:/usr/bin/gpg
```

- 原因: 問題報告書 `PROBLEMS.md` に記入する（この自動生成ファイルは編集しない）

### IC-PY（失敗）

- 期待: 全ケース成功、スキップ0、件数一致
- 実際: exit 1 in IC-PY
- ログ: `logs/IC-PY.attempt1.log`
- 失敗ケース: `IC-PY::ops/canaries/test_canary.py::CanaryTests.test_failure_text_holds_no_answer_and_no_address（prod-python: fail）`
- 失敗ケース: `IC-PY::ops/canaries/test_canary.py::CanaryTests.test_healthy_endpoint_without_headers_or_body_in_the_report（prod-python: fail）`
- 失敗ケース: `IC-PY::ops/canaries/test_canary.py::CanaryTests.test_older_runtime_name_still_works（prod-python: fail）`
- 失敗ケース: `IC-PY::ops/canaries/test_canary.py::CanaryTests.test_unsafe_addresses_are_refused_before_any_request（prod-python: fail）`

```text
TypeError: expected str, bytes or os.PathLike object, not NoneType

======================================================================
ERROR: test_unsafe_addresses_are_refused_before_any_request (registered_fu_canaries.CanaryTests.test_unsafe_addresses_are_refused_before_any_request) (endpoint='https://api.example.invalid:8443/')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "/tmp/p04/runs/first/w/U-ic-py/ws/ops/canaries/test_canary.py", line 62, in test_unsafe_addresses_are_refused_before_any_request
    result = run(endpoint=endpoint)
             ^^^^^^^^^^^^^^^^^^^^^^
  File "/tmp/p04/runs/first/w/U-ic-py/ws/ops/canaries/test_canary.py", line 37, in run
    done = subprocess.run([shutil.which("node"), "-e", DRIVER, json.dumps(values), str(HERE / "canary.js")], capture_output=True, text=True, timeout=30, check=True)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<PYTHON_RUNTIME>/lib/python3.12/subprocess.py", line 548, in run
    with Popen(*popenargs, **kwargs) as process:
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<PYTHON_RUNTIME>/lib/python3.12/subprocess.py", line 1026, in __init__
    self._execute_child(args, executable, preexec_fn, close_fds,
  File "<PYTHON_RUNTIME>/lib/python3.12/subprocess.py", line 1826, in _execute_child
    and os.path.dirname(executable)
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<frozen posixpath>", line 181, in dirname
TypeError: expected str, bytes or os.PathLike object, not NoneType

======================================================================
ERROR: test_unsafe_addresses_are_refused_before_any_request (registered_fu_canaries.CanaryTests.test_unsafe_addresses_are_refused_before_any_request) (endpoint='')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "/tmp/p04/runs/first/w/U-ic-py/ws/ops/canaries/test_canary.py", line 62, in test_unsafe_addresses_are_refused_before_any_request
    result = run(endpoint=endpoint)
             ^^^^^^^^^^^^^^^^^^^^^^
  File "/tmp/p04/runs/first/w/U-ic-py/ws/ops/canaries/test_canary.py", line 37, in run
    done = subprocess.run([shutil.which("node"), "-e", DRIVER, json.dumps(values), str(HERE / "canary.js")], capture_output=True, text=True, timeout=30, check=True)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<PYTHON_RUNTIME>/lib/python3.12/subprocess.py", line 548, in run
    with Popen(*popenargs, **kwargs) as process:
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<PYTHON_RUNTIME>/lib/python3.12/subprocess.py", line 1026, in __init__
    self._execute_child(args, executable, preexec_fn, close_fds,
  File "<PYTHON_RUNTIME>/lib/python3.12/subprocess.py", line 1826, in _execute_child
    and os.path.dirname(executable)
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<frozen posixpath>", line 181, in dirname
TypeError: expected str, bytes or os.PathLike object, not NoneType

----------------------------------------------------------------------
Ran 4 tests in 0.014s

FAILED (errors=11)
Integration contracts failed closed: fu_test_outcome

Traceback (most recent call last):
  File "/tmp/p04pkg/P04/adapters/ic.py", line 319, in <module>
    {"gate": gate, "fu": fu, "_fu": fu_child, "fu-tf": fu_tf, "py": py, "_py": py_child, "tf": tf,
  File "/tmp/p04pkg/P04/adapters/ic.py", line 235, in py_child
    prod.run_python(ROOT, path, rows_of("register")[path], observe=recorder())
  File "/tmp/p04/runs/first/w/U-ic-py/ws/scripts/ci/prod_source_tests.py", line 417, in run_python
    raise CatalogError("prod_python_outcome:" + path)
integration_catalog.CatalogError: prod_python_outcome:ops/canaries/test_canary.py

1 unit(s) failed
```

- 原因: 問題報告書 `PROBLEMS.md` に記入する（この自動生成ファイルは編集しない）

### ADD-TF（失敗）

- 期待: 全ケース成功、スキップ0、件数一致
- 実際: exit 1 in ADD-TF
- ログ: `logs/ADD-TF.attempt1.log`
- 失敗ケース: `ADD-TF::infra/services/dev/ca-central-1/edge/tests/q1g_draft_contract.tftest.hcl::canonical_local_draft_scope（prod-native: error）`
- 失敗ケース: `ADD-TF::infra/services/dev/ca-central-1/edge/tests/q1g_draft_contract.tftest.hcl::wrong_environment_refused（prod-native: skip）`

```text
##### ADD-TF 2026-12-28T10:49:19+00:00
05:49:19 fixtures=15 directories=15 already_passed=0 jobs=2
05:49:27 PASS infra/modules/context fixtures=1 seconds=1
05:49:38 PASS infra/modules/backup_plan fixtures=1 seconds=12
05:49:39 PASS infra/services/dev/ca-central-1/access fixtures=1 seconds=12
05:49:49 PASS infra/services/dev/ca-central-1/backup fixtures=1 seconds=11
05:49:50 PASS infra/services/dev/ca-central-1/data-streaming fixtures=1 seconds=11
05:50:00 PASS infra/services/dev/ca-central-1/data-warehouse fixtures=1 seconds=12
05:50:01 PASS infra/services/dev/ca-central-1/database fixtures=1 seconds=11
05:50:08 FAIL infra/services/dev/ca-central-1/edge fixtures=1 seconds=7
05:50:08 PASS infra/services/dev/ca-central-1/ec2-service fixtures=1 seconds=8
05:50:16 PASS infra/services/dev/ca-central-1/network-protection fixtures=1 seconds=8
05:50:17 PASS infra/services/dev/ca-central-1/kms fixtures=1 seconds=9
05:50:24 PASS infra/services/dev/ca-central-1/observability fixtures=1 seconds=8
05:50:25 PASS infra/services/dev/ca-central-1/ops-automation fixtures=1 seconds=7
05:50:32 PASS infra/services/dev/ca-central-1/platform-addons fixtures=1 seconds=8
05:50:32 PASS infra/services/dev/ca-central-1/security-baseline fixtures=1 seconds=8

===== P04_FAILED_UNIT infra/services/dev/ca-central-1/edge/tests/q1g_draft_contract.tftest.hcl
{"@level":"info","@message":"Terraform 1.17.0","@module":"terraform.ui","@timestamp":"2026-12-28T05:50:04.518535-05:00","terraform":"1.17.0","type":"version","ui":"1.3"}
{"@level":"info","@message":"Found 1 file and 2 run blocks","@module":"terraform.ui","@timestamp":"2026-12-28T05:50:05.443221-05:00","test_abstract":{"tests/q1g_draft_contract.tftest.hcl":["canonical_local_draft_scope","wrong_environment_refused"]},"type":"test_abstract"}
{"@level":"info","@message":"tests/q1g_draft_contract.tftest.hcl... in progress","@module":"terraform.ui","@testfile":"tests/q1g_draft_contract.tftest.hcl","@timestamp":"2026-12-28T05:50:05.443313-05:00","test_file":{"path":"tests/q1g_draft_contract.tftest.hcl","progress":"starting"},"type":"test_file"}
{"@level":"info","@message":"  \"canonical_local_draft_scope\"... in progress","@module":"terraform.ui","@testfile":"tests/q1g_draft_contract.tftest.hcl","@testrun":"canonical_local_draft_scope","@timestamp":"2026-12-28T05:50:08.312672-05:00","test_run":{"path":"tests/q1g_draft_contract.tftest.hcl","run":"canonical_local_draft_scope","progress":"starting","elapsed":0},"type":"test_run"}
{"@level":"info","@message":"  \"canonical_local_draft_scope\"... fail","@module":"terraform.ui","@testfile":"tests/q1g_draft_contract.tftest.hcl","@testrun":"canonical_local_draft_scope","@timestamp":"2026-12-28T05:50:08.455264-05:00","test_run":{"path":"tests/q1g_draft_contract.tftest.hcl","run":"canonical_local_draft_scope","progress":"complete","status":"error"},"type":"test_run"}
{"@level":"error","@message":"Error: Invalid value for input variable","@module":"terraform.ui","@testfile":"tests/q1g_draft_contract.tftest.hcl","@testrun":"canonical_local_draft_scope","@timestamp":"2026-12-28T05:50:08.456147-05:00","diagnostic":{"severity":"error","summary":"Invalid value for input variable","detail":"The given value is not suitable for module.composition.var.configuration declared at ../../../../stacks/edge/main.tf.json:23,22-23: attribute \"cloudfront_distribution\": attribute \"origin_client_cert_arn\" is required.","range":{"filename":"main.tf.json","start":{"line":43,"column":24,"byte":1631},"end":{"line":43,"column":46,"byte":1653}},"snippet":{"context":"module.composition","code":"      \"configuration\": \"${var.configuration}\"","start_line":43,"highlight_start_offset":23,"highlight_end_offset":45,"values":[]}},"type":"diagnostic"}
{"@level":"info","@message":"  \"wrong_environment_refused\"... skip","@module":"terraform.ui","@testfile":"tests/q1g_draft_contract.tftest.hcl","@testrun":"wrong_environment_refused","@timestamp":"2026-12-28T05:50:08.456312-05:00","test_run":{"path":"tests/q1g_draft_contract.tftest.hcl","run":"wrong_environment_refused","progress":"complete","status":"skip"},"type":"test_run"}
{"@level":"info","@message":"tests/q1g_draft_contract.tftest.hcl... tearing down","@module":"terraform.ui","@testfile":"tests/q1g_draft_contract.tftest.hcl","@timestamp":"2026-12-28T05:50:08.456359-05:00","test_file":{"path":"tests/q1g_draft_contract.tftest.hcl","progress":"teardown"},"type":"test_file"}
{"@level":"info","@message":"tests/q1g_draft_contract.tftest.hcl... fail","@module":"terraform.ui","@testfile":"tests/q1g_draft_contract.tftest.hcl","@timestamp":"2026-12-28T05:50:08.480874-05:00","test_file":{"path":"tests/q1g_draft_contract.tftest.hcl","progress":"complete","status":"error"},"type":"test_file"}
{"@level":"info","@message":"Failure! 0 passed, 1 failed, 1 skipped.","@module":"terraform.ui","@timestamp":"2026-12-28T05:50:08.480961-05:00","test_summary":{"status":"error","passed":0,"failed":0,"errored":1,"skipped":1},"type":"test_summary"}

Traceback (most recent call last):
  File "/tmp/p04pkg/P04/adapters/ic.py", line 319, in <module>
    {"gate": gate, "fu": fu, "_fu": fu_child, "fu-tf": fu_tf, "py": py, "_py": py_child, "tf": tf,
  File "/tmp/p04pkg/P04/adapters/ic.py", line 312, in tf_child
    prod.run_directory(ROOT, workspace, {p: tests[p] for p in paths}, lock, os.environ["MAIN_FU_TERRAFORM_BINARY"],
  File "/tmp/p04/runs/first/w/U-add-tf/ws/scripts/ci/prod_source_tests.py", line 351, in run_directory
    events = native_events(command(test, directory, environment, 120 + 5 * len(names), trace=trace))
                           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/tmp/p04/runs/first/w/U-add-tf/ws/scripts/ci/prod_source_tests.py", line 203, in command
    raise CatalogError("prod_child_failed:" + str(result.returncode))
integration_catalog.CatalogError: prod_child_failed:1

1 unit(s) failed
```

- 原因: 問題報告書 `PROBLEMS.md` に記入する（この自動生成ファイルは編集しない）

### ADD-PY-O1（失敗）

- 期待: 全ケース成功、スキップ0、件数一致
- 実際: exit 1 in ADD-PY-O1
- ログ: `logs/ADD-PY-O1.attempt1.log`

```text
##### ADD-PY-O1 2026-12-28T10:43:11+00:00
Failed to import test module: test_trace_egress
Traceback (most recent call last):
  File "<PYTHON_RUNTIME>/lib/python3.12/unittest/loader.py", line 137, in loadTestsFromName
    module = __import__(module_name)
             ^^^^^^^^^^^^^^^^^^^^^^^
  File "/tmp/p04/runs/first/w/U-add-py/ws/docs/step3/pr-o/O1/test_trace_egress.py", line 5, in <module>
    from datadog_endpoint_binding import trace_egress
  File "/tmp/p04/runs/first/w/U-add-py/ws/docs/step3/pr-o/O1/datadog_endpoint_binding.py", line 6, in <module>
    from integration_catalog import strict_json
ModuleNotFoundError: No module named 'integration_catalog'

```

- 原因: 問題報告書 `PROBLEMS.md` に記入する（この自動生成ファイルは編集しない）

### ADD-PY-S2（失敗）

- 期待: 全ケース成功、スキップ0、件数一致
- 実際: exit 1 in ADD-PY-S2
- ログ: `logs/ADD-PY-S2.attempt1.log`

```text
##### ADD-PY-S2 2026-12-28T10:43:11+00:00
Failed to import test module: test_identity_center_prerequisite
Traceback (most recent call last):
  File "<PYTHON_RUNTIME>/lib/python3.12/unittest/loader.py", line 137, in loadTestsFromName
    module = __import__(module_name)
             ^^^^^^^^^^^^^^^^^^^^^^^
  File "/tmp/p04/runs/first/w/U-add-py/ws/docs/step3/pr-s/S2/test_identity_center_prerequisite.py", line 7, in <module>
    from identity_center_prerequisite import INSTANCE_FIELDS, POLICY, verify_access_prerequisite
  File "/tmp/p04/runs/first/w/U-add-py/ws/docs/step3/pr-s/S2/identity_center_prerequisite.py", line 5, in <module>
    from integration_catalog import strict_json
ModuleNotFoundError: No module named 'integration_catalog'

```

- 原因: 問題報告書 `PROBLEMS.md` に記入する（この自動生成ファイルは編集しない）

### ADD-PY-S4（失敗）

- 期待: 全ケース成功、スキップ0、件数一致
- 実際: exit 1 in ADD-PY-S4
- ログ: `logs/ADD-PY-S4.attempt1.log`

```text
##### ADD-PY-S4 2026-12-28T10:43:12+00:00
Failed to import test module: test_control_readback
Traceback (most recent call last):
  File "<PYTHON_RUNTIME>/lib/python3.12/unittest/loader.py", line 137, in loadTestsFromName
    module = __import__(module_name)
             ^^^^^^^^^^^^^^^^^^^^^^^
  File "/tmp/p04/runs/first/w/U-add-py/ws/docs/step3/pr-s/S4/test_control_readback.py", line 6, in <module>
    from control_readback import SELECTION, load_selection, validate_sensor_plan
  File "/tmp/p04/runs/first/w/U-add-py/ws/docs/step3/pr-s/S4/control_readback.py", line 6, in <module>
    from integration_catalog import strict_json
ModuleNotFoundError: No module named 'integration_catalog'

```

- 原因: 問題報告書 `PROBLEMS.md` に記入する（この自動生成ファイルは編集しない）

### ADD-PY-S6A（失敗）

- 期待: 全ケース成功、スキップ0、件数一致
- 実際: exit 1 in ADD-PY-S6A
- ログ: `logs/ADD-PY-S6A.attempt1.log`

```text
##### ADD-PY-S6A 2026-12-28T10:43:12+00:00
Failed to import test module: test_certificate_parameter
Traceback (most recent call last):
  File "<PYTHON_RUNTIME>/lib/python3.12/unittest/loader.py", line 137, in loadTestsFromName
    module = __import__(module_name)
             ^^^^^^^^^^^^^^^^^^^^^^^
  File "/tmp/p04/runs/first/w/U-add-py/ws/docs/step3/pr-s/S6/test_certificate_parameter.py", line 5, in <module>
    from origin_client_pki import certificate_parameter
  File "/tmp/p04/runs/first/w/U-add-py/ws/docs/step3/pr-s/S6/origin_client_pki.py", line 8, in <module>
    from integration_catalog import strict_json
ModuleNotFoundError: No module named 'integration_catalog'

```

- 原因: 問題報告書 `PROBLEMS.md` に記入する（この自動生成ファイルは編集しない）

### ADD-PY-S6B（失敗）

- 期待: 全ケース成功、スキップ0、件数一致
- 実際: exit 1 in ADD-PY-S6B
- ログ: `logs/ADD-PY-S6B.attempt1.log`

```text
##### ADD-PY-S6B 2026-12-28T10:43:12+00:00
Failed to import test module: test_origin_client_pki
Traceback (most recent call last):
  File "<PYTHON_RUNTIME>/lib/python3.12/unittest/loader.py", line 137, in loadTestsFromName
    module = __import__(module_name)
             ^^^^^^^^^^^^^^^^^^^^^^^
  File "/tmp/p04/runs/first/w/U-add-py/ws/docs/step3/pr-s/S6/test_origin_client_pki.py", line 9, in <module>
    from origin_client_pki import validate_client
  File "/tmp/p04/runs/first/w/U-add-py/ws/docs/step3/pr-s/S6/origin_client_pki.py", line 8, in <module>
    from integration_catalog import strict_json
ModuleNotFoundError: No module named 'integration_catalog'

```

- 原因: 問題報告書 `PROBLEMS.md` に記入する（この自動生成ファイルは編集しない）

### ADD-JAVA-1（実行不能）

- 期待: go-offlineで得た依存だけで mvn --offline verify が成功し、8試験成功、jar生成
- 実際: supply:maven: RuntimeError: JDK 21 or later is missing (setup.sh installs it)
- ログ: `None`
- 事前判明: P04-KI-02: go-offlineだけでは試験実行に必要な org.apache.maven.surefire:surefire-junit-platform:3.6.1 が取得されず、Dockerfileの mvn --offline verify が失敗する見込み（準備時に、実pom.xmlと架空の空Sourceの組合せで同じ失敗を観測。実Sourceでは未実行）

- 原因: 問題報告書 `PROBLEMS.md` に記入する（この自動生成ファイルは編集しない）

### ADD-JAVA-2（実行不能）

- 期待: 8試験成功、jar生成
- 実際: supply:maven: RuntimeError: JDK 21 or later is missing (setup.sh installs it)
- ログ: `None`

- 原因: 問題報告書 `PROBLEMS.md` に記入する（この自動生成ファイルは編集しない）

### ADD-ENTRY（失敗）

- 期待: 終了コード0と OFFLINE_MOCK_PASS
- 実際: exit 2 in ADD-ENTRY
- ログ: `logs/ADD-ENTRY.attempt1.log`
- 事前判明: P04-KI-01: scripts/local-workflow/run.py の OFFLINE_INFRA_TREE が古いTreeを固定しており、現行の HEAD:infra と一致しないため、offline_mock_unreviewed_infra で拒否される見込み（静的な読み取りによる予測。実行結果ではない）

```text
##### ADD-ENTRY 2026-12-28T10:42:51+00:00
Stopped: offline_mock_unreviewed_infra
```

- 原因: 問題報告書 `PROBLEMS.md` に記入する（この自動生成ファイルは編集しない）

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
