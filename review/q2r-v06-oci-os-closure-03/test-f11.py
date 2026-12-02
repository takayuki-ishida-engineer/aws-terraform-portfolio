import hashlib,importlib.util,json,unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location("bind",Path(__file__).with_name("f11-binding.py"))
f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f)
class Binding(unittest.TestCase):
    def setUp(self):
        self.raw=b'{"name":"axios","version":"1.16.0"}'
        self.binding={"package_json_sha256":f.sha(self.raw)}
        self.cat={"used":["javascript-package-cataloger"],"requested":{"default":["javascript-package-cataloger"],"removal":["deb-archive-cataloger","file"]}}
        self.doc={"source":{"type":"directory"},"descriptor":{"version":"1.57.2","configuration":{"archive":{"max-depth":0},"catalogers":self.cat}},
           "artifacts":[{"name":"axios","version":"1.16.0","purl":"pkg:npm/axios@1.16.0","foundBy":"javascript-package-cataloger",
                         "locations":[{"accessPath":"/package.json"}]}]}
        self.capture={"case":"axios","exit":0,"source":"dir:/mnt/axios","used_catalogers":self.cat}
        self.match={"case":"axios","exit":0,"scope":"fixed_sbom_only","repetitions":1,
                    "observed_utc":"2026-12-02T01:00:00Z","elapsed_db_age_seconds":3600,"archive_sha256":"a","hydrated_sha256":"b",
                    "effective_offline":{"network":"none","app_auto_update":False,"db_auto_update":False,"validate_age":True,"max_age_hours":24},
                    "matches":[{"name":"axios","version":"1.16.0","purl":"pkg:npm/axios@1.16.0","id":"CVE-x","aliases":["GHSA-x"]}]}
        self.plan={"db":{"built":"2026-12-02T00:00:00Z","sha256":"a","hydrated_sha256":"b"},
                   "planned_matches":{"axios":{"name":"axios","version":"1.16.0","purl":"pkg:npm/axios@1.16.0","advisory":["GHSA-x"]}}}
    def run_join(self,rebind=True):
        snap=json.dumps(self.doc).encode()
        self.capture["capture_sha256"]=f.sha(snap)
        if rebind:self.match["subject_sha256"]=f.sha(snap)
        return f.join_metadata(self.binding,self.raw,snap,self.capture,self.match,self.plan)
    def test_chain(self):self.assertEqual(self.run_join()["matches"][0]["name"],"axios")
    def test_wrong_metadata(self):
        self.raw+=b" "
        with self.assertRaisesRegex(ValueError,"PACKAGE_METADATA_DIGEST"):self.run_join()
    def test_wrong_capture(self):
        self.match["subject_sha256"]="x"
        with self.assertRaisesRegex(ValueError,"SBOM_BINDING"):self.run_join(False)
    def test_unapproved_cataloger(self):
        self.cat["used"].append("deb-archive-cataloger")
        with self.assertRaisesRegex(ValueError,"EFFECTIVE_CATALOGER"):self.run_join()
    def test_wrong_location(self):
        self.doc["artifacts"][0]["locations"][0]["accessPath"]="/different.json"
        with self.assertRaisesRegex(ValueError,"PACKAGE_LOCATION"):self.run_join()
    def test_finding_wrong_purl(self):
        self.match["matches"][0]["purl"]="pkg:npm/other@1.16.0"
        with self.assertRaisesRegex(ValueError,"ADVISORY_MATCH"):self.run_join()
    def test_finding_missing(self):
        self.match["matches"]=[]
        with self.assertRaisesRegex(ValueError,"ADVISORY_MATCH"):self.run_join()
    def test_db_age(self):
        self.match["observed_utc"]="2026-12-03T00:00:00Z"
        self.match["elapsed_db_age_seconds"]=86400
        with self.assertRaisesRegex(ValueError,"EXECUTION_DB"):self.run_join()
if __name__=="__main__":unittest.main(verbosity=2)
