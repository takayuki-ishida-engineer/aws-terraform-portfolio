"""Checks that GitHub CI does not run. Expected IDs come from data/additional.json, bound to the source bytes."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ElementTree

ROOT = Path.cwd().resolve()
CASES = Path(os.environ["P04_CASES"])
DATA = json.loads((Path(os.environ["P04_DATA"]) / "additional.json").read_text(encoding="utf-8"))


def record(lane, path, case, state):
    with open(CASES, "a", encoding="utf-8") as out:
        out.write(json.dumps({"lane": lane, "path": path, "case": case, "state": state}, sort_keys=True) + "\n")


def bytes_of(path, expected):
    raw = (ROOT / path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise SystemExit("bound bytes differ: " + path)
    return raw


def python(path):
    """One stand-alone unittest file in its own directory: exact IDs, no skip."""
    row = DATA["python"][path]
    bytes_of(path, row["sha256"])
    file = ROOT / path
    os.chdir(file.parent)
    sys.path[0:0] = [str(file.parent)]
    suite = unittest.defaultTestLoader.loadTestsFromName(file.stem)
    if unittest.defaultTestLoader.errors:
        raise SystemExit("\n".join(unittest.defaultTestLoader.errors))

    def flat(group):
        for item in group:
            yield from flat(item) if isinstance(item, unittest.TestSuite) else [item]
    found = sorted(".".join(t.id().split(".")[-2:]) for t in flat(suite))
    if found != row["tests"]:
        raise SystemExit(f"test IDs differ: {found} != {row['tests']}")

    class Result(unittest.TextTestResult):
        def startTest(self, test):
            super().startTest(test)
            self.good = False

        def addSuccess(self, test):
            super().addSuccess(test)
            self.good = True

        def stopTest(self, test):
            super().stopTest(test)
            record("add-python", path, ".".join(test.id().split(".")[-2:]), "pass" if self.good else "fail")
    result = unittest.TextTestRunner(stream=sys.stdout, verbosity=2, resultclass=Result).run(suite)
    if not result.wasSuccessful() or result.skipped or result.expectedFailures or result.testsRun != len(row["tests"]):
        raise SystemExit("tests failed or were skipped")


def prometheus(which):
    """promtool with the spec of rules.yaml, as the header of rules_test.yaml says."""
    sys.path.insert(0, str(ROOT / "kubernetes/vendor/pyyaml"))
    import yaml
    row = DATA["prometheus"]
    rules = yaml.safe_load(bytes_of(row["rules"]["path"], row["rules"]["sha256"]).decode("utf-8"))
    if which == "original":
        text = bytes_of(row["tests"]["path"], row["tests"]["sha256"]).decode("utf-8")
    else:
        text = (Path(os.environ["P04_DATA"]) / "prometheus_added.yaml").read_text(encoding="utf-8")
    cases = [(f"group{n}", t["alertname"], t["eval_time"]) for n, g in enumerate(yaml.safe_load(text)["tests"]) for t in g["alert_rule_test"]]
    if len(cases) != row["count"][which]:
        raise SystemExit("number of expectations differs")
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        (work / "rules-under-test.yaml").write_text(yaml.safe_dump(rules["spec"], sort_keys=False), encoding="utf-8")
        (work / "rules_test.yaml").write_text(text, encoding="utf-8")
        good = True
        for arguments in (["check", "rules", "rules-under-test.yaml"], ["test", "rules", "rules_test.yaml"]):
            done = subprocess.run([os.environ["P04_PROMTOOL"], *arguments], cwd=work, text=True, capture_output=True, timeout=120)
            print(done.stdout + done.stderr)
            good = good and done.returncode == 0
    for case in cases:
        record("prometheus", row["tests"]["path"] if which == "original" else "data/prometheus_added.yaml", ":".join(case),
               "pass" if good else "fail")
    if not good:
        raise SystemExit("promtool refused the rules or an expectation (the output names the expectation)")


def java(which):
    """The Dockerfile's offline build with the Maven repository of the supply phase, in a private copy."""
    row = DATA["java"]
    repository = Path(os.environ["P04_M2_DOCKER" if which == "dockerfile" else "P04_M2_FULL"])
    if not repository.is_dir():
        raise SystemExit("P04_BLOCKED maven repository was not supplied: " + str(repository))
    with tempfile.TemporaryDirectory(dir=os.environ["P04_BIG"]) as directory:
        work = Path(directory)
        archive = subprocess.run(["git", "-C", str(ROOT), "archive", "HEAD", row["path"]], check=True, capture_output=True).stdout
        subprocess.run(["tar", "-x", "-C", str(work)], input=archive, check=True)
        shutil.copytree(repository, work / "m2")
        project = work / row["path"]
        done = subprocess.run([os.environ["P04_MVN"], "--batch-mode", "--no-transfer-progress", "--offline",
                               "-Dmaven.repo.local=" + str(work / "m2"), "verify"], cwd=project, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=900)
        print(done.stdout[-20000:])
        seen = {}
        for report in sorted((project / "target/surefire-reports").glob("TEST-*.xml")):
            for case in ElementTree.parse(report).getroot().iter("testcase"):
                bad = [c.tag for c in case if c.tag in ("failure", "error", "skipped")]
                seen[case.get("name").split("(")[0]] = "fail" if bad else "pass"
        for name in row["tests"]:
            record("java-" + which, row["path"], name, seen.get(name, "fail"))
        jar = (project / "target/sample-api.jar").is_file()
        print(json.dumps({"exit": done.returncode, "jar": jar, "tests": seen}, sort_keys=True))
        if done.returncode or not jar or sorted(seen) != sorted(row["tests"]) or set(seen.values()) != {"pass"}:
            raise SystemExit("Maven verify failed, or the exact tests did not all pass")


# --- static check of the 23 fixtures that need a vendor provider without an approved lock -------------------------------

def strip(text):
    """Blank HCL comments, keep strings."""
    return re.sub(r'"(?:\\.|[^"\\\n])*"|#[^\n]*|//[^\n]*|/\*.*?\*/', lambda m: m[0] if m[0][0] == '"' else " ", text, flags=re.S)


def blocks(text, header):
    """(labels, body) of every top-level or nested block whose header matches."""
    for match in re.finditer(r"(?m)^[ \t]*" + header + r"\s*\{", text):
        depth, index, quoted = 1, match.end(), False
        while depth and index < len(text):
            char = text[index]
            if quoted:
                if char == "\\":
                    index += 1
                elif char == '"':
                    quoted = False
            elif char == '"':
                quoted = True
            elif char in "{}":
                depth += 1 if char == "{" else -1
            index += 1
        yield match.groups(), text[match.end():index - 1]


def keys(body):
    """Attribute names on the first level of a block body."""
    found, depth, quoted, line = set(), 0, False, ""
    for char in body + "\n":
        if quoted:
            quoted = char != '"'
            continue
        if char == '"':
            quoted = True
        elif char in "{[(":
            depth += 1
        elif char in "}])":
            depth -= 1
        elif char == "\n":
            line = "" if depth == 0 else line
        elif depth == 0:
            line += char
            match = re.fullmatch(r"\s*([A-Za-z_][\w-]*)\s*=", line)
            if match:
                found.add(match[1])
    return found


def configuration(directory):
    """Variables, outputs, sources, providers and resources of one directory, native and JSON syntax."""
    result = {"variables": {}, "outputs": set(), "sources": set(), "providers": set()}
    for path in sorted(directory.iterdir()):
        if path.name.endswith(".tf.json"):
            data = json.loads(path.read_text(encoding="utf-8"))

            def items(value):
                return value if isinstance(value, list) else [value] if value else []
            for part in items(data.get("variable")):
                result["variables"].update({k: "default" in (v[0] if isinstance(v, list) else v) for k, v in part.items()})
            for part in items(data.get("output")):
                result["outputs"].update(part)
            for part in items(data.get("module")):
                result["sources"].update((v[0] if isinstance(v, list) else v)["source"] for v in part.values())
            for part in items(data.get("terraform")):
                for need in items(part.get("required_providers")):
                    result["providers"].update(k for k in need if not k.startswith("//"))
        elif path.name.endswith(".tf"):
            text = strip(path.read_text(encoding="utf-8"))
            for (name,), body in blocks(text, r'variable\s+"([^"]+)"'):
                result["variables"][name] = "default" in keys(body)
            result["outputs"].update(name for (name,), _ in blocks(text, r'output\s+"([^"]+)"'))
            for _, body in blocks(text, r'module\s+"([^"]+)"'):
                source = re.search(r'(?m)^\s*source\s*=\s*"([^"]+)"', body)
                result["sources"].add(source[1] if source else "?")
            for _, body in blocks(text, r"()required_providers"):
                result["providers"].update(keys(body))
    return result


def static():
    """Stronger than the registry's own rule, still no execution: such a fixture stays 'not run' in the report."""
    failed = 0
    for path, row in DATA["static"].items():
        problems = []
        text = strip(bytes_of(path, row["sha256"]).decode("utf-8"))
        root = (ROOT / path).parent.parent
        own, queue, seen, providers = configuration(root), [root], set(), set()
        while queue:
            directory = queue.pop()
            if directory in seen:
                continue
            seen.add(directory)
            if not directory.is_dir():
                problems.append("module source is missing: " + str(directory))
                continue
            part = configuration(directory)
            providers |= part["providers"]
            for source in part["sources"]:
                if source.startswith("."):
                    queue.append((directory / source).resolve())
                else:
                    problems.append("module source is not local: " + source)
        mocks = {name for (name,), _ in blocks(text, r'mock_provider\s+"([^"]+)"')}
        if re.search(r'(?m)^\s*provider\s+"', text):
            problems.append("real provider block")
        if providers - mocks:
            problems.append("provider without a mock: " + ",".join(sorted(providers - mocks)))
        runs = [(name, body) for (name,), body in blocks(text, r'run\s+"([^"]+)"')]
        if sorted(n for n, _ in runs) != row["tests"]:
            problems.append("run names differ")
        shared = set()
        for _, body in blocks(re.sub(r"(?s)\nrun\s+\".*", "\n", text), r"()variables"):
            shared |= keys(body)
        for name, body in runs:
            given = set(shared)
            for _, inner in blocks(body, r"()variables"):
                given |= keys(inner)
            if re.findall(r"(?m)^\s*command\s*=\s*(\w+)", body) != ["plan"]:
                problems.append(name + ": command is not plan")
            if re.search(r"(?m)^\s*module\s*\{", body):
                problems.append(name + ": another module under test")
            unknown = given - set(own["variables"])
            lacking = {v for v, default in own["variables"].items() if not default} - given
            if unknown:
                problems.append(f"{name}: undeclared variables {sorted(unknown)}")
            if lacking:
                problems.append(f"{name}: required variables not set {sorted(lacking)}")
            for output in set(re.findall(r"\boutput\.([A-Za-z_]\w*)", body)) - own["outputs"]:
                problems.append(f"{name}: undeclared output {output}")
            for expected in re.findall(r"expect_failures\s*=\s*\[([^\]]*)\]", body):
                for variable in set(re.findall(r"\bvar\.([A-Za-z_]\w*)", expected)) - set(own["variables"]):
                    problems.append(f"{name}: expect_failures names the undeclared variable {variable}")
        record("static-only", path, "static-shape", "fail" if problems else "pass")
        print("FAIL" if problems else "PASS", path, "; ".join(problems))
        failed += bool(problems)
    if failed or len(DATA["static"]) != DATA["static_count"]:
        raise SystemExit(f"{failed} static-only fixture(s) have a problem")


if __name__ == "__main__":
    {"python": python, "prometheus": prometheus, "java": java, "static": static}[sys.argv[1]](*sys.argv[2:])
