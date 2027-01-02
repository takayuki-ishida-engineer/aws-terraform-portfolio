"""Check a dedicated client CA and independently verified authorization context."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import re
import subprocess

from integration_catalog import strict_json


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def validate_client(certificate, truststore, readback, *, now, expected_pin, approved_route, required_scopes):
    """Use only the supplied CA. The caller provides trusted transport and Cognito readback."""
    need(isinstance(readback, bytes) and 0 < len(readback) <= 65536
         and sha256(readback).hexdigest() == expected_pin, "pki-independent-readback")
    receipt = strict_json(readback.decode())
    need(isinstance(receipt, dict) and set(receipt) == {"route", "transport", "claims", "trust", "revocation"}
         and isinstance(approved_route, dict)
         and set(approved_route) == {"origin","cognito_issuer","client_sha256","truststore_version"}
         and receipt["route"] == approved_route, "pki-route")
    need(isinstance(certificate, bytes) and isinstance(truststore, bytes)
         and 0 < len(certificate) <= 16384 and 0 < len(truststore) <= 16384
         and certificate.count(b"-----BEGIN CERTIFICATE-----") == truststore.count(b"-----BEGIN CERTIFICATE-----") == 1,
         "pki-bounded-certificate-input")
    cert_hash, ca_hash = sha256(certificate).hexdigest(), sha256(truststore).hexdigest()
    need(receipt["transport"] == {"verified": True, "source": "CLOUDFRONT", "client_sha256": cert_hash}
         and receipt["transport"]["verified"] is True and approved_route["client_sha256"] == cert_hash, "pki-direct-origin")
    trust = receipt["trust"]
    need(isinstance(trust, dict) and set(trust) == {"ca_sha256", "truststore_version", "mode"}
         and trust["ca_sha256"] == ca_hash and trust["mode"] == "DEDICATED_CLIENT_CA"
         and isinstance(trust["truststore_version"], str) and bool(trust["truststore_version"])
         and trust["truststore_version"] == approved_route["truststore_version"] != "null", "pki-ca-truststore")
    claims = receipt["claims"]
    need(isinstance(claims, dict) and set(claims) == {"verified", "issuer", "scopes"}
         and claims["verified"] is True and claims["issuer"] == approved_route["cognito_issuer"]
         and isinstance(claims["scopes"], list) and all(isinstance(scope, str) for scope in claims["scopes"])
         and isinstance(required_scopes, frozenset) and bool(required_scopes)
         and required_scopes <= set(claims["scopes"]), "pki-cognito-scope")
    revoked = receipt["revocation"]
    need(isinstance(revoked, dict) and set(revoked) == {"checked_at", "expires_at", "serials", "issuer_sha256"}
         and all(type(x) is int for x in (now, revoked["checked_at"], revoked["expires_at"]))
         and 0 < revoked["checked_at"] <= now < revoked["expires_at"] and revoked["issuer_sha256"] == ca_hash
         and isinstance(revoked["serials"], list)
         and all(isinstance(serial, str) and re.fullmatch(r"[0-9A-F]+", serial) for serial in revoked["serials"]),
         "pki-stale-or-missing-revocation")

    with TemporaryDirectory(prefix="q2r-client-pki-") as directory:
        root = Path(directory)
        leaf, ca = root/"client.pem", root/"trusted-ca.pem"
        leaf.write_bytes(certificate)
        ca.write_bytes(truststore)
        options = {"cwd":root, "env":{"PATH":"/usr/bin:/bin", "LC_ALL":"C"}, "capture_output":True, "timeout":10}
        serial = subprocess.run(["/usr/bin/openssl","x509","-in",str(leaf),"-noout","-serial"],
                                **options)
        match = re.fullmatch(rb"serial=([0-9A-F]+)\r?\n", serial.stdout)
        need(serial.returncode == 0 and bool(match), "pki-invalid-leaf")
        # As numbers: a list may write the serial 0AB and openssl prints AB, or the other way round.
        need(int(match[1], 16) not in {int(item, 16) for item in revoked["serials"]}, "pki-revoked")
        result = subprocess.run(["/usr/bin/openssl","verify","-no-CAfile","-no-CApath","-no-CAstore",
                                 "-purpose","sslclient","-attime",str(now),"-trusted",str(ca),str(leaf)],
                                **options)
        need(result.returncode == 0, "pki-chain-or-validity")
    return {"status":"VERIFIED_OFFLINE", "activation":"BLOCKED"}


def certificate_parameter(readback, *, expected_pin, scope, last_version, writer):
    """Accept the independently observed non-secret ARN only after external rotation."""
    need(isinstance(readback, bytes) and len(readback) <= 32768 and sha256(readback).hexdigest() == expected_pin,
         "pki-parameter-readback")
    row = strict_json(readback.decode())
    need(isinstance(row, dict) and set(row) == {"scope","name","type","value","version","writer","metadata",
         "rotation_active"} and row["scope"] == scope, "pki-parameter-scope")
    path = "/{project}/{environment}/{region}/pki/backend-client-certificate-arn".format(**scope)
    need(row["name"] == path and row["type"] == "String" and row["writer"] == writer
         and isinstance(writer, str) and bool(writer) and row["metadata"] ==
             {"terraform_ignore":["insecure_value"],"prevent_destroy":True}
         and row["metadata"]["prevent_destroy"] is True, "pki-parameter-ownership")
    need(type(last_version) is int and last_version >= 0 and type(row["version"]) is int
         and row["version"] > last_version, "pki-parameter-version")
    value = row["value"]
    if value == "UNINITIALIZED":
        need(row["rotation_active"] is False,"pki-invalid-initial-state")
        return {"status":"BLOCKED","reason":"UNINITIALIZED"}
    prefix = f"arn:aws:acm:{scope['region']}:{scope['account_id']}:certificate/"
    need(isinstance(value,str) and re.fullmatch(re.escape(prefix)+r"[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}",value)
         and value != prefix+"00000000-0000-0000-0000-000000000000" and row["rotation_active"] is True,
         "pki-parameter-value")
    return {"status":"VERIFIED_OFFLINE","parameter_version":row["version"],"activation":"BLOCKED"}
