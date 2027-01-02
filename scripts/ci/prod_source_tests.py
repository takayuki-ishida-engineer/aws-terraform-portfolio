"""Run the exact PROD source tests of tests/prod-source-tests.json offline, after the permanent FU registry.

The permanent main FU registry stays frozen. A reviewed pull request adds a PROD test to the register by path,
SHA-256 and exact test IDs. A registered path or ID never disappears and a new test file must be registered.
A Terraform fixture that mocks a vendor provider is listed as static only and never counts as executed.
A reader is the root's own plan checker. It receives the recorded events and must return the exact report.
A gated fixture tests the implementation behind the activation gates of its path. Each gate, from the root inwards,
must first refuse the fixture with its own message, which carries a label of this gate in the private copy. Then exactly
this condition is opened there, and behind the last gate every run must pass. Gates that refuse in the same run are
opened together. The repository keeps the gates, and the result permits no activation.
No credential, backend, State or cloud API is used.
Test files run beside each other, at most four at a time. Every Terraform worker has its own private copy of the tree, so
an opened gate is never visible to another worker, and all fixtures of one directory stay in one worker.
"""
from collections import deque
from concurrent.futures import ThreadPoolExecutor
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from integration_catalog import CatalogError, fields, local_native, require, strict_json, unique_strings
from main_fu_registry import (AWS_PACKAGE, TF_SHA256, prepare_ci_provider_mirror, prepare_offline_workspace,
                              unpacked_toolchain, verify_provider_archive)

REGISTER = "tests/prod-source-tests.json"
SELF_TEST = "scripts/ci/test_prod_source_tests.py"
# What a fixture or a root checker reads outside infra/: locks, parameters, function sources, documents and state machines.
SOURCES = ("kubernetes", "ops", "scripts/terraform-testing")
NATIVE = re.compile(r"infra/(?:modules/[a-z0-9_]+|services/prod/ca-central-1/[a-z0-9-]+)/tests/[a-z0-9_]+\.tftest\.hcl")
GATED = re.compile(r"(infra/(?:modules/[a-z0-9_]+|services/prod/ca-central-1/[a-z0-9-]+))/tests/gated/[a-z0-9_]+\.tftest\.hcl")
GATE = re.compile(r"var\.[a-z0-9_]+ == null|!var\.[a-z0-9_]+|length\(var\.[a-z0-9_]+\) == 0")
# The dummy project and account of the module fixtures, and what the second plan uses instead (GAP-07).
SECOND = ((re.compile(r"\bproject(?=[-_/])"), "zeta"), (re.compile(r'"project"'), '"zeta"'), (re.compile("000000000000"), "777777777777"))
GATE_FILE = r"/[a-z0-9_.-]+\.tf(?:\.json)?"
INNER_GATE = re.compile(r"infra/(?:modules/[a-z0-9_]+|stacks/[a-z0-9-]+)" + GATE_FILE)
READER = re.compile(r"infra/services/prod/ca-central-1/[a-z0-9-]+/tests/check_[a-z0-9_]+\.py")
PYTHON = re.compile(r"(?:cicd|data|kubernetes|ops|scripts/ci)/(?:[a-z0-9_-]+/)*(?:test|check)_[a-z0-9_]+\.py")
NEW_PYTHON = re.compile(r"(?:(?:cicd|data|ops)/(?:.*/)?test_[^/]+|(?:infra/.*|kubernetes)/tests/(?:test|check)_[^/]+)\.py")
NATIVE_ID = re.compile(r"[a-z0-9_]+")
PYTHON_ID = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\.test_[A-Za-z0-9_]+")
HEX = re.compile(r"[0-9a-f]{64}")
ROOT_FILE = re.compile(r"infra/services/prod/ca-central-1/([a-z0-9-]+)/(?!technology-selection-input\.tf$)[^/]+\.tf(?:\.json)?")


def pinned(value):
    return isinstance(value, str) and HEX.fullmatch(value) is not None


def parse(text):
    """Read one register. Paths, IDs and digests are exact, sorted and unique."""
    document = strict_json(text)
    fields(document, {"schema", "static_only", "tests"}, "prod_register")
    require(document["schema"] == "prod-source-tests-v1", "prod_register_schema")
    static, tests = document["static_only"], document["tests"]
    require(static == sorted(unique_strings(static, "prod_register_static"))
            and all(NATIVE.fullmatch(path) for path in static), "prod_register_static")
    require(isinstance(tests, dict) and list(tests) == sorted(tests) and not set(static) & set(tests),
            "prod_register_order")
    for path, row in tests.items():
        native, gated = NATIVE.fullmatch(path) is not None, GATED.fullmatch(path)
        require(native or gated or PYTHON.fullmatch(path) is not None, "prod_register_path:" + path)
        has_reader = native and isinstance(row, dict) and "reader" in row
        again = {"second_scope"} if (native or gated) and isinstance(row, dict) and "second_scope" in row else set()
        fields(row, {"sha256", "tests"} | again | ({"reader"} if has_reader else {"gates"} if gated else set()), "prod_register_row")
        require(row.get("second_scope", True) is True, "prod_register_second_scope:" + path)
        shape = NATIVE_ID if native or gated else PYTHON_ID
        require(pinned(row["sha256"]) and row["tests"]
                and row["tests"] == sorted(unique_strings(row["tests"], "prod_register_tests"))
                and all(shape.fullmatch(name) for name in row["tests"]), "prod_register_row:" + path)
        if has_reader:
            fields(row["reader"], {"path", "report", "sha256"}, "prod_register_reader")
            require(isinstance(row["reader"]["path"], str) and READER.fullmatch(row["reader"]["path"])
                    and row["reader"]["path"].rsplit("/", 1)[0] == path.rsplit("/", 1)[0]
                    and pinned(row["reader"]["sha256"]) and isinstance(row["reader"]["report"], dict)
                    and row["reader"]["report"].get("status") == "passed", "prod_register_reader:" + path)
        if gated:
            gates, own = row["gates"], re.compile(re.escape(gated[1]) + GATE_FILE)
            require(isinstance(gates, list) and 1 <= len(gates) <= 12, "prod_register_gates:" + path)
            for gate in gates:
                fields(gate, {"condition", "path"}, "prod_register_gate")
            require(all(isinstance(value, str) for gate in gates for value in gate.values())
                    and all(GATE.fullmatch(gate["condition"]) for gate in gates)
                    and own.fullmatch(gates[0]["path"])
                    and all(own.fullmatch(gate["path"]) or INNER_GATE.fullmatch(gate["path"]) for gate in gates[1:])
                    and len({(gate["path"], gate["condition"]) for gate in gates}) == len(gates), "prod_register_gate:" + path)
    require(SELF_TEST in tests, "prod_register_self_test")
    return document


def pins(register):
    """Every file that the register names, with its digest."""
    result = {path: row["sha256"] for path, row in register["tests"].items()}
    result.update({row["reader"]["path"]: row["reader"]["sha256"]
                   for row in register["tests"].values() if "reader" in row})
    return result


def carry_forward(before, after):
    """A change may add or re-pin tests. It never drops a registered path, test ID or reader."""
    for path, row in before["tests"].items():
        kept = after["tests"].get(path, {"tests": []})
        require(path in after["tests"] and set(row["tests"]) <= set(kept["tests"])
                and all(key not in row or key in kept for key in ("reader", "gates", "second_scope")), "prod_register_removed:" + path)
    require(set(before["static_only"]) <= set(after["static_only"]) | set(after["tests"]), "prod_register_static_removed")


def unregistered(before, after, listed):
    """Test files added since the protected base that no register names."""
    return sorted(path for path in after - before - listed
                  if path.endswith(".tftest.hcl") or NEW_PYTHON.fullmatch(path))


def local_remainder(files, listed):
    """Enumerate the whole tree, including existing scripts/ci and tool tests.
    An independent inventory must explain every residual file by path and exact blob.
    """
    return sorted(path for path in files - listed
                  if path.endswith(".tftest.hcl") or NEW_PYTHON.fullmatch(path)
                  or PYTHON.fullmatch(path) or READER.fullmatch(path)
                  or re.search(r"(?:^|/)(?:check_|test_)[^/]*\.py$", path))


def roots_without_fixture(files, listed):
    """PROD roots with more than their technology selection input that own no registered Terraform fixture."""
    owned = {path.split("/")[4] for path in listed if path.startswith("infra/services/prod/") and NATIVE.fullmatch(path)}
    return sorted({match[1] for match in map(ROOT_FILE.fullmatch, files) if match} - owned)


def second_scope(text):
    """The same fixture for another project and another account. Nothing else changes, so every expectation must hold again."""
    require("777777777777" not in text and "zeta" not in text and "000000000000" in text, "prod_second_scope_text")
    for pattern, value in SECOND:
        text = pattern.sub(value, text)
    return text


def mocked_providers(text):
    return re.findall(r'^\s*mock_provider\s+"([^"]+)"', text, re.M)


def opened(text, condition):
    """The same configuration with exactly one condition open. Any other number of places is refused."""
    json_form, plain = '"${' + condition + '}"', "= " + condition
    places = [(form, len(re.findall(re.escape(form) + end, text, re.M))) for form, end in ((json_form, ""), (plain, "$"))]
    require(sum(count for _, count in places) == 1, "prod_gate_not_unique:" + condition)
    form = next(form for form, count in places if count)
    opening = form.replace(condition, condition + " || true")
    return re.sub(re.escape(form) + ("$" if form == plain else ""), lambda _: opening, text, count=1, flags=re.M)


def labelled(text, condition, label):
    """The same configuration with a label before the error message next to the gate condition. Several gates may share
    one message, so only the label says which of them refused."""
    found = re.search(r'(?:"\$\{' + re.escape(condition) + r'\}",\s*"error_message":\s*|= ' + re.escape(condition)
                      + r'\n\s*error_message\s*=\s*)"([^"\n]+)"', text)
    require(found is not None, "prod_gate_message:" + condition)
    return text[:found.start(1)] + label + text[found.start(1):]


def refusals(events, labels):
    """The positions of the labels that the first run shows as refusals. The first gate must be one of them."""
    runs = [event["test_run"] for event in events
            if event.get("type") == "test_run" and "status" in event.get("test_run", {})]
    require(runs and runs[0]["status"] == "error", "prod_gate_not_closed")
    details = [event["diagnostic"].get("detail", "") for event in events
               if event.get("type") == "diagnostic" and event.get("@testrun") == runs[0].get("run")]
    seen = [position for position, label in enumerate(labels) if any(label in detail for detail in details)]
    require(seen[:1] == [0], "prod_gate_not_closed")
    return seen


def native_shape(text, names):
    """True for one AWS mock, False for a fixture without any provider. Only plan runs are accepted."""
    mocks = mocked_providers(text)
    require(mocks in ([], ["aws"]) and not re.search(r'^\s*provider\s+"', text, re.M)
            and sorted(re.findall(r'^\s*run\s+"([^"]+)"', text, re.M)) == names
            and re.findall(r"^\s*command\s*=\s*(\w+)", text, re.M) == ["plan"] * len(names), "prod_fixture_shape")
    return bool(mocks)


def command(arguments, directory, environment, seconds, expected=0, *, trace=None):
    """Bounded child process. Its output is shown only when it ends differently than expected."""
    try:
        result = subprocess.run(arguments, cwd=directory, env=environment, text=True, capture_output=True,
                                check=False, timeout=seconds)
    except subprocess.TimeoutExpired as error:
        if trace is not None:
            local_native(error.stdout, *trace)
        raise
    if trace is not None:
        local_native(result.stdout, *trace)
    if result.returncode != expected:
        print((result.stdout + result.stderr)[-20000:], file=sys.stderr)
        raise CatalogError("prod_child_failed:" + str(result.returncode))
    return result.stdout


def native_events(output):
    """JSON events of one test run without the repeated provider schemas."""
    events = [strict_json(line) for line in output.splitlines() if line.startswith("{")]
    for event in events:
        if event.get("type") == "test_plan" and isinstance(event.get("test_plan"), dict):
            event["test_plan"].pop("provider_schemas", None)
    return events


def native_outcome(events, names):
    """Every registered run passed exactly once; nothing was skipped or added."""
    runs = [event["test_run"] for event in events
            if event.get("type") == "test_run" and "status" in event.get("test_run", {})]
    totals = [event["test_summary"] for event in events if event.get("type") == "test_summary"]
    require(sorted((run["run"], run["status"]) for run in runs) == [(name, "pass") for name in names]
            and totals == [{"status": "pass", "passed": len(names), "failed": 0, "errored": 0, "skipped": 0}],
            "prod_native_outcome")


def toolchain():
    """The pinned Terraform binary and the one provider archive that the FU step already staged and checked."""
    binary, mirror = (Path(os.environ[name]).resolve(strict=True)
                      for name in ("MAIN_FU_TERRAFORM_BINARY", "MAIN_FU_PROVIDER_MIRROR"))
    require(hashlib.sha256(binary.read_bytes()).hexdigest() == TF_SHA256, "prod_terraform_pin")
    archive = mirror / AWS_PACKAGE
    if not archive.exists() and os.environ.get("MAIN_FU_PROVIDER_ARCHIVE_URL"):
        prepare_ci_provider_mirror(os.environ["MAIN_FU_PROVIDER_ARCHIVE_URL"])
    verify_provider_archive(archive)
    return str(binary), mirror


def offline_environment(private, mirror, directory, cache):
    """Terraform settings for one directory: the packed mirror only, no backend, profile or cloud access. The provider is
    unpacked once into a cache of this run. Every later init compares the cached files with the lock again. Terraform and
    the provider live for a few seconds, so each collects garbage only when its heap comes near 1 GiB."""
    config = private / "terraform.rc"
    config.write_text("disable_checkpoint = true\nplugin_cache_dir = " + json.dumps(str(cache)) + "\nprovider_installation {\n  filesystem_mirror {\n    path = "
                      + json.dumps(str(mirror)) + '\n    include = ["registry.terraform.io/hashicorp/aws"]\n  }\n}\n')
    return {"PATH": "/usr/bin:/bin", "HOME": str(private), "TMPDIR": str(private), "CHECKPOINT_DISABLE": "1",
            "TF_CLI_CONFIG_FILE": str(config), "TF_DATA_DIR": str(directory / ".terraform"),
            "AWS_EC2_METADATA_DISABLED": "true", "AWS_CONFIG_FILE": "/dev/null",
            "AWS_SHARED_CREDENTIALS_FILE": "/dev/null", "GOGC": "off", "GOMEMLIMIT": "1GiB"}


def run_reader(workspace, reader, events, binary, directory, environment, private):
    """The root's checker reads the recorded plans and must return its registered report."""
    record = private / "events.jsonl"
    record.write_text("".join(json.dumps(event) + "\n" for event in events), encoding="utf-8")
    output = command([sys.executable, "-S", "-B", str(workspace / reader["path"]), "--test-events", str(record),
                      "--terraform-exit-code", "0", "--terraform", binary, "--self-test"], directory, environment, 600)
    require(strict_json(output) == reader["report"], "prod_reader_report:" + reader["path"])


def workers(observe):
    """A local record keeps the order of its events, so it uses one worker."""
    return min(4, len(os.sched_getaffinity(0))) if observe is None else 1


def run_native(root, tests, *, observe=None):
    """Run every Terraform fixture in a private copy of the committed tree, one directory per worker at a time."""
    if not tests:
        return
    binary, _mirror = toolchain()
    groups = {}
    for path, row in tests.items():
        groups.setdefault(path.split("/tests/")[0], {})[path] = row
    # The longest directories go first, so that no long one is left for the end.
    cost = {name: sum(3 + len(row["tests"]) * (1 + ("second_scope" in row) + ("gates" in row)) for row in rows.values())
            for name, rows in groups.items()}
    waiting = deque(sorted(groups, key=lambda name: (-cost[name], name)) if observe is None else groups)
    done = []
    with TemporaryDirectory(prefix="prod-source-provider-") as unpacked:
        (_binary, mirror), _archive = unpacked_toolchain(Path(unpacked).resolve())

        def worker():
            try:
                run_directories(root, groups, waiting, done, binary, mirror, observe)
            except BaseException:
                waiting.clear()
                raise
        with ThreadPoolExecutor(max_workers=workers(observe)) as pool:
            for result in [pool.submit(worker) for _ in range(workers(observe))]:
                result.result()
    require(sorted(done) == sorted(tests), "prod_native_inventory")


def run_directories(root, groups, waiting, done, binary, mirror, observe):
    """One worker: take the next directory until none is left. The provider comes from the checked, unpacked mirror."""
    with TemporaryDirectory(prefix="prod-source-tree-") as tree, TemporaryDirectory(prefix="prod-source-cache-") as cache:
        workspace = Path(tree).resolve()
        aws_lock = prepare_offline_workspace(root, workspace)
        archive = subprocess.run(["git", "--no-replace-objects", "-C", str(root), "archive", "HEAD", *SOURCES],
                                 check=True, capture_output=True, timeout=60).stdout
        with tarfile.open(fileobj=BytesIO(archive), mode="r:") as source:
            source.extractall(workspace, filter="data")
        while True:
            try:
                tests = groups[waiting.popleft()]
            except IndexError:
                return
            run_directory(root, workspace, tests, aws_lock, binary, mirror, cache, observe)
            done.extend(tests)


def run_directory(root, workspace, tests, aws_lock, binary, mirror, cache, observe):
    """Every registered fixture of one directory, one after the other."""
    prepared = None
    for path, row in tests.items():
        fixture, names, reader, gates = workspace / path, row["tests"], row.get("reader"), row.get("gates", [])
        directory = fixture.parent.parent.parent if gates else fixture.parent.parent
        require(hashlib.sha256(fixture.read_bytes()).hexdigest() == row["sha256"], "prod_fixture_bytes:" + path)
        aws = native_shape(fixture.read_text(encoding="utf-8"), names)
        if observe is not None:
            for case in names:
                observe("prod-native", path, case, "found")
        lock = directory / ".terraform.lock.hcl"
        if aws and not lock.exists():
            # A child module owns no lock. A PROD root uses the same adopted bytes until its own lock is adopted.
            lock.write_bytes(aws_lock)
        require(lock.read_bytes() == aws_lock if aws else not lock.exists(), "prod_fixture_lock:" + path)
        with TemporaryDirectory(prefix="prod-source-test-") as temporary:
            private = Path(temporary).resolve()
            environment = offline_environment(private, mirror, directory, Path(cache).resolve())
            try:
                if directory != prepared:
                    # The rows of one directory follow each other, so its provider is compared with the lock once.
                    command([binary, "init", "-backend=false", "-input=false", "-no-color",
                             *(["-lockfile=readonly"] if aws else [])], directory, environment, 120)
                    prepared = directory
                require(aws or not lock.exists(), "prod_fixture_unexpected_provider:" + path)
                folder = "tests/gated" if gates else "tests"
                test = [binary, "test", "-json", "-no-color", *(["-verbose"] if reader else []),
                        *(["-test-directory=" + folder] if gates else []), "-filter=" + folder + "/" + fixture.name]
                labels = [f"[gate {index}] " for index in range(len(gates))]
                for gate, label in zip(gates, labels, strict=True):
                    source = workspace / gate["path"]
                    source.write_text(labelled(source.read_text(encoding="utf-8"), gate["condition"], label), encoding="utf-8")
                pending = list(range(len(gates)))
                while pending:
                    seen = refusals(native_events(command(test, directory, environment, 120 + 5 * len(names), 1)),
                                    [labels[index] for index in pending])
                    for index in [pending[position] for position in seen]:
                        if observe is not None:
                            observe("gate", path, str(index), "refused")
                        source = workspace / gates[index]["path"]
                        source.write_text(opened(source.read_text(encoding="utf-8"), gates[index]["condition"]), encoding="utf-8")
                        pending.remove(index)
                trace = (observe, "prod-native", path, names) if observe is not None else None
                events = native_events(command(test, directory, environment, 120 + 5 * len(names), trace=trace))
                native_outcome(events, names)
                if reader:
                    if observe is not None:
                        observe("reader", path, reader["path"], "start")
                    run_reader(workspace, reader, events, binary, directory, environment, private)
                    if observe is not None:
                        observe("reader", path, reader["path"], "pass")
                if row.get("second_scope"):
                    fixture.write_text(second_scope(fixture.read_text(encoding="utf-8")), encoding="utf-8")
                    if observe is not None:
                        native_shape(fixture.read_text(encoding="utf-8"), names)
                        for case in names:
                            observe("second", path, case, "found")
                        trace = (observe, "second", path, names)
                    native_outcome(native_events(command(test, directory, environment, 120 + 5 * len(names),
                                                         trace=trace)), names)
            finally:
                for gate in gates:
                    (workspace / gate["path"]).write_bytes(root.joinpath(gate["path"]).read_bytes())
    shutil.rmtree(prepared / ".terraform", ignore_errors=True)


def local_child_events(output, path, names, observe, *, complete):
    """A missing footer, timeout or unreported case cannot become a local pass."""
    if isinstance(output, bytes):
        output = output.decode("utf-8")
    states = dict.fromkeys(names)
    for line in (output or "").splitlines():
        if not line.startswith("LOCAL_CASE="):
            continue
        pair = strict_json(line[len("LOCAL_CASE="):])
        require(isinstance(pair, list) and len(pair) == 2 and all(isinstance(s, str) for s in pair),
                "local_child_shape")
        case, state = pair
        require(case in states and state in {None: ("found",), "found": ("start",),
                "start": ("pass", "fail", "skip")}.get(states[case], ()), "local_child_order")
        observe("prod-python", path, case, state)
        states[case] = state
    if complete:
        require(states and all(value == "pass" for value in states.values()), "local_child_missing")


def run_python(root, path, row, *, observe=None):
    """Run one Python test file in its own process, without site packages, credentials or inherited variables."""
    with TemporaryDirectory(prefix="prod-source-python-") as private:
        # Node.js of the hosted runner stands in /usr/local/bin.
        environment = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": private, "TMPDIR": private,
                       "PYTHONPATH": str((root / path).parent), "AWS_EC2_METADATA_DISABLED": "true",
                       "AWS_CONFIG_FILE": "/dev/null", "AWS_SHARED_CREDENTIALS_FILE": "/dev/null"}
        request = json.dumps({"path": str(root / path), "sha256": row["sha256"], "test_ids": row["tests"],
                              "count": len(row["tests"])})
        action = "run-fixture-child" if observe is None else "run-local-fixture-child"
        try:
            result = subprocess.run([sys.executable, "-P", "-S", "-B",
                                     str(Path(__file__).resolve().with_name("integration_catalog.py")), action],
                                    cwd=root, env=environment, input=request, text=True,
                                    capture_output=True, check=False, timeout=300)
        except subprocess.TimeoutExpired as error:
            if observe is not None:
                local_child_events(error.stdout, path, row["tests"], observe, complete=False)
            raise
        if observe is not None:
            local_child_events(result.stdout, path, row["tests"], observe, complete=result.returncode == 0)
    if result.returncode != 0 or result.stdout.splitlines()[-1:] != [json.dumps({"passed": len(row["tests"])})]:
        print((result.stdout + result.stderr)[-20000:], file=sys.stderr)
        raise CatalogError("prod_python_outcome:" + path)


def run_registered(root, base, head, permanent, *, observe=None):
    """Check the register against the protected base, then run every registered test exactly once."""
    root = Path(root).resolve()
    register = parse(head.read(REGISTER))
    if REGISTER in base.fileset:
        carry_forward(parse(base.read(REGISTER)), register)
    tests, static, named = register["tests"], register["static_only"], pins(register)
    frozen = {path for row in permanent.values() for path in row["test_sources"]}
    listed = set(named) | set(static)
    require(not frozen & listed and listed <= head.fileset, "prod_register_paths")
    missing = unregistered(base.fileset, head.fileset, listed | frozen)
    require(not missing, "prod_test_not_registered:" + ",".join(missing))
    bare = roots_without_fixture(head.fileset, listed)
    require(not bare, "prod_root_without_fixture:" + ",".join(bare))
    for path in static:
        require(set(mocked_providers(head.read(path))) - {"aws"}, "prod_static_only_without_vendor:" + path)
    for path, digest in named.items():
        file = root / path
        require(file.resolve() == file and file.is_file()
                and hashlib.sha256(file.read_bytes()).hexdigest() == digest, "prod_test_bytes:" + path)
    python = {path: row for path, row in tests.items() if path.endswith(".py")}
    native = {path: row for path, row in tests.items() if path not in python}
    run_python(root, SELF_TEST, python[SELF_TEST], observe=observe)
    with ThreadPoolExecutor(max_workers=workers(observe)) as pool:
        for result in [pool.submit(run_python, root, path, python[path], observe=observe)
                       for path in sorted(python) if path != SELF_TEST]:
            result.result()
    run_native(root, native, observe=observe)
    return {kind: {"files": len(rows), "tests": sum(len(row["tests"]) for row in rows.values())}
            for kind, rows in (("python", python), ("terraform", native))} | {"static_only": len(static)}
