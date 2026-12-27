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
        current = {"pk": "proof#origin.invalid", "until_epoch": 100}
        db, kms = Mock(), Mock()
        kms.verify.return_value = dict(SignatureValid=True, SigningAlgorithm=intake.ALG, KeyId="key-A")
        env = dict(TARGET=self.state["pk"], PROOF_KEY="key-A", LANE="A",
                   STATE_TABLE="state", LEDGER_TABLE="ledger", SENDER_TABLE="sender")
        proof = self.issue()
        with patch.dict(os.environ, env), patch.object(lease, "clients", return_value=(db, kms)), \
                patch.object(lease, "read", return_value=(self.state, self.head, self.sender, current)), \
                patch.object(intake, "attrs", side_effect=lambda row: row), patch.object(lease.time, "time", return_value=105):
            for item in [dict(proof, until=146), dict(proof, generation=5), dict(proof, lane="B"),
                         dict(proof, target="another.invalid"), dict(proof, seq=0)]:
                with self.assertRaises(ValueError):
                    lease.handler(dict(proof=item, signature="YQ=="), None)
            db.transact_write_items.assert_not_called()
            self.assertEqual(lease.handler(dict(proof=proof, signature="YQ=="), None)["generation"], 6)
            ops = db.transact_write_items.call_args.kwargs["TransactItems"]
            self.assertEqual([list(op) for op in ops], [["ConditionCheck"]] * 3 + [["Update"]])
            control = ops[2]["ConditionCheck"]
            self.assertIn("#a_stopped = :no", control["ConditionExpression"])
            self.assertIn("#a_pending = :no", control["ConditionExpression"])
            update = ops[3]["Update"]
            self.assertEqual(update["ExpressionAttributeValues"][":end"], 145)
            current["until_epoch"] = 145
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
                patch.object(revoke, "clients", return_value=(db, None)), patch.object(revoke, "read", side_effect=[[row], [None], [row]]), \
                patch.object(intake, "attrs", side_effect=lambda data: data):
            self.assertEqual(revoke.handler({"id": key}, None), {"status": "applied", "seq": 3})
            ops = db.transact_write_items.call_args.kwargs["TransactItems"]
            self.assertEqual(len(ops), 4)
            self.assertEqual(ops[0]["Update"]["ExpressionAttributeNames"]["#leaf"], leaf)
            self.assertIn("REMOVE #a_slots.#leaf", ops[0]["Update"]["UpdateExpression"])
            self.assertIn("attribute_type(#a_slots, :maptype)", ops[0]["Update"]["ConditionExpression"])
            self.assertEqual(ops[3]["Put"]["ConditionExpression"], "attribute_not_exists(pk)")
            self.assertEqual(ops[3]["Put"]["Item"]["pk"], "retired#origin.invalid#" + leaf)
            self.assertEqual(ops[3]["Put"]["Item"]["t0"], 91)
            row["result_code"] = "applied"
            self.assertEqual(revoke.handler({"id": key}, None)["seq"], 3)
            db.transact_write_items.assert_called_once()

    def install(self, lane, db):
        import os
        import lease
        from unittest.mock import Mock
        key = "key-" + lane
        kms = Mock()
        kms.verify.return_value = dict(SignatureValid=True, SigningAlgorithm=intake.ALG, KeyId=key)
        with patch.dict(os.environ, TARGET=self.state["pk"], PROOF_KEY=key, LANE=lane,
                        STATE_TABLE="state", LEDGER_TABLE="ledger", SENDER_TABLE="sender"), \
                patch.object(lease, "clients", return_value=(db, kms)), \
                patch.object(lease, "read", return_value=(self.state, self.head, self.sender, None)), \
                patch.object(intake, "attrs", side_effect=lambda row: row), patch.object(lease.time, "time", return_value=105):
            return lease.handler(dict(proof=self.issue(lane), signature="YQ=="), None)

    def test_each_lane_only_writes_the_proof_key(self):
        from unittest.mock import Mock
        for lane in ("A", "B"):
            db = Mock()
            self.assertEqual(self.install(lane, db), {"generation": 6, "seq": 2})
            ops = db.transact_write_items.call_args.kwargs["TransactItems"]
            self.assertEqual([list(op) for op in ops], [["ConditionCheck"]] * 3 + [["Update"]])
            items = [next(iter(op.values())) for op in ops]
            self.assertEqual([(x["TableName"], x["Key"]["pk"]) for x in items], [
                ("sender", "sender#origin.invalid"), ("ledger", "head#origin.invalid"),
                ("state", "origin.invalid"), ("state", "proof#origin.invalid")])
            self.assertIn("#a_generation = :g", items[1]["ConditionExpression"])
            control = items[2]
            for attribute, operand in (("generation", ":g"), ("received", ":s"), ("applied", ":s"),
                                       ("stopped", ":no"), ("pending", ":no"), ("slots", ":set")):
                name = "#a_" + attribute
                self.assertEqual(control["ExpressionAttributeNames"][name], attribute)
                self.assertIn(name + " = " + operand, control["ConditionExpression"])
                self.assertEqual(control["ExpressionAttributeValues"][operand], self.state[attribute])
            update = items[3]
            self.assertEqual(set(update["ExpressionAttributeNames"].values()), {"pk", "proof", "signature", "until_epoch"})
            self.assertEqual(update["ConditionExpression"], "attribute_not_exists(#a_pk) OR #a_until_epoch < :end")
            self.assertEqual(update["ExpressionAttributeValues"][":proof"]["lane"], lane)
            self.assertEqual(update["UpdateExpression"], "SET #a_proof = :proof, #a_signature = :sig, #a_until_epoch = :end")

    def test_install_conflict_never_falls_back_to_direct_write(self):
        from unittest.mock import Mock
        for lane in ("A", "B"):
            db = Mock()
            db.transact_write_items.side_effect = RuntimeError("transaction cancelled")
            with self.assertRaises(RuntimeError):
                self.install(lane, db)
            db.transact_write_items.assert_called_once()
            db.put_item.assert_not_called()
            db.update_item.assert_not_called()

    def test_acceptance_removes_only_the_proof_in_one_transaction(self):
        import os
        from unittest.mock import Mock
        msg = dict(kind="revoke", target="origin.invalid", environment="prod", issued=99, t0=91,
                   seq=3, generation=6, id="c" * 32, leaf="d" * 64)
        db, kms = Mock(), Mock()
        kms.verify.return_value = dict(SignatureValid=True, SigningAlgorithm=intake.ALG, KeyId="sender-key")
        env = dict(TARGET=self.state["pk"], STATE_TABLE="state", SENDER_KEY="sender-key",
                   LEDGER_TABLE="ledger", SENDER_TABLE="sender")
        with patch.dict(os.environ, env), patch.object(intake, "clients", return_value=(db, kms)), \
                patch.object(intake, "read", return_value=[None]), patch.object(intake.time, "time", return_value=100), \
                patch.object(intake, "attrs", side_effect=lambda row: row):
            result = intake.handler(dict(message=msg, signature="YQ=="), None)
            self.assertEqual(result, {"status": "accepted", "seq": 3})
            ops = db.transact_write_items.call_args.kwargs["TransactItems"]
            self.assertEqual([list(op) for op in ops], [["ConditionCheck"], ["Put"], ["Update"], ["Update"], ["Delete"]])
            self.assertEqual(ops[3]["Update"]["Key"], {"pk": self.state["pk"]})
            self.assertEqual(ops[3]["Update"]["UpdateExpression"], "SET #a_received = :seq, #a_pending = :yes")
            self.assertEqual(ops[4], {"Delete": {"TableName": "state", "Key": {"pk": "proof#origin.invalid"}}})
            db.transact_write_items.assert_called_once()

    def repeat(self, db, prior, result="accepted"):
        import os
        import revoke
        req = dict(target="origin.invalid", id="b" * 32, seq=4, generation=7, leaf="9" * 64, t0=112)
        row = dict(result_code=result, request_record=req)
        with patch.dict(os.environ, TARGET=req["target"], STATE_TABLE="state", LEDGER_TABLE="ledger"), \
                patch.object(revoke, "clients", return_value=(db, None)), \
                patch.object(revoke, "read", side_effect=[[row], [prior]]), \
                patch.object(intake, "attrs", side_effect=lambda data: data):
            return revoke.handler({"id": req["id"]}, None)

    def test_new_request_for_retired_leaf_keeps_the_first_marker(self):
        from unittest.mock import Mock
        db = Mock()
        prior = dict(pk="retired#origin.invalid#" + "9" * 64, seq=3, t0=91)
        self.assertEqual(self.repeat(db, prior), {"status": "applied", "seq": 4})
        ops = db.transact_write_items.call_args.kwargs["TransactItems"]
        self.assertEqual([list(op) for op in ops], [["Update"]] * 3 + [["ConditionCheck"]])
        guard = ops[3]["ConditionCheck"]
        self.assertEqual(guard["Key"], {"pk": prior["pk"]})
        self.assertEqual(guard["ConditionExpression"], "#a_seq = :first AND #a_t0 = :original")
        self.assertEqual(guard["ExpressionAttributeValues"], {":first": 3, ":original": 91})
        state, head, receipt = [op["Update"] for op in ops[:3]]
        self.assertIn("attribute_not_exists(#a_slots.#leaf)", state["ConditionExpression"])
        self.assertEqual(state["ExpressionAttributeNames"]["#leaf"], "9" * 64)
        self.assertNotIn("slots", state["UpdateExpression"])
        for record in (state, head):
            self.assertEqual(record["ExpressionAttributeValues"][":next"], 8)
            self.assertEqual(record["ExpressionAttributeValues"][":s"], 4)
            self.assertIn("#a_applied = :s", record["UpdateExpression"])
        self.assertIn("#a_pending = :no", state["UpdateExpression"])
        self.assertIs(state["ExpressionAttributeValues"][":no"], False)
        self.assertEqual(head["ExpressionAttributeValues"][":zero"], 0)
        self.assertEqual(receipt["ExpressionAttributeValues"][":first"], 3)
        self.assertEqual(receipt["ExpressionAttributeValues"][":original"], 91)
        self.assertEqual(receipt["ExpressionAttributeValues"][":request"]["t0"], 112)
        self.assertEqual(self.repeat(db, prior, "applied"), {"status": "applied", "seq": 4})
        db.transact_write_items.assert_called_once()

    def test_inconsistent_retirement_never_consumes_the_request(self):
        from unittest.mock import Mock
        first = dict(pk="retired#origin.invalid#" + "9" * 64, seq=3, t0=91)
        for change in (dict(seq=4), dict(seq=True), dict(seq=0), dict(t0=113), dict(t0=0),
                       dict(pk="wrong"), dict(extra=True)):
            db = Mock()
            with self.assertRaises(ValueError):
                self.repeat(db, dict(first, **change))
            db.transact_write_items.assert_not_called()

    def test_retirement_race_must_be_read_back_before_retry(self):
        from unittest.mock import Mock
        db = Mock()
        prior = dict(pk="retired#origin.invalid#" + "9" * 64, seq=3, t0=91)
        db.transact_write_items.side_effect = RuntimeError("concurrent change")
        with self.assertRaises(RuntimeError):
            self.repeat(db, prior)
        db.transact_write_items.assert_called_once()
        db.update_item.assert_not_called()
        db.put_item.assert_not_called()
        db.delete_item.assert_not_called()

    def test_installer_policy_keeps_the_six_conditions_read_only(self):
        from pathlib import Path
        root = Path(__file__).resolve().parents[3]
        control = (root / "infra/modules/certificate_rotation/origin-control.tf").read_text(encoding="utf-8")
        policy = " ".join(control.split())
        def statement(action):
            prefix = 'startswith(each.key, "update-") ? [{ Effect = "Allow", Action = "dynamodb:' + action
            prefix += '", Resource = local.oc_state, Condition = {'
            self.assertEqual(policy.count(prefix), 1)
            return policy.split(prefix)[1].split("}] : []", 1)[0]
        check = statement("ConditionCheckItem")
        write = statement("UpdateItem")
        self.assertIn('"dynamodb:LeadingKeys" = [local.oc.target]', check)
        self.assertIn('"dynamodb:Attributes" = ["pk", "generation", "received", "applied", "stopped", "pending", "slots"]', check)
        self.assertIn('"dynamodb:LeadingKeys" = ["proof#${local.oc.target}"]', write)
        self.assertIn('"dynamodb:Attributes" = ["pk", "until_epoch", "proof", "signature"]', write)
        self.assertIn('"dynamodb:EnclosingOperation" = ["TransactWriteItems"]', write)
        self.assertIn('contains(keys(local.oc_write), each.key)', policy)
        allowed = policy.split("oc_write = {", 1)[1].split("}", 1)[0]
        self.assertNotIn("update", allowed)
        self.assertEqual(policy.count('Action = "dynamodb:UpdateItem", Resource = local.oc_state'), 2)
        self.assertEqual(policy.count('Action = "dynamodb:DeleteItem"'), 1)
        self.assertIn('each.key == "intake" ? [{ Effect = "Allow", Action = "dynamodb:DeleteItem", Resource = local.oc_state', policy)
        api = (root / "infra/services/prod/ca-central-1/api/origin-authorization.tf").read_text(encoding="utf-8")
        reader = " ".join(api.split()).split('resource "aws_iam_role_policy" "origin_admission" {', 1)[1].split('resource "', 1)[0]
        self.assertIn('"dynamodb:EnclosingOperation" = ["TransactGetItems"]', reader)
        self.assertIn('"dynamodb:LeadingKeys" = [each.value.target, "proof#${each.value.target}"]', reader)
        self.assertIn('Action = "dynamodb:GetItem"', reader)
        self.assertNotIn('dynamodb:UpdateItem', reader)
