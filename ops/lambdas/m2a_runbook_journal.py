"""Durable local Q2R reference for RB-07 and SSM approval readback.

Callers must independently verify authority, time, inventory and service receipts.
The journal accepts narrow fixture identities and returns draft intent metadata.
It opens no cloud connection and performs no send, delete or SSM operation.
"""

from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from hashlib import sha256
import json
import re
import sqlite3

from m2a_approval_contract import Refused, Scope, first_effect


@dataclass(frozen=True)
class Request:
    operation_id: str
    target: str
    scope: Scope
    policy_digest: str


@dataclass(frozen=True)
class Replay:
    request: Request
    source_queue: str
    destination_queue: str
    route_id: str
    generation: int
    cap: int
    messages: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class SSM:
    request: Request
    document: str
    document_version: int
    parameters_digest: str


@dataclass(frozen=True)
class Lease:
    operation_id: str
    owner: str
    fence: int


@dataclass(frozen=True)
class Receipt:
    attempt_id: str
    resource: str
    external_id: str
    evidence_digest: str


@dataclass(frozen=True)
class QueueReadback:
    # source_generation binds the fixed initial inventory and exclusive drain.
    source_queue: str
    source_generation: str
    exact_visible: int
    exact_in_flight: int
    exact_delayed: int
    quiesced: bool
    evidence_digest: str


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def request_digest(spec):
    return digest(asdict(spec))


def check(condition, reason):
    if not condition:
        raise Refused(reason)


def is_id(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9._:/-]{1,160}", value) is not None


def is_digest(value):
    return isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value) is not None


SSM_NONTERMINAL = frozenset({"Pending", "InProgress", "Waiting"})
SSM_TERMINAL = frozenset({"Success", "Failed", "Cancelled", "TimedOut", "Rejected"})


SFN_PAYLOAD_BUDGET = 65_536
SFN_HARD_LIMIT = 262_144


def verify_sfn_readback(raw, *, evidence_reference=None):
    """Project only status and an independently verified immutable reference."""
    check(isinstance(raw, bytes) and len(raw) <= SFN_HARD_LIMIT, "sfn-hard-limit")
    check(len(raw) <= SFN_PAYLOAD_BUDGET, "sfn-payload-budget")

    def unique(pairs):
        out = dict(pairs)
        check(len(out) == len(pairs), "sfn-duplicate-field")
        return out

    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    except (UnicodeError, json.JSONDecodeError, RecursionError):
        raise Refused("sfn-input-format") from None
    check(isinstance(value, dict) and set(value) <= {"approval", "execution", "evidence"},
          "sfn-input-fields")
    check(value.get("approval") == "CONSUMED_ONCE_VERIFIED", "sfn-approval-readback")
    if "execution" in value:
        status = value["execution"]
        check(isinstance(status, str) and status in SSM_NONTERMINAL | SSM_TERMINAL, "sfn-execution-readback")
    if "evidence" in value:
        ref = value["evidence"]
        required = {"bucket", "key", "version", "sha256"}
        check(isinstance(ref, dict) and set(ref) == required and ref == evidence_reference
              and isinstance(ref["bucket"], str) and re.fullmatch(r"[a-z0-9][a-z0-9-]{1,61}[a-z0-9]", ref["bucket"])
              and isinstance(ref["key"], str) and re.fullmatch(r"[a-zA-Z0-9_./-]{1,512}", ref["key"])
              and all(part not in ("", ".", "..") for part in ref["key"].split("/"))
              and isinstance(ref["version"], str) and ref["version"] != "null"
              and re.fullmatch(r"[a-zA-Z0-9._~-]{1,128}", ref["version"])
              and is_digest(ref["sha256"]), "sfn-artifact-reference")
    return value


@dataclass(frozen=True)
class AlarmReceipt:
    """Exact scope and state from the independent delivery and alarm readbacks."""

    account_id: str
    region: str
    alarm_arn: str
    delivery_id: str
    envelope_sha256: str
    generation: int
    observed_at: int
    valid_until: int
    suppressed: bool
    maintenance: bool
    stopped: bool
    active: bool
    channel: str


class Journal:
    def __init__(self, path):
        self.path = path
        with self.transaction() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS operations (
                operation_id TEXT PRIMARY KEY, approval_id TEXT NOT NULL UNIQUE,
                kind TEXT NOT NULL, payload TEXT NOT NULL, request_digest TEXT NOT NULL,
                deadline INTEGER NOT NULL, source_queue TEXT, replay_key TEXT UNIQUE,
                lease_owner TEXT, lease_until INTEGER, fence INTEGER NOT NULL DEFAULT 0,
                last_time INTEGER NOT NULL, closed INTEGER NOT NULL DEFAULT 0,
                execution_id TEXT, observed_seq INTEGER NOT NULL DEFAULT 0, ssm_status TEXT)""")
            db.execute("""CREATE UNIQUE INDEX IF NOT EXISTS one_open_replay
                ON operations(source_queue) WHERE kind='RB07' AND closed=0""")
            db.execute("""CREATE TABLE IF NOT EXISTS messages (
                operation_id TEXT NOT NULL REFERENCES operations(operation_id),
                original_id TEXT NOT NULL, business_id TEXT NOT NULL, state TEXT NOT NULL,
                sent_id TEXT, PRIMARY KEY(operation_id, original_id), UNIQUE(operation_id, business_id))""")
            db.execute("CREATE UNIQUE INDEX IF NOT EXISTS one_destination_receipt ON messages(operation_id,sent_id)")
            db.execute("CREATE UNIQUE INDEX IF NOT EXISTS one_ssm_execution ON operations(execution_id)")
            db.execute("""CREATE TABLE IF NOT EXISTS alarm_intake (
                delivery_id TEXT PRIMARY KEY, alarm_arn TEXT NOT NULL, generation INTEGER NOT NULL,
                envelope_digest TEXT NOT NULL, disposition TEXT NOT NULL)""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS alarm_intake_append_update
                BEFORE UPDATE ON alarm_intake BEGIN SELECT RAISE(ABORT,'immutable-alarm-intake'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS alarm_intake_append_delete
                BEFORE DELETE ON alarm_intake BEGIN SELECT RAISE(ABORT,'immutable-alarm-intake'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS alarm_intake_append_replace
                BEFORE INSERT ON alarm_intake WHEN EXISTS (
                    SELECT 1 FROM alarm_intake WHERE delivery_id=NEW.delivery_id)
                BEGIN SELECT RAISE(ABORT,'immutable-alarm-intake'); END""")
            db.execute("""CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY, operation_id TEXT NOT NULL REFERENCES operations(operation_id),
                happened_at INTEGER NOT NULL, original_id TEXT, transition TEXT NOT NULL,
                evidence_digest TEXT, external_id TEXT)""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS block_event_update BEFORE UPDATE ON events
                BEGIN SELECT RAISE(ABORT,'immutable-journal-event'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS block_event_delete BEFORE DELETE ON events
                BEGIN SELECT RAISE(ABORT,'immutable-journal-event'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS block_event_replacement BEFORE INSERT ON events
                WHEN EXISTS (SELECT 1 FROM events WHERE id=NEW.id)
                BEGIN SELECT RAISE(ABORT,'immutable-journal-event'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS block_approval_identity_update
                BEFORE UPDATE OF operation_id,approval_id,kind,payload,request_digest,deadline,source_queue,replay_key
                ON operations BEGIN SELECT RAISE(ABORT,'immutable-approval-binding'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS block_operation_delete BEFORE DELETE ON operations
                BEGIN SELECT RAISE(ABORT,'immutable-approval-binding'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS block_operation_replacement BEFORE INSERT ON operations
                WHEN EXISTS (SELECT 1 FROM operations WHERE operation_id=NEW.operation_id
                    OR approval_id=NEW.approval_id OR replay_key=NEW.replay_key OR execution_id=NEW.execution_id
                    OR (kind='RB07' AND closed=0 AND NEW.kind='RB07' AND NEW.closed=0
                        AND source_queue=NEW.source_queue))
                BEGIN SELECT RAISE(ABORT,'journal-identity-or-writer-conflict'); END""")
            db.execute("""CREATE TABLE IF NOT EXISTS policy_observations (
                target TEXT NOT NULL, generation INTEGER NOT NULL, version INTEGER NOT NULL,
                policy_digest TEXT NOT NULL, disposition TEXT NOT NULL, PRIMARY KEY (target,generation))""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS policy_observations_no_change
                BEFORE UPDATE ON policy_observations BEGIN SELECT RAISE(ABORT,'immutable-policy-observation'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS policy_observations_no_delete
                BEFORE DELETE ON policy_observations BEGIN SELECT RAISE(ABORT,'immutable-policy-observation'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS policy_observations_no_replace
                BEFORE INSERT ON policy_observations WHEN EXISTS (
                  SELECT 1 FROM policy_observations WHERE target=NEW.target AND generation=NEW.generation)
                BEGIN SELECT RAISE(ABORT,'immutable-policy-observation'); END""")

            db.execute("""CREATE TABLE IF NOT EXISTS evidence_receipts (
                object_key TEXT PRIMARY KEY, object_version TEXT NOT NULL,
                evidence_digest TEXT NOT NULL, retain_until INTEGER NOT NULL,
                delivery_digest TEXT NOT NULL)""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS evidence_receipts_no_change
                BEFORE UPDATE ON evidence_receipts BEGIN SELECT RAISE(ABORT,'immutable-evidence'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS evidence_receipts_no_delete
                BEFORE DELETE ON evidence_receipts BEGIN SELECT RAISE(ABORT,'immutable-evidence'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS evidence_receipts_no_replace
                BEFORE INSERT ON evidence_receipts WHEN EXISTS (
                  SELECT 1 FROM evidence_receipts WHERE object_key=NEW.object_key)
                BEGIN SELECT RAISE(ABORT,'immutable-evidence'); END""")


    @contextmanager
    def transaction(self):
        db = sqlite3.connect(self.path, isolation_level=None, timeout=5)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        except sqlite3.IntegrityError as exc:
            db.rollback()
            raise Refused("journal-identity-or-writer-conflict") from exc
        finally:
            db.close()  # Also rolls back any incomplete transaction.

    def record_relay_alarm(self, event, receipt, *, observed_route, expected_route_sha256, approved_path, now):
        """Bind independently observed hops to the alarm; never dispatch replay or DLQ."""
        check(isinstance(observed_route,dict)
              and set(observed_route) == {"event_sha256","delivery_id","channel","hops"}
              and is_digest(expected_route_sha256) and digest(observed_route) == expected_route_sha256,
              "alarm-relay-receipt")
        check(isinstance(receipt,AlarmReceipt)
              and (observed_route["event_sha256"],observed_route["delivery_id"],observed_route["channel"]) ==
                  (receipt.envelope_sha256,receipt.delivery_id,receipt.channel), "alarm-relay-subject")
        hops = observed_route["hops"]
        check(isinstance(hops,list) and 2 <= len(hops) <= 8 and all(is_id(hop) for hop in hops)
              and len(set(hops)) == len(hops), "alarm-relay-loop")
        check(isinstance(approved_path,tuple) and tuple(hops) == approved_path, "alarm-relay-path")
        return self.record_alarm(event, receipt, now=now)

    def record_alarm(self, event, receipt, *, now):
        """Record a bounded, authenticated offline envelope. No action dispatcher."""
        check(isinstance(receipt, AlarmReceipt) and receipt.account_id == "000000000000"
              and receipt.region == "ca-central-1" and isinstance(receipt.alarm_arn, str) and re.fullmatch(
                  r"arn:aws:cloudwatch:ca-central-1:000000000000:alarm:[A-Za-z0-9_.-]{1,128}", receipt.alarm_arn)
              and is_id(receipt.delivery_id) and is_digest(receipt.envelope_sha256)
              and type(now) is int and type(receipt.observed_at) is int and type(receipt.valid_until) is int
              and receipt.observed_at <= now < receipt.valid_until and type(receipt.generation) is int
              and receipt.generation >= 0 and all(type(value) is bool for value in
                  (receipt.suppressed, receipt.maintenance, receipt.stopped, receipt.active))
              and isinstance(receipt.channel, str) and receipt.channel in {"BUS", "ARCHIVE_REPLAY", "DLQ"}, "alarm-readback")
        fields = {"schema", "source", "type", "account", "region", "alarm", "id", "generation", "state"}
        check(isinstance(event, dict) and set(event) in (fields, fields | {"replay_name"})
              and event["schema"] == "alarm-envelope-v1" and event["source"] == "aws.cloudwatch"
              and event["type"] == "CloudWatch Alarm State Change"
              and (event["account"], event["region"], event["alarm"], event["id"]) ==
                  (receipt.account_id, receipt.region, receipt.alarm_arn, receipt.delivery_id)
              and type(event["generation"]) is int and 0 <= event["generation"] <= receipt.generation
              and event["state"] in ("ALARM", "OK", "INSUFFICIENT_DATA")
              and ("replay_name" not in event or is_id(event["replay_name"])), "alarm-delivery")
        envelope = digest(event)
        check(envelope == receipt.envelope_sha256, "alarm-delivery-digest")
        with self.transaction() as db:
            prior = db.execute("SELECT envelope_digest FROM alarm_intake WHERE delivery_id=?",
                               (receipt.delivery_id,)).fetchone()
            if prior is not None:
                check(prior["envelope_digest"] == envelope, "alarm-delivery-rewrite")
                return {"status": "DUPLICATE", "side_effect": "PROHIBITED"}
            previous = db.execute("""SELECT max(generation) FROM alarm_intake
                WHERE alarm_arn=? AND disposition IN ('RECORDED_PENDING_SEPARATE_APPROVAL','SUPPRESSED_OR_INACTIVE')""",
                                  (receipt.alarm_arn,)).fetchone()[0]
            if receipt.channel != "BUS" or "replay_name" in event:
                status = "REPLAY_OR_DLQ"
            elif event["generation"] != receipt.generation or (previous is not None and event["generation"] <= previous):
                status = "STALE"
            elif not receipt.active or event["state"] != "ALARM" or receipt.suppressed or receipt.maintenance or receipt.stopped:
                status = "SUPPRESSED_OR_INACTIVE"
            else:
                status = "RECORDED_PENDING_SEPARATE_APPROVAL"
            db.execute("INSERT INTO alarm_intake VALUES (?,?,?,?,?)",
                       (receipt.delivery_id, receipt.alarm_arn, event["generation"], envelope, status))
        return {"status": status, "side_effect": "PROHIBITED"}

    def observe_policy(self, policy, *, receipt, expected_baseline_digest, expected_deployment_digest, now):
        """Persist a fixture deployment readback and classify drift or authenticated rollback."""
        fields = {"target", "generation", "version", "baseline_sha256", "mode"}
        check(isinstance(policy, dict) and set(policy) == fields
              and policy["target"] == "fixture-dev-appconfig-ops-policy"
              and all(type(policy[key]) is int and 0 < policy[key] < 2**63
                      for key in ("version", "generation"))
              and policy["mode"] in ("RUN", "STOP")
              and is_digest(policy["baseline_sha256"]) and is_digest(expected_baseline_digest)
              and is_digest(expected_deployment_digest), "policy-shape")
        policy_digest = digest(policy)
        check(isinstance(receipt, dict) and set(receipt) == {"target", "policy_sha256", "observed_at", "expires_at"}
              and receipt["target"] == policy["target"] and receipt["policy_sha256"] == policy_digest
              and all(type(value) is int for value in (now, receipt["observed_at"], receipt["expires_at"]))
              and receipt["observed_at"] <= now < receipt["expires_at"], "policy-readback")
        target, generation, version = (policy[key] for key in ("target", "generation", "version"))
        with self.transaction() as db:
            prior = db.execute("""SELECT generation,policy_digest,disposition FROM policy_observations
                                  WHERE target=? ORDER BY generation DESC LIMIT 1""", (target,)).fetchone()
            if prior and generation <= prior["generation"]:
                check(generation == prior["generation"] and policy_digest == prior["policy_digest"],
                      "policy-generation-replay")
                return {"status": "DUPLICATE", "side_effect": "PROHIBITED"}
            if (policy["baseline_sha256"], policy_digest) != (expected_baseline_digest, expected_deployment_digest):
                status = "DRIFT"
            elif policy["mode"] == "STOP":
                status = "EMERGENCY_STOP"
            else:
                stopped = db.execute("""SELECT 1 FROM policy_observations
                                       WHERE target=? AND disposition='EMERGENCY_STOP' LIMIT 1""",
                                     (target,)).fetchone()
                last_reviewed = db.execute("""SELECT version FROM policy_observations
                                             WHERE target=? AND disposition!='DRIFT'
                                             ORDER BY generation DESC LIMIT 1""", (target,)).fetchone()
                pending = prior and prior["disposition"] == "ROLLBACK_OR_RESTART_REVIEW"
                if stopped or pending or (last_reviewed and version < last_reviewed["version"]):
                    status = "ROLLBACK_OR_RESTART_REVIEW"
                else:
                    status = "OBSERVED"
            db.execute("INSERT INTO policy_observations VALUES (?,?,?,?,?)",
                       (target, generation, version, policy_digest, status))
        return {"status": status, "side_effect": "PROHIBITED"}


    def record_evidence_receipt(self, content, *, write, delivery, verified_delivery_digest, minimum_until, now):
        """Bind offline evidence readbacks and retain only version and digest metadata."""
        check(isinstance(content, bytes) and 0 < len(content) <= SFN_PAYLOAD_BUDGET
              and type(now) is int and type(minimum_until) is int and 0 <= now < minimum_until < 2**63,
              "evidence-content")
        check(isinstance(write, dict) and set(write) == {
                  "bucket", "key", "version", "condition", "sha256", "retain_until"},
              "evidence-write-shape")
        key, version = write["key"], write["version"]
        check(write["bucket"] == "fixture-dev-audit-evidence"
              and isinstance(key, str) and re.fullmatch(r"audit/[A-Za-z0-9_-]{1,90}\.json", key)
              and isinstance(version, str) and re.fullmatch(r"[a-zA-Z0-9._~-]{1,128}", version)
              and version != "null" and write["condition"] == "*"
              and type(write["retain_until"]) is int and minimum_until <= write["retain_until"] < 2**63
              and sha256(content).hexdigest() == write["sha256"], "evidence-write-binding")
        check(isinstance(delivery, dict) and set(delivery) == {
                  "bucket", "key", "version", "operation", "object_sha256", "log_sha256"},
              "evidence-delivery-shape")
        check(delivery["bucket"] == "fixture-dev-cloudtrail-delivery"
              and delivery["operation"] == "PutObject"
              and (delivery["key"], delivery["version"], delivery["object_sha256"]) == (key, version, write["sha256"])
              and is_digest(delivery["log_sha256"]) and is_digest(verified_delivery_digest)
              and digest(delivery) == verified_delivery_digest, "evidence-delivery-binding")
        with self.transaction() as db:
            check(db.execute("SELECT 1 FROM evidence_receipts WHERE object_key=?", (key,)).fetchone() is None,
                  "evidence-duplicate-key")
            db.execute("INSERT INTO evidence_receipts VALUES (?,?,?,?,?)",
                       (key, version, write["sha256"], write["retain_until"], verified_delivery_digest))
        return {"status": "RECORDED_OFFLINE", "side_effect": "PROHIBITED"}

    def _event(self, db, operation_id, now, transition, original=None, evidence=None, external_id=None):
        db.execute("INSERT INTO events(operation_id,happened_at,original_id,transition,evidence_digest,external_id) "
                   "VALUES (?,?,?,?,?,?)", (operation_id, now, original, transition, evidence, external_id))

    def _authorize(self, db, kind, spec, now, approval, consumption, expectation, **identity):
        request = spec.request
        check(is_id(request.operation_id) and type(now) is int and now >= 0, "operation-identity")
        # Fixture boundary remains in place until the AWS persistence and IAM contracts are accepted.
        check(request.scope.account_id == "000000000000" and request.scope.environment == "dev", "fixture-scope")
        check(approval.operation_id == request.operation_id, "approval-operation")
        binding = request_digest(spec)
        first_effect(approval=approval, approved_scope=request.scope, policy_digest=request.policy_digest,
                     request_digest=binding, target=request.target, latest_consumption_receipt=consumption,
                     expected_consumption=expectation, now=datetime.fromtimestamp(now, timezone.utc))
        deadline = int(approval.issued_at.timestamp()) + approval.ttl_seconds
        db.execute("""INSERT INTO operations(operation_id,approval_id,kind,payload,request_digest,deadline,
                   source_queue,replay_key,last_time) VALUES (?,?,?,?,?,?,?,?,?)""",
                   (request.operation_id, approval.approval_id, kind, json.dumps(asdict(spec)), binding, deadline,
                    identity.get("source_queue"), identity.get("replay_key"), now))

    def open_replay(self, spec, *, now, approval, consumption, expectation):
        request = spec.request
        scope = request.scope
        prefix = f"arn:{scope.partition}:sqs:{scope.region}:{scope.account_id}:"

        def source_bound(arn):
            return (isinstance(arn, str) and arn.startswith(prefix)
                    and re.fullmatch(r"[A-Za-z0-9_-]{1,75}(?:\.fifo)?", arn.removeprefix(prefix)) is not None)

        check(source_bound(spec.source_queue) and source_bound(spec.destination_queue)
              and spec.source_queue != spec.destination_queue and request.target == spec.destination_queue
              and spec.source_queue.endswith(".fifo") == spec.destination_queue.endswith(".fifo"), "queue-binding")
        check(type(spec.cap) is int and spec.cap > 0 and type(spec.generation) is int and spec.generation >= 0
              and is_id(spec.route_id) and isinstance(spec.messages, tuple) and len(spec.messages) <= spec.cap,
              "hard-cap-or-replay-identity")
        check(all(isinstance(pair, tuple) and len(pair) == 2 and all(is_id(part) for part in pair)
                  for pair in spec.messages), "exact-original-inventory")
        # One operation per physical source/route/generation. The stored inventory also
        # reserves the complete maximum send count before the first dispatch is eligible.
        key = digest([spec.source_queue, spec.route_id, spec.generation])
        operation = request.operation_id
        with self.transaction() as db:
            self._authorize(db, "RB07", spec, now, approval, consumption, expectation,
                            source_queue=spec.source_queue, replay_key=key)
            db.executemany("INSERT INTO messages VALUES (?,?,?,'RESERVED',NULL)",
                           [(operation, original, business) for original, business in spec.messages])
            self._event(db, operation, now, "APPROVAL_CONSUMED_AND_INVENTORY_RESERVED", evidence=request_digest(spec))

    def _row(self, db, kind, operation, now):
        row = db.execute("SELECT * FROM operations WHERE operation_id=? AND kind=?", (operation, kind)).fetchone()
        check(row is not None and type(now) is int and now >= row["last_time"], "operation-or-clock")
        db.execute("UPDATE operations SET last_time=? WHERE operation_id=?", (now, operation))
        return row

    def lease(self, operation, owner, *, now, seconds):
        check(is_id(owner) and type(seconds) is int and 1 <= seconds <= 900, "lease-input")
        with self.transaction() as db:
            row = self._row(db, "RB07", operation, now)
            check(not row["closed"] and (row["lease_until"] is None or now >= row["lease_until"]), "lease-active-or-closed")
            fence = row["fence"] + 1
            db.execute("UPDATE operations SET lease_owner=?,lease_until=?,fence=? WHERE operation_id=?",
                       (owner, now + seconds, fence, operation))
            self._event(db, operation, now, "LEASE_ACQUIRED", external_id=owner)
            return Lease(operation, owner, fence)

    def _leased(self, db, lease, now):
        row = self._row(db, "RB07", lease.operation_id, now)
        check(not row["closed"] and type(lease.fence) is int and lease.fence > 0
              and (row["lease_owner"], row["fence"]) == (lease.owner, lease.fence)
              and now < row["lease_until"], "lease-fence")
        return row

    def _message(self, db, operation, original):
        row = db.execute("SELECT * FROM messages WHERE operation_id=? AND original_id=?", (operation, original)).fetchone()
        check(row is not None, "unreserved-original")
        return row

    def _set_message(self, db, operation, original, state, sent_id):
        db.execute("UPDATE messages SET state=?,sent_id=? WHERE operation_id=? AND original_id=?",
                   (state, sent_id, operation, original))

    def begin_replay_step(self, lease, original, *, step, now):
        check(step in {"SEND", "DELETE"}, "replay-step")
        expected = "RESERVED" if step == "SEND" else "SENT"
        with self.transaction() as db:
            row = self._leased(db, lease, now)
            check(now < row["deadline"], "approval-window-expired")
            pending = db.execute("SELECT 1 FROM messages WHERE operation_id=? AND "
                                 "state IN ('SEND_INTENT','SEND_UNKNOWN','DELETE_INTENT','DELETE_UNKNOWN') LIMIT 1",
                                 (lease.operation_id,)).fetchone()
            check(pending is None, "reconcile-before-new-intent")
            message = self._message(db, lease.operation_id, original)
            check(message["state"] == expected, "send-or-delete-order")
            self._set_message(db, lease.operation_id, original, step + "_INTENT", message["sent_id"])
            token = digest([row["request_digest"], original, message["business_id"], step])
            self._event(db, lease.operation_id, now, step + "_INTENT", original, external_id=token)
            return {"attempt_id": token, "side_effect": "PROHIBITED"}

    def reconcile_replay_step(self, lease, original, *, step, now, receipt=None):
        check(step in {"SEND", "DELETE"}, "replay-step")
        with self.transaction() as db:
            row = self._leased(db, lease, now)
            message = self._message(db, lease.operation_id, original)
            check(message["state"] in {step + "_INTENT", step + "_UNKNOWN"}, "missing-replay-intent")
            if receipt is None:
                self._set_message(db, lease.operation_id, original, step + "_UNKNOWN", message["sent_id"])
                self._event(db, lease.operation_id, now, step + "_UNKNOWN", original)
                return "RECONCILE_ONLY"
            spec = json.loads(row["payload"])
            target = spec["destination_queue"] if step == "SEND" else spec["source_queue"]
            token = digest([row["request_digest"], original, message["business_id"], step])
            check(isinstance(receipt, Receipt) and receipt.attempt_id == token and receipt.resource == target
                  and is_id(receipt.external_id) and is_digest(receipt.evidence_digest), "replay-receipt-binding")
            if step == "DELETE":
                check(receipt.external_id == original, "delete-original-id")
            state = "SENT" if step == "SEND" else "DELETED"
            sent_id = receipt.external_id if step == "SEND" else message["sent_id"]
            self._set_message(db, lease.operation_id, original, state, sent_id)
            self._event(db, lease.operation_id, now, state, original, receipt.evidence_digest, receipt.external_id)
            return state

    def close_replay(self, lease, readback, *, now):
        with self.transaction() as db:
            row = self._leased(db, lease, now)
            check(isinstance(readback, QueueReadback) and readback.source_queue == row["source_queue"]
                  and readback.source_generation == row["request_digest"] and readback.quiesced is True
                  and all(type(count) is int and count == 0 for count in
                          (readback.exact_visible, readback.exact_in_flight, readback.exact_delayed))
                  and is_digest(readback.evidence_digest), "independent-exact-queue-readback")
            pending = db.execute("SELECT 1 FROM messages WHERE operation_id=? AND state!='DELETED' LIMIT 1",
                                 (lease.operation_id,)).fetchone()
            check(pending is None, "unresolved-replay-inventory")
            db.execute("UPDATE operations SET closed=1 WHERE operation_id=?", (lease.operation_id,))
            self._event(db, lease.operation_id, now, "EXACT_ZERO_RECORDED", evidence=readback.evidence_digest)

    def open_ssm(self, spec, *, now, approval, consumption, expectation):
        check(is_id(spec.document) and type(spec.document_version) is int and spec.document_version > 0
              and is_digest(spec.parameters_digest), "ssm-exact-document-version")
        with self.transaction() as db:
            self._authorize(db, "SSM", spec, now, approval, consumption, expectation)
            operation = spec.request.operation_id
            token = digest(["SSM", request_digest(spec)])
            self._event(db, operation, now, "SSM_START_INTENT", external_id=token)
            return {"attempt_id": token, "side_effect": "PROHIBITED"}

    def reconcile_ssm(self, operation, *, now, receipt, document_version, status, sequence):
        with self.transaction() as db:
            row = self._row(db, "SSM", operation, now)
            spec = json.loads(row["payload"])
            check(not row["closed"] and type(sequence) is int and sequence > row["observed_seq"], "ssm-observation-order")
            check(type(document_version) is int and document_version == spec["document_version"], "ssm-document-version")
            if receipt is None:
                check(status == "Unknown" and row["execution_id"] is None, "ssm-ambiguous-receipt")
                db.execute("UPDATE operations SET observed_seq=? WHERE operation_id=?", (sequence, operation))
                self._event(db, operation, now, "SSM_START_UNKNOWN")
                return {"status": "RECONCILE_ONLY", "side_effect": "PROHIBITED"}
            check(isinstance(receipt, Receipt) and receipt.attempt_id == digest(["SSM", row["request_digest"]])
                  and receipt.resource == spec["document"] and is_id(receipt.external_id)
                  and is_digest(receipt.evidence_digest)
                  and row["execution_id"] in (None, receipt.external_id), "ssm-execution-binding")
            check(status in SSM_NONTERMINAL | SSM_TERMINAL, "ssm-execution-status")
            terminal = status in SSM_TERMINAL
            db.execute("UPDATE operations SET execution_id=?,observed_seq=?,ssm_status=?,closed=? WHERE operation_id=?",
                       (receipt.external_id, sequence, status, terminal, operation))
            self._event(db, operation, now, "SSM_" + status.upper(), evidence=receipt.evidence_digest,
                        external_id=receipt.external_id)
            return {"status": status, "side_effect": "PROHIBITED"}

    def ssm_projection(self, operation):
        """Provide the offline ASL input from a persisted, bound execution readback."""
        with self.transaction() as db:
            row = db.execute("SELECT execution_id,ssm_status FROM operations WHERE operation_id=? AND kind='SSM'",
                             (operation,)).fetchone()
            check(row is not None, "ssm-projection-operation")
            projection = {"approval": "CONSUMED_ONCE_VERIFIED"}
            if row["execution_id"] is not None:
                projection["execution"] = row["ssm_status"]
            return verify_sfn_readback(json.dumps(projection, separators=(",", ":")).encode("utf-8"))
