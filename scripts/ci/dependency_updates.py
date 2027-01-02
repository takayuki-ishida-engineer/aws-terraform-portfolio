#!/usr/bin/env python3
"""Keep pinned dependency versions in step with cicd/dependency-versions.json.

The table is the one place that decides a version. check() compares every listed place with it. collect() copies versions
and times out of the answer of a publisher. decide() judges one record of facts from the official sources. apply() repeats
that decision from the same record, base and files and returns every changed file; an order that somebody typed is not
accepted. This file opens no network connection and writes no file. scripts/ci/dependency_route.py is the only way from
here to a pull request, and the table says whether it is switched on. Procedure: scripts/ci/README.md, "Dependency updates".

    dependency_updates.py check
"""
import argparse
import copy
import fnmatch
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

TABLE = "cicd/dependency-versions.json"
TOP = {"schema", "purpose", "activation", "minimum_age_days", "history", "locks", "renewed", "procedures", "dependencies", "excluded"}
ACTIVATION = {"state", "decision", "executor", "interval_hours", "until", "only"}
ROW = {"datasource", "package", "extract", "version", "allowed", "official", "procedure", "follow", "digests",
       "generated", "previous", "refused", "places"}
PREVIOUS = {"version", "follow", "digests", "generated"}
DATASOURCES = {"docker", "github-releases", "github-tags", "manual", "maven", "pypi", "terraform-provider"}
FACTS = ("authentic", "secure", "sound", "compatible")
RELEASE = {"version", "published_at", "prerelease", "ci_failed", "evidence", "affected_by", *FACTS, "values", "digests", "generated"}
RECORD = {"schema", "kind", "dependency", "base", "collected_at", "approval", "releases"}
DECISION = {"schema", "kind", "dependency", "base", "table_sha256", "record_sha256", "decided_at", "valid_until", "result", "version",
            "from", "to", "digests", "generated", "paths", "reasons"}
FRESH = timedelta(hours=24)  # age of a record and validity of a decision
KEEP = "keep"  # an existing generated file of the former release that stays until the change is adopted
MARKED = re.compile(r"(?i)(?:^|[^a-z])(?:alpha|beta|rc|pre|preview|dev|snapshot|nightly|canary|[abm](?=[0-9]))(?:[^a-z]|$)")
APPROVAL = re.compile(r"OD-[A-Z0-9]+(?:-[A-Z0-9]+)*")
HEX = re.compile(r"(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])")
SOURCE = re.compile(r'"?source"?\s*[:=]\s*"([\w-]+/[\w-]+)"')
PROVIDER = re.compile(SOURCE.pattern + r'\s*,?\s*"?version"?\s*[:=]\s*"([^"]+)"')
CLI = re.compile(r'"?required_version"?\s*[:=]\s*"([^"]+)"')
# Every value found by these expressions must be a listed place or a listed exclusion.
FIELDS = (
    ("*.lock.json", r'"(?:version|app_version|tag)": "([^"]+)"'),
    ("kubernetes/gitops/pins.preimplementation.json", r'"(?:version|app_version|ref)": "([^"]+)"'),
    ("scripts/emulator-verification/versions.json", r'"(?:version|provider|ubuntu_image)": "([^"]+)"'),
    (".github/workflows/*.yml", r"uses:\s*(\S+@\S+)"),
    ("cicd/github-actions/*.yml", r"uses:\s*(\S+@\S+)"),
    ("*Dockerfile", r"(\S+@sha256:[0-9a-f]{64})"),
    ("*.pkr.hcl", r'version\s*=\s*"= ([^"]+)"'),
    ("*/pom.xml", r"<(?:version|[a-z]+\.version)>([0-9][^<]*)<"),
    ("*/requirements.in", r"==(\S+)"),
)
# A digest used in these files must stand in a lock file or in the table.
FOLLOWERS = ("ansible/*", "apps/*", "cicd/*", "images/*", "infra/modules/delivery_pipeline/*", "kubernetes/addons/*",
             "kubernetes/apps/*", "kubernetes/gitops/*", "kubernetes/platform/*", "scripts/emulator-*/Dockerfile")


class UpdateError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise UpdateError(message)


def strict(pairs):
    require(len(dict(pairs)) == len(pairs), "duplicate_key")
    return dict(pairs)


def number(version):
    """Leading numeric part of a version as integers: v1.21.3 -> (1, 21, 3)."""
    found = re.match(r"[^0-9]*([0-9]+(?:\.[0-9]+)*)", version)
    require(found, "version_form:" + version)
    return tuple(int(part) for part in found[1].split("."))


def within(version, line):
    return number(version)[:len(number(line))] == number(line)


def admits(constraint, version):
    """Evaluate the operators used in this repository: =, >=, < and ~>."""
    value = number(version)
    for part in constraint.split(","):
        found = re.fullmatch(r"\s*(=|>=|<|~>)\s*([0-9]+(?:\.[0-9]+)+)\s*", part)
        require(found, "constraint_form:" + constraint)
        limit = number(found[2])
        if not {"=": value == limit, ">=": value >= limit, "<": value < limit,
                "~>": value >= limit and value[:len(limit) - 1] == limit[:-1]}[found[1]]:
            return False
    return True


def render(table):
    return json.dumps(table, indent=2, ensure_ascii=False) + "\n"


def seal(value):
    """SHA-256 of a file text, or of a JSON value in the form that scripts/ci/integration_evidence.py uses."""
    text = value if isinstance(value, str) else json.dumps(value, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8", "surrogateescape")).hexdigest()


def load(text):
    table = json.loads(text, object_pairs_hook=strict)
    require(set(table) == TOP and table["schema"] == "dependency-versions-v2", "table_fields")
    require(type(table["minimum_age_days"]) is int and table["minimum_age_days"] >= 14, "table_minimum_age")
    switch = table["activation"]
    require(set(switch) == ACTIVATION, "table_activation")
    if switch["state"] == "stopped":
        require(all(switch[name] is None for name in ACTIVATION - {"state"}), "table_activation")
    else:  # "monitor" reads, "proposals" also opens one draft pull request. Every limit comes from the named decision of the Owner
        only = switch["only"]
        require(switch["state"] in ("monitor", "proposals") and APPROVAL.fullmatch(str(switch["decision"])) and re.fullmatch(r"[a-z][a-z0-9-]{2,40}", str(switch["executor"]))
                and type(switch["interval_hours"]) is int and 24 <= switch["interval_hours"] <= 744 and moment_of(switch["until"]) is not None
                and (only == "all" or (type(only) is list and only and set(only) <= set(table["dependencies"]))), "table_activation")
    for name, row in table["dependencies"].items():
        require(set(row) == ROW and row["datasource"] in DATASOURCES, "row_fields:" + name)
        require(within(row["version"], row["allowed"]), "row_version_outside_line:" + name)
        require(row["procedure"] in table["procedures"] and "version" not in row["follow"], "row_values:" + name)
        require(all(HEX.fullmatch(digest) for digest in row["digests"]), "row_digests:" + name)
        require(row["places"] and len(row["places"]) == len(set(row["places"])), "row_places:" + name)
        former = row["previous"]
        require(former is None or (set(former) == PREVIOUS and set(former["follow"]) == set(row["follow"])
                                   and former["version"] != row["version"]), "row_previous:" + name)
        require(row["version"] not in row["refused"] and all(APPROVAL.fullmatch(str(by)) for by in row["refused"].values()), "row_refused:" + name)
    require(render(table) == text, "table_format")
    return table


def values(row):
    return {"version": row["version"], **row["follow"]}


def select(files, patterns):
    return [name for name in files if any(fnmatch.fnmatchcase(name, pattern) for pattern in patterns)]


def current(files, table):
    """Everything except recorded history. Past evidence keeps the versions it was made with."""
    past = set(select(files, table["history"]))
    return {name: text for name, text in files.items() if name not in past}


def expression(text):
    """Compile a place text. {name} captures one version or commit, a blank stands for any white space."""
    parts = [part for part in re.split(r"(\{[a-z_0-9]+\}|\s+)", text) if part]
    slots, result = [], ""
    for index, part in enumerate(parts, 1):
        if re.fullmatch(r"\{[a-z_0-9]+\}", part):
            slots.append(part[1:-1])
            result += r"(v?[0-9][0-9A-Za-z.+_-]*" + ("?" if index < len(parts) else "") + r"|[0-9a-f]{40})"
        else:
            result += r"\s+" if part.isspace() else re.escape(part)
    return re.compile(result), slots


def occurrences(files, row):
    """Yield (place, file, slot, value, span) for every version that the places of one dependency capture."""
    for place in row["places"]:
        path, text = place.split(" :: ", 1)
        regex, slots = expression(text)
        for file in select(files, [path]):
            for match in regex.finditer(files[file]):
                for index, slot in enumerate(slots, 1):
                    yield place, file, slot, match[index], match.span(index)


def check_places(files, table, covered):
    problems = []
    for name, row in table["dependencies"].items():
        found, wanted = set(), values(row)
        for place, file, slot, value, span in occurrences(files, row):
            found.add(place)
            covered.setdefault(file, set()).add(span[0])
            if value != wanted.get(slot):
                problems.append(f"{name}: {file}: {slot} is {value}, table says {wanted.get(slot)}")
        problems += [f"{name}: nothing found for {place}" for place in row["places"] if place not in found]
        problems += [f"{name}: no file for {path}" for path in row["generated"] if not select(files, [path])]
        problems += [f"{name}: unused digest {digest}" for digest in row["digests"]
                     if not any(digest in text for file, text in files.items() if file != TABLE)]
    return problems


def check_constraints(files, table):
    problems = []
    rows = table["dependencies"]
    providers = {row["package"]: row["version"] for row in rows.values() if row["datasource"] == "terraform-provider"}
    for file in select(files, ["*.tf", "*.tf.json"]):
        found = PROVIDER.findall(files[file])
        if len(found) != len(SOURCE.findall(files[file])):
            problems.append(f"{file}: provider without version")
        wanted = [(source, constraint, providers.get(source)) for source, constraint in found]
        wanted += [("terraform", constraint, rows["terraform"]["version"]) for constraint in CLI.findall(files[file])]
        problems += [f"{file}: {source} {constraint} does not admit {version}"
                     for source, constraint, version in wanted if version is None or not admits(constraint, version)]
    return problems


def check(files, table):
    """Return every difference between the table and the tree. An empty list means that all places agree."""
    files, covered = current(files, table), {}
    problems = check_places(files, table, covered) + check_constraints(files, table)
    for path, field in FIELDS:
        for file in select(files, [path]):
            for match in re.finditer(field, files[file]):
                listed = any(match.start(1) <= start < match.end(1) for start in covered.get(file, ()))
                if not listed and f"{file} :: {match[1]}" not in table["excluded"]:
                    problems.append(f"{file}: {match[1]} belongs to no dependency")
    known = {digest for file in table["locks"] for digest in HEX.findall(files[file])}
    known |= {digest for row in table["dependencies"].values() for digest in row["digests"]}
    for file in select(files, FOLLOWERS):
        if not file.endswith(".py") and file != TABLE:  # the table also names the digests of the former release
            problems += [f"{file}: digest {digest} stands in no lock file"
                         for digest in HEX.findall(files[file]) if digest not in known]
    return problems


def instant(text):
    return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def stamp(moment):
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def moment_of(text):
    """The time, or None when the text is no complete time in UTC."""
    try:
        return instant(text)
    except (TypeError, ValueError):
        return None


def sourced(row, evidence):
    """Links with https only, and at least one below the official address of the row."""
    return (type(evidence) is list and all(type(link) is str and link.startswith("https://") for link in evidence)
            and any(link.startswith(row["official"]) for link in evidence))


def refusal(row, item, now, days):
    """Why a release cannot be taken now. HOLD stops the dependency, REVIEW asks for an individual decision.

    Only true and false are answers. null, a number, a text or two answers that exclude each other never pass.
    """
    published = moment_of(item["published_at"])
    if published is None or type(item["prerelease"]) is not bool or type(item["ci_failed"]) is not bool:
        return "HOLD_MISSING_RELEASE_FACT"
    if published > now or (MARKED.search(item["version"]) and not item["prerelease"]) or (item["secure"] is True and item["affected_by"]):
        return "HOLD_CONTRADICTION"
    if item["prerelease"]:
        return "SKIP_PRERELEASE"
    if now - published < timedelta(days=days):
        return "SKIP_TOO_YOUNG"
    if item["version"] in row["refused"]:
        return "SKIP_REFUSED_BY_" + row["refused"][item["version"]]
    if not within(item["version"], row["allowed"]):
        return "REVIEW_OUTSIDE_LINE"
    if type(item["affected_by"]) is not list or not sourced(row, item["evidence"]) or any(type(item[name]) is not bool for name in FACTS):
        return "HOLD_MISSING_EVIDENCE"
    if not item["authentic"]:
        return "HOLD_NOT_AUTHENTIC"
    if not (item["secure"] and item["sound"]):
        return "SKIP_KNOWN_AFFECTED"
    if not item["compatible"]:
        return "REVIEW_INCOMPATIBLE"
    return "HOLD_CI_FAILED" if item["ci_failed"] else None


def json_record(text, position):
    """The innermost JSON object around a position; empty for the outermost object of the file."""
    depth = 0
    while depth >= 0 and position > 0:
        position -= 1
        depth += {"}": 1, "{": -1}.get(text[position], 0)
    return text[position:json.JSONDecoder().raw_decode(text, position)[1]] if position else ""


def needs(files, table, name):
    """What a change of one dependency has to name: every digest, and every generated file that exists."""
    row, digests = table["dependencies"][name], set(table["dependencies"][name]["digests"])
    files = current(files, table)
    generated = set(select(files, row["generated"]))
    for _, file, _, _, span in occurrences(files, row):
        if file not in generated and file in table["locks"] and file.endswith(".json"):
            digests |= set(HEX.findall(json_record(files[file], span[0])))
    return digests, generated


def complete(row, item, digests, generated):
    """The record names every new value, every new digest and every generated file, and nothing else."""
    new = item["generated"]
    return (all(type(item[field]) is dict for field in ("values", "digests", "generated")) and set(item["values"]) == set(values(row))
            and item["values"]["version"] == item["version"] and all(type(value) is str and value for value in item["values"].values())
            and set(item["digests"]) == digests and len(set(item["digests"].values())) == len(digests) and generated <= set(new)
            and all(any(fnmatch.fnmatchcase(path, pattern) for pattern in row["generated"]) for path in new)
            and all(type(value) is str and HEX.fullmatch(value) for value in item["digests"].values())
            and all(type(value) is str and (HEX.fullmatch(value) or (value == KEEP and path in generated)) for path, value in new.items()))


def _bind_delivery_checkout(files, changes, old, wanted):
    """Propose the two reviewed workflow digests only for exact repository-pin line replacements."""
    consumer = "cicd/promotion/approved_delivery.py"
    require(consumer in files and consumer not in changes, "delivery_binding_input")

    def line(pin):
        require(set(pin) == {"commit", "version"} and type(pin["commit"]) is str
                and re.fullmatch("[0-9a-f]{40}", pin["commit"]) and pin["commit"] != "0" * 40
                and type(pin["version"]) is str and re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", pin["version"]),
                "delivery_checkout_pin")
        return "      - uses: actions/checkout@" + pin["commit"] + " # " + pin["version"] + " (repository pin)\n"

    previous, replacement = line(old), line(wanted)
    require(old["commit"] != wanted["commit"] and old["version"] != wanted["version"], "delivery_checkout_step")
    source = files[consumer]
    bindings = (("PROMOTE", "cicd/github-actions/image-supply-chain.workflow-candidate.yml", 4),
                ("RECORD", "cicd/github-actions/release-lock.workflow-candidate.yml", 1))
    blocks = [[], []]
    for role, path, count in bindings:
        require(path in files and path in changes, "delivery_workflow_missing:" + path)
        before, after = files[path], changes[path]
        guard = ("    if: ${{ false }}" if role == "PROMOTE" else
                 "    if: ${{ false && github.ref == 'refs/heads/main' && inputs.environment != 'prod' }}")
        require(before.splitlines(keepends=True).count(previous) == before.count("actions/checkout@") == count
                and before.splitlines().count(guard) == 1 and after == before.replace(previous, replacement),
                "delivery_workflow_drift:" + path)
        require(source.count(path) == 1 and source.count(seal(before)) == 1, "delivery_binding_ambiguous:" + path)
        indent = " " * len(f'    {role}: (')
        for block, content in zip(blocks, (before, after), strict=True):
            block.append(f'    {role}: ("{path}",\n{indent}"{seal(content)}"),\n')

    start = "WORKFLOWS = {\n"
    original, revised = (start + "".join(block) + "}\n" for block in blocks)
    require(source.count(start) == source.count(original) == 1 and "\n" + original in source,
            "delivery_binding_stale")
    changes[consumer] = source.replace(original, revised, 1)


def synchronize(files, table, name, wanted, digests, generated, recovery=None):
    """Write one version into every place and into the table. Generated files are replaced as a whole elsewhere."""
    row, files = table["dependencies"][name], current(files, table)
    separate, spans = set(select(files, row["generated"])), {}
    for _, file, slot, value, span in occurrences(files, row):
        require(value == values(row)[slot], "place_out_of_step:" + file)
        if file not in separate:
            spans.setdefault(file, {})[span] = wanted[slot]
    result = {}
    for file, text in files.items():
        if file in separate or file == TABLE:
            continue
        for (start, end), value in sorted(spans.get(file, {}).items(), reverse=True):
            text = text[:start] + value + text[end:]
        text = HEX.sub(lambda match: digests.get(match[0], match[0]), text)
        if text != files[file]:
            result[file] = text
    if name == "action actions/checkout":
        require(not generated and not row["generated"], "delivery_generated_file")
        _bind_delivery_checkout(files, result, values(row), wanted)
    after = copy.deepcopy(table)
    target = after["dependencies"][name]
    target.update(version=wanted["version"], follow={slot: wanted[slot] for slot in row["follow"]},
                  digests=[digests.get(digest, digest) for digest in row["digests"]],
                  places=[HEX.sub(lambda match: digests.get(match[0], match[0]), place) for place in row["places"]])
    if recovery:  # the left version is not proposed again, and there is nothing to go back to
        target.update(previous=None, refused={**row["refused"], row["version"]: recovery})
    else:
        target["previous"] = {"version": row["version"], "follow": dict(row["follow"]), "digests": {new: old for old, new in digests.items()},
                              "generated": {path: seal(files[path]) for path, value in generated.items() if path in files and value != KEEP}}
    result[TABLE] = render(after)
    return result


def decide(files, table, record, base, now):
    """One decision about one dependency. The same input always gives the same decision, so apply() can repeat it."""
    require(isinstance(record, dict) and set(record) == RECORD and record["schema"] == "dependency-record-v1"
            and record["kind"] in ("update", "recovery"), "record_fields")
    name, reasons = record["dependency"], {}

    def answer(result, **more):
        return {"schema": "dependency-decision-v1", "kind": record["kind"], "dependency": name, "base": base, "table_sha256": seal(files[TABLE]),
                "record_sha256": seal(record), "decided_at": stamp(now), "valid_until": stamp(now + FRESH), "result": result, "version": None,
                "from": None, "to": None, "digests": {}, "generated": {}, "paths": [], "reasons": reasons, **more}

    def take(wanted, digests, generated, recovery=None):
        try:
            changed = synchronize(files, table, name, wanted, digests, generated, recovery)
        except UpdateError as error:
            reasons[wanted["version"]] = "HOLD_" + str(error).upper().partition(":")[0]
            return answer("HOLD")
        return answer("CANDIDATE", version=wanted["version"], **{"from": values(row)}, to=wanted, digests=digests, generated=generated,
                      paths=sorted({*changed, *(path for path, value in generated.items() if value != KEEP)}))

    if name in table["excluded"]:
        reasons["excluded"] = table["excluded"][name]
        return answer("EXCLUDED")
    require(name in table["dependencies"], "unknown_dependency")
    require(all(isinstance(item, dict) and set(item) == RELEASE for item in record["releases"]), "release_fields")
    row, releases = table["dependencies"][name], {item["version"]: item for item in record["releases"]}
    require(len(releases) == len(record["releases"]), "duplicate_release")
    collected = moment_of(record["collected_at"])
    if record["base"] != base:
        reasons["base"] = "HOLD_BASE_CHANGED"
    elif collected is None or not collected <= now <= collected + FRESH:
        reasons["record"] = "HOLD_OLD_RECORD"
    elif row["version"] not in releases:
        reasons["releases"] = "HOLD_INCOMPLETE_LIST"
    if reasons:
        return answer("HOLD")
    if record["kind"] == "recovery":
        return recover(row, record, releases, reasons, now, table["minimum_age_days"], answer, take)
    require(record["approval"] is None, "approval_belongs_to_a_recovery")
    digests, generated = needs(files, table, name)
    for version in sorted(releases, key=number, reverse=True):
        if number(version) <= number(row["version"]):
            break
        reason = refusal(row, releases[version], now, table["minimum_age_days"])
        if reason is None and not complete(row, releases[version], digests, generated):
            reason = "HOLD_INCOMPLETE_VALUES"
        if reason is None:
            item = releases[version]
            return take(dict(item["values"]), dict(item["digests"]), dict(item["generated"]))
        reasons[version] = reason
        if reason.startswith("HOLD"):
            return answer("HOLD")
    used = releases[row["version"]]
    if used["secure"] is not True or used["sound"] is not True or used["affected_by"]:
        reasons[row["version"]] = "REVIEW_USED_VERSION_AFFECTED_OR_UNKNOWN"
    return answer("REVIEW" if any(reason.startswith("REVIEW") for reason in reasons.values()) else "NO_CHANGE")


def recover(row, record, releases, reasons, now, days, answer, take):
    """The way back is not an update in the other direction. It needs all of this:

    the version that this table recorded as the former one, a problem of the used version, the same evidence of safety as for
    an update, and the name of the Owner's decision. The old values come from the table and never from the record.
    """
    former, approval = row["previous"], record["approval"]
    if former is None or former["version"] not in releases:
        reasons["recovery"] = "HOLD_NO_RECORDED_FORMER_VERSION"
    elif not isinstance(approval, dict) or set(approval) != {"decision", "reason"} or not APPROVAL.fullmatch(str(approval["decision"])) or not str(approval["reason"]).strip():
        reasons["recovery"] = "HOLD_NOT_APPROVED"
    else:
        used, back = releases[row["version"]], releases[former["version"]]
        if used["secure"] is not False and used["sound"] is not False and used["ci_failed"] is not True:
            reasons[row["version"]] = "REVIEW_NO_PROBLEM_OF_THE_USED_VERSION"
        reason = refusal({**row, "refused": {}}, back, now, days)
        if reason:
            reasons[former["version"]] = reason
        elif not reasons:
            return take({"version": former["version"], **former["follow"]}, dict(former["digests"]), dict(former["generated"]), approval["decision"])
    return answer("REVIEW" if all(reason.startswith("REVIEW") for reason in reasons.values()) else "HOLD")


def apply(files, table, record, decision, base, now, contents):
    """Every changed file of one accepted decision, or a refusal. Nothing is written here.

    The decision is made once more from the same record, base and files. Another record, a changed table or tree, an order
    with other values and an old decision therefore stop. `contents` holds the generated files that the record names.
    """
    require(isinstance(decision, dict) and set(decision) == DECISION and moment_of(decision["decided_at"]) is not None, "decision_fields")
    decided = instant(decision["decided_at"])
    require(decision == decide(files, table, record, base, decided), "decision_not_reproduced")
    require(decision["result"] == "CANDIDATE", "decision_is_no_candidate")
    require(decided <= now <= instant(decision["valid_until"]), "decision_expired")
    approval = record["approval"]["decision"] if decision["kind"] == "recovery" else None
    changed = synchronize(files, table, decision["dependency"], decision["to"], decision["digests"], decision["generated"], approval)
    for path, value in decision["generated"].items():
        if value != KEEP:
            require(path in contents and seal(contents[path]) == value, "generated_content:" + path)
            changed[path] = contents[path]
    require(sorted(changed) == decision["paths"], "paths_differ_from_the_decision")
    after = {**files, **changed}
    problems = check(after, load(after[TABLE]))
    require(not problems, "synchronisation_incomplete:" + "; ".join(problems[:3]))
    return changed


# --- what else names the changed files --------------------------------------------------------------------------------

def marks(text):
    """SHA-256 and Git blob identifier of a file."""
    data = text.encode("utf-8", "surrogateescape")
    return hashlib.sha256(data).hexdigest(), hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def renew(files, table, changed):
    """Carry the new identifiers of the changed files into the files of `renewed`, until nothing moves any more.

    Returns all changed files and the names of other files that still hold an old identifier. Those have their own rules.
    """
    first, files = dict(changed), current(files, table)
    for _ in range(5):
        swap = {old: new for name, text in changed.items() if name in files for old, new in zip(marks(files[name]), marks(text), strict=True) if old != new}
        if not swap:
            return changed, []
        pattern = re.compile("|".join(sorted(swap)))
        held = {name for name, text in {**files, **first}.items() if pattern.search(text)}
        own = sorted(held - set(select(held, table["renewed"])))
        following = {name: pattern.sub(lambda match: swap[match[0]], {**files, **first}[name]) for name in held if name not in own}
        if {**first, **following} == changed:
            return changed, own
        changed = {**first, **following}
    raise UpdateError("identifiers_never_settle")


def wording(files, decision):
    """Markdown files that still name an old version or a shortened old digest. Their sentences need a person."""
    old = [re.escape(value.removeprefix("v")) for slot, value in decision["from"].items() if value != decision["to"][slot]]
    version = re.compile("(?<![0-9.])(?:" + "|".join(old) + r")(?![0-9]|\.[0-9])")
    short = [digest[:8] for digest, new in decision["digests"].items() if digest != new]
    return [file for file in select(files, ["*.md"])
            if version.search(files[file]) or any(mark in files[file] for mark in short)]


# --- release lists of the publishers ------------------------------------------------------------------------------------

def listed(row, rows):
    """Releases from (name, time, prerelease, withdrawn), from the used version on, and the former version that the table recorded.

    Every judgement stays null, also the result of an earlier CI run: only the history of the pull requests knows it.
    """
    pattern, former, found = re.compile(row["extract"].replace("(?<", "(?P<")), (row["previous"] or {}).get("version"), []
    for tag, published, prerelease, withdrawn in rows:
        match = pattern.search(tag)
        if match and re.match(r"v?[0-9]", match["version"]) and (number(match["version"]) >= number(row["version"]) or match["version"] == former):
            found.append({"version": match["version"], "published_at": re.sub(r"\.[0-9]+Z$", "Z", published),
                          "prerelease": bool(MARKED.search(match["version"])) if prerelease is None else prerelease, "ci_failed": None, "evidence": [],
                          "affected_by": None, "authentic": None, "secure": None, "sound": False if withdrawn else None, "compatible": None,
                          "values": {}, "digests": {}, "generated": {}})
    return sorted(found, key=lambda item: number(item["version"]), reverse=True)


def collect(row, answer):
    """The releases of a saved answer of GitHub, the Terraform Registry or PyPI."""
    source = row["datasource"]
    if source == "github-releases":
        rows = [(item["tag_name"], item["published_at"], item["prerelease"], None) for item in answer if not item["draft"]]
    elif source == "terraform-provider":
        rows = [(item["attributes"]["version"], item["attributes"]["published-at"], None, None) for item in answer["included"] if item["type"] == "provider-versions"]
    elif source == "pypi":
        rows = [(version, min(part["upload_time_iso_8601"] for part in parts), None, all(part["yanked"] for part in parts))
                for version, parts in answer["releases"].items() if parts]
    else:
        raise UpdateError("no_release_list_for:" + source)
    return listed(row, rows)


def tree(root):
    """Read every tracked file of the working copy. Bytes that are not UTF-8 survive a round trip."""
    listing = subprocess.run(["git", "ls-files", "-z"], cwd=root, check=True, capture_output=True).stdout
    return {name: (root / name).read_bytes().decode("utf-8", "surrogateescape")
            for name in listing.decode("utf-8").split("\0")[:-1]}


def main(arguments=None):
    parser = argparse.ArgumentParser(description="Compare the pinned dependency versions with " + TABLE)
    parser.add_argument("command", choices=["check"])
    parser.parse_args(arguments)
    files = tree(Path(__file__).resolve().parents[2])
    table = load(files[TABLE])
    problems = check(files, table)
    print("\n".join(problems) or f"dependency versions: {len(table['dependencies'])} rows agree with the tree")
    return 1 if problems else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except UpdateError as error:
        print("dependency_updates: " + str(error), file=sys.stderr)
        sys.exit(2)
