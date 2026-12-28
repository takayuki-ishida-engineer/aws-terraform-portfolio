"""Regional REST REQUEST decision. No caller-provided key URLs or cached permissions."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import time
from datetime import datetime, timezone

SCOPE = {("api", method): "read" if method in ("GET", "HEAD") else "write"
         for method in ("GET", "HEAD", "POST", "PUT", "PATCH", "DELETE")}
SCOPE.update({("admin", method): "admin" for method in ("GET", "POST", "PUT", "PATCH", "DELETE")})


def need(value):
    if not value:
        raise ValueError("origin_request_refused")


def unique(pairs):
    result = {}
    for k, v in pairs:
        need(k not in result)
        result[k] = v
    return result


def canonical(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=True, sort_keys=True, allow_nan=False).encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def bearer(event):
    def parse(mapping, multi):
        fields = {}
        for key, value in mapping.items():
            name = key.casefold()
            need(re.fullmatch(r"[a-z0-9!#$%&'*+.^_|~-]+", name) and name not in fields)
            need(not name.replace("_", "-").startswith("x-authenticated-"))
            fields[name] = value
        value = fields["authorization"]
        if multi:
            need(type(value) is list and len(value) == 1)
            value = value[0]
        need(re.fullmatch(r"Bearer [A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+", value))
        return value[7:]

    token = parse(event["headers"], False)
    # No fallback when the integration has lost its duplicate-header evidence.
    need(parse(event["multiValueHeaders"], True) == token)
    return token


def route(event, cfg):
    req = event["requestContext"]
    path, method = event["path"], event["httpMethod"]
    need(event["type"] == "REQUEST" and req["httpMethod"] == method and cfg["region"])
    need(req["accountId"] == cfg["account"] and req["apiId"] == cfg["api"])
    need(req["domainName"] == cfg["target"] and req["stage"] == cfg["stage"] != "test-invoke-stage")
    need(re.fullmatch(r"/(api|admin)/[a-zA-Z0-9_.~-]+(?:/[a-zA-Z0-9_.~-]+)*", path))
    need(all(part not in {".", ".."} for part in path.split("/")))
    group = path.split("/")[1]
    need(event["resource"] == req["resourcePath"] == "/" + group + "/{proxy+}")
    arn = f"arn:aws:execute-api:{cfg['region']}:{cfg['account']}:{cfg['api']}/{cfg['stage']}/{method}{path}"
    need(arn == event["methodArn"] and len(arn) <= 512 and "*" not in arn and "?" not in arn)
    return arn, cfg["identifier"] + "/" + SCOPE[group, method]


def part(segment):
    return json.loads(base64.urlsafe_b64decode(segment + "=" * (-len(segment) % 4)), object_pairs_hook=unique)


def user(token, cfg, required, now):
    import jwt

    header, payload, _ = token.split(".")
    h = part(header)
    need(set(h) <= {"alg", "kid", "typ"} and h["alg"] == "RS256" and h.get("typ", "JWT") == "JWT")
    need(isinstance(h["kid"], str) and h["kid"] and now < cfg["jwks_until"])
    matches = [k for k in cfg["jwks"]["keys"] if k["kid"] == h["kid"]]
    need(len(matches) == 1 and matches[0]["kty"] == "RSA" and matches[0]["use"] == "sig"
         and matches[0]["alg"] == "RS256" and "d" not in matches[0])
    need("aud" in cfg and (cfg["aud"] is None or
                             (type(cfg["aud"]) is str and re.fullmatch(r"[!-~]+", cfg["aud"]))))
    audience = cfg["aud"]
    claims = jwt.decode(token, jwt.PyJWK.from_dict(matches[0], algorithm="RS256").key,
                        algorithms=["RS256"], issuer=cfg["issuer"], audience=audience,
                        options={"require": ["iss", "iat", "exp", "token_use", "client_id", "sub", "scope"]})
    need(part(payload) == claims)
    need("aud" not in claims if audience is None else claims.get("aud") == audience)
    need(claims["token_use"] == "access" and claims["client_id"] == cfg["client_id"])
    need(type(claims["exp"]) is int and type(claims["iat"]) is int and claims["iat"] <= now < claims["exp"])
    need(all(re.fullmatch(r"[A-Za-z0-9_.:@-]{1,128}", claims[k]) for k in ("sub", "client_id")))
    need(required in claims["scope"].split(" ") and re.fullmatch(r"[!-~]+(?: [!-~]+)*", claims["scope"]))
    return claims


def leaf(event, cfg, now):
    from cryptography import x509
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.serialization import Encoding
    from cryptography.x509.oid import ExtendedKeyUsageOID

    cert = event["requestContext"]["identity"]["clientCert"]
    pem = cert["clientCertPem"].strip().replace("\r\n", "\n").encode("ascii")
    chain = x509.load_pem_x509_certificates(pem)
    need(len(chain) == 1)
    item = chain[0]
    need(item.public_bytes(Encoding.PEM).strip() == pem)
    need(int(cert["serialNumber"].replace(":", ""), 16) == item.serial_number)
    need(not item.extensions.get_extension_for_class(x509.BasicConstraints).value.ca)
    need(item.extensions.get_extension_for_class(x509.KeyUsage).value.digital_signature)
    need(ExtendedKeyUsageOID.CLIENT_AUTH in item.extensions.get_extension_for_class(x509.ExtendedKeyUsage).value)
    at = datetime.fromtimestamp(now, timezone.utc)
    need(item.not_valid_before_utc <= at < item.not_valid_after_utc)
    issuers = []
    for pin, encoded in cfg["cas"].items():
        der = base64.b64decode(encoded, validate=True)
        need(sha(der) == pin)
        ca = x509.load_der_x509_certificate(der)
        if item.issuer != ca.subject:
            continue
        # During rotation two pinned issuers may have the same name.
        # Only a signature mismatch excludes this candidate without aborting.
        try:
            item.verify_directly_issued_by(ca)
        except InvalidSignature:
            continue
        need(ca.not_valid_before_utc <= at < ca.not_valid_after_utc)
        need(ca.extensions.get_extension_for_class(x509.BasicConstraints).value.ca)
        need(ca.extensions.get_extension_for_class(x509.KeyUsage).value.key_cert_sign)
        issuers.append((pin, ca.not_valid_after_utc.timestamp()))
    need(len(issuers) == 1)
    return (sha(item.public_bytes(Encoding.DER)), issuers[0][0], format(item.serial_number, "x"),
            min(issuers[0][1], item.not_valid_after_utc.timestamp()))


def verify_proof(cfg, proof, signature):
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding, rsa

    lane = proof["lane"]
    key = cfg["keys"][lane]
    need(lane in ("A", "B") and proof["key"] == key["arn"] and proof["alg"] == "RSASSA_PSS_SHA_256")
    der = base64.b64decode(key["der"], validate=True)
    need(sha(der) == cfg["key_fingerprints"][lane])
    pub = serialization.load_der_public_key(der)
    need(isinstance(pub, rsa.RSAPublicKey) and pub.key_size == 3072)
    pub.verify(base64.b64decode(signature, validate=True), canonical(proof),
               padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=32), hashes.SHA256())


def permitted(state, cfg, identity, now, verify=verify_proof):
    digest, ca, serial, expiry = identity
    slots = state["slots"]
    need(state["pk"] == cfg["target"] and state["stopped"] is False and state["pending"] is False)
    need(0 < len(slots) <= 2 and state["generation"] >= cfg["generation"])
    slot = slots[digest]
    need(slot["ca"] == ca and slot["serial"] == serial and slot["status"] == "approved")
    need(0 < slot["issued_generation"] <= state["generation"] and now < min(expiry, slot["until"]))
    proof = state["proof"]
    need(proof["schema"] == "origin-proof-v1" and proof["env"] == "prod" and proof["target"] == state["pk"])
    need(proof["generation"] == state["generation"] and proof["seq"] == state["applied"] == state["received"])
    need(proof["stopped"] is False and proof["slots"] == sha(canonical(slots)))
    need(proof["start"] - 10 <= proof["pulse"] <= proof["start"])
    need(proof["until"] <= proof["pulse"] + 45)
    need(proof["start"] <= now < proof["until"] == state["until_epoch"] <= proof["start"] + 45)
    need(re.fullmatch("[0-9a-f]{32}", proof["nonce"]))
    verify(cfg, proof, state["signature"])


def snapshot(client, cfg, decode):
    target = cfg["target"]
    keys = (target, "proof#" + target)
    replies = client.transact_get_items(TransactItems=[
        {"Get": {"TableName": cfg["table"], "Key": {"pk": {"S": key}}}} for key in keys])["Responses"]
    need(len(replies) == 2)
    control, record = [decode(response["Item"]) for response in replies]
    need(control["pk"] == target and record["pk"] == keys[1])
    fields = {"proof", "signature", "until_epoch"}
    need(fields.isdisjoint(control) and set(record) == fields | {"pk"})
    need(type(record["until_epoch"]) is int and record["until_epoch"] > 0)
    # Never overlay a caller-selected control field or use a legacy inline proof.
    return dict(control, proof=record["proof"], signature=record["signature"], until_epoch=record["until_epoch"])


def handler(event, context):
    try:
        import boto3

        start, elapsed = time.time(), time.monotonic()
        data = Path(__file__).with_name("auth-config.json").read_bytes()
        need(sha(data) == os.environ["CONFIG_SHA256"])
        cfg = json.loads(data, object_pairs_hook=unique)
        need(cfg["region"] == os.environ["AWS_REGION"])
        need(cfg["target"] == os.environ["TARGET"] and cfg["table"] == os.environ["STATE_TABLE"])
        arn, scope = route(event, cfg)
        claims = user(bearer(event), cfg, scope, start)
        identity = leaf(event, cfg, start)
        from boto3.dynamodb.types import TypeDeserializer
        client = boto3.client("dynamodb", region_name=cfg["region"])
        decoder = TypeDeserializer()
        # DynamoDB returns Decimal. Every numeric field in this contract is an integer.
        def integer(value):
            if value != int(value):
                raise ValueError("non_integer")
            return int(value)
        def decode(item):
            row = {name: decoder.deserialize(value) for name, value in item.items()}
            return json.loads(json.dumps(row, default=integer))
        state = snapshot(client, cfg, decode)
        permitted(state, cfg, identity, start)
        finish = time.time()
        need(0 <= finish - start <= 5 and abs((finish - start) - (time.monotonic() - elapsed)) <= 1)
        need(finish < min(state["until_epoch"], claims["exp"], cfg["jwks_until"], identity[3],
                          state["slots"][identity[0]]["until"]))
        print(json.dumps({"id": context.aws_request_id, "reason": "approved", "generation": state["generation"]}))
        return {"principalId": "origin", "policyDocument": {"Version": "2012-10-17",
                "Statement": [{"Action": "execute-api:Invoke", "Effect": "Allow", "Resource": arn}]},
                "context": {"subject": claims["sub"], "client_id": claims["client_id"], "scope": claims["scope"]}}
    except Exception:
        print(json.dumps({"id": context.aws_request_id, "reason": "refused"}))
        raise Exception("Unauthorized") from None
