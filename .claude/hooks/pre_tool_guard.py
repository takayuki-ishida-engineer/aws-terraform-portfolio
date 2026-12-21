#!/usr/bin/env python3
"""Deterministic PreToolUse guard for Claude Code sessions in this repository.

Reads one hook event (JSON object) on stdin and prints nothing for a call that may fall
through to the normal permission system. Otherwise it prints one official PreToolUse
decision: "deny" for absolute prohibitions, malformed or ambiguous input and unknown
tools, and "ask" for scoped governance-file changes, which still need the exact
Owner-approved scope. It never prints "allow", so it never overrides native permissions.

The repository root comes from this file's location, never from the event. The event cwd
is used only to resolve relative tool paths. Standard library only; no network, no LLM
call. Only bounded public ledger inputs are read for exact projection edits. This is defense in depth, not a sandbox: the
Bash checks are conservative text rules, not a shell parser.

    python3 .claude/hooks/pre_tool_guard.py --self-test
"""
from datetime import datetime, timezone
from hashlib import sha256
import stat
import fnmatch
import json
import os
import re
import shlex
import sys
from pathlib import Path, PurePosixPath

REPO = Path(__file__).resolve().parents[2]

# Sensitive file names: never read, written or handed to a shell command.
SENSITIVE_NAMES = ("*.tfstate", "*.tfstate.*", "*.tfplan", "*.tfplan.*", "tfplan", "planout", "plan.out",
                   ".terraform.tfstate.lock.info", "local.auto.tfvars", "local.auto.tfvars.json",
                   "*.local.tfvars", "*.local.tfvars.json", "*.tfbackend", "backend_override.tf",
                   "backend_override.tf.json", ".env", ".env.*", "*.pem", "*.key", "*.p12", "*.pfx", "*.jks",
                   "*.keystore", "id_rsa", "id_ed25519", "id_ecdsa", ".netrc", ".git-credentials")
SENSITIVE_DIRS = (".aws", ".ssh", ".gnupg", ".docker", ".kube", ".config/gh")  # under the home directory

# Governance files: file-tool edits ASK (exact scoped approval); shell mutation is DENIED.
PROTECTED = ("AGENTS.md", "CLAUDE.md", ".claude/**", ".github/**", "scripts/ci/**",
             "scripts/repository-hygiene/**", "scripts/local-workflow/**", "scripts/emulator-verification/**",
             "scripts/emulator-rehearsal/**", "scripts/emulator-evidence/**", "scripts/aws-policy-validation/**",
             "scripts/terraform-testing/isolated_root.py", "tests/expected-counts.json",
             "docs/portfolio-verification-policy.md", "docs/policy-v14-2-alignment.md",
             "docs/step1-audit-report.md", "docs/step2-emulator-rehearsals.md", "docs/step3/**",
             "docs/evidence/**", ".terraform.lock.hcl", "**/.terraform.lock.hcl", "kubernetes/dependencies.lock.json",
             "kubernetes/images.lock.json", "kubernetes/vendor/**", ".gitignore", ".gitattributes",
             ".editorconfig")
EVIDENCE = "docs/evidence/**"  # append-only: an existing file is never edited

EDIT_TOOLS = {"Edit": "file_path", "Write": "file_path", "MultiEdit": "file_path", "NotebookEdit": "notebook_path"}
READ_TOOLS = {"Read", "Grep", "Glob"}
KNOWN_TOOLS = set(EDIT_TOOLS) | READ_TOOLS | {"Bash"}

SEG = r"(?:^|[;&|(`]|\n|\$\()\s*(?:sudo\s+|command\s+|exec\s+|time\s+|nohup\s+)*"
SECRET_VAR = re.compile(r"\$\{?[A-Za-z0-9_]*(?:SECRET|TOKEN|PASSWORD|PASSWD|ACCESS_KEY|SESSION|API_KEY|CREDENTIAL)"
                        r"[A-Za-z0-9_]*\b|\$\{?AWS_[A-Z0-9_]+")
BASH_DENY = (
    (re.compile(r"\bgit\s+push\b[^;&|\n]*(?:\s|:)(?:refs/heads/)?main(?:\s|$|[;&|)])"), "push to main"),
    (re.compile(r"\bgit\s+push\b[^;&|\n]*(?:\s--force(?:-with-lease|-if-includes)?\b|\s-[a-zA-Z]*f\b|\s\+\S)"),
     "force push (including force-with-lease)"),
    (re.compile(r"\bgit\s+push\b[^;&|\n]*(?:\s--delete\b|\s-d\b|\s:\S)"), "remote branch or tag deletion"),
    (re.compile(SEG + r"gh\s+(?:pr\s+merge|repo\s+(?:delete|edit|rename|archive)|release\s+delete|secret|variable|"
                r"ruleset|auth\s+token)\b"), "Owner-only GitHub operation or credential access"),
    (re.compile(SEG + r"gh\s+api\b[^;&|\n]*(?:-X|--method)\s*(?!GET\b)[A-Z]"), "mutating GitHub API call"),
    (re.compile(SEG + r"git\s+(?:reset\s+--hard|clean\s+-[a-zA-Z]*[fdx]|branch\s+-[a-zA-Z]*[dD]\b|tag\s+-d\b|"
                r"update-ref\s+-d|reflog\s+(?:expire|delete)|filter-branch|filter-repo|gc\s+--prune)"),
     "destructive Git operation"),
    (re.compile(SEG + r"(?:aws|aws-vault|aws-sso|sam|cdk|eksctl|copilot)\s"), "real AWS / AWS SSO / STS / API operation"),
    (re.compile(r"\bboto3\b|\bbotocore\b"), "direct AWS SDK use"),
    (re.compile(SEG + r"(?:terraform|tofu)\b[^;&|\n]*\s(?:plan|apply|destroy|import|refresh|taint|untaint|"
                r"force-unlock|state|output|console|login|logout)\b"), "Terraform plan/apply/destroy/import or State access"),
    (re.compile(SEG + r"kubectl\b(?![^;&|\n]*\s--client\b)"), "Kubernetes / EKS cluster operation"),
    (re.compile(SEG + r"helm\s+(?:install|upgrade|uninstall|delete|rollback|push|test|registry)\b"),
     "Helm cluster or registry operation"),
    (SECRET_VAR, "credential or secret environment value"),
    (re.compile(SEG + r"(?:printenv|env|set|export\s+-p|declare\s+-x)\s*(?:$|[;&|)])"), "environment dump"),
    (re.compile(r"/proc/[^\s/]+/environ|\.aws/credentials|\.aws/config|\.config/gh|\.git-credentials|\.netrc|"
                r"\bgit\s+credential\b|\.ssh/"), "credential store access"),
    (re.compile(SEG + r"rm\s+-[a-zA-Z]*[rRf][a-zA-Z]*\s+(?:--\s+)?(?:/|~|\$HOME|\.|\.\.|\*)\s*(?:$|[;&|)])"),
     "recursive delete of a root, home or working directory"),
)
BASH_ASK = (
    (re.compile(SEG + r"(?:git\s+(?:apply|am)\b|patch\b)"), "opaque patch application; confirm the exact target files"),
)
# Commands that can read file contents (used with sensitive names) or mutate files (used with protected paths).
READERS = r"(?:cat|tac|less|more|head|tail|cp|mv|scp|rsync|base64|xxd|od|hexdump|strings|grep|egrep|rg|awk|sed|cut|" \
          r"sort|uniq|diff|cmp|jq|yq|tar|zip|gzip|openssl|curl|wget|nc|vi|vim|nano|source|\.|python3?|perl|ruby|node|php)"
MUTATORS = r"(?:rm|mv|cp|ln|install|rsync|tee|truncate|dd|chmod|chown|touch|unlink|shred|mkdir|rmdir|sed\s+[^;&|\n]*-i|" \
           r"perl\s+[^;&|\n]*-[a-zA-Z]*i|git\s+(?:rm|mv|checkout\s+[^;&|\n]*--|restore|update-index))"
INTERP_INLINE = r"(?:python3?|perl|ruby|node|php|bash|sh|zsh)\s+(?:-[a-zA-Z]*[ce]\b|-\s|<<|$)"


def decision(kind, reason):
    return kind, "repository guard: " + reason


def is_sensitive(path):
    name = PurePosixPath(path).name
    if any(fnmatch.fnmatchcase(name, pattern) for pattern in SENSITIVE_NAMES):
        return True
    home = os.path.expanduser("~")
    return any(path == os.path.join(home, d) or path.startswith(os.path.join(home, d) + os.sep) for d in SENSITIVE_DIRS)


def protected(rel):
    return any(fnmatch.fnmatchcase(rel, pattern) or (pattern.endswith("/**") and rel == pattern[:-3])
               for pattern in PROTECTED)


def repo_relative(path):
    try:
        return Path(path).relative_to(REPO).as_posix()
    except ValueError:
        return None


def resolve_paths(raw, cwd):
    """Return (lexical, resolved) absolute paths; raise ValueError when invalid or ambiguous."""
    if not isinstance(raw, str) or not raw or "\x00" in raw or len(raw) > 4096:
        raise ValueError("invalid path")
    expanded = os.path.expanduser(raw)
    if not os.path.isabs(expanded):
        if not isinstance(cwd, str) or not os.path.isabs(cwd) or "\x00" in cwd:
            raise ValueError("relative path without an absolute cwd")
        expanded = os.path.join(cwd, expanded)
    lexical = os.path.normpath(expanded)
    resolved = str(Path(expanded).resolve(strict=False))  # resolve symlinks before collapsing parent traversal
    return lexical, resolved


EXPECTED_FILES = 23
NEXT_RUN = 11
RECOVERY_TIME = "2026-12-21T01:27:35Z"
LEDGER = "docs/evidence/emulator-runs/"
SNAPSHOT = "actions-runs.json"
INDEX = "index.md"
REHEARSAL = ".github/workflows/aws-emulator-rehearsal.yml"
# W0-G3-20 only. The two columns identify the pre-recovery and recovered
# projections. The second transition is limited to one subsequent main push.
PROJECTIONS = {
    SNAPSHOT: ("e8d1b4503a169e0f97daae0408e040aa9116b43281306f9270193a25ea5c9a84",
               "a668bb5b5059e905f4386b605d3c8f9b4846d1eb498df9a2bb687f9f87e71cd5"),
    INDEX: ("2fce7eda23e22d867fe66d280440390e2b69c18f01b0adc0855ad391cb29ab9b",
            "d3478e2611011d006b0044592aa0379b62ed514513f79ec0dcfee9337fc28c09"),
}
RECOVERED = "2b2fdbd4fd46736c4082d06b8f5c17192a78bbcccd9d4fd82492921327f5f033"
HARVEST = "fc1a1cc40504933b5ab193b3933cb6c548b9383e78fd2129c5cedff80aa6d0a3"


def pinned_read(relative):
    """Read bounded public ledger inputs only, without following aliases."""
    path = REPO / relative
    if path.resolve(strict=True) != path or any(p.is_symlink() for p in path.parents):
        raise ValueError("ledger alias")
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as source:
        info = os.fstat(source.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > 131072:
            raise ValueError("unsafe ledger input")
        data = source.read(131073)
        if len(data) != info.st_size:
            raise ValueError("ledger size")
        return data


def ledger_projection(name, data):
    """Only full-file Edit proposals. Independent review still verifies GitHub provenance."""
    if set(data) != {"file_path", "old_string", "new_string"} or data["file_path"] != str(REPO / (LEDGER + name)):
        return False
    old = pinned_read(LEDGER + name)
    new = data["new_string"].encode()
    if old != data["old_string"].encode() or not new or len(new) > 65536:
        return False
    phase = PROJECTIONS[name].index(sha256(old).hexdigest())
    if name == SNAPSHOT and sha256(pinned_read(LEDGER + INDEX)).hexdigest() != PROJECTIONS[INDEX][phase]:
        return False
    if phase == 0 and sha256(new).hexdigest() != PROJECTIONS[name][1]:
        return False

    # Execute only the exact reviewed validator bytes, never candidate modules
    # from the import path. No log harvesting or Git subprocess is invoked.
    code = pinned_read("scripts/emulator-evidence/harvest.py")
    if sha256(code).hexdigest() != HARVEST:
        return False
    tool = {"__name__": "ledger_validator"}
    exec(compile(code, "harvest.py", "exec"), tool)
    entries, manifest, additions = {}, [], []
    files = sorted((REPO / LEDGER).glob("*.json"))
    if len(files) != EXPECTED_FILES + phase:
        return False
    for path in files:
        if path.name == SNAPSHOT:
            continue
        if not re.fullmatch(r"[1-9][0-9]*-attempt-[1-9][0-9]*[.]json", path.name):
            return False
        raw = pinned_read(LEDGER + path.name)
        entry = json.loads(raw, object_pairs_hook=unique_pairs)
        tool["validate"](entry, path.name)
        run = entry["run"]
        if any(type(run[k]) is not int for k in ("id", "attempt", "number")):
            return False
        key = run["id"], run["attempt"]
        if key in entries:
            return False
        entries[key] = entry
        if entry["workflow"]["file"] == REHEARSAL and run["number"] == NEXT_RUN:
            if (run["event"] != "push" or run["head_branch"] != "main" or run["attempt"] != 1
                    or not run["actor_is_repository_owner"] or not run["triggering_actor_is_repository_owner"]
                    or entry["harvest"]["registration"] != "regular"):
                return False
            additions.append(run)
        else:
            manifest.append(path.name + "=" + sha256(raw).hexdigest() + "\n")
    if len(additions) != phase or sha256("".join(manifest).encode()).hexdigest() != RECOVERED:
        return False
    raw = new if name == SNAPSHOT else pinned_read(LEDGER + SNAPSHOT)
    snapshot = json.loads(raw, object_pairs_hook=unique_pairs)
    if not phase:
        if sha256(raw).hexdigest() != PROJECTIONS[SNAPSHOT][1]:
            return False
    else:
        run, = additions
        stamp = snapshot["retrieved_at"]
        if not (RECOVERY_TIME < run["created_at"] <= run["updated_at"] <= stamp <= datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                and datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ").strftime("%Y-%m-%dT%H:%M:%SZ") == stamp):
            return False
        rows = snapshot["workflows"][REHEARSAL]
        item = {k: run[k] for k in ("id", "attempt", "number", "event", "head_branch", "head_sha",
                                    "status", "conclusion", "created_at")}
        rows[0] = item
        if len(rows) != NEXT_RUN or raw != serialize_snapshot(snapshot):
            return False
        # Removing the sole new row and restoring the previous retrieval time
        # must reproduce the entire approved snapshot byte for byte.
        previous = json.loads(raw)
        previous["workflows"][REHEARSAL].pop(0)
        previous["retrieved_at"] = RECOVERY_TIME
        if sha256(serialize_snapshot(previous)).hexdigest() != PROJECTIONS[SNAPSHOT][1]:
            return False
    problems = tool["reconcile"](snapshot, entries)
    if any(v for k, v in problems.items() if k != "log_unavailable"):
        return False
    return name == SNAPSHOT or new == tool["render_index"](entries, snapshot, problems).encode()


def unique_pairs(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("duplicate field")
    return dict(pairs)


def serialize_snapshot(snapshot):
    return (json.dumps(snapshot, indent=2) + "\n").encode()


def classify_path(tool, raw, cwd, data=None):
    lexical, resolved = resolve_paths(raw, cwd)
    if is_sensitive(lexical) or is_sensitive(resolved):
        return decision("deny", "state, plan, key, credential or local value file: " + PurePosixPath(raw).name)
    if tool in READ_TOOLS:
        return None
    for candidate in (lexical, resolved):
        rel = repo_relative(candidate)
        if rel is None:
            continue
        if tool == "Edit" and rel in (LEDGER + SNAPSHOT, LEDGER + INDEX):
            if lexical == resolved == raw and ledger_projection(Path(rel).name, data):
                return decision("ask", "protected governance file " + rel + "; reviewed ledger projection only")
            return decision("deny", "unverified ledger projection")
        if fnmatch.fnmatchcase(rel, EVIDENCE) and os.path.lexists(candidate):
            return decision("deny", "existing evidence is append-only: " + rel)
    for candidate in (lexical, resolved):
        rel = repo_relative(candidate)
        if rel is not None and protected(rel):
            return decision("ask", "protected governance file " + rel + "; proceed only within the exact "
                            "Owner-approved scope (approval is not a policy waiver)")
    return None


def shell_paths(words, cwds):
    """Conservative literal candidates, not shell expansion or a shell parser."""
    for word in words:
        if not word or word.startswith("-") or word in (";", "&&", "||", "|", "&"):
            continue
        for cwd in cwds:
            yield from resolve_paths(word, cwd)


def ledger_alias(path):
    if not os.path.isfile(path) or os.stat(path).st_nlink <= 1:
        return False
    return any(os.path.samefile(path, entry) for entry in (REPO / LEDGER).iterdir())


def protected_path(paths):
    for path in paths:
        rel = repo_relative(path)
        if ledger_alias(path):
            return LEDGER
        if rel is not None and protected(rel):
            return rel
    return None


def git_push_boundary(words):
    """Recognize explicit literal git push forms; native permissions still apply."""
    separators = (";", "&&", "||", "|", "&", "(", ")", ">", ">>", "<", "\n")
    for i, word in enumerate(words):
        if PurePosixPath(word).name != "git":
            continue
        segment = []
        for token in words[i + 1:]:
            if token in separators:
                break
            segment.append(token)
        # Skip recognized global options and their values. An unrecognized global
        # option is ambiguous and is not accepted for a detected push operation.
        j = 0
        while j < len(segment) and segment[j].startswith("-"):
            option = segment[j]
            if option in ("-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env"):
                j += 2
            elif option in ("--no-pager", "--paginate", "--literal-pathspecs", "--no-optional-locks") or option.startswith(("--git-dir=", "--work-tree=", "--namespace=", "--config-env=")):
                j += 1
            else:
                if "push" in segment[j:]:
                    return decision("deny", "unrecognized git push option")
                break
        if j >= len(segment) or segment[j] != "push":
            continue
        if any(a in ("-c", "--config-env", "--namespace", "--git-dir", "--work-tree") or
               a.startswith(("--config-env=", "--namespace=", "--git-dir=", "--work-tree=")) for a in segment[:j]):
            return decision("deny", "git push cannot override repository or Git configuration")
        args = segment[j + 1:]
        if any(a.startswith(("+", ":", "--force", "--delete", "--all", "--mirror", "--tags", "--follow-tags", "--prune")) or
               a.startswith("-") and not a.startswith("--") and any(c in a[1:] for c in "fd") for a in args):
            return decision("deny", "force, delete or broad git push")
        supported = {"-u", "--set-upstream", "-n", "--dry-run", "--porcelain", "-v", "--verbose",
                     "-q", "--quiet", "--atomic", "--progress"}
        if any(a.startswith("-") and a not in supported for a in args):
            return decision("deny", "unsupported git push option")
        positional = [a for a in args if not a.startswith("-")]
        if len(positional) != 2:
            return decision("deny", "git push requires one explicit remote and destination ref")
        ref = positional[1]
        destination = ref.rsplit(":", 1)[-1]
        if (destination in ("main", "refs/heads/main", "HEAD", "@") or not destination or
                (destination.startswith("refs/") and not destination.startswith("refs/heads/")) or
                any(c in ref for c in "$`*?[]{}") or ref.count(":") > 1):
            return decision("deny", "protected or ambiguous git push destination")
    return None


def classify_bash(command, cwd):
    if not isinstance(command, str) or not command.strip() or "\x00" in command:
        raise ValueError("missing or invalid command")
    if not isinstance(cwd, str) or not os.path.isabs(cwd) or "\x00" in cwd:
        raise ValueError("invalid Bash cwd")
    for pattern, reason in BASH_DENY:
        if pattern.search(command):
            return decision("deny", reason)
    lexer = shlex.shlex(command, posix=True, punctuation_chars=";&|<>()")
    lexer.whitespace_split = True
    lexer.commenters = ""
    words = list(lexer)
    git_result = git_push_boundary(words)
    if git_result:
        return git_result
    # The regex supplements shlex for literal paths embedded in inline source.
    # No shell expansion is performed. Include literal cd destinations as possible
    # working directories; unknown destinations cannot authorize a file mutation.
    names = words + re.findall(r"[A-Za-z0-9_./~${}\-]+", command)
    mutates = bool(re.search(SEG + MUTATORS, command) or re.search(SEG + INTERP_INLINE, command) or
                   re.search(SEG + r"find\b[^;&|\n]*(?:-delete|-exec(?:dir)?)\b", command))
    reads = bool(re.search(SEG + READERS + r"\b", command))
    redirect_ops = {">", ">>", ">|", "&>", "&>>", ">&", "<", "<>", "<&"}
    cwds = {cwd}
    for i, word in enumerate(words):
        if word not in ("cd", "pushd", "popd"):
            continue
        target = words[i + 1] if i + 1 < len(words) else ""
        if word == "popd" or not target or target.startswith("-") or any(c in target for c in "$`*?[]{}"):
            if mutates or reads or redirect_ops.intersection(words):
                return decision("deny", "ambiguous shell working directory for file operation")
            continue
        cwds.update(path for path in shell_paths([target], tuple(cwds)))
        if len(cwds) > 32:
            return decision("deny", "too many possible shell working directories")
    for i, word in enumerate(words):
        if word not in redirect_ops:
            continue
        target = words[i + 1] if i + 1 < len(words) else ""
        if word in (">&", "<&") and (target.isdecimal() or target == "-"):
            continue
        if not target or target in redirect_ops or any(c in target for c in "$`*?[]{}"):
            return decision("deny", "ambiguous shell redirection target")
        paths = list(shell_paths([target], cwds))
        if any(is_sensitive(path) for path in paths):
            return decision("deny", "sensitive shell redirection target")
        if word not in ("<", "<&") and protected_path(paths):
            return decision("deny", "shell write to protected file (use a file-edit tool within approved scope)")
    if mutates or reads:
        paths = list(shell_paths(names, cwds))
        if any(is_sensitive(path) for path in paths):
            return decision("deny", "state, plan, key, credential or local value file in a shell command")
        if mutates and protected_path(paths):
            return decision("deny", "shell mutation of protected file (use a file-edit tool within approved scope)")
    for pattern, reason in BASH_ASK:
        if pattern.search(command):
            return decision("ask", reason)
    return None

def decide(event):
    if not isinstance(event, dict):
        raise ValueError("event is not an object")
    tool, data = event.get("tool_name"), event.get("tool_input")
    if not isinstance(tool, str) or not tool or not isinstance(data, dict):
        raise ValueError("missing tool_name or tool_input")
    if tool not in KNOWN_TOOLS:
        return decision("deny", "unknown tool routed to the guard: " + tool[:64])
    cwd = event.get("cwd", str(REPO))
    if tool == "Bash":
        return classify_bash(data.get("command"), cwd)
    if tool in EDIT_TOOLS:
        raw = data.get(EDIT_TOOLS[tool])
        lexical, resolved = resolve_paths(raw, cwd)
        if ledger_alias(lexical) or ledger_alias(resolved):
            return decision("deny", "ledger alias")
        return classify_path(tool, raw, cwd, data)
    if tool == "Read":
        return classify_path(tool, data.get("file_path"), cwd)
    if tool == "Grep":
        if not isinstance(data.get("pattern"), str):
            raise ValueError("missing Grep pattern")
        glob = data.get("glob")
        if glob is not None and (not isinstance(glob, str) or is_sensitive(glob) or any(
                fnmatch.fnmatchcase(PurePosixPath(glob).name, s) or s.lstrip("*") in glob for s in SENSITIVE_NAMES
                if s.startswith("*."))):
            return decision("deny", "search targets state, plan, key or credential files")
        return classify_path(tool, data["path"], cwd) if data.get("path") is not None else None
    if not isinstance(data.get("pattern"), str):  # Glob
        raise ValueError("missing Glob pattern")
    return None  # Glob lists names only


def evaluate(text):
    try:
        return decide(json.loads(text, object_pairs_hook=unique_pairs))
    except Exception as error:  # malformed, ambiguous or unexpected input never falls through
        return decision("deny", "invalid or unverifiable hook input (" + type(error).__name__ + ")")


def emit(result):
    if result:
        kind, reason = result
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": kind,
                                                 "permissionDecisionReason": reason}}))


def self_test():
    root, out = str(REPO), "/tmp/claude-guard-self-test"
    cases = [
        ({"tool_name": "Bash", "tool_input": {"command": "git push -u origin claude/harness-optimization"}}, None),
        ({"tool_name": "Bash", "tool_input": {"command": "git push origin HEAD:main"}}, "deny"),
        ({"tool_name": "Bash", "tool_input": {"command": "git push --force-with-lease origin x"}}, "deny"),
        ({"tool_name": "Bash", "tool_input": {"command": "cd a && gh pr merge 1"}}, "deny"),
        ({"tool_name": "Bash", "tool_input": {"command": "terraform apply"}}, "deny"),
        ({"tool_name": "Bash", "tool_input": {"command": "terraform test -no-color"}}, None),
        ({"tool_name": "Bash", "tool_input": {"command": "aws s3 ls"}}, "deny"),
        ({"tool_name": "Bash", "tool_input": {"command": "env"}}, "deny"),
        ({"tool_name": "Bash", "tool_input": {"command": "head x/terraform.tfstate"}}, "deny"),
        ({"tool_name": "Bash", "tool_input": {"command": "tee CLAUDE.md < x"}}, "deny"),
        ({"tool_name": "Bash", "tool_input": {"command": "python3 scripts/ci/impact.py check"}}, None),
        ({"tool_name": "Bash", "tool_input": {"command": "git diff --cached --name-status"}}, None),
        ({"tool_name": "Bash", "tool_input": {"command": "git apply x.patch"}}, "ask"),
        ({"tool_name": "Edit", "tool_input": {"file_path": "AGENTS.md"}, "cwd": root}, "ask"),
        ({"tool_name": "Edit", "tool_input": {"file_path": "../CLAUDE.md"}, "cwd": root + "/docs"}, "ask"),
        ({"tool_name": "Edit", "tool_input": {"file_path": root + "/docs/evidence/emulator-runs/index.md"}}, "deny"),
        ({"tool_name": "Write", "tool_input": {"file_path": root + "/infra/a/local.auto.tfvars"}}, "deny"),
        ({"tool_name": "Edit", "tool_input": {"file_path": root + "/infra/modules/vpc/main.tf"}}, None),
        ({"tool_name": "Write", "tool_input": {"file_path": out + "/notes.md"}}, None),
        ({"tool_name": "Read", "tool_input": {"file_path": out + "/.env"}}, "deny"),
        ({"tool_name": "Read", "tool_input": {"file_path": root + "/AGENTS.md"}}, None),
        ({"tool_name": "Grep", "tool_input": {"pattern": "x", "glob": "**/*.tfstate"}}, "deny"),
        ({"tool_name": "Edit", "tool_input": {"file_path": "x"}, "cwd": "relative"}, "deny"),
        ({"tool_name": "Mystery", "tool_input": {}}, "deny"),
    ]
    failures = [(event, expected, got) for event, expected in cases
                for got in [evaluate(json.dumps(event))] if (got[0] if got else None) != expected]
    for raw, expected in (("", "deny"), ("[]", "deny"), ("{", "deny")):
        got = evaluate(raw)
        if (got[0] if got else None) != expected:
            failures.append((raw, expected, got))
    for failure in failures:
        print("FAIL", failure)
    total = len(cases) + 3
    print("self-test: %d cases, %d failures" % (total, len(failures)))
    return 1 if failures else 0


def main():
    if sys.argv[1:] == ["--self-test"]:
        return self_test()
    emit(evaluate(sys.stdin.read()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
