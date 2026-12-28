# 問題報告（実行名: first）

## 検証ID CI-ci_policy

- 結果　失敗
- 期待結果　CI工程の本文が終了コード0（件数・mutation検出は本文が照合）
- 実際の結果　exit 1 in ci_policy
- エラー本文（原文、関連ログ抜粋）

```text
................E.....E..E........Runtime failure diagnostic: {"exception": "AssertionError", "frames": [["scripts/ci/runtime_test_runner.py", 412, "child_entry"], ["scripts/ci/test_ci.py", 100, "crash"]], "kind": "worker_exception", "task": "crash"}
Runtime failed task: crash
....Runtime failed task: escaped
...Runtime failed task: empty
.Runtime failed task: bad
....Runtime failed task: leaked
.....Runtime failure diagnostic: {"exception": "ImportError", "frames": [["scripts/ci/runtime_test_runner.py", 412, "child_entry"], ["scripts/ci/test_ci.py", 485, "<lambda>"], ["scripts/ci/test_ci.py", 482, "crash"]], "kind": "worker_exception", "task": "assembly"}
Runtime failed task: assembly
Runtime failure diagnostic: {"exception": "SyntaxError", "frames": [["scripts/ci/runtime_test_runner.py", 412, "child_entry"], ["scripts/ci/test_ci.py", 485, "<lambda>"], ["scripts/ci/test_ci.py", 482, "crash"]], "kind": "worker_exception", "task": "assembly"}
Runtime failed task: assembly
.Runtime failure diagnostic: {"exception": "AssertionError", "frames": [["<external>", 58, "<external>"], ["<external>", 634, "<external>"], ["<external>", 589, "<external>"], ["scripts/ci/test_ci.py", 469, "body"], ["scripts/ci/runtime_test_runner.py", 840, "witness"], ["scripts/ci/test_ci.py", 466, "scenario_x"]], "kind": "test_failure", "task": "test_ci.BaselineFailure.test_body"}
..........Runtime mutation failed: x (crashed)
..Runtime failure diagnostic: {"exception": "AssertionError", "frames": [["<external>", 58, "<external>"], ["<external>", 539, "<external>"], ["scripts/ci/test_ci.py", 451, "body"]], "kind": "subtest_failure", "task": "test_ci.SubtestFailure.test_body"}
.Runtime mutation failed: x (undetected)
..........
======================================================================
ERROR: test_map_is_consistent_and_covers_every_tracked_file (test_ci.ImpactTests.test_map_is_consistent_and_covers_every_tracked_file)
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
  File "/tmp/p04/runs/first/w/U-ci_policy/ws/scripts/ci/test_ci.py", line 2140, in test_map_is_consistent_and_covers_every_tracked_file
    self.assertEqual(impact.repository_analysis().coverage(), len(tree().files))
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
ERROR: test_unmapped_and_oversized_changes_fail_closed (test_ci.ImpactTests.test_unmapped_and_oversized_changes_fail_closed)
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

- ファイルと行　scripts/ci/impact.py L576,578、scripts/ci/integration_catalog.py L680–683
- 直接原因　75試験中3エラー。比較元がNoneのまま登録断片が存在し、登録を拒否。
- 調査で見たもの　logs/CI-ci_policy.attempt1.log、上記該当箇所。再現なし。
- 後で実施するための条件　対象外（失敗）

## 検証ID CI-terraform

- 結果　失敗
- 期待結果　CI工程の本文が終了コード0。GPG実体がCIの固定値と違う環境では実行不能
- 実際の結果　exit 1 in terraform
- エラー本文（原文、関連ログ抜粋）

```text
Terraform provenance refused: unqualified_platform
```

- ファイルと行　scripts/ci/integration_provenance.py L137
- 直接原因　RUNNER_OS=Linux と RUNNER_ARCH=X64 の同時成立を確認できず拒否。個別の値は未確認。
- 調査で見たもの　logs/CI-terraform.attempt1.log、上記該当箇所。再現なし。
- 後で実施するための条件　対象外（失敗）

## 検証ID CI-closure

- 結果　実行不能
- 期待結果　終了コード0とCI_CLOSURE_DIFFの出力。GPG等の実体が固定値と違う環境では実行不能
- 実際の結果　machine condition: CI closure refused: unqualified_executable:/usr/bin/gpg
- エラー本文（原文、関連ログ抜粋）

```text
CI closure refused: unqualified_executable:/usr/bin/gpg
```

- ファイルと行　logs/CI-closure.attempt1.log L2、preflight.json
- 直接原因　/usr/bin/gpg が固定値と不一致。
- 調査で見たもの　logs/CI-closure.attempt1.log、上記該当箇所。再現なし。
- 後で実施するための条件　固定値に一致するgpg・gpgvを備えた環境。

## 検証ID IC-PY

- 結果　失敗
- 期待結果　全ケース成功、スキップ0、件数一致
- 実際の結果　exit 1 in IC-PY
- エラー本文（原文、関連ログ抜粋）

```text
 ops/canaries/test_canary.py
name(executable)
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<frozen posixpath>", line 181, in dirname
TypeError: expected str, bytes or os.PathLike object, not NoneType

======================================================================
ERROR: test_unsafe_addresses_are_refused_before_any_request (registered_fu_canaries.CanaryTests.test_unsafe_addresses_are_refused_before_any_request) (endpoint='https://localhost/')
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

- ファイルと行　ops/canaries/test_canary.py L37、preflight.json
- 直接原因　shutil.which("node") が None を返し、子プロセス起動に失敗。4試験で11エラー。
- 調査で見たもの　logs/IC-PY.attempt1.log、上記該当箇所。再現なし。
- 後で実施するための条件　対象外（失敗）

## 検証ID ADD-TF

- 結果　失敗
- 期待結果　全ケース成功、スキップ0、件数一致
- 実際の結果　exit 1 in ADD-TF
- エラー本文（原文、関連ログ抜粋）

```text
 infra/services/dev/ca-central-1/edge/tests/q1g_draft_contract.tftest.hcl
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

- ファイルと行　infra/services/dev/ca-central-1/edge/main.tf.json L43、infra/stacks/edge/main.tf.json L23、cases/ADD-TF/84148b60116c414c.log L6
- 直接原因　q1g_draft_contract.tftest.hcl の canonical_local_draft_scope で必須の cloudfront_distribution.origin_client_cert_arn が欠落。wrong_environment_refused はスキップ。
- 調査で見たもの　logs/ADD-TF.attempt1.log、上記該当箇所。再現なし。
- 後で実施するための条件　対象外（失敗）

## 検証ID ADD-ENTRY

- 結果　失敗
- 期待結果　終了コード0と OFFLINE_MOCK_PASS
- 実際の結果　exit 2 in ADD-ENTRY
- エラー本文（原文、関連ログ抜粋）

```text
Stopped: offline_mock_unreviewed_infra
```

- ファイルと行　logs/ADD-ENTRY.attempt1.log L2
- 直接原因　P04-KI-01と一致。追加調査なし。
- 調査で見たもの　logs/ADD-ENTRY.attempt1.log、上記該当箇所。再現なし。
- 後で実施するための条件　対象外（失敗）

## 検証ID ADD-JAVA-1

- 結果　実行不能
- 期待結果　go-offlineで得た依存だけで mvn --offline verify が成功し、8試験成功、jar生成
- 実際の結果　supply:maven: RuntimeError: JDK 21 or later is missing (setup.sh installs it)
- エラー本文（原文、関連ログ抜粋）

```text
supply:maven: RuntimeError: JDK 21 or later is missing (setup.sh installs it)
```

- ファイルと行　preflight.json L3、p04.py L260
- 直接原因　JDK 21以上がなくMaven資材を準備できず。試験開始前。
- 調査で見たもの　supply、preflight、上記該当箇所。再現なし。
- 後で実施するための条件　javacを含むJDK 21以上とMaven資材の準備成功。

## 検証ID ADD-JAVA-2

- 結果　実行不能
- 期待結果　8試験成功、jar生成
- 実際の結果　supply:maven: RuntimeError: JDK 21 or later is missing (setup.sh installs it)
- エラー本文（原文、関連ログ抜粋）

```text
supply:maven: RuntimeError: JDK 21 or later is missing (setup.sh installs it)
```

- ファイルと行　preflight.json L4、p04.py L260
- 直接原因　JDK 21以上がなくMaven資材を準備できず。試験開始前。
- 調査で見たもの　supply、preflight、上記該当箇所。再現なし。
- 後で実施するための条件　javacを含むJDK 21以上とMaven資材の準備成功。

## 検証ID ADD-PY-O1

- 結果　失敗
- 期待結果　全ケース成功、スキップ0、件数一致
- 実際の結果　exit 1 in ADD-PY-O1
- エラー本文（原文、関連ログ抜粋）

```text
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

- ファイルと行　docs/step3/pr-o/O1/datadog_endpoint_binding.py L6、adapters/add.py L35–40
- 直接原因　試験読込時に scripts/ci の integration_catalog を解決できず、strict_json のインポートに失敗。
- 調査で見たもの　logs/ADD-PY-O1.attempt1.log、上記該当箇所。再現なし。
- 後で実施するための条件　対象外（失敗）

## 検証ID ADD-PY-S2

- 結果　失敗
- 期待結果　全ケース成功、スキップ0、件数一致
- 実際の結果　exit 1 in ADD-PY-S2
- エラー本文（原文、関連ログ抜粋）

```text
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

- ファイルと行　docs/step3/pr-s/S2/identity_center_prerequisite.py L5、adapters/add.py L35–40
- 直接原因　試験読込時に scripts/ci の integration_catalog を解決できず、strict_json のインポートに失敗。
- 調査で見たもの　logs/ADD-PY-S2.attempt1.log、上記該当箇所。再現なし。
- 後で実施するための条件　対象外（失敗）

## 検証ID ADD-PY-S4

- 結果　失敗
- 期待結果　全ケース成功、スキップ0、件数一致
- 実際の結果　exit 1 in ADD-PY-S4
- エラー本文（原文、関連ログ抜粋）

```text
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

- ファイルと行　docs/step3/pr-s/S4/control_readback.py L6、adapters/add.py L35–40
- 直接原因　試験読込時に scripts/ci の integration_catalog を解決できず、strict_json のインポートに失敗。
- 調査で見たもの　logs/ADD-PY-S4.attempt1.log、上記該当箇所。再現なし。
- 後で実施するための条件　対象外（失敗）

## 検証ID ADD-PY-S6A

- 結果　失敗
- 期待結果　全ケース成功、スキップ0、件数一致
- 実際の結果　exit 1 in ADD-PY-S6A
- エラー本文（原文、関連ログ抜粋）

```text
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

- ファイルと行　docs/step3/pr-s/S6/origin_client_pki.py L8、adapters/add.py L35–40
- 直接原因　試験読込時に scripts/ci の integration_catalog を解決できず、strict_json のインポートに失敗。
- 調査で見たもの　logs/ADD-PY-S6A.attempt1.log、上記該当箇所。再現なし。
- 後で実施するための条件　対象外（失敗）

## 検証ID ADD-PY-S6B

- 結果　失敗
- 期待結果　全ケース成功、スキップ0、件数一致
- 実際の結果　exit 1 in ADD-PY-S6B
- エラー本文（原文、関連ログ抜粋）

```text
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

- ファイルと行　docs/step3/pr-s/S6/origin_client_pki.py L8、adapters/add.py L35–40
- 直接原因　試験読込時に scripts/ci の integration_catalog を解決できず、strict_json のインポートに失敗。
- 調査で見たもの　logs/ADD-PY-S6B.attempt1.log、上記該当箇所。再現なし。
- 後で実施するための条件　対象外（失敗）
