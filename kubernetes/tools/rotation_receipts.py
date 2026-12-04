"""Track reviewed certificate rotations and scoped NP-2B controller observations offline."""
from contextlib import closing
from hashlib import sha256
import json
import re
import sqlite3


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def pin(value):
    return isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value)


def offline_scope(scope):
    return (isinstance(scope, dict) and set(scope) == {"project","account_id","environment","region","partition"}
            and isinstance(scope["project"],str) and re.fullmatch(r"[a-z][a-z0-9-]{1,28}",scope["project"])
            and scope["account_id"] == "000000000000" and scope["environment"] == "dev"
            and scope["region"] == "ca-central-1" and scope["partition"] == "aws")


class RotationJournal:
    def __init__(self, path):
        self.path = path

    def append(self, receipt, *, expected_digest, subject, scope):
        """Enforce immutable versions and an independently authorized transition."""
        fields = {"scope","object_uid","generation","phase","old_sha256","new_sha256","parent_sha256","approval_ref","activation"}
        need(isinstance(receipt, dict) and set(receipt) == fields and digest(receipt) == expected_digest,
             "rotation-receipt-digest")
        need(isinstance(subject, str) and re.fullmatch(r"[0-9a-f-]{36}", subject)
             and receipt["scope"] == scope and offline_scope(scope)
             and receipt["object_uid"] == subject and receipt["activation"] == "PAUSED"
             and type(receipt["generation"]) is int and 0 < receipt["generation"] < 2**63
             and pin(receipt["old_sha256"]) and pin(receipt["new_sha256"])
             and receipt["old_sha256"] != receipt["new_sha256"]
             and isinstance(receipt["approval_ref"],str) and re.fullmatch(r"AP-[A-Z0-9-]+",receipt["approval_ref"]),
             "rotation-subject")
        allowed = {None: {"DUAL"}, "DUAL": {"ACTIVE","ROLLBACK"}, "ACTIVE": {"RETIRED","ROLLBACK"},
                   "RETIRED":{"DUAL"}, "ROLLBACK":{"DUAL"}}
        with closing(sqlite3.connect(self.path,isolation_level=None,timeout=3)) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                db.execute("""CREATE TABLE IF NOT EXISTS rotations (
                  uid TEXT NOT NULL, generation INTEGER NOT NULL, phase TEXT NOT NULL,
                  old_sha TEXT NOT NULL, new_sha TEXT NOT NULL, digest TEXT NOT NULL UNIQUE,
                  PRIMARY KEY(uid,generation))""")
                db.execute("""CREATE TRIGGER IF NOT EXISTS rotation_no_update BEFORE UPDATE ON rotations
                               BEGIN SELECT RAISE(ABORT,'immutable-rotation'); END""")
                db.execute("""CREATE TRIGGER IF NOT EXISTS rotation_no_delete BEFORE DELETE ON rotations
                               BEGIN SELECT RAISE(ABORT,'immutable-rotation'); END""")
                db.execute("""CREATE TRIGGER IF NOT EXISTS rotation_no_replace BEFORE INSERT ON rotations
                               WHEN EXISTS (SELECT 1 FROM rotations WHERE uid=NEW.uid AND generation=NEW.generation)
                               BEGIN SELECT RAISE(ABORT,'immutable-rotation'); END""")
                old = db.execute("""SELECT generation,phase,old_sha,new_sha,digest FROM rotations WHERE uid=?
                                     ORDER BY generation DESC LIMIT 1""",(subject,)).fetchone()
                generation, prior_phase, old_hash, new_hash, parent = old or (0,None,None,None,None)
                need(receipt["generation"] == generation+1 and receipt["parent_sha256"] == parent,
                     "rotation-parent-or-replay")
                phase = receipt["phase"]
                need(isinstance(phase,str) and phase in allowed[prior_phase],"rotation-transition")
                if prior_phase in ("DUAL","ACTIVE"):
                    need((receipt["old_sha256"],receipt["new_sha256"]) == (old_hash,new_hash),"rotation-key-drift")
                elif prior_phase in ("RETIRED","ROLLBACK"):
                    retained = new_hash if prior_phase == "RETIRED" else old_hash
                    need(receipt["old_sha256"] == retained,"rotation-rollback-anchor")
                db.execute("INSERT INTO rotations VALUES (?,?,?,?,?,?)",
                           (subject,receipt["generation"],phase,receipt["old_sha256"],receipt["new_sha256"],expected_digest))
                db.commit()
            except BaseException:
                db.rollback()
                raise
        return {"phase":phase,"activation":"PAUSED"}


def verify_np2b_controller(receipt, *, pinned_receipt, scope, pod_uid, network_policy_uid, policy_uid, pod_digest, stage_digest):
    """Admit a synthetic controller observation without asserting actual enforcement."""
    need(isinstance(receipt, dict) and digest(receipt) == pinned_receipt, "np2b-observation-digest")
    need(set(receipt) == {"scope","activation","uid","owner","target_pod_uid","stage_sha256","pod_spec_sha256","enforcement"}
         and receipt["scope"] == scope and offline_scope(scope)
         and receipt["activation"] == "PAUSED" and receipt["uid"] == policy_uid and pod_uid != policy_uid
         and receipt["target_pod_uid"] == pod_uid
         and all(isinstance(uid, str) and re.fullmatch(r"[0-9a-f-]{36}",uid)
                 for uid in (policy_uid,pod_uid,network_policy_uid))
         and len({policy_uid,pod_uid,network_policy_uid}) == 3,
         "np2b-observation-scope")
    need(receipt["owner"] == {"kind":"NetworkPolicy","uid":network_policy_uid,"controller":"EKS_VPC_CNI"},
         "np2b-owner-uid")
    need(pin(stage_digest) and pin(pod_digest) and receipt["stage_sha256"] == stage_digest
         and receipt["pod_spec_sha256"] == pod_digest, "np2b-stage-or-pod-drift")
    need(receipt["enforcement"] == {"mode":"standard","startup":"DEFAULT_ALLOW_UNTIL_POLICY",
                                  "runtime":"NOT_TESTED","additive":True}
         and receipt["enforcement"]["additive"] is True, "np2b-enforcement-boundary")
    return {"status":"BOUND_OFFLINE","activation":"PAUSED"}
