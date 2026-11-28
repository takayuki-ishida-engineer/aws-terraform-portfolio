#!/usr/bin/env python3
"""Deterministic shard planning and result checks for CI-INT-01.

These are pure functions. The caller must obtain the impact map and changed-file
completeness independently of candidate-produced reports.
"""
import re


class CatalogError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise CatalogError(message)


def identifiers(values, label):
    require(isinstance(values, (list, tuple)), label + ":not_sequence")
    require(all(isinstance(value, str) and re.fullmatch(r"[a-z][a-z0-9_]*", value)
                for value in values), label + ":invalid_id")
    require(len(values) == len(set(values)), label + ":duplicate_id")
    return set(values)


def graph(mapping, field, known):
    rows = mapping.get(field)
    require(isinstance(rows, dict), field + ":not_mapping")
    result = {}
    for source, targets in rows.items():
        require(source in known, field + ":unknown_source")
        targets = identifiers(targets, field)
        require(targets <= known and source not in targets, field + ":unknown_or_self_target")
        result[source] = targets
    return result


def shard_catalog(mapping):
    """Co-locate each dependency/companion component to preserve job-local files."""
    known = identifiers(mapping["steps"]["selectable"], "selectable")
    require(bool(known), "no_selectable_steps")
    prerequisites = graph(mapping, "prerequisites", known)
    companions = graph(mapping, "companions", known)
    visiting, done = set(), set()

    def visit(step):
        require(step not in visiting, "prerequisite_cycle")
        if step in done:
            return
        visiting.add(step)
        for prerequisite in sorted(prerequisites.get(step, ())):
            visit(prerequisite)
        visiting.remove(step)
        done.add(step)

    for step in sorted(known):
        visit(step)
    links = {step: set() for step in known}
    for edges in (prerequisites, companions):
        for step, targets in edges.items():
            for other in targets:
                links[step].add(other)
                links[other].add(step)
    remaining = set(known)
    groups = {}
    while remaining:
        seed = min(remaining)
        component, pending = set(), [seed]
        while pending:
            step = pending.pop()
            if step in component:
                continue
            component.add(step)
            pending.extend(links[step] - component)
        remaining -= component
        groups["shard_" + seed] = [step for step in mapping["steps"]["selectable"]
                                    if step in component]
    return groups


def select_shards(mapping, impacted, *, changed_count, enumerated_count,
                  complete, full=False, full_catalog_complete=False):
    """Select whole components, never trust an incomplete impact enumeration.

    Full fallback requires an independently established complete catalog;
    passing a boolean here is not itself proof of that condition.
    """
    groups = shard_catalog(mapping)
    known = set(mapping["steps"]["selectable"])
    impacted = identifiers(impacted, "impacted")
    require(impacted <= known, "unknown_impacted_step")
    require(type(changed_count) is int and type(enumerated_count) is int
            and 0 <= enumerated_count <= changed_count, "invalid_change_counts")
    require(type(complete) is bool and type(full) is bool and type(full_catalog_complete) is bool,
            "invalid_completeness_flags")
    require(not complete or changed_count == enumerated_count, "contradictory_change_counts")
    ceiling = mapping.get("max_changed_files")
    require(type(ceiling) is int and ceiling > 0, "invalid_changed_file_ceiling")
    if changed_count > ceiling or not complete or enumerated_count != changed_count:
        require(full and full_catalog_complete, "incomplete_impact_requires_verified_full")
    if full:
        require(full_catalog_complete, "unverified_full_catalog")
    selected = [name for name, steps in groups.items() if full or impacted.intersection(steps)]
    return {"shards": groups, "selected": selected, "full": full}


def verify_shards(groups, selected, outcomes):
    """Verify exact shard identities and exact success/skipped outcomes."""
    require(isinstance(groups, dict) and bool(groups), "invalid_shard_catalog")
    require(all(isinstance(name, str) and re.fullmatch(r"shard_[a-z][a-z0-9_]*", name)
                for name in groups), "invalid_shard_name")
    selected = identifiers(selected, "selected_shards")
    require(selected <= groups.keys(), "unknown_selected_shard")
    require(isinstance(outcomes, dict) and outcomes.keys() == groups.keys(), "missing_or_foreign_shard")
    for name in sorted(groups):
        expected = "success" if name in selected else "skipped"
        require(outcomes[name] == expected, "wrong_shard_outcome:" + name)
    return True
