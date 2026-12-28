#!/usr/bin/env python3
"""Phase 04 offline verification: supply, preflight, run, status, report, candidate.

Standard library only (Python 3.11+). Nothing here contacts AWS, uses credentials, pushes, or writes to the repository
that Codex has open: every check runs in its own clean clone made from the bundled history.
See 02_Runbook.md. Exit codes of `run`: 0 every selected check passed, 10 finished with other results, 2 could not start.
"""
import argparse
import collections
import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tarfile
import threading
import time
import urllib.parse
import zipfile

HERE = Path(__file__).resolve().parent
PLAN = json.loads((HERE / "data/plan.json").read_text(encoding="utf-8"))
SUPPLY = json.loads((HERE / "data/supply.json").read_text(encoding="utf-8"))
WORKFLOW = ".github/workflows/terraform-offline-ci.yml"
REPOSITORY = "https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio"
OK, NG, TODO, BLOCKED, RUNNING = "成功", "失敗", "未実施", "実行不能", "実行中"
AWS_DIR = "registry.terraform.io/hashicorp/aws"
# Only facts about this machine. A match never becomes a success: it moves a failed check to 実行不能, with the line.
MACHINE = re.compile(r"^.*(?:P04_BLOCKED|unqualified_gpg_binary:|unqualified_executable:|missing_qualified_executable:"
                     r"|RunnerError: (?:\w*cgroup\w*|memory_availability_unknown|memory_limit_invalid|no_available_cpu|linux_required"
                     r"|linux_fork_required|subreaper_query_failed|subreaper_enable_failed|process_group_unobservable"
                     r"|child_inventory_unobservable)"
                     r"|No space left on device|Cannot allocate memory|cannot allocate memory).*$", re.M)
GUARD = threading.RLock()


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def sha(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + f".{os.getpid()}.tmp")
    with open(temporary, "w", encoding="utf-8") as out:
        json.dump(value, out, ensure_ascii=False, indent=1, sort_keys=True)
        out.flush()
        os.fsync(out.fileno())
    os.replace(temporary, path)


def die(text):
    print("P04_STOP " + text, file=sys.stderr)
    raise SystemExit(2)


def git(repo, *arguments, **options):
    environment = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": "/nonexistent", "LANG": "C.UTF-8", "GIT_CONFIG_NOSYSTEM": "1",
                   **options.pop("extra", {})}
    return subprocess.run(["git", "--no-replace-objects", "-C", str(repo), *arguments], check=True, capture_output=True,
                          text=True, env=environment, **options).stdout.strip()


class Home:
    """Fixed places below the work root."""
    def __init__(self, work):
        self.work = Path(work).resolve()
        self.supply = self.work / "supply"
        self.repo = self.supply / "repo.git"
        self.runs = self.work / "runs"
        self.bin = self.supply / "bin"
        self.shim = self.supply / "shim"
        self.mirror = self.supply / "mirror"
        self.unpacked = self.supply / "unpacked"
        self.receipt = self.supply / "receipt.json"


# --- supply: the only phase that needs the network ---------------------------------------------------------------------

def download(url, target, expected):
    if target.is_file() and expected and sha(target) == expected:
        return "cached"
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_name(target.name + ".part")
    problem = ""
    for attempt in range(3):
        done = subprocess.run(["curl", "-q", "--fail", "--silent", "--show-error", "--location", "--proto", "=https",
                               "--tlsv1.2", "--connect-timeout", "20", "--max-time", "900", "--output", str(part), url],
                              capture_output=True, text=True)
        if done.returncode == 0:
            break
        problem = done.stderr.strip()
        time.sleep(2 + 4 * attempt)
    else:
        raise RuntimeError(f"download failed: {url}: {problem}")
    if expected and sha(part) != expected:
        raise RuntimeError(f"SHA-256 differs: {url}: {sha(part)} != {expected}")
    os.replace(part, target)
    return "downloaded"


def python312():
    for name in ("/usr/bin/python3", "/usr/bin/python3.12", shutil.which("python3.12"), shutil.which("python3")):
        if name and Path(name).exists():
            version = subprocess.run([name, "-I", "-c", "import sys;print('%d.%d' % sys.version_info[:2])"], capture_output=True, text=True).stdout.strip()
            if version == "3.12":
                return name
    return None


def java_home():
    """A JDK of at least 21, or None."""
    names = [os.environ.get("JAVA_HOME"), *sorted(map(str, Path("/usr/lib/jvm").glob("*")))]
    found = shutil.which("javac")
    names.append(str(Path(found).resolve().parent.parent) if found else None)
    for name in names:
        if name and (Path(name) / "bin/javac").exists():
            text = subprocess.run([name + "/bin/javac", "-version"], capture_output=True, text=True)
            match = re.search(r"javac (\d+)", text.stdout + text.stderr)
            if match and int(match[1]) >= 21:
                return name
    return None


def supply(home, options):
    home.supply.mkdir(parents=True, exist_ok=True)
    previous = json.loads(home.receipt.read_text(encoding="utf-8")) if home.receipt.is_file() else {"items": {}}
    record = {"started_at": now(), "items": dict(previous["items"])}

    def step(name, action):
        try:
            detail = action()
            record["items"][name] = {"ok": True, "detail": detail, "at": now()}
        except Exception as error:
            record["items"][name] = {"ok": False, "detail": f"{type(error).__name__}: {error}"[:1500], "at": now()}
        print(("OK   " if record["items"][name]["ok"] else "NG   ") + name, record["items"][name]["detail"], flush=True)
        write_json(home.receipt, record)

    def history():
        bundle = HERE / "data" / PLAN["target"]["bundle"]
        if sha(bundle) != PLAN["target"]["bundle_sha256"]:
            raise RuntimeError("bundle bytes differ")
        if home.repo.is_dir() and subprocess.run(["git", "-C", str(home.repo), "rev-parse", "refs/heads/main"], capture_output=True,
                                                 text=True).stdout.strip() != PLAN["target"]["commit"]:
            shutil.rmtree(home.repo)  # a renewed package names another target
        if not home.repo.is_dir():
            temporary = home.supply / "repo.tmp"
            shutil.rmtree(temporary, ignore_errors=True)
            subprocess.run(["git", "clone", "--quiet", "--bare", str(bundle), str(temporary)], check=True, capture_output=True, text=True)
            os.replace(temporary, home.repo)
        git(home.repo, "fsck", "--full", "--strict", "--no-dangling")
        if git(home.repo, "rev-parse", "--is-shallow-repository") != "false":
            raise RuntimeError("history is shallow")
        seen = [git(home.repo, "rev-parse", "refs/heads/main" + kind) for kind in ("", "^{tree}")]
        if seen != [PLAN["target"]["commit"], PLAN["target"]["tree"]]:
            raise RuntimeError("bundle target differs: " + " ".join(seen))
        return " ".join(seen)

    def files():
        states = collections.Counter(download(row["url"], home.supply / "dl" / row["file"], row["sha256"]) for row in SUPPLY["files"])
        return dict(states)

    def terraform():
        dl = home.supply / "dl"
        with zipfile.ZipFile(dl / "terraform_1.17.0_linux_amd64.zip") as source:
            home.bin.mkdir(parents=True, exist_ok=True)
            target = home.bin / "terraform"
            target.unlink(missing_ok=True)
            target.write_bytes(source.read("terraform"))
            target.chmod(0o755)
        if sha(target) != SUPPLY["terraform_binary_sha256"]:
            raise RuntimeError("Terraform binary differs")
        note = "gpgv not available: SHA-256 pins only"
        if shutil.which("gpgv") and shutil.which("gpg"):
            ring = home.supply / "gnupg"
            shutil.rmtree(ring, ignore_errors=True)
            ring.mkdir(mode=0o700)
            environment = {"PATH": "/usr/bin:/bin", "GNUPGHOME": str(ring), "LANG": "C"}
            subprocess.run(["gpg", "--batch", "--no-tty", "--no-options", "--output", str(ring / "k.gpg"), "--dearmor",
                            str(dl / "hashicorp_pgp_public.asc")], check=True, capture_output=True, env=environment)
            subprocess.run(["gpgv", "--keyring", str(ring / "k.gpg"), str(dl / "terraform_1.17.0_SHA256SUMS.72D7468F.sig"),
                            str(dl / "terraform_1.17.0_SHA256SUMS")], check=True, capture_output=True, env=environment)
            note = "signature verified with the local gpgv"
        if SUPPLY["terraform_archive_sha256"] + "  terraform_1.17.0_linux_amd64.zip" not in (dl / "terraform_1.17.0_SHA256SUMS").read_text():
            raise RuntimeError("archive is not in the signed list")
        return note

    def provider():
        name = "terraform-provider-aws_6.72.0_linux_amd64.zip"
        packed = home.mirror / AWS_DIR / name
        packed.parent.mkdir(parents=True, exist_ok=True)
        if not packed.is_file():
            os.link(home.supply / "dl" / name, packed)
        directory = home.unpacked / AWS_DIR / "6.72.0/linux_amd64"
        shutil.rmtree(home.unpacked, ignore_errors=True)
        directory.mkdir(parents=True)
        with zipfile.ZipFile(packed) as source:
            if sorted(source.namelist()) != sorted(SUPPLY["provider_members"]):
                raise RuntimeError("provider members differ")
            for member, expected in SUPPLY["provider_members"].items():
                source.extract(member, directory)
                (directory / member).chmod(0o755)
                if sha(directory / member) != expected:
                    raise RuntimeError("provider member differs: " + member)
        return "packed mirror and unpacked provider verified"

    def references():
        rows = {}
        for service in SUPPLY["references"]:
            url = f"https://servicereference.us-east-1.amazonaws.com/v1/{service}/{service}.json"
            target = home.supply / "dl" / f"ref-{service}.json"
            target.unlink(missing_ok=True)
            download(url, target, None)
            if json.loads(target.read_text(encoding="utf-8")).get("Name") != service:
                raise RuntimeError("unexpected reference: " + service)
            rows[service] = {"sha256": sha(target), "at": now()}
        write_json(home.supply / "references.json", rows)
        return rows

    def shims():
        shutil.rmtree(home.shim, ignore_errors=True)
        home.shim.mkdir()
        python = python312()
        if python is None:
            raise RuntimeError("Python 3.12 is missing (setup.sh installs it)")
        table = {row["url"]: str(home.supply / "dl" / row["file"]) for row in SUPPLY["files"]}
        table.update({f"https://servicereference.us-east-1.amazonaws.com/v1/{s}/{s}.json": str(home.supply / "dl" / f"ref-{s}.json") for s in SUPPLY["references"]})
        write_json(home.shim / "curl.json", table)
        (home.shim / "curl").write_text(f"#!{Path(python).resolve()} -I\n" + (HERE / "tools/curl_shim.py").read_text(encoding="utf-8"), encoding="utf-8")
        (home.shim / "curl").chmod(0o755)
        if Path("/usr/bin/python3").resolve() != Path(python).resolve():
            (home.shim / "python3").symlink_to(python)
        return "python " + python

    def promtool():
        with tarfile.open(home.supply / "dl" / SUPPLY["promtool"]["file"]) as source:
            data = source.extractfile(SUPPLY["promtool"]["member"]).read()
        target = home.bin / "promtool"
        target.unlink(missing_ok=True)
        target.write_bytes(data)
        target.chmod(0o755)
        if sha(target) != SUPPLY["promtool"]["sha256"]:
            raise RuntimeError("promtool binary differs")
        return "promtool verified"

    def maven():
        jdk = java_home()
        if jdk is None:
            raise RuntimeError("JDK 21 or later is missing (setup.sh installs it)")
        directory = home.supply / "maven"
        if not directory.is_dir():
            with tarfile.open(home.supply / "dl" / SUPPLY["maven"]["file"]) as source:
                source.extractall(home.supply / "maven.tmp", filter="data")
            os.replace(home.supply / "maven.tmp" / SUPPLY["maven"]["directory"], directory)
        work = home.supply / "maven-work"
        shutil.rmtree(work, ignore_errors=True)
        work.mkdir()
        (work / "pom.xml").write_text(git(home.repo, "show", "refs/heads/main:apps/sample-api/pom.xml") + "\n", encoding="utf-8")
        environment = dict(os.environ, JAVA_HOME=jdk)
        settings = "<settings/>"
        proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
        if proxy and "proxyHost" not in os.environ.get("JAVA_TOOL_OPTIONS", ""):
            url = urllib.parse.urlsplit(proxy)
            settings = ("<settings><proxies><proxy><active>true</active><protocol>https</protocol>"
                        f"<host>{url.hostname}</host><port>{url.port}</port></proxy></proxies></settings>")
        (work / "settings.xml").write_text(settings, encoding="utf-8")
        certificate = os.environ.get("CODEX_PROXY_CERT")
        if certificate and Path(certificate).is_file() and "trustStore" not in os.environ.get("JAVA_TOOL_OPTIONS", ""):
            store = work / "cacerts"
            shutil.copy(Path(jdk) / "lib/security/cacerts", store)
            store.chmod(0o600)
            subprocess.run([jdk + "/bin/keytool", "-importcert", "-noprompt", "-alias", "proxy", "-file", certificate,
                            "-keystore", str(store), "-storepass", "changeit"], check=True, capture_output=True)
            environment["JAVA_TOOL_OPTIONS"] = (environment.get("JAVA_TOOL_OPTIONS", "") + f" -Djavax.net.ssl.trustStore={store}").strip()

        def mvn(repository, *arguments):
            done = subprocess.run([str(directory / "bin/mvn"), "--batch-mode", "--no-transfer-progress", "-s", str(work / "settings.xml"),
                                   "-Dmaven.repo.local=" + str(repository), *arguments], cwd=work, env=environment, text=True,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=1200)
            if done.returncode:
                raise RuntimeError("mvn " + " ".join(arguments) + ": " + "\n".join(line for line in done.stdout.splitlines() if "ERROR" in line)[-900:])
        first, full = home.supply / "m2-docker", home.supply / "m2-full"
        shutil.rmtree(first, ignore_errors=True)
        shutil.rmtree(full, ignore_errors=True)
        mvn(first, "dependency:go-offline")
        shutil.copytree(first, full)
        for artifact in SUPPLY["maven"]["extra"]:
            mvn(full, "dependency:get", "-Dartifact=" + artifact)
        listing = sorted(f"{sha(p)}  {p.relative_to(full)}" for p in full.rglob("*") if p.suffix in (".jar", ".pom"))
        (home.supply / "maven-files.txt").write_text("\n".join(listing) + "\n", encoding="utf-8")
        return {"jdk": jdk, "files": len(listing), "list_sha256": sha(home.supply / "maven-files.txt")}

    steps = {"history": history, "files": files, "terraform": terraform, "provider": provider, "references": references,
             "shims": shims, "promtool": promtool, "maven": maven}
    for name, action in steps.items():
        if options.only and name not in options.only:
            continue
        step(name, action)
    record["finished_at"] = now()
    write_json(home.receipt, record)
    return 0 if all(record["items"].get(name, {}).get("ok") for name in steps) else 10


# --- preflight ----------------------------------------------------------------------------------------------------------

def capacity():
    memory = int(re.search(r"MemAvailable:\s+(\d+)", Path("/proc/meminfo").read_text())[1]) / 1048576
    for name in ("/sys/fs/cgroup/memory.max", "/sys/fs/cgroup/memory/memory.limit_in_bytes"):
        try:
            text = Path(name).read_text().strip()
            if text.isdigit():
                memory = min(memory, int(text) / 1073741824)
        except OSError:
            pass
    cpus = len(os.sched_getaffinity(0))
    try:
        quota, period = Path("/sys/fs/cgroup/cpu.max").read_text().split()
        if quota != "max":
            cpus = min(cpus, max(1, int(quota) // int(period)))
    except (OSError, ValueError):
        pass
    return cpus, memory


def preflight(home, commit=None):
    """Facts of this machine. `fatal` stops every check, `blocked` only the named ones."""
    facts, fatal, blocked, notes = {}, [], {}, []
    receipt = json.loads(home.receipt.read_text(encoding="utf-8"))["items"] if home.receipt.is_file() else {}
    for name in ("history", "files", "terraform", "provider", "shims"):
        if not receipt.get(name, {}).get("ok"):
            text = f"supply:{name}: " + str(receipt.get(name, {}).get("detail", "not run"))
            # One missing side download must not stop the rest: the needed files are checked one by one below.
            (notes if name == "files" else fatal).append(text)
    needed = {row["file"]: row for row in SUPPLY["files"]}
    for name, row in needed.items():
        path = home.supply / "dl" / name
        if not path.is_file() or sha(path) != row["sha256"]:
            for item in row["for"]:
                blocked[item] = "supply file missing or different: " + name
    for name, items in (("promtool", ["ADD-PROM-1", "ADD-PROM-2"]), ("maven", ["ADD-JAVA-1", "ADD-JAVA-2"])):
        if not receipt.get(name, {}).get("ok"):
            blocked.update(dict.fromkeys(items, f"supply:{name}: " + str(receipt.get(name, {}).get("detail", "not run"))))
    rows = home.supply / "references.json"
    stale = "official authorization references are missing: run `supply --only references`"
    if rows.is_file():
        ages = [(datetime.datetime.now(datetime.timezone.utc) - datetime.datetime.fromisoformat(r["at"])).total_seconds() / 3600
                for r in json.loads(rows.read_text(encoding="utf-8")).values()]
        facts["reference_age_hours"] = round(max(ages), 1)
        stale = None if len(ages) == len(SUPPLY["references"]) and max(ages) < 24 else "official authorization references are older than 24 hours: run `supply --only references`"
    if stale:
        blocked.update({"CI-reference": stale, "CI-lambda_workload": stale})
    facts["python"] = python312()
    if facts["python"] is None:
        fatal.append("Python 3.12 is missing")
    search = "/usr/local/bin:/usr/bin:/bin"
    for tool in ("bash", "git", "openssl", "node", "tar", "du", "df", "find", "grep"):
        facts[tool] = shutil.which(tool, path=search)
        if facts[tool] is None:
            (notes if tool == "node" else fatal).append(f"{tool} is not in {search}")
    cpus, memory = capacity()
    home.work.mkdir(parents=True, exist_ok=True)
    disk = shutil.disk_usage(home.work).free / 1e9
    facts.update(cpus=cpus, memory_gb=round(memory, 1), disk_free_gb=round(disk, 1), system=" ".join(os.uname()[:3:2]), at=now(),
                 root=os.geteuid() == 0, work=str(home.work))
    if disk < 12:
        fatal.append(f"12 GB free disk needed, {disk:.1f} GB found")
    if memory < 5:
        notes.append(f"only {memory:.1f} GB memory: checks run one after another and may be killed")
    if len(str(home.work)) > 24:
        fatal.append("the work root must be short (AF_UNIX limit), for example /tmp/p04")
    facts["gpg"] = {name: sha(name) if Path(name).is_file() else None for name in SUPPLY["gpg_pins"]}
    facts["gpg_equals_ci_pin"] = facts["gpg"] == SUPPLY["gpg_pins"]
    if not facts["gpg_equals_ci_pin"]:
        notes.append("gpg/gpgv are not the bytes that CI pins: CI-terraform and CI-closure may end as 実行不能")
    if not fatal:
        ref = commit or "refs/heads/main"
        facts["commit"], facts["tree"] = git(home.repo, "rev-parse", ref + "^{commit}"), git(home.repo, "rev-parse", ref + "^{tree}")
        facts["base"] = git(home.repo, "rev-parse", "refs/heads/main")
        if facts["base"] != PLAN["target"]["commit"]:
            fatal.append("base differs from the plan")
        ancestor = subprocess.run(["git", "-C", str(home.repo), "merge-base", "--is-ancestor", facts["base"], facts["commit"]])
        if ancestor.returncode:
            fatal.append("the target does not contain the base")
    return {"facts": facts, "fatal": fatal, "blocked": blocked, "notes": notes}


# --- steps of the workflow ----------------------------------------------------------------------------------------------

def step_bodies(text):
    """The run body of each step id of the offline CI workflow. Same bytes that GitHub hands to bash."""
    lines, result, index = text.split("\n"), {}, 0
    starts = [n for n, line in enumerate(lines) if line.startswith("      - ")] + [len(lines)]
    for first, last in zip(starts, starts[1:]):
        name, body = None, None
        index = first
        while index < last:
            line = lines[index]
            match = re.fullmatch(r"        id: (\S+)", line)
            if match:
                name = match[1]
            if line == "        run: |":
                body, index = [], index + 1
                while index < last and (lines[index].startswith("          ") or not lines[index].strip()):
                    body.append(lines[index][10:])
                    index += 1
                while body and not body[-1]:
                    body.pop()
                body = "\n".join(body) + "\n"
                continue
            index += 1
        if name and body is not None:
            result[name] = body
    return result


# --- run ----------------------------------------------------------------------------------------------------------------

class Run:
    def __init__(self, home, name):
        self.home, self.dir = home, home.runs / name
        self.path = self.dir / "state.json"
        self.state = json.loads(self.path.read_text(encoding="utf-8")) if self.path.is_file() else None

    def save(self):
        with GUARD:
            write_json(self.path, self.state)

    def put(self, item, **values):
        with GUARD:
            self.state["items"][item].update(values)
            self.save()


def items_of(plan):
    return {item["id"]: (unit, item) for unit in plan["units"] for item in unit["items"]}


def choose(plan, only, dependents):
    known, filters = items_of(plan), collections.defaultdict(list)
    if not only:
        return set(known), filters
    chosen = set()
    for token in only:
        name, _, rest = token.partition("::")
        if name not in known:
            die("unknown verification ID: " + name)
        chosen.add(name)
        if rest:
            filters[name].append(rest)
    whole = {t for t in only if "::" not in t}
    for name in whole:
        filters.pop(name, None)
    changed = dependents
    while changed:
        more = {n for n, (_, item) in known.items() if set(item.get("needs", [])) & chosen} - chosen
        chosen |= more
        changed = bool(more)
    queue = list(chosen)  # what a chosen check needs must run too
    while queue:
        for need in known[queue.pop()][1].get("needs", []):
            if need not in chosen:
                chosen.add(need)
                queue.append(need)
    return chosen, filters


def kill_group(process):
    for number in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(process.pid, number)
        except ProcessLookupError:
            return
        time.sleep(0.3)


def execute(arguments, cwd, environment, log, seconds):
    with open(log, "ab") as out:
        process = subprocess.Popen(arguments, cwd=cwd, env=environment, stdin=subprocess.DEVNULL, stdout=out,
                                   stderr=subprocess.STDOUT, start_new_session=True)
        try:
            return process.wait(seconds), False
        except subprocess.TimeoutExpired:
            return None, True
        finally:
            kill_group(process)
            process.wait()


def case_results(path):
    """Last state of every observed case. `reset` drops what a directory run recorded before each fixture ran alone."""
    seen = {}
    if Path(path).is_file():
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
            except ValueError:  # the last line of a killed attempt
                continue
            if row["lane"] == "reset":
                seen = {key: value for key, value in seen.items() if key[1] != row["path"]}
            else:
                seen[row["lane"], row["path"], row["case"]] = row["state"]
    return seen


GOOD = {"pass", "checked", "refused"}


class Worker:
    """One unit: a clean clone, a private home, its checks one after the other."""
    def __init__(self, run, unit, index, bodies, report, jobs):
        self.run, self.unit, self.report, self.bodies, self.jobs = run, unit, report, bodies, jobs
        self.home = run.home
        self.dir = run.dir / "w" / unit["id"]
        self.big = run.dir / "w" / (unit["id"] + ".big")
        self.tmp = self.home.work / "t" / f"{run.state['serial']}{index:02d}"

    def prepare(self):
        self.clean()
        for name in ("rt", "home", "gh"):
            (self.dir / name).mkdir(parents=True)
        self.tmp.mkdir(parents=True)
        self.big.mkdir(parents=True)
        workspace = self.dir / "ws"
        facts = self.run.state["target"]
        subprocess.run(["git", "clone", "--quiet", "--no-checkout", str(self.home.repo), str(workspace)], check=True, capture_output=True, text=True)
        if facts["commit"] != facts["base"]:
            git(workspace, "fetch", "--quiet", "origin", facts["commit_ref"])
        git(workspace, "checkout", "--quiet", "--detach", facts["commit"])
        git(workspace, "remote", "set-url", "origin", REPOSITORY)
        if [git(workspace, "rev-parse", ref) for ref in ("HEAD", "HEAD^{tree}", "refs/remotes/origin/main")] != [facts["commit"], facts["tree"], facts["base"]]:
            raise RuntimeError("the clone does not show the target")
        cache = self.dir / "rt/terraform-plugin-cache"
        if self.unit.get("cache"):
            subprocess.run(["cp", "-al", str(self.home.unpacked), str(cache)], check=True)
        mirror = json.dumps(str(self.home.mirror))
        (self.dir / "home/.terraformrc").write_text(
            f'disable_checkpoint = true\nprovider_installation {{\n  filesystem_mirror {{\n    path = {mirror}\n  }}\n}}\n', encoding="utf-8")
        for name in ("output", "env", "summary", "path"):
            (self.dir / "gh" / name).touch()

    def clean(self):
        for path in (self.dir, self.big, self.tmp):
            if path.exists():
                subprocess.run(["chmod", "-R", "u+rwX", str(path)], capture_output=True)
                shutil.rmtree(path, ignore_errors=True)

    def environment(self, item):
        d, rt = self.dir, self.dir / "rt"
        values = {
            "PATH": f"{self.home.shim}:{self.home.bin}:/usr/bin:/usr/local/bin:/bin:/usr/sbin:/sbin", "HOME": str(d / "home"), "TMPDIR": str(self.tmp),
            "LANG": "C.UTF-8", "USER": "runner", "LOGNAME": "runner", "CI": "true",
            "TF_IN_AUTOMATION": "true", "TF_INPUT": "false", "CHECKPOINT_DISABLE": "1", "PYTHONDONTWRITEBYTECODE": "1",
            "AWS_EC2_METADATA_DISABLED": "true", "AWS_SHARED_CREDENTIALS_FILE": "/dev/null", "AWS_CONFIG_FILE": "/dev/null",
            "GITHUB_WORKSPACE": str(d / "ws"), "RUNNER_TEMP": str(rt), "GITHUB_OUTPUT": str(d / "gh/output"),
            "GITHUB_ENV": str(d / "gh/env"), "GITHUB_STEP_SUMMARY": str(d / "gh/summary"), "GITHUB_PATH": str(d / "gh/path"),
            **({"TF_PLUGIN_CACHE_DIR": str(rt / "terraform-plugin-cache")} if self.unit.get("cache") else {}), **item.get("env", {})}
        if self.unit.get("identity"):
            # integration_evidence.py binds its receipts to a run identity. These are labels of this local run, not GitHub evidence.
            values.update(GITHUB_REPOSITORY="local/phase04-offline", GITHUB_RUN_ID=str(self.run.state["serial"]), GITHUB_RUN_ATTEMPT="1",
                          GITHUB_JOB="p04-local", GITHUB_SHA=self.run.state["target"]["commit"], GITHUB_WORKFLOW_REF="local/p04.py")
        if item["type"] == "command":
            values.update(P04_TERRAFORM=str(self.home.bin / "terraform"), P04_MIRROR=str(self.home.mirror))
        if item["type"] == "adapter":
            for name in [n for n in values if n.startswith("GITHUB_")] + ["TF_IN_AUTOMATION", "TF_INPUT"]:
                values.pop(name, None)
            store = self.run.dir / "cases" / item["id"]
            store.mkdir(parents=True, exist_ok=True)
            jdk = java_home() if item["id"].startswith("ADD-JAVA") else None
            values.update(P04_STATE=str(store), P04_CASES=str(store / "cases.jsonl"), P04_JOBS=str(self.jobs), P04_BIG=str(self.big),
                          P04_DATA=str(HERE / "data"), P04_FILTER="\n".join(self.run.state["filters"].get(item["id"], [])),
                          MAIN_FU_TERRAFORM_BINARY=str(self.home.bin / "terraform"), MAIN_FU_PROVIDER_MIRROR=str(self.home.mirror),
                          P04_PROMTOOL=str(self.home.bin / "promtool"), P04_MVN=str(self.home.supply / "maven/bin/mvn"),
                          P04_M2_DOCKER=str(self.home.supply / "m2-docker"), P04_M2_FULL=str(self.home.supply / "m2-full"),
                          **({"JAVA_HOME": jdk} if jdk else {}))
        return values

    def script(self, item):
        """The shell text of one check, or the reason why its definition no longer fits."""
        if item["type"] == "step":
            body = self.bodies.get(item["step"])
            if body is None or hashlib.sha256(body.encode()).hexdigest() != item["body_sha256"]:
                return None, "the step body differs from the plan: Claude renews data/plan.json with tools/build_plan.py"
            parts = []
            for name in item.get("before", []):
                if hashlib.sha256((self.bodies.get(name) or "").encode()).hexdigest() != PLAN["bodies"][name]:
                    return None, "the preparing step body differs from the plan: " + name
                parts.append((f"P04 prepares: {name}", self.bodies[name], None))
            if item.get("prelude"):
                parts.append(("P04 prelude", item["prelude"], None))
            return parts + [(item["step"], body, item.get("cwd"))], None
        return [(item["id"], item["command"], item.get("cwd"))], None

    def one(self, item, attempt):
        logs = self.run.dir / "logs"
        logs.mkdir(parents=True, exist_ok=True)
        log = logs / f"{item['id']}.attempt{attempt}.log"
        log.write_bytes(b"")
        workspace, environment = self.dir / "ws", self.environment(item)
        for source, name in item.get("imports", []):
            shutil.copy(self.run.dir / "handoff" / source / name, self.dir / "rt" / name)
        parts, problem = self.script(item)
        if problem:
            return BLOCKED, problem, log
        deadline = time.monotonic() + item["timeout"]
        for title, text, cwd in parts:
            with open(log, "a", encoding="utf-8") as out:
                out.write(f"##### {title} {now()}\n")
            file = self.dir / "step.sh"
            file.write_text(text, encoding="utf-8")
            code, late = execute(["bash", "--noprofile", "--norc", "-e", "-o", "pipefail", str(file)], workspace / (cwd or "."),
                                 environment, log, max(1, deadline - time.monotonic()))
            if late:
                return NG, f"timeout after {item['timeout']} s in {title}", log
            if code:
                text = log.read_text(encoding="utf-8", errors="replace")
                machine = MACHINE.search(text[-60000:])
                if machine:
                    return BLOCKED, "machine condition: " + machine[0].strip()[:300], log
                if code in (-9, 137):
                    return BLOCKED, "killed by signal 9 (probably out of memory)", log
                return NG, f"exit {code} in {title}", log
        changed = git(workspace, "status", "--porcelain", "--untracked-files=no")
        if changed:
            return NG, "tracked files changed: " + changed[:300], log
        text = log.read_text(encoding="utf-8", errors="replace")
        for pattern in item.get("must_print", []):
            if not re.search(pattern, text):
                return NG, "expected output is missing: " + pattern, log
        if item.get("cases") and not self.run.state["filters"].get(item["id"]):
            seen = case_results(self.run.dir / "cases" / item["id"] / "cases.jsonl")
            counts = collections.Counter(key[0] for key, state in seen.items() if state in GOOD)
            if dict(counts) != item["cases"] or any(state not in GOOD for state in seen.values()):
                return NG, f"observed cases {dict(counts)} differ from {item['cases']}", log
        for name in item.get("exports", []):
            target = self.run.dir / "handoff" / item["id"] / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(self.dir / "rt" / name, target)
        return OK, "", log

    def work(self, chosen):
        items = [i for i in self.unit["items"] if i["id"] in chosen]
        state = self.run.state["items"]
        # A restarted session repeats its earlier checks: later ones read files that only this private copy holds.
        final = (OK, NG, BLOCKED)
        if all(state[i["id"]]["status"] in final for i in items):
            return
        try:
            self.prepare()
        except Exception as error:
            detail = getattr(error, "stderr", "") or ""
            for item in items:
                self.run.put(item["id"], status=BLOCKED, reason=f"workspace: {error} {detail}"[:600], ended=now())
            return
        for item in items:
            name = item["id"]
            if state[name]["status"] in (NG, BLOCKED):
                continue
            bad = [n for n in item.get("needs", []) if state[n]["status"] != OK]
            if bad:
                self.run.put(name, status=TODO, reason="前提が成功していない: " + ", ".join(bad), ended=now())
                continue
            if name in self.report["blocked"]:
                self.run.put(name, status=BLOCKED, reason=self.report["blocked"][name], ended=now())
                continue
            attempt, begin = state[name].get("attempt", 0) + 1, time.time()
            self.run.put(name, status=RUNNING, attempt=attempt, started=now(), reason="")
            print(f"{time.strftime('%H:%M:%S')} start {name}", flush=True)
            try:
                status, reason, log = self.one(item, attempt)
            except Exception as error:
                status, reason, log = BLOCKED, f"harness: {type(error).__name__}: {error}"[:600], None
            self.run.put(name, status=status, reason=reason, ended=now(), seconds=round(time.time() - begin, 1),
                         log=str(log.relative_to(self.run.dir)) if log else None)
            print(f"{time.strftime('%H:%M:%S')} {status} {name} {time.time() - begin:.0f}s {reason}", flush=True)
        if not self.run.state["keep_work"]:
            self.clean()


def derive(run, chosen):
    """Limits that must still hold. Judged from the cases of this run, so nothing runs twice."""
    for name, (_, item) in items_of(PLAN).items():
        if item["type"] != "derived" or name not in chosen:
            continue
        missing, bad, count = [], [], 0
        for source, path, lane in item["evidence"]:
            rows = {k: v for k, v in case_results(run.dir / "cases" / source / "cases.jsonl").items() if k[1] == path and k[0] == lane}
            count += len(rows)
            if not rows:
                missing.append(path)
            bad += [f"{k[1]}::{k[2]}={v}" for k, v in rows.items() if v not in GOOD]
        if missing:
            run.put(name, status=TODO, reason="根拠の試験結果がない: " + ", ".join(missing), ended=now())
        elif bad:
            run.put(name, status=NG, reason="; ".join(bad)[:600], ended=now())
        else:
            run.put(name, status=OK, reason=f"根拠 {count} ケース", ended=now(), attempt=1)


def stop_leftovers(run):
    """End processes of an interrupted attempt of this run. They are known by the run's own private RUNNER_TEMP."""
    marker, stopped = b"RUNNER_TEMP=" + str(run.dir / "w").encode() + b"/", 0
    for entry in Path("/proc").iterdir():
        if entry.name.isdigit() and int(entry.name) != os.getpid():
            try:
                if marker in (entry / "environ").read_bytes():
                    os.kill(int(entry.name), signal.SIGKILL)
                    stopped += 1
            except OSError:
                pass
    return stopped


def start(home, options):
    if options.background:
        arguments = [sys.executable, "-B", str(Path(__file__).resolve()), *[a for a in sys.argv[1:] if a != "--background"]]
        folder = home.runs / options.run
        folder.mkdir(parents=True, exist_ok=True)
        with open(folder / "console.log", "ab") as out:
            process = subprocess.Popen(arguments, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
        time.sleep(3)
        print(f"background pid {process.pid}, console {folder / 'console.log'}")
        return process.poll() or 0
    (home.runs / options.run).mkdir(parents=True, exist_ok=True)
    lock = open(home.runs / options.run / "lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        die("this run is already active: use status")
    run = Run(home, options.run)
    reference = "refs/p04/candidate" if options.candidate else "refs/heads/main"
    if options.candidate and home.repo.is_dir() and subprocess.run(["git", "-C", str(home.repo), "rev-parse", "--verify", "--quiet", reference],
                                                                   capture_output=True).returncode:
        die("no candidate commit: use `candidate --patch FILE` first")
    report = preflight(home, reference)
    write_json(run.dir / "preflight.json", report)
    for note in report["notes"]:
        print("NOTE", note)
    if report["fatal"]:
        die("; ".join(report["fatal"]))
    facts = report["facts"]
    package = sha(HERE / "data/plan.json")
    if run.state is None:
        chosen, filters = choose(PLAN, options.only, options.with_dependents)
        run.state = {"run": options.run, "serial": int(time.time()) % 10 ** 8, "created": now(), "plan_sha256": package, "keep_work": options.keep_work,
                     "kind": "再検証" if options.only else "全体", "only": options.only or [], "filters": filters,
                     "target": {"commit": facts["commit"], "tree": facts["tree"], "base": facts["base"], "commit_ref": reference},
                     "items": {name: {"status": TODO, "reason": "まだ開始していない"} for name in items_of(PLAN) if name in chosen}}
    else:
        if not options.resume:
            die("this run exists: use --resume, or another --run name")
        if (run.state["target"]["commit"], run.state["plan_sha256"]) != (facts["commit"], package):
            die("target or plan changed: use a new --run name")
        chosen = set(run.state["items"])
        print("stopped leftovers", stop_leftovers(run))
        run.state.pop("finished", None)
        for name, row in run.state["items"].items():
            # A finished result is never repeated here. Interrupted and dependent checks go back to the queue.
            if row["status"] in (RUNNING, TODO) or (options.retry_blocked and row["status"] == BLOCKED):
                if row["status"] == RUNNING:
                    row.setdefault("history", []).append(f"attempt {row.get('attempt')} interrupted")
                row.update(status=TODO, reason="再開待ち")
    run.save()
    workflow = git(home.repo, "show", facts["commit"] + ":" + WORKFLOW) + "\n"
    bodies = step_bodies(workflow)
    cpus = options.cpus or facts["cpus"]
    memory = max(4.0, facts["memory_gb"] * 0.85)
    print(f"target {facts['commit']} tree {facts['tree']} cpus {cpus} memory {memory:.1f} GB checks {len(chosen)}", flush=True)
    units = [(n, u) for n, u in enumerate(PLAN["units"]) if any(i["id"] in chosen and i["type"] != "derived" for i in u["items"])]
    units.sort(key=lambda pair: -pair[1]["seconds"])
    owner = {i["id"]: u["id"] for u in PLAN["units"] for i in u["items"]}
    waiting = {u["id"]: {owner[n] for i in u["items"] if i["id"] in chosen for n in i.get("needs", [])} - {u["id"]} for _, u in units}
    active, finished, condition = {}, set(), threading.Condition()

    def launch(index, unit, share):
        try:
            Worker(run, unit, index, bodies, report, share).work(chosen)
        except Exception as error:
            print(f"HARNESS {unit['id']}: {type(error).__name__}: {error}", flush=True)
            for item in unit["items"]:
                if item["id"] in chosen and run.state["items"][item["id"]]["status"] in (RUNNING, TODO):
                    run.put(item["id"], status=BLOCKED, reason=f"harness: {type(error).__name__}: {error}"[:600], ended=now())
        finally:
            with condition:
                active.pop(unit["id"], None)
                finished.add(unit["id"])
                condition.notify_all()

    left = list(units)
    with condition:
        while left or active:
            used_cpu, used_memory = sum(v[0] for v in active.values()), sum(v[1] for v in active.values())
            begun = False
            for index, unit in left:
                if waiting[unit["id"]] - finished:
                    continue
                share = min(unit["cpus"], cpus)
                need = min(unit["memory_gb"] * (share if unit.get("per_job") else 1), memory)
                if unit.get("per_job"):  # fewer jobs when memory is the limit
                    share = max(1, min(share, int(memory // unit["memory_gb"])))
                    need = min(unit["memory_gb"] * share, memory)
                if active and (used_cpu + share > cpus or used_memory + need > memory):
                    continue
                left.remove((index, unit))
                active[unit["id"]] = (share, need)
                threading.Thread(target=launch, args=(index, unit, share), daemon=True).start()
                begun = True
                break
            if not begun:
                condition.wait(5)
    derive(run, chosen)
    run.state["finished"] = now()
    run.save()
    code = report_files(home, [options.run])
    print("P04_FINISHED", options.run, "exit", code, flush=True)
    return code


# --- status and report --------------------------------------------------------------------------------------------------

def alive(home, name):
    path = home.runs / name / "lock"
    if not path.is_file():
        return False
    with open(path) as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return False
        except OSError:
            return True


def status(home, options):
    until = time.monotonic() + options.wait
    while True:
        run = Run(home, options.run)
        if run.state is None:
            text, active = "not started (see console.log)", alive(home, options.run)
        else:
            counts = collections.Counter(row["status"] for row in run.state["items"].values())
            active = alive(home, options.run)
            text = f"active={active} finished={run.state.get('finished')} " + " ".join(f"{k}={v}" for k, v in sorted(counts.items()))
        if not active or time.monotonic() >= until:
            break
        time.sleep(5)
    print(text)
    for name, row in sorted((run.state or {"items": {}})["items"].items()):
        if row["status"] in (NG, BLOCKED, RUNNING):
            print(row["status"], name, row.get("reason", ""))
    if run.state and not active and not run.state.get("finished"):
        print("P04_INTERRUPTED: start again with `run --run", options.run, "--resume --background`")
    return 0


def tail(path, count=60):
    try:
        return "\n".join(path.read_text(encoding="utf-8", errors="replace").splitlines()[-count:])
    except OSError:
        return "(ログなし)"


def failed_units(run, name, row):
    """Files or FUs of a check that did not pass, also those that were still open from the runs before."""
    path, last = run.dir / "cases" / name / "done.jsonl", {}
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            unit = json.loads(line)
            last[unit["unit"]] = unit["ok"]
    failed = {unit for unit, good in last.items() if not good} | set(row.get("open", []))
    return failed or {"(個別の失敗単位が記録されていない)"}


def report_files(home, names):
    """Latest result per ID over the named runs (in order), and what is still open."""
    runs = [Run(home, name) for name in names]
    if any(run.state is None for run in runs):
        die("no such run: " + ", ".join(names))
    final, partial = {}, collections.defaultdict(list)
    for run in runs:
        for name, row in run.state["items"].items():
            if run.state["filters"].get(name) and name in final and final[name][1]["status"] != OK:
                # A narrowed re-check closes only the named cases of an earlier failure.
                paths = {p.split("::")[0] for p in run.state["filters"][name]}
                rest = failed_units(final[name][0], name, final[name][1]) - paths
                partial[name].append(run.state["run"])
                if rest and row["status"] == OK:
                    row = dict(row, status=NG, open=sorted(rest), reason="再検証の範囲外に前回の失敗が残る: " + ", ".join(sorted(rest))[:400])
            final[name] = (run, row)
    known = items_of(PLAN)
    counts = collections.Counter(row["status"] for _, row in final.values())
    absent = sorted(set(known) - set(final))
    complete = not absent and set(counts) == {OK}
    result = {"runs": names, "generated": now(), "complete": complete, "counts": dict(counts), "not_selected": absent,
              "targets": {run.state["run"]: run.state["target"] for run in runs},
              "items": {name: {**{k: row.get(k) for k in ("status", "reason", "attempt", "seconds", "started", "ended", "log")}, "run": run.state["run"],
                               "title": known[name][1]["title"], "known_issue": known[name][1].get("known_issue")} for name, (run, row) in final.items()}}
    last = runs[-1]
    out = last.dir
    write_json(out / "result.json", result)
    order = [name for name in known if name in final]
    lines = [f"# Phase 04 検証結果（{' + '.join(names)}）", "", f"- 作成: {now()}"]
    for run in runs:
        target = run.state["target"]
        lines.append(f"- {run.state['run']}（{run.state['kind']}）: HEAD `{target['commit']}` / Tree `{target['tree']}` / Base `{target['base']}` / "
                     f"開始 {run.state['created']} / 終了 {run.state.get('finished', '未完了')}")
    lines += [f"- 計画データ SHA-256: `{last.state['plan_sha256']}`", "- 件数: " + "、".join(f"{k} {v}" for k, v in sorted(counts.items()))
              + (f"、対象に含めていないID {len(absent)}" if absent else ""),
              f"- 全項目成功: **{'はい' if complete else 'いいえ'}**", "- これはローカルのオフライン結果です。GitHubの必須CI、独立レビュー、Owner承認の代わりにはなりません。", "",
              "| 検証ID | 内容 | 結果 | 秒 | 試行 | 実行 | 理由 |", "|---|---|---|---:|---:|---|---|"]
    for name in order:
        run, row = final[name]
        reason = str(row.get("reason", "")).replace("|", "\\|").replace("\n", " ")
        lines.append(f"| {name} | {known[name][1]['title']} | {row['status']} | {row.get('seconds', '')} | {row.get('attempt', '')} | {run.state['run']} | {reason} |")
    lines += ["", "## 成功以外の詳細", ""]
    for name in order:
        run, row = final[name]
        if row["status"] == OK:
            continue
        item = known[name][1]
        lines += [f"### {name}（{row['status']}）", "", f"- 期待: {item['expect']}", f"- 実際: {row.get('reason', '')}", f"- ログ: `{row.get('log')}`"]
        if item.get("known_issue"):
            lines.append(f"- 事前判明: {item['known_issue']}")
        cases = case_results(run.dir / "cases" / name / "cases.jsonl")
        bad = sorted(f"{name}::{k[1]}::{k[2]}（{k[0]}: {v}）" for k, v in cases.items() if v not in GOOD)
        lines += [f"- 失敗ケース: `{c}`" for c in bad[:80]]
        if row.get("log"):
            lines += ["", "```text", tail(run.dir / row["log"]).replace("```", "'''"), "```"]
        lines += ["", "- 原因: 問題報告書 `PROBLEMS.md` に記入する（この自動生成ファイルは編集しない）", ""]
    lines += ["## このパッケージでは実行しない項目", ""] + [f"- {row['id']}: {row['title']} — {row['reason']}" for row in PLAN["outside"]]
    (out / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    rows = ["verification_id,status,run,attempt,seconds,reason"]
    for name in order:
        run, row = final[name]
        rows.append(",".join('"' + str(v if v is not None else "").replace('"', '""').replace("\n", " ") + '"' for v in
                             (name, row["status"], run.state["run"], row.get("attempt"), row.get("seconds"), row.get("reason"))))
    (out / "RESULT.csv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    listing = []
    for run in runs:
        for part in ("REPORT.md", "RESULT.csv", "result.json", "state.json", "preflight.json", "console.log", "logs", "cases"):
            path = run.dir / part
            listing += sorted(p for p in path.rglob("*") if p.is_file()) if path.is_dir() else [path] if path.is_file() else []
    listing += [p for p in (home.receipt, home.supply / "references.json", home.supply / "maven-files.txt") if p.is_file()]
    # console.log still grows while this process writes to it, so it is archived but not listed with a digest.
    manifest = "".join(f"{sha(p)}  {p.relative_to(home.work)}\n" for p in listing if p.name != "console.log")
    (out / "EVIDENCE.sha256").write_text(manifest, encoding="utf-8")
    archive = out / "evidence.tar.gz"
    with tarfile.open(archive, "w:gz") as target:
        for path in [out / "EVIDENCE.sha256", *listing]:
            target.add(path, arcname=str(path.relative_to(home.work)))
    print(f"report {out / 'REPORT.md'}\nevidence {archive} sha256 {sha(archive)}")
    print("counts", dict(counts), "not_selected", len(absent), "complete", complete)
    selected = {row["status"] for name in last.state["items"] for row in [final[name][1]]}
    return 0 if selected == {OK} else 10


# --- candidate ----------------------------------------------------------------------------------------------------------

def candidate(home, options):
    """A local commit of Claude's correction on the fixed base. Its author and time are fixed, so the ID is reproducible."""
    patch = Path(options.patch).resolve()
    work = home.work / "candidate"
    shutil.rmtree(work, ignore_errors=True)
    subprocess.run(["git", "clone", "--quiet", str(home.repo), str(work)], check=True, capture_output=True)
    git(work, "apply", "--index", "--whitespace=nowarn", str(patch))
    changed = git(work, "diff", "--cached", "--name-status")
    if not changed:
        die("the patch changes nothing")
    tree = git(work, "write-tree")
    if options.expect_tree and tree != options.expect_tree:
        die(f"tree {tree} differs from the expected {options.expect_tree}")
    who = {f"GIT_{role}_{key}": value for role in ("AUTHOR", "COMMITTER") for key, value in
           (("NAME", "phase04-local"), ("EMAIL", "phase04@example.invalid"), ("DATE", "2026-12-28T00:00:00Z"))}
    commit = git(work, "commit-tree", tree, "-p", PLAN["target"]["commit"], "-m", "Phase 04 local verification candidate", extra=who)
    git(work, "push", "--quiet", str(home.repo), "+" + commit + ":refs/p04/candidate")
    shutil.rmtree(work)
    write_json(home.work / "candidate.json", {"commit": commit, "tree": tree, "patch_sha256": sha(patch), "changed": changed.splitlines(), "at": now()})
    print(f"candidate commit {commit}\ncandidate tree {tree}\n{changed}")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--work", default="/tmp/p04", help="short path outside every repository")
    commands = parser.add_subparsers(dest="command", required=True)
    part = commands.add_parser("supply")
    part.add_argument("--only", nargs="+", choices=("history", "files", "terraform", "provider", "references", "shims", "promtool", "maven"))
    commands.add_parser("preflight")
    commands.add_parser("list")
    part = commands.add_parser("run")
    part.add_argument("--run", default="first")
    part.add_argument("--only", nargs="+", metavar="ID", help="verification IDs, or ID::test path")
    part.add_argument("--with-dependents", action="store_true")
    part.add_argument("--candidate", action="store_true", help="judge the candidate commit instead of main")
    part.add_argument("--cpus", type=int)
    for name in ("--background", "--resume", "--retry-blocked", "--keep-work"):
        part.add_argument(name, action="store_true")
    part = commands.add_parser("status")
    part.add_argument("--run", default="first")
    part.add_argument("--wait", type=int, default=0, help="return after this many seconds, or when the run ends")
    part = commands.add_parser("report")
    part.add_argument("--runs", nargs="+", default=["first"])
    part = commands.add_parser("candidate")
    part.add_argument("--patch", required=True)
    part.add_argument("--expect-tree")
    options = parser.parse_args()
    if hasattr(options, "run") and not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,30}", options.run):
        die("run name: lower case letters, digits and hyphens")
    home = Home(options.work)
    if (home.work / ".git").exists() or HERE.is_relative_to(home.work):
        die("the work root must be an own directory")
    if options.command == "supply":
        return supply(home, options)
    if options.command == "preflight":
        result = preflight(home)
        print(json.dumps(result, ensure_ascii=False, indent=1, sort_keys=True))
        return 2 if result["fatal"] else 0
    if options.command == "list":
        for name, (unit, item) in items_of(PLAN).items():
            print(name, unit["id"], ",".join(item.get("needs", [])) or "-", item["title"], sep="\t")
        return 0
    if options.command == "run":
        return start(home, options)
    if options.command == "status":
        return status(home, options)
    if options.command == "report":
        return report_files(home, options.runs)
    return candidate(home, options)


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.exit(main())
