"""Search the objects that the refs of a local Git copy reach for values that look like credentials. Values are never printed.

PR Safety scans the tracked files of the current tree. This tool adds older commits, deleted files, commit messages and
tags, as far as the copy holds them. It runs on a copy that already exists, in an approved verification phase, and contacts
nothing. It uses the patterns of scripts/ci/safety_checks.py and adds rules for high-entropy assignments. A result names
the rule, the object, the path and a short digest of the value, so that two people can talk about it without the value.
    python3 cicd/contracts/history_scan.py <repository>

The report starts with its scope: the refs, the kinds and numbers of objects, and what was not searched. A copy that misses
branches, tags, pull request heads or older commits has a gap, and so has an object that is too large. Then the result is
INCOMPLETE, never clean. An approved fetch closes the gap, and the scan runs again:
    git fetch --unshallow --tags origin "+refs/heads/*:refs/remotes/origin/*" "+refs/pull/*/head:refs/remotes/pull/*"
Never searched: objects that no ref reaches, compressed or encrypted content, other repositories, logs and artifacts.
GitHub secret scanning also asks some issuers whether a value is still valid. That is a separate check of the Owner.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/ci"))
from safety_checks import SECRET_PATTERNS  # noqa: E402

LIMIT = 5_000_000
ASSIGNED = re.compile(r"(?i)\b(?:password|passwd|secret|token|api[_-]?key|app[_-]?key|private[_-]?key|client[_-]?secret)\b[\"']?\s*[:=]\s*[\"']([A-Za-z0-9+/_=.-]{20,200})[\"']")
MORE = [
    (re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"), "signed-token"),
    (re.compile(r"\b[a-z][a-z0-9+.-]*://[^/\s:@]{1,64}:[^/\s:@]{8,128}@[a-z0-9.-]+"), "password-in-address"),
    (re.compile(r"\"serial\":\s*\d+,\s*\"lineage\":\s*\"[0-9a-f-]{36}\""), "terraform-state"),
]
DUMMY = re.compile(r"(?i)example|fixture|sample|dummy|placeholder|synthetic|invalid|required|xxxx|0{8}|1234567890|\$\{")


def entropy(value):
    return -sum(n / len(value) * math.log2(n / len(value)) for n in (value.count(c) for c in set(value)))


def findings(text):
    """(rule, line number, short digest) of every hit. A repeated digest shows the same value in another place."""
    found = []
    for number, line in enumerate(text.splitlines(), 1):
        hits = [(name, match[0]) for pattern, name in [(p, n) for p, n in SECRET_PATTERNS] + MORE for match in pattern.finditer(line)]
        hits += [("assigned-value", match[1]) for match in ASSIGNED.finditer(line) if entropy(match[1]) >= 3.8 and not DUMMY.search(match[1])]
        found += [(name, number, hashlib.sha256(value.encode()).hexdigest()[:12]) for name, value in hits]
    return found


def git(repository, *arguments, data=None):
    return subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "-C", str(repository), *arguments], input=data, capture_output=True, check=True, timeout=900).stdout


def objects(repository):
    """(id, type, path) of every object that the refs of the copy reach, plus the commits and tags themselves."""
    named = git(repository, "rev-list", "--objects", "--all").decode("utf-8", "replace").splitlines()
    rows = [line.partition(" ")[::2] for line in named]
    kinds = git(repository, "cat-file", "--batch-check=%(objectname) %(objecttype) %(objectsize)", data="\n".join(name for name, _ in rows).encode() + b"\n")
    for (name, path), line in zip(rows, kinds.decode().splitlines(), strict=True):
        found, kind, size = line.split()
        if found != name:
            raise ValueError("object_order")
        if kind in ("blob", "commit", "tag"):
            yield name, kind, path, int(size)


def scope(repository):
    """What the copy holds. A missing kind of ref is a gap, because its commits are not in the result."""
    refs = git(repository, "for-each-ref", "--format=%(refname)").decode("utf-8", "replace").split()
    kinds = {"branches": ("refs/remotes/origin/",), "pull request heads": ("refs/remotes/pull/", "refs/pull/"), "tags": ("refs/tags/",)}
    found = {kind: sum(ref.startswith(starts) for ref in refs) for kind, starts in kinds.items()}
    # A repository without a tag is possible. A copy without its remote branches or pull request heads is not complete.
    gaps = [f"no {kind} in the copy" for kind in ("branches", "pull request heads") if not found[kind]]
    if git(repository, "rev-parse", "--is-shallow-repository").strip() != b"false":
        gaps.append("shallow copy: older commits are missing")
    if git(repository, "config", "--default", "", "--get", "remote.origin.partialclonefilter").strip():
        gaps.append("partial copy: some objects are missing")
    return {"refs": len(refs), **{kind.replace(" ", "_"): number for kind, number in found.items()}}, gaps


def scan(repository):
    """Findings in the scope of the copy. Everything that was not searched stands in the report and is never called clean."""
    seen, gaps = scope(repository)
    report = {"schema": "history-scan-v2", "scope": {**seen, "commits": 0, "annotated_tags": 0, "files": 0, "binary_files": 0},
              "not_searched": ["objects that no ref reaches", "compressed or encrypted content", "logs, artifacts and other repositories"],
              "findings": [], "gaps": gaps}
    for name, kind, path, size in objects(repository):
        report["scope"][{"commit": "commits", "tag": "annotated_tags", "blob": "files"}[kind]] += 1
        if size > LIMIT:
            report["gaps"].append(f"{name} {path}: larger than {LIMIT} bytes")
            continue
        data = git(repository, "cat-file", kind, name)
        # A binary file is searched as raw bytes. A value inside a compressed part stays invisible.
        report["scope"]["binary_files"] += kind == "blob" and b"\0" in data[:8192]
        for rule, line, seal in findings(data.decode("utf-8", "replace")):
            report["findings"].append({"rule": rule, "object": name, "type": kind, "path": path, "line": line, "value_sha256_12": seal})
    report["status"] = "FINDINGS" if report["findings"] else "INCOMPLETE" if report["gaps"] else "NO_FINDING_IN_SCOPE"
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("repository", type=Path)
    result = scan(parser.parse_args().repository)
    print(json.dumps(result, indent=1))
    raise SystemExit(result["status"] != "NO_FINDING_IN_SCOPE")
