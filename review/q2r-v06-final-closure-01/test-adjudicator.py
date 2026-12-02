import copy,importlib.util,tempfile,unittest
from hashlib import sha256
from pathlib import Path
s=importlib.util.spec_from_file_location("adj",Path(__file__).with_name("adjudicator.py"))
a=importlib.util.module_from_spec(s); s.loader.exec_module(a)
class TestEvidence(unittest.TestCase):
    def setUp(self):
        self.row={"exit":0,"scope":"fixed_sbom_only","subject_sha256":"fixture",
            "matches":[{"name":"example","version":"1.2","id":"CVE-example","purl":"pkg:pypi/example@1.2","aliases":["GHSA-example"]}]}
        self.rule={"name":"example","version":"1.2","identity":"pkg:pypi/example@1.2","advisory":["GHSA-example"],"expect":True}
    def evaluate(self):return a.match_case(self.row,"fixture",[self.rule])
    def test_alias(self):self.assertTrue(self.evaluate())
    def test_empty_expectation(self):
        with self.assertRaisesRegex(a.EvidenceError,"EMPTY_EXPECTATIONS"):a.match_case(self.row,"fixture",[])
    def test_identity(self):
        self.row["matches"][0]["name"]="different";self.assertFalse(self.evaluate())
    def test_purl(self):
        self.row["matches"][0]["purl"]="different";self.assertFalse(self.evaluate())
    def test_version(self):
        self.row["matches"][0]["version"]="0";self.assertFalse(self.evaluate())
    def test_advisory(self):
        self.row["matches"][0]["aliases"]=[];self.assertFalse(self.evaluate())
    def test_nonzero_exit(self):
        self.row["exit"]=1
        with self.assertRaisesRegex(a.EvidenceError,"EXECUTION_BINDING"):self.evaluate()
    def test_wrong_subject(self):
        self.row["subject_sha256"]="mismatch"
        with self.assertRaisesRegex(a.EvidenceError,"EXECUTION_BINDING"):self.evaluate()
    def test_manual_boolean(self):
        self.row["status"]="PASS";self.row["matches"]=[];self.assertFalse(self.evaluate())
    def test_scope(self):
        self.row["scope"]="raw"
        with self.assertRaisesRegex(a.EvidenceError,"EXECUTION_BINDING"):self.evaluate()
    def test_extra_case(self):
        with self.assertRaisesRegex(a.EvidenceError,"CASE_SET"):a.group([{"case":"a"},{"case":"b"}],["a"])
    def test_missing_case(self):
        with self.assertRaisesRegex(a.EvidenceError,"CASE_SET"):a.group([],["a"])
    def test_duplicates(self):
        with self.assertRaisesRegex(a.EvidenceError,"CASE_SET"):a.group([{"case":"a"},{"case":"a"}],["a"])
    def test_evidence_change(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/"input";f.write_bytes(b"changed")
            with self.assertRaisesRegex(a.EvidenceError,"EVIDENCE_DIGEST"):a.read_fixed(f,sha256(b"original").hexdigest())
    def test_bad_actual_cataloger(self):
        doc={"artifacts":[{"foundBy":"go"}],"descriptor":{"configuration":{"archive":{"max-depth":0},
             "catalogers":{"used":["go","unexpected"],"requested":{"default":["go"],"removal":["file","deb-archive-cataloger"]}}}}}
        with self.assertRaisesRegex(a.EvidenceError,"EFFECTIVE_CATALOGERS"):a.catalog_scope(doc,["go"])
    def test_zero_is_distinct(self):
        row={"case":"python","repetitions":2,"repeat_equal":True,"triples":[]}
        self.assertTrue(a.zero_control(row,29));self.assertFalse(a.zero_control(row,28))
    def test_unresolved_nonzero(self):self.assertEqual(a.outcome([{"case":"a","status":"HOLD"}],["a"]),1)
if __name__=="__main__":unittest.main(verbosity=2)
