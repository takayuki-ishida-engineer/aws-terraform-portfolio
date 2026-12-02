import importlib.util,unittest,json
from pathlib import Path
s=importlib.util.spec_from_file_location("checks",Path(__file__).with_name("receipt-checks.py"))
c=importlib.util.module_from_spec(s);s.loader.exec_module(c)
class EvidenceChecks(unittest.TestCase):
    def setUp(self):
        self.package={"name":"openssh-server","version":"old","type":"deb","foundBy":"dpkg-db-cataloger",
                      "metadata":{"source":"openssh","sourceVersion":"old","architecture":"amd64"}}
        self.sbom={"distro":{"id":"ubuntu","versionID":"24.04","versionCodename":"noble"},
                   "artifacts":[self.package]}
        self.db={"built":"2026-12-02T00:00:00Z","sha256":"a","hydrated_sha256":"b"}
        self.event={"observed_utc":"2026-12-02T01:00:00Z","elapsed_db_age_seconds":3600,"archive_sha256":"a",
                "hydrated_sha256":"b","scope":"fixed_sbom_only","exit":0,
                "effective_offline":{"network":"none","app_auto_update":False,"db_auto_update":False,"validate_age":True,"max_age_hours":24}}
    def assess_os(self):
        raw=json.dumps(self.sbom).encode()
        return c.os_subject(raw,c.digest(raw),"old")
    def test_unique_os(self):self.assertEqual(self.assess_os()["source_version"],"old")
    def test_duplicate_os(self):
        self.sbom["artifacts"].append(self.package)
        with self.assertRaisesRegex(ValueError,"OS_PACKAGE_UNIQUE"):self.assess_os()
    def test_wrong_os_source(self):
        self.package["metadata"]["source"]="not-openssh"
        with self.assertRaisesRegex(ValueError,"OS_IDENTITY"):self.assess_os()
    def test_wrong_os_digest(self):
        with self.assertRaisesRegex(ValueError,"OS_FIXED_CAPTURE"):c.os_subject(b"modified","another","old")
    def test_known_import_no_symbol(self):
        advisory={"affected":[{"package":{"name":"a"},"ecosystem_specific":{"imports":[{"path":"a/x","symbols":["affected"]}]}}]}
        self.assertFalse(c.affected_symbol_rules(advisory,"a",{"a/x":["different"]})[0]["intersects"])
        self.assertTrue(c.affected_symbol_rules(advisory,"a",{"a/x":["affected"]})[0]["intersects"])
    def test_wrong_module(self):
        with self.assertRaisesRegex(ValueError,"MISSING_OFFICIAL_IMPORTS"):c.affected_symbol_rules({}, "a", {})
    def test_db_valid(self):self.assertTrue(c.executed_db(self.event,self.db))
    def test_db_expired(self):
        self.event["observed_utc"]="2026-12-03T00:00:00Z"
        self.event["elapsed_db_age_seconds"]=86400
        with self.assertRaisesRegex(ValueError,"DB_EXECUTION_AGE"):c.executed_db(self.event,self.db)
    def test_db_changed(self):
        self.event["hydrated_sha256"]="different"
        with self.assertRaisesRegex(ValueError,"DB_DIGEST"):c.executed_db(self.event,self.db)
    def test_db_online(self):
        self.event["effective_offline"]["db_auto_update"]=True
        with self.assertRaisesRegex(ValueError,"DB_OFFLINE"):c.executed_db(self.event,self.db)
    def test_jar_fake_location(self):
        w={"member_path":"kafka-connect-aws-s3-11.7.3/nested.jar","member_sha256":"digest","opened_member_sha256":"digest"}
        with self.assertRaisesRegex(ValueError,"JAR_LOCATION"):
            c.nested_location(b"fixture",c.digest(b"fixture"),{"path":"/other","accessPath":"/other"},w)
    def test_jar_wrong_nested_bytes(self):
        w={"member_path":"kafka-connect-aws-s3-11.7.3/nested.jar","member_sha256":"digest","opened_member_sha256":"unrelated"}
        with self.assertRaisesRegex(ValueError,"JAR_NESTING"):
            c.nested_location(b"fixture",c.digest(b"fixture"),{"path":"/lenses.jar","accessPath":"/lenses.jar"},w)
    def test_repro_reuses(self):
        self.assertEqual(c.repeated_receipt({"repetitions":2,"repeat_equal":True},2)["new_executions"],0)
    def test_repro_missing_witness(self):
        with self.assertRaisesRegex(ValueError,"REPRO_RECEIPT"):c.repeated_receipt({"repetitions":1,"repeat_equal":True},2)
if __name__=="__main__":unittest.main(verbosity=2)
