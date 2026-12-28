#!/usr/bin/env python3
"""For the author of a correction (Claude) only: bind the plan to a commit. It reads the repository and executes nothing.

usage: build_plan.py --repo CHECKOUT --bundle FILE [--target MAIN_COMMIT]
Writes data/plan.json, expected.json, additional.json, fixtures.json. Counts are read from the reviewed registers of that
commit, never from a test result. Codex does not run this file.
"""
import argparse
import ast
import csv
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
parser = argparse.ArgumentParser()
parser.add_argument("--repo", type=Path, required=True)
parser.add_argument("--bundle", type=Path, required=True)
parser.add_argument("--target", default="HEAD", help="reviewed main commit, when --repo holds a correction on top of it")
arguments = parser.parse_args()
REPO = arguments.repo.resolve()


def read(path):
    return (REPO / path).read_text(encoding="utf-8")


def digest(path):
    return hashlib.sha256((REPO / path).read_bytes()).hexdigest()


def save(name, value):
    (HERE / "data" / name).write_text(json.dumps(value, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def git(*words):
    return subprocess.run(["git", "-C", str(REPO), *words], check=True, capture_output=True, text=True).stdout.strip()


# --- registers ---
register = json.loads(read("tests/prod-source-tests.json"))
tests, static_only = register["tests"], register["static_only"]
drafts = json.loads(read("scripts/ci/main_fu_draft_inventory.json"))["rows"]
idents = [i for row in drafts.values() for i in row["test_ids"]]
python = {p: r for p, r in tests.items() if p.endswith(".py")}
native = {p: r for p, r in tests.items() if not p.endswith(".py")}
integration = {
    "fu": len(drafts), "fu_files": len({p for r in drafts.values() for p in r["test_sources"]}),
    "fu_catalog": sum(i.endswith("/catalog-contract") for i in idents), "fu_python": sum(".py::" in i for i in idents),
    "fu_terraform": sum(".tftest.hcl::" in i for i in idents), "python_files": len(python),
    "python_tests": sum(len(r["tests"]) for r in python.values()), "terraform_files": len(native),
    "terraform_tests": sum(len(r["tests"]) for r in native.values()),
    "second_scope": sum(len(r["tests"]) for r in native.values() if r.get("second_scope")),
    "gates": sum(len(r.get("gates", [])) for r in native.values()), "readers": sum("reader" in r for r in native.values()),
    "static_only": len(static_only)}
save("expected.json", {"integration": integration})


# --- what GitHub CI does not run ---
def python_ids(path):
    return sorted(f"{c.name}.{f.name}" for c in ast.parse(read(path)).body if isinstance(c, ast.ClassDef)
                  for f in c.body if isinstance(f, ast.FunctionDef) and f.name.startswith("test"))


def run_ids(path):
    return sorted(re.findall(r'(?m)^\s*run\s+"([^"]+)"', read(path)))


OUTSIDE_PYTHON = {
    "ADD-PY-O1": "docs/step3/pr-o/O1/test_trace_egress.py",
    "ADD-PY-S2": "docs/step3/pr-s/S2/test_identity_center_prerequisite.py",
    "ADD-PY-S4": "docs/step3/pr-s/S4/test_control_readback.py",
    "ADD-PY-S6A": "docs/step3/pr-s/S6/test_certificate_parameter.py",
    "ADD-PY-S6B": "docs/step3/pr-s/S6/test_origin_client_pki.py",
    "ADD-PY-INT00": "infra/modules/context/tests/test_int00_contracts.py"}
fixtures = ["infra/modules/backup_plan/tests/q2r_mock.tftest.hcl", "infra/modules/context/tests/context.tftest.hcl"] + sorted(
    str(p.relative_to(REPO)) for p in REPO.glob("infra/services/dev/ca-central-1/*/tests/q1g_draft_contract.tftest.hcl"))
covered = set(tests) | {p for r in drafts.values() for p in r["test_sources"]}
if covered & (set(fixtures) | set(OUTSIDE_PYTHON.values())) or len(fixtures) != 15:
    raise SystemExit("the additional inventory overlaps the registers or changed: review it")
save("fixtures.json", {p: {"sha256": digest(p), "tests": run_ids(p)} for p in sorted(fixtures)})
base = "kubernetes/addons/prometheus/"
java = read("apps/sample-api/src/test/java/portfolio/sampleapi/SampleApiTest.java")
additional = {
    "python": {p: {"sha256": digest(p), "tests": python_ids(p)} for p in OUTSIDE_PYTHON.values()},
    "static": {p: {"sha256": digest(p), "tests": run_ids(p)} for p in static_only}, "static_count": len(static_only),
    "java": {"path": "apps/sample-api", "tests": sorted(re.findall(r"@Test\s+(?:public\s+)?void\s+(\w+)", java))},
    "prometheus": {"rules": {"path": base + "rules.yaml", "sha256": digest(base + "rules.yaml")},
                   "tests": {"path": base + "rules_test.yaml", "sha256": digest(base + "rules_test.yaml")},
                   "count": {"original": 4, "added": 11}}}
save("additional.json", additional)
fixture_runs = sum(len(run_ids(p)) for p in fixtures)

# --- workflow steps ---
from p04 import WORKFLOW, step_bodies  # noqa: E402  (p04 reads the previous plan.json; a stub is enough)
bodies = step_bodies(read(WORKFLOW))
ids = re.findall(r"(?m)^        id: (\S+)", read(WORKFLOW))
working, current = {}, None
for line in read(WORKFLOW).split("\n"):
    if line.startswith("        id: "):
        current = line.split(": ", 1)[1]
    elif line.startswith("        working-directory: "):
        working[current] = line.split(": ", 1)[1]
KUBE = {"KUBECONFIG": "/dev/null"}
used = set()


def step(name, title, count="", needs=(), timeout=1200, **more):
    used.add(name)
    row = {"id": "CI-" + name, "type": "step", "step": name, "title": title, "body_sha256": hashlib.sha256(bodies[name].encode()).hexdigest(),
           "cwd": working.get(name), "needs": ["CI-" + n for n in needs], "timeout": timeout, "count": count,
           "expect": more.pop("expect", "CI工程の本文が終了コード0（件数・mutation検出は本文が照合）"), "basis": f"{WORKFLOW} の id: {name}"}
    row.update(more)
    return row


def adapter(name, title, script, count, timeout=900, expect="全ケース成功、スキップ0、件数一致", basis="", needs=(), **more):
    return {"id": name, "type": "adapter", "title": title, "command": f'python3 -B "$P04_DATA/../adapters/{script}', "needs": list(needs),
            "timeout": timeout, "count": count, "expect": expect, "basis": basis, "cwd": None, **more}


def unit(name, seconds, items, cpus=1, memory=3.0, cache=True, **more):
    return {"id": name, "seconds": seconds, "cpus": cpus, "memory_gb": memory, "cache": cache, "items": items, **more}


def single(name, title, seconds, count="", **more):
    settings = {k: more.pop(k) for k in ("cpus", "memory", "cache") if k in more}
    return unit("U-" + name, seconds, [step(name, title, count, **more)], **settings)


counts = {}
for path in [REPO / "tests/expected-counts.json"]:
    counts = json.loads(path.read_text(encoding="utf-8"))


def suite(name):
    """Reviewed counts of a suite as text, for the inventory only."""
    row = counts["suites"].get(name, {})
    return "、".join(f"{k}={v}" for k, v in sorted(row.items()) if isinstance(v, int))


DEV = "infra/services/dev/ca-central-1/"
SEVEN = "serverless-api network platform api tfstate registry developer-access"
INIT7 = (f"for root in {SEVEN}; do\n  (cd \"{DEV}$root\" && terraform init -backend=false -input=false -no-color -lockfile=readonly)\ndone\n")
MODULES = ("vpc secrets_manager iam_account_policies iam_access lambda_workload cloudwatch_logs s3_artifact_bucket api_gateway_http "
           "eks_platform private_ingress cognito_auth api_gateway_rest tfstate_bucket developer_access ecr_repository")
INIT22 = INIT7 + (f"for name in {MODULES}; do\n  cp {DEV}serverless-api/.terraform.lock.hcl \"infra/modules/$name/.terraform.lock.hcl\"\n"
                  "  (cd \"infra/modules/$name\" && terraform init -backend=false -input=false -no-color -lockfile=readonly)\ndone\n")
HELM = 'python3 kubernetes/tools/install_helm.py --destination "$RUNNER_TEMP/v5-tools/helm"\n'
F = integration
CATALOG = "scripts/ci/main_fu_registry.py、registered_draft_inputs.py、main_fu_draft_inventory.json"
REGISTER = "tests/prod-source-tests.json、scripts/ci/prod_source_tests.py"
KNOWN = ("P04-KI-01: scripts/local-workflow/run.py の OFFLINE_INFRA_TREE が古いTreeを固定しており、現行の HEAD:infra と一致しないため、"
         "offline_mock_unreviewed_infra で拒否される見込み（静的な読み取りによる予測。実行結果ではない）")
KNOWN_JAVA = ("P04-KI-02: go-offlineだけでは試験実行に必要な org.apache.maven.surefire:surefire-junit-platform:3.6.1 が取得されず、"
              "Dockerfileの mvn --offline verify が失敗する見込み（準備時に、実pom.xmlと架空の空Sourceの組合せで同じ失敗を観測。実Sourceでは未実行）")
units = [
    unit("U-root", 80, [
        step("provider_cache", "Provider領域と計測器の準備"),
        step("storage_after_cleanup", "保存領域の計測（初期）", needs=["provider_cache"]),
        step("dev", "DEV serverless-api Rootのinit・validate・lock"),
        step("storage_after_first_init", "最初のinit後のProvider共有計測", needs=["provider_cache", "dev"]),
        step("root_integration", "DEV serverless-api Rootの結合plan・必須入力・mutation", suite("root_integration"), needs=["dev"]),
        step("storage_final", "保存領域の最終計測", needs=["provider_cache"])]),
    single("format", "Terraform書式", 10, cache=False, memory=0.5),
    single("hygiene", "ローカル専用ファイルの非追跡確認", 5, cache=False, memory=0.5),
    single("ci_policy", "CI方針・Workflow安全性・秘密情報・実操作ガード・P1 Trust", 141, suite("ci_policy"), cache=False, cpus=2, memory=1.0, env=KUBE, timeout=1800),
    single("network", "DEV network Root", 60, suite("network")),
    single("platform", "DEV platform Root（EKS）", 90, suite("platform")),
    single("eks_platform", "EKS module", 90, suite("eks_platform")),
    single("private_ingress", "Private Ingress module", 60, suite("private_ingress")),
    single("vpc", "VPC module", 60, suite("vpc")),
    single("secrets", "Secrets Manager module", 30, suite("secrets")),
    single("cloudwatch_logs", "CloudWatch Logs module", 30, suite("cloudwatch_logs")),
    single("account_policies", "アカウント別IAM policy module", 40, suite("account_policies"), exports=["account-policies-tests.jsonl"]),
    single("iam", "IAM module", 40, suite("iam"), exports=["iam-tests.jsonl"]),
    unit("U-authorization", 60, [
        step("reference", "生成IAM policyと公式認可リファレンスの照合", needs=["iam", "account_policies"],
             imports=[["CI-iam", "iam-tests.jsonl"], ["CI-account_policies", "account-policies-tests.jsonl"]]),
        step("self_tests", "認可チェッカーの負例"),
        step("lambda_workload", "Lambda workload moduleと実行policy", suite("lambda_workload"), needs=["reference"])], identity=True),
    single("toolkit", "AWS policy検証ツールのオフライン試験", 30, suite("toolkit"), cache=False, memory=1.0, needs=["iam", "account_policies"],
           imports=[["CI-iam", "iam-tests.jsonl"], ["CI-account_policies", "account-policies-tests.jsonl"]]),
    single("artifact_bucket", "S3 artifact bucket module", 40, suite("artifact_bucket")),
    single("http_api", "HTTP API module", 50, suite("http_api")),
    single("r1_r2_guards", "R1・R2の所有と移動ガード", 5, cache=False, memory=0.5),
    single("kubernetes_runtime", "Kubernetes runtimeの描画・schema・TLS・RBAC・mutation", 44, suite("kubernetes_render"), cache=False, memory=1.5, env=KUBE),
    single("kubernetes_runtime_plan", "Kubernetes runtimeの入力・offline plan・receipt・拒否", 455,
           "、".join(filter(None, (suite("k8s_runtime_plan_tests"), suite("k8s_runtime_receipt_tests")))), cache=False, cpus=3, memory=4.0,
           env=KUBE, prelude=HELM, timeout=3600),
    single("kubernetes_runtime_apply", "Kubernetes runtimeの参照専用statusと模擬apply", 186,
           "、".join(filter(None, (suite("k8s_runtime_status_tests"), suite("k8s_runtime_apply_tests")))), cache=False, cpus=3, memory=4.0, env=KUBE, timeout=2400),
    single("kubernetes_certificates", "DEV証明書スクリプト", 9, suite("k8s_certificates_tests"), cache=False, memory=0.5, env=KUBE),
    single("image_mirror", "Private ECR image mirrorスクリプト", 18, suite("image_mirror_tests"), cache=False, memory=0.5),
    single("cognito", "Cognito module", 92, suite("cognito"), timeout=1800),
    unit("U-api", 100, [
        step("api", "DEV api Root", suite("api")),
        step("rest_core", "REST API moduleと拡張契約", "、".join(filter(None, (suite("rest_child"), suite("rest_root")))), needs=["api"], timeout=1800)]),
    single("tfstate", "DEV State bucket moduleとRoot", 60, suite("tfstate")),
    single("registry", "DEV ECR registry moduleとRoot", 60, suite("registry")),
    single("developer_access", "Developer access moduleとRoot", 60, suite("developer_access")),
    single("committed_values", "DEV確定値・ローカル手順の事前検査・backend例", 150, prelude=INIT7, timeout=1800),
    single("storage_after_modules", "22構成のProvider共有", 60, "22構成", before=["provider_cache"], prelude=INIT22, timeout=1800),
    unit("U-supply-chain", 15, [
        step("terraform", "Terraform公式導入手順（署名・GPG固定値）", expect="CI工程の本文が終了コード0。GPG実体がCIの固定値と違う環境では実行不能"),
        {"id": "CI-closure", "type": "command", "title": "CI閉包と整合記録の照合", "command": "python3 scripts/ci/integration_evidence.py closure\n",
         "cwd": None, "needs": [], "timeout": 600, "count": "", "expect": "終了コード0とCI_CLOSURE_DIFFの出力。GPG等の実体が固定値と違う環境では実行不能",
         "must_print": ["CI_CLOSURE_DIFF="], "basis": "pr-safety-ci.yml・terraform-offline-ci.yml のclosure呼出し"}], cache=False, memory=0.5),
    unit("U-contracts", 20, [
        {"id": f"OC-{n}", "type": "command", "title": title, "command": f"python3 {command}\n", "cwd": None, "needs": [], "timeout": 900, "count": "",
         "expect": "終了コード0", "basis": ".github/workflows/aws-emulator-contracts.yml"} for n, title, command in (
            (1, "Emulator安全制御の契約試験", "scripts/emulator-verification/tests/test_verification.py"),
            (2, "Emulatorリハーサルの契約試験", "scripts/emulator-rehearsal/test_rehearse.py"),
            (3, "証跡台帳の収集試験", "scripts/emulator-evidence/test_harvest.py"),
            (4, "証跡台帳の整合", "scripts/emulator-evidence/harvest.py check docs/evidence/emulator-runs"))], cache=False, memory=0.5),
    unit("U-ic-gate", 30, [adapter("IC-GATE", "登録簿の履歴・固定値・網羅・件数", 'ic.py" gate\n', "登録総数の照合",
                                   expect="登録簿の事前検査がすべて成立し、固定した件数と完全一致", basis=CATALOG + "、" + REGISTER)], cache=False, memory=1.0),
    unit("U-ic-fu", 60, [adapter("IC-FU", "FU登録27件のカタログ・Python・現行入力", 'ic.py" fu\n', f"FU {F['fu']}、Python {F['fu_python']}、現行入力 20",
                                 cases={"catalog": F["fu_catalog"], "fu-python": F["fu_python"], "fu-present": 20}, basis=CATALOG)], cpus=2, memory=0.7, cache=False, per_job=True),
    unit("U-ic-fu-tf", 400, [adapter("IC-FU-TF", "FU登録のTerraform mock", 'ic.py" fu-tf\n', f"{F['fu_terraform']}",
                                     cases={"fu-native": F["fu_terraform"]}, timeout=5400, basis=CATALOG)], cpus=2, memory=2.2, cache=False, per_job=True),
    unit("U-ic-py", 200, [adapter("IC-PY", "登録済みPython試験", 'ic.py" py\n', f"{F['python_files']}ファイル {F['python_tests']}件",
                                  cases={"prod-python": F["python_tests"]}, timeout=3600, basis=REGISTER)], cpus=2, memory=0.7, cache=False, per_job=True),
    unit("U-ic-tf", 900, [adapter("IC-TF", "登録済みTerraform mock（第二Scope・ゲート・読取検査を含む）", 'ic.py" tf\n',
                                  f"{F['terraform_files']}ファイル {F['terraform_tests']}件、第二Scope {F['second_scope']}、ゲート {F['gates']}、読取検査 {F['readers']}",
                                  cases={"prod-native": F["terraform_tests"], "second": F["second_scope"], "gate": F["gates"], "reader": F["readers"]},
                                  timeout=9000, basis=REGISTER)], cpus=4, memory=2.2, cache=False, per_job=True),
    unit("U-add-tf", 60, [adapter("ADD-TF", "CI未実行のTerraform mock（DEV 13 Root・Backup Q2R・INT-00）", 'ic.py" tf fixtures.json\n',
                                  f"15ファイル {fixture_runs}件", cases={"prod-native": fixture_runs}, timeout=2400,
                                  basis="run.pyのoffline-mock対象13 Root、backup_plan、integration_test_expectations.INT-00")], cpus=2, memory=2.2, cache=False, per_job=True),
    unit("U-add-py", 15, [adapter(name, f"CI未実行のPython試験 {path.rsplit('/', 1)[1]}", f'add.py" python {path}\n', f"{len(additional['python'][path]['tests'])}件",
                                  cases={"add-python": len(additional["python"][path]["tests"])}, timeout=300, basis=path) for name, path in OUTSIDE_PYTHON.items()],
         cache=False, memory=0.5),
    unit("U-add-prom", 5, [
        adapter("ADD-PROM-1", "Prometheus警報規則（リポジトリの4期待）", 'add.py" prometheus original\n', "4件", cases={"prometheus": 4}, timeout=300, basis=base + "rules_test.yaml"),
        adapter("ADD-PROM-2", "Prometheus警報規則（収集器停止・復旧の11期待）", 'add.py" prometheus added\n', "11件", cases={"prometheus": 11}, timeout=300,
                basis="R3 Outside/Prometheusの追加案。EventCollectorMissing規則の本文（for: 15m、全体不在）から導いた期待")], cache=False, memory=0.5),
    unit("U-add-java", 90, [
        adapter("ADD-JAVA-1", "sample-apiのDockerfileと同じ順のオフラインbuild", 'add.py" java dockerfile\n', "8件", cases={"java-dockerfile": 8}, timeout=1200, known_issue=KNOWN_JAVA,
                expect="go-offlineで得た依存だけで mvn --offline verify が成功し、8試験成功、jar生成", basis="apps/sample-api/Dockerfile、pom.xml"),
        adapter("ADD-JAVA-2", "sample-apiの機能試験（Surefire Providerを補った依存）", 'add.py" java full\n', "8件", cases={"java-full": 8}, timeout=1200,
                expect="8試験成功、jar生成", basis="apps/sample-api/src/test")], cache=False, memory=1.5),
    unit("U-add-static", 5, [adapter("ADD-STATIC23", "Vendor Provider用fixture 23件の静的検査（実行ではない）", 'add.py" static\n', f"{len(static_only)}件の静的検査",
                                     cases={"static-only": len(static_only)}, timeout=300,
                                     expect="SHA・run名・plan限定・Provider全mock・変数と出力の宣言が一致。成功しても試験の実行とは数えない", basis=REGISTER + " の static_only")],
         cache=False, memory=0.5),
    unit("U-add-entry", 20, [
        {"id": "ADD-ENTRY", "type": "command", "title": "公式入口 run.py <root> offline-mock の動作",
         "command": 'python3 scripts/local-workflow/run.py kms offline-mock --terraform "$P04_TERRAFORM" --provider-mirror "$P04_MIRROR"\n',
         "cwd": None, "needs": [], "timeout": 600, "count": "1 Root", "expect": "終了コード0と OFFLINE_MOCK_PASS", "must_print": ["OFFLINE_MOCK_PASS"],
         "basis": "scripts/local-workflow/run.py", "known_issue": KNOWN}], cache=False, memory=2.5),
    unit("U-limits", 0, [
        {"id": "LIM-COGNITO", "type": "derived", "title": "Cognito公開サインイン用ドメインが閉じたままであること", "needs": ["IC-PY", "IC-TF"], "timeout": 0, "count": "",
         "expect": "閉鎖の試験と有効化ゲートの拒否がこの実行で成功", "basis": "cicd/contracts/test_source_prevention.py、access/tests/gated/operator_sign_in.tftest.hcl",
         "evidence": [["IC-PY", "cicd/contracts/test_source_prevention.py", "prod-python"],
                      ["IC-TF", "infra/services/prod/ca-central-1/access/tests/gated/operator_sign_in.tftest.hcl", "gate"]]},
        {"id": "LIM-MWAA", "type": "derived", "title": "MWAA配布が保留条件どおり拒否されること", "needs": ["IC-PY"], "timeout": 0, "count": "",
         "expect": "runtime差異・制約・lock・期限の拒否試験がこの実行で成功", "basis": "data/dags/test_mwaa_delivery_v2.py",
         "evidence": [["IC-PY", "data/dags/test_mwaa_delivery_v2.py", "prod-python"]]},
        {"id": "LIM-CATALOG", "type": "derived", "title": "引渡しカタログ未完成の間、実入力を有効化しないこと", "needs": ["IC-PY"], "timeout": 0, "count": "",
         "expect": "選択契約・引渡し束の拒否試験がこの実行で成功", "basis": "cicd/promotion/test_selection_contract.py、handoff_binding.py",
         "evidence": [["IC-PY", "cicd/promotion/test_selection_contract.py", "prod-python"]]}], cache=False, memory=0.1)]

ONLY_GITHUB = {"checkout": "GitHub上のcheckout。ローカルは同じcommitの履歴付き複製で代替", "trigger": "GitHubイベント・PR・HEADの照合",
               "disk_cleanup": "GitHub runner専用の削除処理", "integration_contracts": "IC-*がID単位で全範囲を実行", "summary": "GitHubの結果表"}
rest = set(ids) - used
if rest != set(ONLY_GITHUB) or set(ids) != set(bodies) | {"checkout"}:
    raise SystemExit("workflow steps changed, review the plan: " + ", ".join(sorted(rest ^ set(ONLY_GITHUB))))
outside = [{"id": "G-" + k, "title": f"CI工程 {k}", "reason": v} for k, v in ONLY_GITHUB.items()] + [
    {"id": "G-PR", "title": "PRイベントに結び付く経路（差分登録・Impact・P1の保護名簿）", "reason": "GitHubのPRイベントが必要。最新PR HEADの必須CIで確認する"},
    {"id": "G-VENDOR", "title": "Vendor Provider用fixture 23件の実行", "reason": "約14種のProviderに承認済みlockがない。供給網の承認後に対象とする（ADD-STATIC23は静的検査のみ）"},
    {"id": "G-MWAA", "title": "MWAAの実行環境での配布", "reason": "修正済みruntimeと依存制約の確認待ち（PR #145の保留条件）"},
    {"id": "G-CATALOG", "title": "引渡しの実入力による成功経路", "reason": "登録カタログが未完成。完成と採用の決定後に正例を作る"},
    {"id": "G-DBT", "title": "dbt imageの入力照合", "reason": "承認済みwheelがない"},
    {"id": "G-IMAGE", "title": "sample-api等のimage build", "reason": "runtime image digestとRDS CAの固定値がREQUIREDの置き場所のまま。Dockerが必要"},
    {"id": "G-EMULATOR", "title": "AWS Emulatorリハーサル", "reason": "Ownerの起動だけが認められる。今回は不要（対象機能の契約はOC-1〜4で確認）"},
    {"id": "G-AWS", "title": "実AWSでのplan・apply・権限・通信", "reason": "禁止事項。オフライン結果から推定しない"}]

plan = {"schema": "p04-plan-v1", "target": {"commit": git("rev-parse", arguments.target), "tree": git("rev-parse", arguments.target + "^{tree}"), "bundle": arguments.bundle.name,
        "bundle_sha256": hashlib.sha256(arguments.bundle.read_bytes()).hexdigest()}, "bodies": {"provider_cache": hashlib.sha256(bodies["provider_cache"].encode()).hexdigest()},
        "units": units, "outside": outside}
known = [i["id"] for u in units for i in u["items"]]
if len(set(known)) != len(known) or any(n not in known for u in units for i in u["items"] for n in i["needs"]):
    raise SystemExit("duplicate or unknown IDs")
save("plan.json", plan)
with open(HERE / "01_検証対象一覧.csv", "w", encoding="utf-8", newline="") as out:
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["順", "検証ID", "実行単位", "内容", "固定件数", "前提ID", "CPU", "合格条件", "上限秒", "根拠", "事前判明"])
    order = sorted(units, key=lambda u: -u["seconds"])
    number = 0
    for u in order:
        for i in u["items"]:
            number += 1
            writer.writerow([number, i["id"], u["id"], i["title"], i["count"], " ".join(i["needs"]), u["cpus"], i["expect"], i["timeout"] or "", i["basis"], i.get("known_issue", "")])
    for row in outside:
        writer.writerow(["対象外", row["id"], "", row["title"], "", "", "", "", "", row["reason"], ""])
KIND = {"CI": "GitHub CIと同じ工程", "IC": "結合契約（登録済み試験の全件）", "OC": "Emulator契約試験（起動なし）", "ADD": "GitHub CIで実行されない追加検証",
        "LIM": "既存制約の確認（他の結果から判定）"}
text = f"""# 検証対象一覧及び実行順序

対象: main `{plan['target']['commit']}` / Tree `{plan['target']['tree']}`

この表は `tools/build_plan.py` が計画データから生成したものです。合格条件・根拠・上限時間を含む全列は `01_検証対象一覧.csv` にあります。

## 件数

| 区分 | 検証ID数 | 内容 |
|---|---:|---|
""" + "\n".join(f"| {k} | {sum(i.split('-')[0] == k for i in known)} | {v} |" for k, v in KIND.items()) + f"""
| 合計 | {len(known)} | 実行単位 {len(units)} |

- 結合契約の固定件数: FU {F['fu']}、FU Python {F['fu_python']}、FU Terraform {F['fu_terraform']}、登録Python {F['python_files']}ファイル {F['python_tests']}件、登録Terraform {F['terraform_files']}ファイル {F['terraform_tests']}件、第二Scope {F['second_scope']}、ゲート {F['gates']}、読取検査 {F['readers']}
- 追加検証の固定件数: Terraform 15ファイル {fixture_runs}件、Python {len(OUTSIDE_PYTHON)}ファイル {sum(len(r['tests']) for r in additional['python'].values())}件、Prometheus 4件＋11件、Java {len(additional['java']['tests'])}件（2条件）、静的検査 {len(static_only)}件
- 件数はレビュー済みの登録簿から読み取った期待値で、実行結果ではありません。

## 実行順序の規則

1. `supply`（外部資材の取得と照合）→ `preflight`（環境確認）→ `run`（全検証）の順に行います。
2. `run` は下表の順に、CPUとメモリの空きに合わせて並列に開始します。長いものを先に始めます。
3. 並列にするのは、作業領域・HOME・一時領域が別の実行単位だけです。同じ実行単位の中は上から順に行います。
4. 前提IDが成功しなかった検証だけを「未実施」とし、ほかは最後まで続けます。
5. LIMは、すべての検証が終わった後に既存の結果から判定します。

## 一覧

| 順 | 検証ID | 実行単位 | 内容 | 固定件数 | 前提ID | CPU |
|---:|---|---|---|---|---|---:|
""" + "\n".join(f"| {n} | {i['id']} | {u['id']} | {i['title']}{'（事前判明あり）' if i.get('known_issue') else ''} | {i['count']} | {' '.join(i['needs'])} | {u['cpus']} |"
                for n, (u, i) in enumerate(((u, i) for u in order for i in u["items"]), 1)) + """

## 事前に判明している問題

""" + "\n".join(f"- {i['id']}: {i['known_issue']}" for u in units for i in u["items"] if i.get("known_issue")) + """

## このパッケージで実行しない項目

| ID | 内容 | 理由と解除条件 |
|---|---|---|
""" + "\n".join(f"| {r['id']} | {r['title']} | {r['reason']} |" for r in outside) + "\n"
(HERE / "01_検証対象一覧及び実行順序.md").write_text(text, encoding="utf-8")
print(json.dumps({"commit": plan["target"]["commit"], "ids": len(known), "units": len(units), "integration": integration, "additional_terraform": fixture_runs}, ensure_ascii=False))
