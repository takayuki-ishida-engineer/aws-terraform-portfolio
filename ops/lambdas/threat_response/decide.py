"""From signals to one decision: record, tell people, ask for approval or contain within the pre-approved limits.

Pure functions. The rules follow policy 06B "Decide" and "Act":
- one weak trace is recorded; a name match alone is investigated first and never contained
- findings of the same log are one piece of evidence, and an attack sequence is not added to its own parts
- automatic containment needs independent evidence AND every safety check. A missing fact is a failed check.
- a time limit without an answer never turns into an automatic action
- a signal that arrives after its window, for example out of a dead letter queue, goes to people and never contains
- the executing side asks open_reasons() again right before every effect
"""
from datetime import datetime, timedelta, timezone
import re

import signals as form

RECORD, NOTIFY, APPROVAL, CONTAIN = "RECORD", "NOTIFY", "AWAIT_APPROVAL", "CONTAIN"
RANK = {form.WEAK: 0, form.MEDIUM: 1, form.HIGH: 2, form.CONFIRMED: 3}
SHARED = {"revoke_role_sessions"}  # every session of a role: people decide
MODES = {"enforce", "observe", "stopped"}
# What the approval of a person can cover. Every other reason stops the operation, also with an approval.
ACCEPTABLE = {"automation_not_enforced", "action_needs_a_person", "key_belongs_to_a_known_process", "service_would_stop", "instance_role_not_bounded"}
WORKLOAD_CATEGORIES = {"execution", "backdoor", "cryptocurrency", "trojan", "impact", "privilegeescalation", "defenseevasion", "defenseimpairment"}


def moment(text):
    value = datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    if value.utcoffset() != timedelta(0):
        raise form.Refused("time_without_utc")
    return value.astimezone(timezone.utc)


def key_of(row):
    """An instance and the session of its role belong to one incident. Signals without a subject are never added up."""
    subject = row["subject"]
    if subject["kind"] == "unknown":
        return "unknown:" + row["id"]
    if subject["kind"] == "instance_session":
        return "instance:" + subject["id"].split(":", 1)[1]
    return subject["kind"] + ":" + subject["id"]


def approved_change(signal, changes):
    """A change window names the principal, the exact actions and its time. Anything else is no approval."""
    for change in changes:
        if (signal.get("principal") == change["principal"] and signal.get("action") in change["actions"]
                and moment(change["from"]) <= moment(signal["time"]) <= moment(change["until"])):
            return change["reference"]
    return None


def outside_window(row, policy):
    """The signal was already too old, or in the future, when it was seen for the first time."""
    if "seen_at" not in row:
        return False
    age = moment(row["seen_at"]) - moment(row["time"])
    return age > timedelta(seconds=policy["window_seconds"]) or age < -timedelta(seconds=policy["clock_skew_seconds"])


def apply_running(change, now):
    return change.get("kind") == "apply" and moment(change["from"]) <= now <= moment(change["until"])


def evidence(rows):
    """Strongest signal per log. Logs that an attack sequence already combines are left out."""
    covered = {group for row in rows for group in row["covers"]}
    best = {}
    for row in rows:
        if row["group"] not in covered and RANK[row["strength"]] > RANK.get(best.get(row["group"]), -1):
            best[row["group"]] = row["strength"]
    return best


def actions_for(key, rows):
    """Smallest reversible step first. Pods, functions, buckets and the root user need a person with the runbook."""
    kind, name = key.split(":", 1)
    if kind == "access_key":
        return [("disable_access_key", name)]
    if kind == "role_session":
        return [("revoke_role_sessions", name.split(":", 1)[0])]
    if kind == "instance":
        session = any(row["subject"]["kind"] == "instance_session" for row in rows)
        workload = any(row["subject"]["kind"] == "instance" or row["category"] in WORKLOAD_CATEGORIES for row in rows)
        return [("deny_instance_session", name)] * session + [("isolate_instance", name)] * workload
    return []


def blockers(action, facts, control, policy):
    """Reasons that forbid an automatic action. An empty list is the only way to an automatic containment."""
    facts = facts or {}
    release = action.startswith("release_")
    found = [] if control.get("mode") == "enforce" else ["automation_not_enforced"]
    if release or action in SHARED or action not in policy["automatic_actions"]:
        found.append("action_needs_a_person")

    def need(name, wanted, reason):
        if name not in facts:
            found.append("fact_missing:" + name)
        elif facts[name] != wanted:
            found.append(reason)

    need("exists", True, "target_not_found")
    need("protected", False, "protected_target")
    need("change_running", False, "configuration_change_running")
    if action == "disable_access_key":
        need("known_use", False, "key_belongs_to_a_known_process")
    if action in ("deny_instance_session", "isolate_instance"):
        need("allowed", True, "target_not_pre_approved")
        need("cluster_node", False, "kubernetes_or_karpenter_would_replace_it")
        need("scheduled", False, "a_schedule_would_change_it")
        if "healthy_peers" not in facts:
            found.append("fact_missing:healthy_peers")
        elif facts["healthy_peers"] < policy["minimum_healthy_peers"]:
            found.append("service_would_stop")
    if action in ("deny_instance_session", "revoke_role_sessions"):
        need("role_bounded", True, "role_without_boundary")
        need("policy_slot_free", True, "no_policy_slot")
    if action == "isolate_instance":
        need("single_interface", True, "several_network_interfaces")
        need("separable", True, "scaling_group_not_separable")
        if facts.get("role_bounded") is not True:  # also an instance without a role: no automation, but a person may still isolate it
            found.append("instance_role_not_bounded")
    if release:
        need("still_contained", True, "target_changed")
        need("restore_is_safe", True, "restore_state_not_safe")
    return sorted(found)


def open_reasons(plan, facts, control, policy):
    """What stands against an approved operation at this moment. An empty list is the only way to an effect.

    A machine approval covers no reason. The approval of a person covers only the impacts that the operation names, and
    not a larger one: fewer healthy instances than the person has seen always stop it.
    """
    if control.get("mode") not in MODES:
        return ["control_record_missing"]
    if control["mode"] == "stopped":
        return ["automation_stopped"]
    found = blockers(plan["action"], facts, control, policy)
    if plan["requires"] == "machine":
        return found
    accepted = {"automation_not_enforced", "action_needs_a_person"} | (set(plan["parameters"].get("accepted", [])) & ACCEPTABLE)
    left = [reason for reason in found if reason not in accepted]
    if facts.get("healthy_peers", 0) < plan["parameters"].get("healthy_peers", 0):
        left.append("service_impact_grew")
    return sorted(left)


def proof(groups):
    """AWS itself reports the exposure, or two logs agree and one of them is certain enough."""
    strong = [strength for strength in groups.values() if RANK[strength] >= RANK[form.MEDIUM]]
    top = max((RANK[strength] for strength in groups.values()), default=-1)
    return top == RANK[form.CONFIRMED] or (len(strong) >= 2 and top >= RANK[form.HIGH])


def decide(key, rows, facts, control, changes, policy, now, since=None):
    """One decision for one subject. `facts` maps an action name to the facts that were read for it.

    `since` keeps the evidence of an incident that is still open. Automatic containment needs its proof inside the window.
    """
    start = now - timedelta(seconds=policy["window_seconds"])
    begin = min(start, since) if since else start
    fresh = [row for row in rows if begin <= moment(row["time"]) <= now + timedelta(seconds=policy["clock_skew_seconds"]) and row["category"] != "sample"]
    known = {row["id"]: approved_change(row, changes) for row in fresh}
    rest = [row for row in fresh if not known[row["id"]]]
    groups = evidence(rest)
    strong = sorted(group for group, strength in groups.items() if RANK[strength] >= RANK[form.MEDIUM])
    top = max((RANK[strength] for strength in groups.values()), default=-1)
    result = {"key": key, "outcome": RECORD, "actions": [], "reasons": [], "groups": groups, "evidence": sorted(row["id"] for row in rest),
              "decided_at": now.isoformat(), "policy": policy["version"]}
    late = [row for row in rows if row["category"] != "sample" and RANK[row["strength"]] >= RANK[form.MEDIUM] and outside_window(row, policy)
            and not approved_change(row, changes)]
    if late and not strong:  # a weak trace inside the window does not hide it
        return dict(result, outcome=NOTIFY, reasons=["signal_outside_its_window"], evidence=sorted(row["id"] for row in late))
    if not rest:
        result["reasons"] = ["approved_change"] if fresh else ["no_signal_in_the_window"]
        return result
    if not strong:
        result["reasons"] = ["single_weak_trace"]
        return result
    if {row["category"] for row in rest if RANK[row["strength"]] >= RANK[form.MEDIUM]} == {"framework-name"}:
        return dict(result, outcome=NOTIFY, reasons=["name_match_investigate_first"])
    if len(strong) == 1 and top < RANK[form.HIGH]:
        return dict(result, outcome=NOTIFY, reasons=["single_medium_signal"])
    proven = proof(evidence([row for row in rest if moment(row["time"]) >= start]))
    weakness = "evidence_older_than_the_window" if proof(groups) else "single_high_signal" if len(strong) == 1 else "no_high_signal"
    candidates = actions_for(key, rest)
    if not candidates:
        return dict(result, outcome=NOTIFY, reasons=["runbook_for_people:" + key.split(":", 1)[0]])
    for name, target in candidates:
        found = blockers(name, (facts or {}).get(name), control, policy)
        reasons = ([] if proven else [weakness]) + found
        result["actions"].append({"name": name, "target": target, "approval": "human" if reasons else "machine", "reasons": reasons, "blockers": found})
    # A later step never overtakes an earlier one that waits for a person.
    waiting = False
    for action in result["actions"]:
        waiting = waiting or action["approval"] == "human"
        if waiting and action["approval"] == "machine":
            action.update(approval="human", reasons=["earlier_step_waits"])
    automatic = result["actions"][0]["approval"] == "machine"
    return dict(result, outcome=CONTAIN if automatic else APPROVAL, reasons=sorted({reason for a in result["actions"] for reason in a["reasons"]}))


def policy_errors(policy):
    """The limits themselves are checked at start, so that a wrong configuration stops the automation."""
    errors = []
    ranges = {"window_seconds": (300, 86400), "clock_skew_seconds": (0, 300), "minimum_healthy_peers": (1, 100), "approval_seconds": (1, 900),
              "automatic_per_hour": (0, 10), "answer_seconds": (300, 3600), "rounds": (1, 2)}
    if set(policy) != set(ranges) | {"version", "automatic_actions"}:
        errors.append("fields")
    for name, (low, high) in ranges.items():
        if type(policy.get(name)) is not int or not low <= policy[name] <= high:
            errors.append(name)
    allowed = {"disable_access_key", "deny_instance_session", "isolate_instance"}
    if not isinstance(policy.get("automatic_actions"), list) or not set(policy["automatic_actions"]) <= allowed:
        errors.append("automatic_actions")
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,40}", str(policy.get("version", ""))):
        errors.append("version")
    return sorted(errors)
