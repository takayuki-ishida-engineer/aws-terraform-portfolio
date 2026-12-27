"""Isolated contract examples. No SDK, signature, clock or database evidence."""
import unittest
from unittest.mock import patch
import intake
import issuer


class ControlTests(unittest.TestCase):
    def setUp(self):
        self.state = dict(pk="origin.invalid", generation=6, slots={"A": {}}, pending=False, stopped=False,
                          applied=2, received=2)
        self.head = dict(seq=2, applied=2, message_id="h", pulse=100, generation=6)
        self.sender = dict(seq=2, message_id="h", issued=100)

    def issue(self, lane="A", at=102):
        return issuer.candidate(self.state, self.head, self.sender, lane, "key-" + lane, at, "a" * 32)

    def test_independent_issuers_share_absolute_limit(self):
        for lane in ("A", "B"):
            self.assertEqual(self.issue(lane)["until"], 145)
            self.assertEqual(self.issue(lane, 110)["until"], 145)
        for at in (99, 111, 146):
            with self.assertRaises(ValueError):
                self.issue(at=at)

    def test_a_missed_intake_or_pending_change_stops_both_lanes(self):
        for record, name, new in [(self.head, "pulse", 98), (self.sender, "seq", 3),
                                  (self.sender, "message_id", "lost"), (self.state, "pending", True),
                                  (self.state, "stopped", True), (self.state, "generation", 7),
                                  (self.state, "slots", {}), (self.state, "received", 3)]:
            with patch.dict(record, {name: new}):
                for lane in ("A", "B"):
                    with self.assertRaises(ValueError):
                        self.issue(lane)

    def test_sender_has_a_target_sequence_and_immutable_origin(self):
        msg = dict(kind="revoke", target="origin.invalid", environment="prod", issued=99, t0=90,
                   seq=3, generation=6, id="a" * 32, leaf="b" * 64)
        intake.check_stamp(msg, "origin.invalid", 100)
        for edit in [dict(t0=102), dict(issued=89), dict(seq=0), dict(leaf=""), dict(environment="dev")]:
            with self.assertRaises(ValueError):
                intake.check_stamp(dict(msg, **edit), "origin.invalid", 100)

    def test_install_rechecks_latest_generation_and_deadline(self):
        import os
        import lease
        from unittest.mock import Mock
        self.state["until_epoch"] = 100
        db, kms = Mock(), Mock()
        kms.verify.return_value = dict(SignatureValid=True, SigningAlgorithm=intake.ALG, KeyId="key-A")
        env = dict(TARGET=self.state["pk"], PROOF_KEY="key-A", LANE="A",
                   STATE_TABLE="state", LEDGER_TABLE="ledger", SENDER_TABLE="sender")
        proof = self.issue()
        with patch.dict(os.environ, env), patch.object(lease, "clients", return_value=(db, kms)), \
                patch.object(lease, "read", return_value=(self.state, self.head, self.sender)), \
                patch.object(intake, "attrs", side_effect=lambda row: row), patch.object(lease.time, "time", return_value=105):
            for item in [dict(proof, until=146), dict(proof, generation=5), dict(proof, lane="B"),
                         dict(proof, target="another.invalid"), dict(proof, seq=0)]:
                with self.assertRaises(ValueError):
                    lease.handler(dict(proof=item, signature="YQ=="), None)
            db.transact_write_items.assert_not_called()
            self.assertEqual(lease.handler(dict(proof=proof, signature="YQ=="), None)["generation"], 6)
            ops = db.transact_write_items.call_args.kwargs["TransactItems"]
            self.assertEqual([list(op) for op in ops], [["ConditionCheck"], ["ConditionCheck"], ["Update"]])
            update = ops[2]["Update"]
            self.assertIn("#a_stopped = :no", update["ConditionExpression"])
            self.assertIn("#a_pending = :no", update["ConditionExpression"])
            self.assertEqual(update["ExpressionAttributeValues"][":end"], 145)
            self.state["until_epoch"] = 145
            with self.assertRaises(ValueError):
                lease.handler(dict(proof=proof, signature="YQ=="), None)
            db.transact_write_items.assert_called_once()

    def test_emergency_stop_has_no_reset_and_checks_readback(self):
        import os
        import stop
        from unittest.mock import Mock
        db = Mock()
        db.get_item.return_value = {"Item": {"stopped": {"BOOL": False}}}
        with patch.dict(os.environ, TARGET="origin.invalid", STATE_TABLE="state"), \
                patch.object(stop, "clients", return_value=(db, None)), patch.object(stop, "attrs", side_effect=lambda row: row):
            with self.assertRaises(ValueError):
                stop.handler({"stopped": False}, None)
            args = db.update_item.call_args.kwargs
            self.assertEqual(args["ExpressionAttributeValues"], {":yes": True})
            self.assertTrue(db.get_item.call_args.kwargs["ConsistentRead"])
            db.get_item.return_value = {"Item": {"stopped": {"BOOL": True}}}
            self.assertEqual(stop.handler({}, None), {"status": "stopped"})

    def test_revocation_records_retirement_in_the_same_transaction(self):
        import os
        import revoke
        from unittest.mock import Mock
        db = Mock()
        key, leaf = "a" * 32, "9" * 64
        row = dict(result_code="accepted", request_record=dict(
            target="origin.invalid", id=key, seq=3, generation=6, leaf=leaf, t0=91))
        with patch.dict(os.environ, TARGET="origin.invalid", STATE_TABLE="state", LEDGER_TABLE="ledger"), \
                patch.object(revoke, "clients", return_value=(db, None)), patch.object(revoke, "read", return_value=[row]), \
                patch.object(intake, "attrs", side_effect=lambda data: data):
            self.assertEqual(revoke.handler({"id": key}, None), {"status": "applied", "seq": 3})
            ops = db.transact_write_items.call_args.kwargs["TransactItems"]
            self.assertEqual(len(ops), 4)
            self.assertEqual(ops[0]["Update"]["ExpressionAttributeNames"]["#leaf"], leaf)
            self.assertIn("REMOVE #a_slots.#leaf", ops[0]["Update"]["UpdateExpression"])
            self.assertEqual(ops[3]["Put"]["Item"]["pk"], "retired#origin.invalid#" + leaf)
            self.assertEqual(ops[3]["Put"]["Item"]["t0"], 91)
            row["result_code"] = "applied"
            self.assertEqual(revoke.handler({"id": key}, None)["seq"], 3)
            db.transact_write_items.assert_called_once()
