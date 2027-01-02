from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import time
import unittest

from origin_client_pki import validate_client


class PkiWitness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp=TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        directory=Path(tmp.name)
        def openssl(*args):
            subprocess.run(["/usr/bin/openssl",*args],cwd=directory,check=True,capture_output=True)
        for ca in ("dedicated","foreign"):
            openssl("req","-x509","-newkey","rsa:2048","-nodes","-days","2","-subj","/CN="+ca,
                    "-addext","basicConstraints=critical,CA:TRUE","-keyout",ca+".key","-out",ca+".pem")
        openssl("req","-new","-newkey","rsa:2048","-nodes","-subj","/CN=fixture-client",
                "-keyout","client.key","-out","client.csr")
        (directory/"leaf.ext").write_text("basicConstraints=critical,CA:FALSE\nextendedKeyUsage=clientAuth\n")
        for ca in ("dedicated","foreign"):
            openssl("x509","-req","-in","client.csr","-CA",ca+".pem","-CAkey",ca+".key","-days","1",
                    "-set_serial","0xAB","-extfile","leaf.ext","-out",ca+"-client.pem")
        cls.ca=(directory/"dedicated.pem").read_bytes()
        cls.leaf=(directory/"dedicated-client.pem").read_bytes()
        cls.foreign=(directory/"foreign-client.pem").read_bytes()
        cls.now=int(time.time())+2

    def verify(self, *, leaf=None, now=None, revoked=(), source="CLOUDFRONT", scopes=("app/read",), stale=False, trust_version="fixture-version", expected_leaf=None):
        leaf=self.leaf if leaf is None else leaf
        now=self.now if now is None else now
        route={"origin":"origin.fixture.invalid","cognito_issuer":"https://cognito.fixture.invalid",
               "client_sha256":sha256(leaf if expected_leaf is None else expected_leaf).hexdigest(),
               "truststore_version":"fixture-version"}
        ca_sha=sha256(self.ca).hexdigest()
        receipt={"route":route,
                 "transport":{"verified":True,"source":source,"client_sha256":sha256(leaf).hexdigest()},
                 "claims":{"verified":True,"issuer":route["cognito_issuer"],"scopes":list(scopes)},
                 "trust":{"ca_sha256":ca_sha,"truststore_version":trust_version,"mode":"DEDICATED_CLIENT_CA"},
                 "revocation":{"checked_at":now-20,"expires_at":now if stale else now+20,"serials":list(revoked),
                               "issuer_sha256":ca_sha}}
        raw=json.dumps(receipt).encode()
        return validate_client(leaf,self.ca,raw,now=now,expected_pin=sha256(raw).hexdigest(),approved_route=route,
                               required_scopes=frozenset({"app/read"}))

    def test_OP01_OP03_IX02_AUD53_verified_client_and_scope(self):
        self.assertEqual(self.verify(),{"status":"VERIFIED_OFFLINE","activation":"BLOCKED"})
        self.assertEqual(self.verify(revoked=["00AC","AB0"]),{"status":"VERIFIED_OFFLINE","activation":"BLOCKED"})

    def test_OP01_OP03_IX02_AUD53_refuse_other_ca_expired_revoked_direct_and_no_scope(self):
        for options,reason in (({"leaf":self.foreign},"chain-or-validity"),
                               ({"now":self.now+86400+30},"chain-or-validity"),
                               ({"revoked":["AB"]},"revoked"),({"source":"DIRECT"},"direct-origin"),
                               ({"revoked":["0AB"]},"revoked"),({"revoked":["AC","00AB"]},"revoked"),
                               ({"scopes":()},"cognito-scope"),({"stale":True},"stale-or-missing-revocation"),
                               ({"trust_version":"drift"},"ca-truststore"),
                               ({"expected_leaf":self.foreign},"direct-origin")):
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError,reason):
                self.verify(**options)
