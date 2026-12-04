from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
import importlib.util
from hashlib import sha256
import sqlite3
import sys
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest

OPS = Path(__file__).resolve().parents[4] / "ops/lambdas"
sys.path.insert(0, str(OPS))
try:
    from m2a_approval_contract import Approval, Consumption, ConsumptionExpectation, Refused, Scope
    from m2a_runbook_journal import (
        AlarmReceipt, Journal, QueueReadback, Receipt, Replay, Request, SSM, digest, request_digest, verify_sfn_readback,
    )
finally:
    sys.path.remove(str(OPS))


class RunbookJournal(unittest.TestCase):
    def setUp(self):
        self.scratch = TemporaryDirectory()
        self.addCleanup(self.scratch.cleanup)
        self.path = Path(self.scratch.name) / "journal.sqlite"
        self.journal = Journal(self.path)
        self.scope = Scope("fixture", "dev", "aws", "000000000000", "ca-central-1")
        self.source = "arn:aws:sqs:ca-central-1:000000000000:fixture-dlq"
        self.dest = "arn:aws:sqs:ca-central-1:000000000000:fixture-source"
        self.start = 1767225600
        self.replay = Replay(Request("fixture-replay", self.dest, self.scope, "a" * 64),
                             self.source, self.dest, "fixture-route", 1, 2, (("m1", "b1"), ("m2", "b2")))
        self.ssm = SSM(Request("fixture-ssm", "fixture-target", self.scope, "a" * 64),
                       "FixtureAutomation", 3, "b" * 64)

    def approval(self, spec, *, ttl=120, approval_id=None):
        request = spec.request
        at = datetime.fromtimestamp(self.start, timezone.utc)
        name = approval_id or "approval-" + request.operation_id
        issue = Approval(request.scope, request.policy_digest, request_digest(spec), request.target,
                         at, ttl, name, request.operation_id)
        event = Consumption("consumption", name, request.operation_id, at, 1, 1, "transaction",
                            request.policy_digest, "reviewer", 1)
        expectation = ConsumptionExpectation("consumption", "transaction", "reviewer", 1, 1, 1)
        return {"approval": issue, "consumption": event, "expectation": expectation}

    def open_replay(self, replay=None, **delta):
        replay = replay or self.replay
        self.journal.open_replay(replay, now=self.start, **(self.approval(replay) | delta))
        return self.journal.lease(replay.request.operation_id, "worker-1", now=self.start, seconds=10)

    def send(self, lease, original, offset):
        return self.journal.begin_replay_step(lease, original, step="SEND", now=self.start + offset)["attempt_id"]

    def record(self, lease, original, step, token, offset, **delta):
        resource = self.dest if step == "SEND" else self.source
        external_id = "delivered-" + original if step == "SEND" else original
        receipt = replace(Receipt(token, resource, external_id, "f" * 64), **delta)
        return self.journal.reconcile_replay_step(lease, original, step=step, now=self.start + offset, receipt=receipt)

    def complete_original(self, lease, original):
        send = self.send(lease, original, 1)
        self.assertEqual(self.record(lease, original, "SEND", send, 2), "SENT")
        token = self.journal.begin_replay_step(lease, original, step="DELETE", now=self.start + 2)["attempt_id"]
        self.assertEqual(self.record(lease, original, "DELETE", token, 3), "DELETED")

    def exact_empty(self, **delta):
        return replace(QueueReadback(self.source, request_digest(self.replay), 0, 0, 0, True, "e" * 64), **delta)

    def test_exact_cap_plus_one_refuses_all_reservations(self):
        oversized = replace(self.replay, messages=self.replay.messages + (("m3", "b3"),))
        with self.assertRaisesRegex(Refused, "hard-cap"):
            self.open_replay(oversized)
        self.open_replay()

    def test_duplicate_original_or_business_id_rolls_back_admission(self):
        for messages in ((("m1", "b1"), ("m1", "b2")), (("m1", "b1"), ("m2", "b1"))):
            with self.subTest(messages=messages), self.assertRaisesRegex(Refused, "journal-identity"):
                self.open_replay(replace(self.replay, messages=messages))
        self.open_replay()

    def test_unregistered_queue_cross_account_or_queue_type_refused(self):
        for target in (self.source, self.dest + ".fifo", self.dest.replace("000000000000", "000000000001")):
            spec = replace(self.replay, destination_queue=target, request=replace(self.replay.request, target=target))
            with self.subTest(target=target), self.assertRaisesRegex(Refused, "queue-binding"):
                self.open_replay(spec)

    def test_cap_and_reserved_identity_persist_after_reopen(self):
        lease = self.open_replay()
        self.complete_original(lease, "m1")
        self.journal = Journal(self.path)
        self.complete_remaining(lease, "m2")
        with self.assertRaisesRegex(Refused, "unreserved-original"):
            self.send(lease, "m3", 6)

    def complete_remaining(self, lease, original):
        token = self.send(lease, original, 4)
        self.record(lease, original, "SEND", token, 4)
        deletion = self.journal.begin_replay_step(lease, original, step="DELETE", now=self.start + 5)["attempt_id"]
        self.record(lease, original, "DELETE", deletion, 5)

    def test_duplicate_send_and_delete_before_send_are_refused(self):
        lease = self.open_replay()
        with self.assertRaisesRegex(Refused, "send-or-delete-order"):
            self.journal.begin_replay_step(lease, "m1", step="DELETE", now=self.start + 1)
        token = self.send(lease, "m1", 1)
        self.record(lease, "m1", "SEND", token, 2)
        with self.assertRaisesRegex(Refused, "send-or-delete-order"):
            self.send(lease, "m1", 2)

    def test_crash_after_send_intent_blocks_new_send_and_delete(self):
        lease = self.open_replay()
        self.send(lease, "m1", 1)
        self.journal = Journal(self.path)
        for original, step in (("m1", "DELETE"), ("m1", "SEND"), ("m2", "SEND")):
            with self.subTest(original=original, step=step), self.assertRaisesRegex(Refused, "reconcile-before"):
                self.journal.begin_replay_step(lease, original, step=step, now=self.start + 2)

    def test_unknown_send_reconciles_with_exact_receipt_after_lease_takeover(self):
        first = self.open_replay()
        token = self.send(first, "m1", 1)
        self.assertEqual(self.journal.reconcile_replay_step(first, "m1", step="SEND", now=self.start + 2),
                         "RECONCILE_ONLY")
        second = self.journal.lease(first.operation_id, "worker-2", now=self.start + 10, seconds=10)
        with self.assertRaisesRegex(Refused, "lease-fence"):
            self.record(first, "m1", "SEND", token, 11)
        with self.assertRaisesRegex(Refused, "replay-receipt"):
            self.record(second, "m1", "SEND", token, 11, resource=self.source)
        self.assertEqual(self.record(second, "m1", "SEND", token, 11), "SENT")

    def test_delete_requires_its_source_receipt_and_exact_original(self):
        lease = self.open_replay()
        token = self.send(lease, "m1", 1)
        self.record(lease, "m1", "SEND", token, 2)
        deletion = self.journal.begin_replay_step(lease, "m1", step="DELETE", now=self.start + 2)["attempt_id"]
        with self.assertRaisesRegex(Refused, "delete-original-id"):
            self.record(lease, "m1", "DELETE", deletion, 3, external_id="m2")
        result = self.journal.reconcile_replay_step(lease, "m1", step="DELETE", now=self.start + 3)
        self.assertEqual(result, "RECONCILE_ONLY")
        with self.assertRaisesRegex(Refused, "reconcile-before"):
            self.send(lease, "m2", 4)

    def test_approximate_zero_unquiesced_or_pending_never_close_replay(self):
        lease = self.open_replay()
        for readback in ({"ApproximateNumberOfMessages": 0}, self.exact_empty(exact_in_flight=1),
                         self.exact_empty(exact_delayed=1), self.exact_empty(quiesced=False),
                         self.exact_empty(source_generation="wrong"), self.exact_empty(exact_visible=False)):
            with self.subTest(readback=readback), self.assertRaisesRegex(Refused, "independent-exact"):
                self.journal.close_replay(lease, readback, now=self.start + 1)
        with self.assertRaisesRegex(Refused, "unresolved-replay"):
            self.journal.close_replay(lease, self.exact_empty(), now=self.start + 1)

    def test_exact_zero_records_append_only_trace_after_all_deletions(self):
        lease = self.open_replay()
        self.complete_original(lease, "m1")
        self.complete_remaining(lease, "m2")
        self.journal.close_replay(lease, self.exact_empty(), now=self.start + 6)
        with sqlite3.connect(self.path) as db:
            events = [r[0] for r in db.execute("SELECT transition FROM events ORDER BY id")]
        self.assertEqual(events, ["APPROVAL_CONSUMED_AND_INVENTORY_RESERVED", "LEASE_ACQUIRED",
                                  "SEND_INTENT", "SENT", "DELETE_INTENT", "DELETED", "SEND_INTENT",
                                  "SENT", "DELETE_INTENT", "DELETED", "EXACT_ZERO_RECORDED"])
        with self.assertRaisesRegex(Refused, "lease-active-or-closed"):
            self.journal.lease(lease.operation_id, "worker-3", now=self.start + 10, seconds=10)

    def test_two_contenders_get_only_one_lease(self):
        self.journal.open_replay(self.replay, now=self.start, **self.approval(self.replay))
        barrier = Barrier(2)
        def attempt(owner):
            barrier.wait(timeout=5)
            try:
                return self.journal.lease(self.replay.request.operation_id, owner, now=self.start, seconds=10)
            except Refused as exc:
                self.assertEqual(str(exc), "lease-active-or-closed")
                return None
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(attempt, ("worker-1", "worker-2")))
        self.assertEqual([lease.fence for lease in results if lease], [1])

    def test_second_generation_cannot_write_same_open_source(self):
        self.open_replay()
        spec = replace(self.replay, generation=2, request=replace(self.replay.request, operation_id="other-run"))
        with self.assertRaisesRegex(Refused, "journal-identity"):
            self.open_replay(spec)

    def test_expired_approval_disallows_new_intent_but_permits_exact_reconciliation(self):
        lease = self.open_replay(**self.approval(self.replay, ttl=2))
        token = self.send(lease, "m1", 1)
        self.assertEqual(self.record(lease, "m1", "SEND", token, 3), "SENT")
        with self.assertRaisesRegex(Refused, "approval-window-expired"):
            self.journal.begin_replay_step(lease, "m1", step="DELETE", now=self.start + 3)

    def test_replayed_approval_cannot_start_a_second_operation(self):
        self.open_replay()
        original_id = "approval-" + self.replay.request.operation_id
        with self.assertRaisesRegex(Refused, "journal-identity"):
            self.journal.open_ssm(self.ssm, now=self.start, **self.approval(self.ssm, approval_id=original_id))

    def test_ssm_rejects_latest_document_or_unconsumed_approval(self):
        with self.assertRaisesRegex(Refused, "ssm-exact-document-version"):
            self.journal.open_ssm(replace(self.ssm, document_version="$LATEST"), now=self.start, **self.approval(self.ssm))
        approval = self.approval(self.ssm) | {"consumption": None}
        with self.assertRaisesRegex(Refused, "no-verified"):
            self.journal.open_ssm(self.ssm, now=self.start, **approval)

    def test_ssm_unknown_intent_survives_reopen_without_a_second_start(self):
        opened = self.journal.open_ssm(self.ssm, now=self.start, **self.approval(self.ssm))
        self.journal = Journal(self.path)
        self.assertEqual(opened["side_effect"], "PROHIBITED")
        observed = self.journal.reconcile_ssm(self.ssm.request.operation_id, now=self.start + 1, receipt=None,
                                              document_version=3, status="Unknown", sequence=1)
        self.assertEqual(observed["status"], "RECONCILE_ONLY")
        with self.assertRaisesRegex(Refused, "journal-identity"):
            self.journal.open_ssm(self.ssm, now=self.start + 1, **self.approval(self.ssm))

    def test_ssm_waiting_and_success_are_distinct_and_terminal_is_immutable(self):
        token = self.journal.open_ssm(self.ssm, now=self.start, **self.approval(self.ssm))["attempt_id"]
        receipt = Receipt(token, self.ssm.document, "execution-1", "f" * 64)
        def observe(status, revision, **delta):
            args = {"receipt": receipt, "document_version": 3, "status": status, "sequence": revision} | delta
            return self.journal.reconcile_ssm(self.ssm.request.operation_id, now=self.start + 2, **args)
        self.assertEqual(observe("Waiting", 1)["status"], "Waiting")
        for change in ({"document_version": 4}, {"receipt": replace(receipt, external_id="other")},
                       {"receipt": replace(receipt, attempt_id="other")}, {"sequence": 1}):
            with self.subTest(change=change), self.assertRaises(Refused):
                observe("Success", 2, **change)
        self.assertEqual(observe("Success", 2), {"status": "Success", "side_effect": "PROHIBITED"})
        with self.assertRaisesRegex(Refused, "ssm-observation-order"):
            observe("InProgress", 3)

    def test_ssm_failed_execution_preserves_its_failure_without_retry(self):
        token = self.journal.open_ssm(self.ssm, now=self.start, **self.approval(self.ssm))["attempt_id"]
        receipt = Receipt(token, self.ssm.document, "execution-failed", "f" * 64)
        result = self.journal.reconcile_ssm(self.ssm.request.operation_id, now=self.start + 1, receipt=receipt,
                                            document_version=3, status="Failed", sequence=1)
        self.assertEqual(result, {"status": "Failed", "side_effect": "PROHIBITED"})
        with self.assertRaisesRegex(Refused, "journal-identity"):
            self.journal.open_ssm(self.ssm, now=self.start + 2, **self.approval(self.ssm))

    def test_ssm_projection_requires_persisted_execution_before_asl_completion(self):
        token = self.journal.open_ssm(self.ssm, now=self.start, **self.approval(self.ssm))["attempt_id"]
        operation = self.ssm.request.operation_id
        spec = importlib.util.spec_from_file_location("approval_readback_asl", Path(__file__).with_name("test_approval_readback_asl.py"))
        adapter = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(adapter)
        projection = adapter.ApprovalReadbackASL()
        projection.setUp()
        self.assertEqual(projection.trace(self.journal.ssm_projection(operation))["status"], "BLOCKED")
        receipt = Receipt(token, self.ssm.document, "execution-1", "f" * 64)
        for status, expected, sequence in (("InProgress", "EXECUTION_PENDING_READBACK", 1),
                                           ("Success", "EXECUTION_SUCCESS_READBACK", 2)):
            self.journal.reconcile_ssm(operation, now=self.start + sequence, receipt=receipt,
                                       document_version=3, status=status, sequence=sequence)
            with self.subTest(status=status):
                reread = Journal(self.path).ssm_projection(operation)
                self.assertEqual(projection.trace(reread), {"status": expected, "side_effect": "PROHIBITED"})

    def test_aud94_refuses_large_unscoped_or_secret_workflow_payload(self):
        import json
        status = {"approval": "CONSUMED_ONCE_VERIFIED", "execution": "Success"}
        ref = {"bucket": "fixture-evidence", "key": "scoped/path/receipt.json", "version": "v1", "sha256": "f"*64}
        encode = lambda value: json.dumps(value).encode()
        self.assertEqual(verify_sfn_readback(encode(status)), status)
        self.assertEqual(verify_sfn_readback(encode(status | {"evidence": ref}), evidence_reference=ref)["evidence"], ref)
        for raw, expected in (
            (b" " * 262145, "sfn-hard-limit"),
            (b" " * 65537, "sfn-payload-budget"),
            (encode(status | {"unapproved_field": "fixture-value"}), "sfn-input-fields"),
            (encode(status | {"execution": "fixture-value"}), "sfn-execution-readback"),
            (encode(status | {"evidence": ref | {"version": "v2"}}), "sfn-artifact-reference"),
            (encode(status | {"evidence": ref | {"raw": "fixture-value"}}), "sfn-artifact-reference"),
        ):
            with self.subTest(reason=expected), self.assertRaisesRegex(Refused, expected):
                verify_sfn_readback(raw, evidence_reference=ref)

    def test_alarm_delivery_scope_replay_dedup_and_suppression(self):
        arn = "arn:aws:cloudwatch:ca-central-1:000000000000:alarm:fixture"
        event = {"schema": "alarm-envelope-v1", "source": "aws.cloudwatch", "type": "CloudWatch Alarm State Change",
                 "account": "000000000000", "region": "ca-central-1", "alarm": arn, "id": "alarm-1",
                 "generation": 2, "state": "ALARM"}
        proof = AlarmReceipt("000000000000", "ca-central-1", arn, "alarm-1", digest(event), 2, 100, 200,
                             False, False, False, True, "BUS")
        with self.assertRaisesRegex(Refused, "alarm-delivery"):
            self.journal.record_alarm(event | {"source": "fixture.spoof"}, proof, now=120)
        changed = event | {"state": "OK"}
        with self.assertRaisesRegex(Refused, "alarm-delivery-digest"):
            self.journal.record_alarm(changed, proof, now=120)
        self.assertEqual(self.journal.record_alarm(event, proof, now=120)["status"],
                         "RECORDED_PENDING_SEPARATE_APPROVAL")
        reread = Journal(self.path)
        self.assertEqual(reread.record_alarm(event, proof, now=120)["status"], "DUPLICATE")
        with self.assertRaisesRegex(Refused, "alarm-delivery-rewrite"):
            reread.record_alarm(changed, replace(proof, envelope_sha256=digest(changed)), now=120)
        cases = [
            ({"generation":1}, {}, "STALE"),
            ({"generation":3, "replay_name":"fixture-replay"}, {"generation":3}, "REPLAY_OR_DLQ"),
            ({"generation":4}, {"generation":4, "channel":"DLQ"}, "REPLAY_OR_DLQ"),
            ({"generation":4}, {"generation":4}, "RECORDED_PENDING_SEPARATE_APPROVAL"),
            ({"generation":5}, {"generation":5, "suppressed":True}, "SUPPRESSED_OR_INACTIVE"),
            ({"generation":6}, {"generation":6, "maintenance":True}, "SUPPRESSED_OR_INACTIVE"),
            ({"generation":7}, {"generation":7, "stopped":True}, "SUPPRESSED_OR_INACTIVE"),
        ]
        for i, (changes, trust, state) in enumerate(cases, 2):
            name = f"alarm-{i}"
            with self.subTest(state=state):
                delivered = event | changes | {"id": name}
                receipt = replace(proof, delivery_id=name, envelope_sha256=digest(delivered), **trust)
                self.assertEqual(reread.record_alarm(delivered, receipt, now=120),
                                 {"status": state, "side_effect": "PROHIBITED"})
        with sqlite3.connect(self.path) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM alarm_intake").fetchone()[0], 8)
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM alarm_intake")
        with self.assertRaisesRegex(Refused, "alarm-readback"):
            reread.record_alarm(event, proof, now=200)

    def test_OP_07_AUD33_records_rollback_stop_and_drift(self):
        policy = {"target": "fixture-dev-appconfig-ops-policy", "generation": 1,
                  "version": 4, "baseline_sha256": "a" * 64, "mode": "RUN"}

        def observe(journal, payload, *, reviewed=None, bad_receipt=False):
            signature = digest(payload)
            receipt = {"target": policy["target"], "policy_sha256": signature, "observed_at": 10, "expires_at": 20}
            if bad_receipt:
                receipt["policy_sha256"] = "c" * 64
            return journal.observe_policy(payload, receipt=receipt, expected_baseline_digest="a" * 64,
                                          expected_deployment_digest=reviewed or signature, now=11)

        first = observe(self.journal, policy)
        self.assertEqual(first, {"status": "OBSERVED", "side_effect": "PROHIBITED"})
        journal = Journal(self.path)
        with self.assertRaisesRegex(Refused, "policy-readback"):
            observe(journal, policy | {"generation": 2}, bad_receipt=True)
        with self.assertRaisesRegex(Refused, "policy-shape"):
            observe(journal, policy | {"generation": 2, "mode": "UNREVIEWED"})
        self.assertEqual(observe(journal, policy | {"generation": 2, "version": 3})["status"],
                         "ROLLBACK_OR_RESTART_REVIEW")
        self.assertEqual(observe(journal, policy | {"generation": 3, "mode": "STOP"})["status"],
                         "EMERGENCY_STOP")
        self.assertEqual(observe(journal, policy | {"generation": 4})["status"], "ROLLBACK_OR_RESTART_REVIEW")
        with self.assertRaisesRegex(Refused, "policy-generation-replay"):
            observe(journal, policy)
        drift = policy | {"generation": 5, "baseline_sha256": "b" * 64}
        self.assertEqual(observe(journal, drift)["status"], "DRIFT")
        self.assertEqual(observe(Journal(self.path), drift)["status"], "DUPLICATE")
        self.assertEqual(observe(journal, policy | {"generation": 6})["status"], "ROLLBACK_OR_RESTART_REVIEW")
        with sqlite3.connect(self.path) as db, self.assertRaises(sqlite3.IntegrityError):
            db.execute("UPDATE policy_observations SET disposition='OBSERVED'")

    def test_OP_08_AUD34_conditions_versions_and_independent_delivery(self):
        content = b'{"fixture":true}'
        evidence_sha = sha256(content).hexdigest()
        write = {"bucket": "fixture-dev-audit-evidence", "key": "audit/fixed.json", "version": "v1",
                 "condition": "*", "sha256": evidence_sha, "retain_until": 200}
        delivery = {"bucket": "fixture-dev-cloudtrail-delivery", "key": "audit/fixed.json", "version": "v1",
                    "operation": "PutObject", "object_sha256": evidence_sha, "log_sha256": "a" * 64}
        options = {"verified_delivery_digest": digest(delivery), "minimum_until": 150, "now": 100}

        def receive(journal, obj=write, log=delivery, data=content):
            return journal.record_evidence_receipt(data, write=obj, delivery=log, **options)

        for obj, log, data, reason in (
            (write | {"condition": None}, delivery, content, "evidence-write-binding"),
            (write | {"retain_until": 149}, delivery, content, "evidence-write-binding"),
            (write, delivery, b"altered", "evidence-write-binding"),
            (write, delivery | {"bucket": write["bucket"]}, content, "evidence-delivery-binding"),
            (write, delivery | {"log_sha256": "b" * 64}, content, "evidence-delivery-binding"),
        ):
            with self.subTest(reason=reason), self.assertRaisesRegex(Refused, reason):
                receive(self.journal, obj, log, data)
        self.assertEqual(receive(self.journal), {"status": "RECORDED_OFFLINE", "side_effect": "PROHIBITED"})
        with self.assertRaisesRegex(Refused, "evidence-duplicate-key"):
            receive(Journal(self.path))
        with sqlite3.connect(self.path) as db, self.assertRaises(sqlite3.IntegrityError):
            db.execute("DELETE FROM evidence_receipts")

    def test_one_destination_receipt_cannot_prove_two_originals_were_sent(self):
        lease = self.open_replay()
        first = self.send(lease, "m1", 1)
        self.record(lease, "m1", "SEND", first, 2)
        second = self.send(lease, "m2", 2)
        with self.assertRaisesRegex(Refused, "journal-identity"):
            self.record(lease, "m2", "SEND", second, 3, external_id="delivered-m1")
        with self.assertRaisesRegex(Refused, "reconcile-before"):
            self.journal.begin_replay_step(lease, "m2", step="DELETE", now=self.start + 3)
        self.assertEqual(self.record(lease, "m2", "SEND", second, 3), "SENT")

    def test_one_ssm_execution_cannot_be_claimed_by_another_operation(self):
        next_spec = replace(self.ssm, request=replace(self.ssm.request, operation_id="other-ssm"))
        tokens = [self.journal.open_ssm(spec, now=self.start, **self.approval(spec))["attempt_id"]
                  for spec in (self.ssm, next_spec)]
        for spec, token in zip((self.ssm, next_spec), tokens, strict=True):
            evidence = Receipt(token, spec.document, "execution-shared", "f" * 64)
            kwargs = dict(now=self.start + 1, receipt=evidence, document_version=3, status="InProgress", sequence=1)
            if spec == self.ssm:
                self.journal.reconcile_ssm(spec.request.operation_id, **kwargs)
            else:
                with self.assertRaisesRegex(Refused, "journal-identity"):
                    self.journal.reconcile_ssm(spec.request.operation_id, **kwargs)
                self.assertNotIn("execution", self.journal.ssm_projection(spec.request.operation_id))

    def test_audit_and_approval_history_survives_direct_dml_and_replace(self):
        lease = self.open_replay()
        self.journal = Journal(self.path)
        operation = lease.operation_id
        # SQLite REPLACE can otherwise delete an existing row without running
        # its DELETE triggers when recursive triggers are disabled.
        with sqlite3.connect(self.path) as db:
            db.execute("PRAGMA recursive_triggers=OFF")
            for statement in ("UPDATE events SET transition='forged' WHERE id=1",
                              "DELETE FROM events WHERE id=1",
                              "INSERT OR REPLACE INTO events SELECT * FROM events WHERE id=1",
                              "DELETE FROM operations WHERE operation_id=?",
                              "UPDATE operations SET deadline=0 WHERE operation_id=?",
                              "INSERT OR REPLACE INTO operations SELECT * FROM operations WHERE operation_id=?"):
                args = (operation,) if "?" in statement else ()
                with self.subTest(statement=statement), self.assertRaises(sqlite3.IntegrityError):
                    db.execute(statement, args)
            self.assertEqual(db.execute("SELECT transition FROM events WHERE id=1").fetchone(),
                             ("APPROVAL_CONSUMED_AND_INVENTORY_RESERVED",))
        self.assertTrue(self.send(lease, "m1", 1))
