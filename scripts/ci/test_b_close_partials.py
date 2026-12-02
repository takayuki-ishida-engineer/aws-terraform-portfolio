from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

from draft_trusted_manifest import Rejected, verify_evidence_scope

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"ops/lambdas"))
try:
    from m2a_runbook_journal import AlarmReceipt, Journal, Refused, digest
finally:
    sys.path.pop(0)


class PartialWitnesses(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.journal=Journal(Path(tmp.name)/"journal.db")
        self.event={"schema":"alarm-envelope-v1","source":"aws.cloudwatch","type":"CloudWatch Alarm State Change",
                    "account":"000000000000","region":"ca-central-1","alarm":
                    "arn:aws:cloudwatch:ca-central-1:000000000000:alarm:fixture","id":"event-1",
                    "generation":1,"state":"ALARM"}
        self.receipt=AlarmReceipt(account_id=self.event["account"],region=self.event["region"],alarm_arn=self.event["alarm"],
            delivery_id=self.event["id"],envelope_sha256=digest(self.event),generation=1,observed_at=10,valid_until=20,
            suppressed=False,maintenance=False,stopped=False,active=True,channel="BUS")
        self.trace={"event_sha256":self.receipt.envelope_sha256,"delivery_id":"event-1","channel":"BUS","hops":["source","consumer"]}

    def relay(self, trace, receipt=None, pin=None):
        return self.journal.record_relay_alarm(self.event,self.receipt if receipt is None else receipt,
            observed_route=trace,expected_route_sha256=pin or digest(trace),approved_path=("source","consumer"),now=11)

    def test_OP04_OP07_AUD19_AUD36_relay_bound_and_dlq_readonly(self):
        for channel in ("DLQ","ARCHIVE_REPLAY"):
            with self.subTest(channel=channel):
                self.assertEqual(self.relay(self.trace|{"channel":channel},replace(self.receipt,channel=channel))["side_effect"],
                                 "PROHIBITED")
        result=self.relay(self.trace)
        self.assertEqual(result["status"],"DUPLICATE")

    def test_OP04_OP07_AUD19_AUD36_reject_loop_spoof_and_tampering(self):
        for delta,reason in (({"hops":["source","consumer","source"]},"relay-loop"),
                             ({"hops":["source","other"]},"relay-path"),
                             ({"delivery_id":"spoof"},"relay-subject")):
            with self.subTest(reason=reason), self.assertRaisesRegex(Refused,reason):
                self.relay(self.trace|delta)
        with self.assertRaisesRegex(Refused,"relay-receipt"):
            self.relay(self.trace,pin="0"*64)

    def test_CI02_AUD84_e1_e2_cannot_narrow_independent_scope(self):
        raw=json.dumps({"schema":"protected-evidence-scope-v1","subject":"draft-tree",
                        "required_paths":["infra/source.tf","tests/original.py"]}).encode()
        pin=sha256(raw).hexdigest()
        all_paths=frozenset({"infra/source.tf","tests/original.py","docs/extra.md"})
        self.assertEqual(verify_evidence_scope(raw,independently_verified_sha256=pin,subject="draft-tree",
                         paths=all_paths,supporting_paths={"E2":frozenset({"docs/extra.md"})})["mandatory_paths"],2)
        for key in ("E1","E2"):
            with self.subTest(key=key), self.assertRaisesRegex(Rejected,"scope-floor-reduction"):
                verify_evidence_scope(raw,independently_verified_sha256=pin,subject="draft-tree",
                    paths=all_paths-{"tests/original.py"},supporting_paths={key:frozenset({"docs/extra.md"})})
