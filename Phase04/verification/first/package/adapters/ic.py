"""Registered integration contracts, one record per test ID. No stop at the first failure.

The repository's own functions do the work (main_fu_registry, registered_draft_inputs, prod_source_tests).
This file only selects the inputs, runs them side by side and writes the observed cases. It changes no expectation.
The stock command `integration_catalog.py run-contracts` is not used: without a GitHub pull request event it prints
NO_ELIGIBLE_INT_TARGET and ends with exit 0, which would be a false pass.
"""
import collections
import concurrent.futures as futures
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import time

ROOT = Path.cwd().resolve()
STATE = Path(os.environ["P04_STATE"])
CASES = Path(os.environ["P04_CASES"])
JOBS = max(1, int(os.environ.get("P04_JOBS", "1")))
ONLY = [p for p in os.environ.get("P04_FILTER", "").split("\n") if p]
DATA = Path(os.environ["P04_DATA"])
sys.path.insert(0, str(ROOT / "scripts/ci"))
LOCK = threading.Lock()


def say(text):
    with LOCK:
        print(time.strftime("%H:%M:%S"), text, flush=True)


def append(path, row):
    with LOCK, open(path, "a", encoding="utf-8") as out:
        out.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
        out.flush()


def recorder():
    """observe(lane, path, case, state) of the repository. One line per event."""
    def observe(lane, path, case, state):
        append(CASES, {"lane": lane, "path": path, "case": case, "state": state})
    return observe


def registry():
    from impact import Tree
    from integration_evidence import comparison_base
    import prod_source_tests as prod
    return Tree(comparison_base(ROOT), cwd=ROOT), Tree("HEAD", cwd=ROOT), prod


def permanent(base=None, head=None):
    from main_fu_registry import permanent_registry
    if base is None:
        base, head, _ = registry()
    rows = permanent_registry(base, head)
    if not rows:
        raise SystemExit("permanent registry is empty: nothing would run")
    return rows


def gate():
    """Every check of run_registered before the first test, and the reviewed totals."""
    base, head, prod = registry()
    rows = permanent(base, head)
    prod.run_python = prod.run_native = lambda *a, **k: None  # the tests themselves run in IC-PY and IC-TF
    totals = prod.run_registered(ROOT, base, head, rows)
    tests = prod.parse(head.read(prod.REGISTER))["tests"]
    idents = [i for r in rows.values() for i in r["test_ids"]]
    seen = {"fu": len(rows), "fu_files": len({p for r in rows.values() for p in r["test_sources"]}),
            "fu_catalog": sum(i.endswith("/catalog-contract") for i in idents),
            "fu_python": sum(".py::" in i for i in idents), "fu_terraform": sum(".tftest.hcl::" in i for i in idents),
            "python_files": totals["python"]["files"], "python_tests": totals["python"]["tests"],
            "terraform_files": totals["terraform"]["files"], "terraform_tests": totals["terraform"]["tests"],
            "second_scope": sum(len(r["tests"]) for r in tests.values() if r.get("second_scope")),
            "gates": sum(len(r.get("gates", [])) for r in tests.values()),
            "readers": sum("reader" in r for r in tests.values()), "static_only": totals["static_only"]}
    expected = json.loads((DATA / "expected.json").read_text(encoding="utf-8"))["integration"]
    print(json.dumps({"observed": seen, "expected": expected}, sort_keys=True))
    if seen != expected:
        raise SystemExit("registered totals differ from the reviewed totals")


def child(args, log, seconds):
    with open(log, "ab") as out:
        process = subprocess.Popen([sys.executable, "-B", str(Path(__file__).resolve()), *args], cwd=ROOT,
                                   stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT)
        try:
            return process.wait(seconds)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
            out.write(b"\nP04_TIMEOUT\n")
            return 124


def finished():
    """What passed in an earlier, interrupted attempt of the same run."""
    path = STATE / "done.jsonl"
    if not path.is_file():
        return set()
    return {row["unit"] for row in map(json.loads, path.read_text(encoding="utf-8").splitlines()) if row["ok"]}


def wanted(names):
    if not ONLY:
        return names
    chosen = [n for n in names if any(n == o or o.startswith(n + "::") for o in ONLY)]
    missing = [o for o in ONLY if not any(o == n or o.startswith(n + "::") for n in names)]
    if missing:
        raise SystemExit("unknown selection: " + ", ".join(missing))
    return chosen


def parallel(units, work):
    done, failed = finished(), []
    left = [u for u in units if u not in done]
    say(f"units={len(units)} already_passed={len(units) - len(left)} jobs={JOBS}")

    def one(unit):
        start = time.time()
        try:
            code = work(unit)
        except Exception as error:  # recorded as a failure, never hidden
            say(f"ERROR {unit}: {type(error).__name__}: {error}")
            code = 125
        append(STATE / "done.jsonl", {"unit": unit, "ok": code == 0, "code": code, "seconds": round(time.time() - start, 1)})
        say(("PASS " if code == 0 else f"FAIL({code}) ") + unit)
        if code:
            failed.append(unit)
    with futures.ThreadPoolExecutor(JOBS) as pool:
        list(pool.map(one, left))
    return failed


def logname(unit):
    return STATE / (hashlib.sha256(unit.encode()).hexdigest()[:16] + ".log")


def show(failed):
    for unit in sorted(failed):
        print("\n===== P04_FAILED_UNIT", unit)
        path = logname(unit)
        print(path.read_text(encoding="utf-8", errors="replace")[-6000:] if path.is_file() else "(no log)")
    if failed:
        raise SystemExit(f"{len(failed)} unit(s) failed")
    print("P04_ALL_UNITS_PASSED")


def fu():
    """Catalogue row and Python tests of each FU in its own process. The FU fixtures run in fu_tf."""
    show(parallel(wanted(sorted(permanent())), lambda u: child(["_fu", u], logname(u), 900)))


def fu_child(name):
    import registered_draft_inputs as drafts
    row = dict(permanent()[name])
    if name + "/catalog-contract" not in row["test_ids"]:
        raise SystemExit("catalog row missing")
    row["test_ids"] = [i for i in row["test_ids"] if ".tftest.hcl::" not in i]
    observe = recorder()
    print(json.dumps(drafts.run(ROOT, {name: row}, observe=observe), sort_keys=True))
    observe("catalog", name, name + "/catalog-contract", "checked")


def toolchain(directory):
    from main_fu_registry import unpacked_toolchain
    (binary, mirror), archive = unpacked_toolchain(directory)
    return binary, mirror, archive


def fu_tf():
    """The registered FU fixtures. Same preparation as execute_registry, each fixture judged alone."""
    from main_fu_registry import digest, offline_mock, prepare_offline_workspace
    expect, pinned = collections.defaultdict(set), {}
    for row in permanent().values():
        pinned.update(row["test_sources"])
        for ident in row["test_ids"]:
            if ".tftest.hcl::" in ident:
                path, case = ident.split("::", 1)
                expect[path].add(case)
    observe = recorder()
    with tempfile.TemporaryDirectory(prefix="p04-fu-", dir=os.environ["P04_BIG"]) as tmp:
        work, unpacked = Path(tmp).resolve() / "w", Path(tmp).resolve() / "m"
        work.mkdir()
        unpacked.mkdir()
        lock_bytes = prepare_offline_workspace(ROOT, work)
        binary, mirror, archive = toolchain(unpacked)
        for name in expect:
            if digest((ROOT / name).read_text(encoding="utf-8")) != pinned[name]:
                raise SystemExit("registered bytes differ: " + name)
            lock = (work / name).parent.parent / ".terraform.lock.hcl"
            if not lock.exists():
                lock.write_bytes(lock_bytes)
            elif lock.read_bytes() != lock_bytes:
                raise SystemExit("lock differs: " + name)

        def one(name):
            try:
                offline_mock(work / name, expect[name], toolchain=(binary, mirror), unpacked_archive=archive,
                             local=(observe, name))
                return 0
            except Exception as error:
                parts = [getattr(error, key, None) or "" for key in ("stdout", "stderr")]
                text = "\n".join(p.decode("utf-8", "replace") if isinstance(p, bytes) else p for p in parts)
                logname(name).write_text(f"{type(error).__name__}: {error}\n{text[-6000:]}", encoding="utf-8")
                return 1
        show(parallel(wanted(sorted(expect)), one))


def rows_of(source):
    if source == "register":
        _, head, prod = registry()
        return prod.parse(head.read(prod.REGISTER))["tests"]
    return json.loads((DATA / source).read_text(encoding="utf-8"))


def py():
    from prod_source_tests import SELF_TEST
    units = wanted(sorted(p for p in rows_of("register") if p.endswith(".py")))
    first = [u for u in units if u == SELF_TEST]  # the register's own self test goes first, as in the repository
    failed = []
    for group in (first, [u for u in units if u != SELF_TEST]):
        if group:
            failed += parallel(group, lambda u: child(["_py", u], logname(u), 360))
    show(failed)


def py_child(path):
    import prod_source_tests as prod
    prod.run_python(ROOT, path, rows_of("register")[path], observe=recorder())


def tf(source="register"):
    tests = {p: r for p, r in rows_of(source).items() if not p.endswith(".py")}
    chosen = wanted(sorted(tests))
    groups = collections.defaultdict(list)
    for path in chosen:
        groups[path.split("/tests/")[0]].append(path)
    done = finished()

    def rounds(path):
        return 1 + ("second_scope" in tests[path]) + len(tests[path].get("gates", []))
    order = sorted(groups, key=lambda g: (-sum(3 + len(tests[p]["tests"]) * rounds(p) for p in groups[g]), g))
    say(f"fixtures={len(chosen)} directories={len(order)} already_passed={len(done & set(chosen))} jobs={JOBS}")
    failed, queue = [], collections.deque(order)
    with tempfile.TemporaryDirectory(prefix="p04-tf-", dir=os.environ["P04_BIG"]) as tmp:
        base = Path(tmp).resolve()
        (base / "m").mkdir()
        _binary, mirror, _archive = toolchain(base / "m")

        def attempt(slot, paths):
            (slot / "ok").unlink(missing_ok=True)
            seconds = 300 + sum(rounds(p) * (120 + 5 * len(tests[p]["tests"])) for p in paths)
            code = child(["_tf", source, str(slot), mirror, *paths], logname(paths[0]), seconds)
            if code == 0 and (slot / "ok").is_file():
                return 0
            shutil.rmtree(slot / "w", ignore_errors=True)  # an interrupted fixture may leave a changed private copy
            return code or 125

        def worker(number):
            slot = base / f"s{number}"
            slot.mkdir()
            while True:
                with LOCK:
                    if not queue:
                        return
                    group = queue.popleft()
                paths = [p for p in groups[group] if p not in done]
                if not paths:
                    continue
                start, code = time.time(), attempt(slot, paths)
                results = dict.fromkeys(paths, code)
                if code and len(paths) > 1:  # judge every fixture of the directory alone
                    say(f"directory {group} failed ({code}); each fixture runs again alone")
                    logname(paths[0]).unlink(missing_ok=True)
                    for path in paths:
                        append(CASES, {"lane": "reset", "path": path, "case": "", "state": "retry"})
                    results = {path: attempt(slot, [path]) for path in paths}
                for path, value in results.items():
                    append(STATE / "done.jsonl", {"unit": path, "ok": value == 0, "code": value})
                    if value:
                        failed.append(path)
                say(f"{'FAIL' if any(results.values()) else 'PASS'} {group} fixtures={len(paths)} seconds={time.time() - start:.0f}")
        with futures.ThreadPoolExecutor(JOBS) as pool:
            for job in [pool.submit(worker, n) for n in range(JOBS)]:
                job.result()
    show(failed)


def tf_child(source, slot, mirror, *paths):
    import io
    import tarfile
    import prod_source_tests as prod
    from main_fu_registry import AWS_LOCK_SOURCE, prepare_offline_workspace
    tests, slot = rows_of(source), Path(slot)
    workspace, cache = slot / "w", slot / "c"
    cache.mkdir(exist_ok=True)
    if not workspace.exists():
        workspace.mkdir()
        prepare_offline_workspace(ROOT, workspace)
        archive = subprocess.run(["git", "--no-replace-objects", "-C", str(ROOT), "archive", "HEAD", *prod.SOURCES],
                                 check=True, capture_output=True, timeout=60).stdout
        with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as files:
            files.extractall(workspace, filter="data")
    lock = subprocess.run(["git", "--no-replace-objects", "-C", str(ROOT), "show", "HEAD:" + AWS_LOCK_SOURCE],
                          check=True, capture_output=True, timeout=60).stdout
    prod.run_directory(ROOT, workspace, {p: tests[p] for p in paths}, lock, os.environ["MAIN_FU_TERRAFORM_BINARY"],
                       Path(mirror), str(cache), recorder())
    (slot / "ok").write_text("ok", encoding="utf-8")


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    {"gate": gate, "fu": fu, "_fu": fu_child, "fu-tf": fu_tf, "py": py, "_py": py_child, "tf": tf,
     "_tf": tf_child}[sys.argv[1]](*sys.argv[2:])
