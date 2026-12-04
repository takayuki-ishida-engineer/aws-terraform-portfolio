"""Evaluate complete, independently collected queue evidence for one PR workflow."""
from integration_premerge import SHA, canonical, require


CAPACITY = 100
IDENTITY = {"id", "attempt", "head", "base", "tree"}
PENDING = {"queued", "pending", "waiting", "requested"}


def queue_readback(previous, current, *, scope, prior_digest, current_digest, retained):
    """Classify retention and overflow without mutating any GitHub run."""
    require(isinstance(scope, dict) and set(scope) == {"repository", "pr", "workflow", "group"},
            "queue_scope")
    require(all(isinstance(scope[key], str) and scope[key] for key in ("repository", "workflow", "group"))
            and type(scope["pr"]) is int and scope["pr"] > 0, "queue_scope")

    def inventory(snapshot, expected_digest):
        require(isinstance(snapshot, dict)
                and set(snapshot) == {"scope", "complete", "total", "runs"}
                and snapshot["scope"] == scope and snapshot["complete"] is True
                and type(snapshot["total"]) is int and isinstance(snapshot["runs"], list)
                and snapshot["total"] == len(snapshot["runs"]) <= CAPACITY + 1,
                "queue_incomplete")
        require(canonical(snapshot) == expected_digest, "queue_anchor")
        rows = {}
        for row in snapshot["runs"]:
            require(isinstance(row, dict) and set(row) == IDENTITY | {"position", "status"},
                    "queue_identity")
            require(type(row["id"]) is int and row["id"] > 0 and row["id"] not in rows
                    and type(row["attempt"]) is int and row["attempt"] > 0
                    and type(row["position"]) is int and 1 <= row["position"] <= CAPACITY + 1
                    and all(isinstance(row[k], str) and SHA.fullmatch(row[k]) for k in ("head", "base", "tree"))
                    and isinstance(row["status"], str) and row["status"] in PENDING | {"cancelled"},
                    "queue_identity")
            rows[row["id"]] = row
        require({r["position"] for r in rows.values()} == set(range(1, len(rows)+1)),
                "queue_order")
        return rows

    before = inventory(previous, prior_digest)
    after = inventory(current, current_digest)
    require(isinstance(retained, tuple) and len(retained) == 3
            and all(type(run_id) is int for run_id in retained) and len(set(retained)) == 3,
            "queue_retention_inventory")

    def stable(run_id):
        return all(before[run_id][k] == after[run_id][k] for k in IDENTITY | {"position"})

    require(all(run_id in before and run_id in after and stable(run_id)
                and before[run_id]["status"] in PENDING and after[run_id]["status"] in PENDING
                and after[run_id]["position"] <= CAPACITY for run_id in retained), "queue_retained_run")
    require(before.keys() <= after.keys() and all(stable(run_id) for run_id in before),
            "queue_missing_or_replaced_run")
    cancelled = [r for r in after.values() if r["status"] == "cancelled"]
    require(all(r["position"] == CAPACITY + 1 for r in cancelled), "queue_cancelled_within_capacity")
    require(all(r["status"] == "cancelled" for r in after.values() if r["position"] > CAPACITY),
            "queue_overflow_pending")
    return {"retained": list(retained), "overflow_cancelled": [r["id"] for r in cancelled],
            "authorization": "READBACK_ONLY"}
