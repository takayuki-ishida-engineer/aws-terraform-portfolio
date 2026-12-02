from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from rotation_receipts import RotationJournal, digest, verify_np2b_controller


class RuntimeReceipts(unittest.TestCase):
    def setUp(self):
        self.uid="11111111-1111-1111-1111-111111111111"
        self.policy="22222222-2222-2222-2222-222222222222"
        self.network_policy="33333333-3333-3333-3333-333333333333"
        self.scope={"project":"fixture","partition":"aws","account_id":"000000000000","region":"ca-central-1","environment":"dev"}
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db=Path(tmp.name)/"rotation.db"

    def row(self, phase, generation, parent=None, **change):
        return {"scope":self.scope,"object_uid":self.uid,"generation":generation,"phase":phase,"old_sha256":"a"*64,
                "new_sha256":"b"*64,"parent_sha256":parent,"approval_ref":"AP-FIXTURE","activation":"PAUSED"} | change

    def append(self, row, pin=None):
        return RotationJournal(self.db).append(row,expected_digest=pin or digest(row),subject=self.uid,scope=self.scope)

    def test_KR03_OP03_G3002_dual_active_retired_immutable(self):
        one=self.row("DUAL",1)
        two=self.row("ACTIVE",2,digest(one))
        three=self.row("RETIRED",3,digest(two))
        for row in (one,two,three):
            self.assertEqual(self.append(row),{"phase":row["phase"],"activation":"PAUSED"})
        with sqlite3.connect(self.db) as db, self.assertRaises(sqlite3.IntegrityError):
            db.execute("UPDATE rotations SET old_sha='bad' WHERE generation=1")
        with self.assertRaisesRegex(ValueError,"parent-or-replay"):
            self.append(one)

    def test_KR03_OP03_G3002_failed_write_rolls_back_and_explicit_rollback(self):
        one=self.row("DUAL",1)
        self.append(one)
        interrupted = subprocess.run([sys.executable, "-c",
            "import sqlite3,sys,os; d=sqlite3.connect(sys.argv[1]); d.execute('BEGIN IMMEDIATE'); "
            "d.execute('INSERT INTO rotations VALUES (?,?,?,?,?,?)',(sys.argv[2],2,'ACTIVE','a'*64,'b'*64,'c'*64)); "
            "os._exit(17)", str(self.db), self.uid], capture_output=True, timeout=5)
        self.assertEqual(interrupted.returncode,17)
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM rotations").fetchone()[0],1)
            db.execute("""CREATE TRIGGER force_crash AFTER INSERT ON rotations WHEN new.generation=2
                          BEGIN SELECT RAISE(ABORT,'fixture-crash'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            self.append(self.row("ACTIVE",2,digest(one)))
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM rotations").fetchone()[0],1)
            db.execute("DROP TRIGGER force_crash")
        for row, reason in ((self.row("RETIRED",2,digest(one)),"transition"),
                            (self.row("ACTIVE",2,digest(one),new_sha256="c"*64),"key-drift")):
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError,reason):
                self.append(row)
        self.assertEqual(self.append(self.row("ROLLBACK",2,digest(one)))["phase"],"ROLLBACK")

    def observation(self):
        return {"scope":self.scope,"activation":"PAUSED","uid":self.policy,
                "owner":{"kind":"NetworkPolicy","uid":self.network_policy,"controller":"EKS_VPC_CNI"},
                "target_pod_uid":self.uid,
                "stage_sha256":"a"*64,"pod_spec_sha256":"b"*64,
                "enforcement":{"mode":"standard","startup":"DEFAULT_ALLOW_UNTIL_POLICY","runtime":"NOT_TESTED","additive":True}}

    def observed(self,row,sha=None):
        return verify_np2b_controller(row,pinned_receipt=sha or digest(row),scope=self.scope,pod_uid=self.uid,
                                      network_policy_uid=self.network_policy,policy_uid=self.policy,pod_digest="b"*64,stage_digest="a"*64)

    def test_KR01_KR02_KR08_AUD24_accept_exact_scoped_controller_receipt(self):
        self.assertEqual(self.observed(self.observation()),{"status":"BOUND_OFFLINE","activation":"PAUSED"})

    def test_KR01_KR02_KR08_AUD24_forbid_uid_apply_stage_and_fake_enforcement(self):
        o=self.observation()
        for change,reason in (({"activation":"ACTIVE"},"scope"),({"stage_sha256":"c"*64},"stage-or-pod"),
                              ({"owner":o["owner"]|{"uid":self.policy}},"owner-uid"),
                              ({"enforcement":o["enforcement"]|{"startup":"DENY_ALL"}},"enforcement")):
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError,reason):
                self.observed(o|change)
        with self.assertRaisesRegex(ValueError,"observation-digest"):
            self.observed(o,"0"*64)
