from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import sqlite3
import unittest

from operation_contract import BootstrapJournal, CAPABILITIES, digest, plan_copy_restore, verify_database_roles


class DatabaseWitnesses(unittest.TestCase):
    def setUp(self):
        self.scope = dict(project="fixture", environment="dev", account_id="000000000000", region="ca-central-1")
        self.copy = dict(bucket="fixture-dev-source", region="ca-central-1", bucket_owner="000000000000",
                         namespace="restored", notification_writers=["S3_EVENT_INTEGRATION"], associated=False, jobs=[])
        self.job = dict(name="fixture_copy", spec_sha256="a"*64)
        self.principals = {k: "fixture-"+k for k in CAPABILITIES}
        self.secret = "arn:aws:secretsmanager:ca-central-1:000000000000:secret:fixture-master"
        self.matrix = {"database":"fixture", "tls_mode":"verify-full",
                       "principals":{k:{"principal":self.principals[k], "grants":sorted(grants),
                                       "auth":"SERVICE_MANAGED_SECRET" if k=="bootstrap" else "IAM",
                                       "secret_ref":self.secret if k=="bootstrap" else None}
                                     for k, grants in CAPABILITIES.items()}}

    def copy_plan(self, observed, original="original", pin=None):
        return plan_copy_restore(observed, expected_sha256=pin or digest(observed), scope=self.scope,
                                 approved_bucket="fixture-dev-source", source_namespace=original,
                                 restore_namespace="restored", job=self.job)

    def roles(self, matrix):
        return verify_database_roles(matrix, expected_sha256=digest(matrix), database="fixture",
                                     expected_principals=self.principals, master_secret=self.secret)

    def test_OP11_SC09_AUD14_restore_and_duplicate_safe_replay(self):
        self.assertEqual(self.copy_plan(self.copy), "REASSOCIATE_ONLY")
        self.assertEqual(self.copy_plan(self.copy, original="restored"), "BLOCKED_EXPECTED_RETAINED_ASSOCIATION")
        self.assertEqual(self.copy_plan(self.copy | {"associated":True}), "SQL_MIGRATION_CANDIDATE")
        self.assertEqual(self.copy_plan(self.copy | {"associated":True}, original="restored"),
                         "BLOCKED_EXPECTED_RETAINED_JOB")
        readback = self.copy | {"associated":True, "jobs":[self.job]}
        self.assertEqual(self.copy_plan(readback, original="restored"), "NO_OP")
        self.assertEqual(self.copy_plan(readback), "NO_OP")
        with TemporaryDirectory() as tmp:
            journal=BootstrapJournal(Path(tmp)/"journal.db")
            options={"scope": self.scope,"approved_bucket":"fixture-dev-source","source_namespace":"original",
                     "restore_namespace":"restored","job":self.job}

            def reserve_copy(observed):
                return journal.reserve_copy_change(observed,expected_sha256=digest(observed),**options)

            with ThreadPoolExecutor(max_workers=2) as writers:
                outcomes=list(writers.map(reserve_copy,(self.copy,self.copy)))
            self.assertCountEqual(outcomes,["REASSOCIATE_ONLY","COPY_INTENT_ALREADY_RECORDED"])
            self.assertEqual(reserve_copy(self.copy|{"associated":True}),"SQL_MIGRATION_CANDIDATE")
            self.assertEqual(reserve_copy(self.copy|{"associated":True}),"COPY_INTENT_ALREADY_RECORDED")
            self.assertEqual(reserve_copy(readback),"NO_OP")

    def test_OP11_SC09_AUD14_reject_foreign_duplicate_or_tampered(self):
        for delta, reason in (
            ({"bucket":"other-dev-source"}, "source-or-target"), ({"region":"us-east-1"}, "source-or-target"),
            ({"notification_writers":["S3_EVENT_INTEGRATION","OTHER"]}, "ownership"),
            ({"associated":True,"jobs":[self.job,self.job]}, "conflict"),
            ({"associated":True,"jobs":[self.job | {"spec_sha256":"b"*64}]}, "conflict"),
        ):
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError,reason):
                self.copy_plan(self.copy | delta)
        with self.assertRaisesRegex(ValueError,"readback-digest"):
            self.copy_plan(self.copy,pin="0"*64)

    def bootstrap(self, path, role, version, statements):
        matrix = self.roles(self.matrix)
        return BootstrapJournal(path).apply_fixture(database="fixture", version=version, statements=statements,
             sql_sha256=digest(statements), role=role, matrix=matrix, reviewed_matrix_sha256=digest(matrix))

    def test_OP11_AUD48_bootstrap_replay_noop_and_historical_bytes(self):
        statements=("CREATE TABLE fixture_records (value INTEGER)","INSERT INTO fixture_records VALUES (1)")
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"journal.db"
            with ThreadPoolExecutor(max_workers=2) as writers:
                outcomes = list(writers.map(lambda _: self.bootstrap(path,"bootstrap",1,statements), (0, 1)))
            self.assertCountEqual(outcomes, ["APPLIED_OFFLINE_FIXTURE", "NO_OP"])
            self.assertEqual(self.bootstrap(path,"bootstrap",1,statements),"NO_OP")
            with self.assertRaisesRegex(ValueError,"version-conflict"):
                self.bootstrap(path,"bootstrap",1,("INSERT INTO fixture_records VALUES (2)",))
            with self.assertRaisesRegex(ValueError,"role"):
                self.bootstrap(path,"application",2,statements)
            with sqlite3.connect(path) as db:
                self.assertEqual(db.execute("SELECT value FROM fixture_records").fetchall(), [(1,)])

    def test_OP11_AUD48_midway_failure_rolls_back_schema_and_ledger(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"journal.db"
            with self.assertRaises(sqlite3.OperationalError):
                self.bootstrap(path,"bootstrap",1,("CREATE TABLE fixture_records (value INTEGER)",
                                                   "INSERT INTO fixture_missing VALUES (1)"))
            with sqlite3.connect(path) as db:
                self.assertEqual(db.execute("SELECT name FROM sqlite_master").fetchall(), [])
            self.assertEqual(self.bootstrap(path,"bootstrap",1,("CREATE TABLE fixture_records (value INTEGER)",)),
                             "APPLIED_OFFLINE_FIXTURE")

    def test_OP11_KR10_AUD77_distinct_expected_roles_with_verified_tls(self):
        self.assertEqual(self.roles(self.matrix),{"status":"VERIFIED_OFFLINE","database":"fixture","authorization":False})

    def test_OP11_KR10_AUD77_never_share_master_or_grants(self):
        for who, mutation, reason in (
            ("application", {"auth":"SERVICE_MANAGED_SECRET","secret_ref":self.secret}, "master-secret-forbidden"),
            ("readonly", {"grants":["SELECT","UPDATE"]}, "role-isolation"),
            ("migration", {"principal":self.principals["application"]}, "role-isolation"),
        ):
            changed=deepcopy(self.matrix)
            changed["principals"][who].update(mutation)
            with self.subTest(who=who), self.assertRaisesRegex(ValueError,reason):
                self.roles(changed)
        with self.assertRaisesRegex(ValueError,"target-or-tls"):
            self.roles(self.matrix | {"tls_mode":"require"})
