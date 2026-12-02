import copy, hashlib, importlib.util, json, tempfile, unittest
from pathlib import Path

spec=importlib.util.spec_from_file_location("closure_harness",Path(__file__).with_name("closure-harness.py"))
h=importlib.util.module_from_spec(spec)
spec.loader.exec_module(h)
def sha(b): return hashlib.sha256(b).hexdigest()

class Controls(unittest.TestCase):
    def setUp(self):
        self.fixture=[{"id":case,"status":"PASS","evaluated":True,"expected_assertions_matched":True} for case in h.CASES]
        self.row={r["id"]:r for r in self.fixture}
        self.row["NEG-INPUT"].update(scanner_launches=0,prelaunch_controls={n:True for n in
            ("forbidden_input","missing_input","unrecognized_sbom","unpinned_digest","forbidden_cataloger")})
        for n in ("NEG-DB-MISSING","NEG-DB-EXPIRED"):
            self.row[n].update(exit=1,expected_reason_match=True)
        self.row["REPRO"]["fixed_result_sets_equal"]=True
    def test_fixture_valid(self): self.assertEqual(h.finalize(self.fixture),0)
    def test_missing(self):
        with self.assertRaisesRegex(ValueError,"UNEXPECTED_CASE_SET"): h.finalize(self.fixture[:-1])
    def test_extra(self):
        with self.assertRaisesRegex(ValueError,"UNEXPECTED_CASE_SET"): h.finalize(self.fixture+[{"id":"extra"}])
    def test_duplicate(self):
        changed=copy.deepcopy(self.fixture)
        changed[-1]["id"]=changed[0]["id"]
        with self.assertRaisesRegex(ValueError,"UNEXPECTED_CASE_SET"): h.finalize(changed)
    def test_advisory_missing(self):
        self.row["COV-GO"]["expected_assertions_matched"]=False
        self.assertEqual(h.finalize(self.fixture),1)
    def test_unverified(self):
        self.row["COV-GO"]["evaluated"]=False
        self.assertEqual(h.finalize(self.fixture),1)
    def test_repro(self):
        self.row["REPRO"]["fixed_result_sets_equal"]=False
        self.assertEqual(h.finalize(self.fixture),1)
    def test_expired_wrong_reason(self):
        self.row["NEG-DB-EXPIRED"]["expected_reason_match"]=False
        self.assertEqual(h.finalize(self.fixture),1)
    def test_expired_exit_zero(self):
        self.row["NEG-DB-EXPIRED"]["exit"]=0
        self.assertEqual(h.finalize(self.fixture),1)
    def test_raw_input(self):
        raw=b"synthetic raw input"
        with self.assertRaises(ValueError): h.validate_syft_json(raw,sha(raw),"file")
    def test_unknown_sbom(self):
        raw=b'{"format":"unrecognized"}'
        with self.assertRaisesRegex(ValueError,"SBOM_PROFILE_REJECTED"): h.validate_syft_json(raw,sha(raw),"file")
    def test_wrong_digest(self):
        with self.assertRaisesRegex(ValueError,"SBOM_DIGEST_REJECTED"): h.validate_syft_json(b"{}",sha(b"other"),"file")
    def test_missing_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError,"SUBJECT_REJECTED"): h.validate_subject(Path(tmp)/"missing",sha(b"none"))
    def test_cataloger_not_allowed(self):
        with self.assertRaisesRegex(ValueError,"CATALOGER_REJECTED"): h.validate_catalogers(["deb-archive-cataloger"],["dpkg-db-cataloger"])
    def test_forbidden_cataloger_even_if_configured(self):
        with self.assertRaisesRegex(ValueError,"CATALOGER_REJECTED"): h.validate_catalogers(["archive-cataloger"],["archive-cataloger"])
    def test_missing_negative_input_witness(self):
        self.row["NEG-INPUT"]["prelaunch_controls"].pop("missing_input")
        self.assertEqual(h.finalize(self.fixture),1)
    def test_synthetic_sbom_shape(self):
        payload={"descriptor":{"name":"syft","version":"1.57.2"},"schema":{"version":"16.1.13",
             "url":"https://raw.githubusercontent.com/anchore/syft/main/schema/json/schema-16.1.13.json"},
             "source":{"name":"file"},"artifacts":[{"name":"test"}]}
        raw=json.dumps(payload).encode()
        self.assertEqual(h.validate_syft_json(raw,sha(raw),"file")["artifacts"],payload["artifacts"])
if __name__=="__main__":
    unittest.main(verbosity=2)
