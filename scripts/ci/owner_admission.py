"""One later pull request that protected main admits in advance.

The contract on protected main can hold one ``owner_admission`` record. The Owner grants it by
merging the pull request that adds it, so a pull request never admits itself. The record names one
pull request, and it allows two things that the checks otherwise refuse:

* an edit of the two Writer files, but only from and to the exact Git blobs in the record;
* more changed files than the ceiling, but only with every Full CI step.

The admitted pull request must remove the record, so it works once. It also ends at its expiry.
Every other check applies to the admitted pull request as it does to any other.
"""
from datetime import datetime
import json
import os
from pathlib import Path
import re

from integration_catalog import CONTRACT_PATH, CatalogError, fields, require, strict_json

KEY = "owner_admission"
STATE = "prod_writer_transition"
OWNER = "takayuki-ishida-engineer"
OID = re.compile(r"[0-9a-f]{40}")
STAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
MAX_DAYS = 14


def compact(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def instant(value):
    require(type(value) is str and STAMP.fullmatch(value), "admission_time")
    try:
        return datetime.fromisoformat(value)
    except ValueError as error:
        raise CatalogError("admission_time") from error


def admission(contract, writer_paths):
    """The validated record of one contract, or None."""
    if KEY not in contract:
        return None
    record = contract[KEY]
    fields(record, {"schema", "id", "pull_request", "head_ref", "issued_at", "expires_at",
                    "writer_edits", "large_full"}, "admission")
    require(record["schema"] == "owner-admission-v1" and type(record["id"]) is str
            and re.fullmatch(r"OD-[A-Z0-9]+(?:-[A-Z0-9]+)*", record["id"]), "admission_identity")
    require(type(record["pull_request"]) is int and record["pull_request"] > 0 and type(record["head_ref"]) is str
            and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]*", record["head_ref"]), "admission_pull_request")
    lifetime = (instant(record["expires_at"]) - instant(record["issued_at"])).total_seconds()
    require(0 < lifetime <= MAX_DAYS * 86400, "admission_lifetime")
    require(type(record["large_full"]) is bool and type(record["writer_edits"]) is dict
            and set(record["writer_edits"]) <= set(writer_paths)
            and (record["large_full"] or record["writer_edits"]), "admission_scope")
    for pair in record["writer_edits"].values():
        fields(pair, {"old", "new"}, "admission_writer")
        require(all(type(oid) is str and OID.fullmatch(oid) for oid in pair.values())
                and pair["old"] != pair["new"], "admission_writer_blob")
    return record


def current(record, when):
    require(instant(record["issued_at"]) <= when < instant(record["expires_at"]), "admission_expired")


def bind(record, base_commit, event_head):
    """The running event is the admitted same-repository pull request to main, by the Owner."""
    from main_fu_registry import main_pull
    require(main_pull(base_commit, event_head), "admission_main_only")
    event = strict_json(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    pull = event["pull_request"]
    require(event["action"] in ("opened", "synchronize", "reopened")
            and event["sender"]["login"] == pull["user"]["login"] == OWNER, "admission_owner_event")
    require(pull["number"] == record["pull_request"] and pull["head"]["ref"] == record["head_ref"],
            "admission_other_pull_request")


def writer_changes(before, after, writer_paths):
    """Exact blob edits of the Writer files between two trees. A deletion or a mode change is refused."""
    edits = {}
    for path in sorted(writer_paths):
        old, new = before.get(path), after.get(path)
        if old == new:
            continue
        require(old and new and tuple(old[:2]) == tuple(new[:2]) == ("100644", "blob"), "admission_writer_entry")
        edits[path] = {"old": old[2], "new": new[2]}
    return edits


def writer_edge(before, after, parent, edits, when, writer_paths):
    """One step of protected history, or the proposal on top of it. Returns the record that it used."""
    old, new = before[STATE], after[STATE]
    record = admission(before, writer_paths)
    admission(after, writer_paths)
    if not edits:
        require(compact(old) == compact(new), "writer_state_without_edit")
        return None
    require(record is not None and compact(record["writer_edits"]) == compact(edits), "writer_not_admitted")
    current(record, when)
    require(KEY not in after, "admission_not_consumed")
    expected = dict(old, active_epoch=old["active_epoch"] + 1, consumed=old["consumed"] + [
        {"registration": record, "registration_commit": parent}])
    require(old["pending"] is None and compact(new) == compact(expected), "writer_consumption_record")
    return record


def large_full(base, head, *, event_head, tested_tree, changes, now):
    """Admit one pull request above the changed-file ceiling. The caller then selects every step."""
    from main_fu_registry import WRITER_PATHS, candidate_entries, digest
    before, after = (strict_json(tree.read(CONTRACT_PATH)) for tree in (base, head))
    record = admission(before, WRITER_PATHS)
    require(record is not None and record["large_full"], "large_full_not_admitted")
    current(record, now)
    bind(record, base.rev, event_head)
    require(KEY not in after, "admission_not_consumed")
    entries = candidate_entries(base, head, event_head, tested_tree)
    require(sorted(tuple(change) for change in changes) == sorted(("A" if old is None else "M", name) for name, old, _ in entries), "large_full_inventory")
    return "%s PR %d files=%d exact_delta_sha256=%s" % (
        record["id"], record["pull_request"], len(entries), digest(json.dumps(entries, separators=(",", ":"))))
