"""Offline predicate for the signed PROD admission handoff. Does not perform an apply."""
import base64
import hashlib
import json
import re


def require(value):
    if not value:
        raise ValueError("origin_binding_refused")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def unique(rows):
    value = dict(rows)
    require(len(value) == len(rows))
    return value


def check_binding(request, config_bytes, bundle, approval, verifier, now):
    """The separate trust store, current readbacks and time source belong to the caller."""
    cfg = json.loads(config_bytes, object_pairs_hook=unique)
    # Pin the entire requested object except its detached receipt digest.
    body = {k: v for k, v in request.items() if k != "approval_sha256"}
    payload = json.dumps(body, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode()
    require(digest(approval) == request["approval_sha256"])
    # verifier must independently authenticate the decision, caller and both state readbacks.
    verified = verifier(payload, approval)
    require(verified["decision"] == "21b" and verified["issued"] <= now < verified["expiry"])
    require(verified["edge"] == request["edge"] and verified["stage_association"] == request["stage_association"])
    require(verified["bundle_version"] == request["bundle_version"] and verified["target"] == request["target"])
    require(request["bundle_key"] == "origin-admission/" + digest(bundle) + ".zip")
    require(request["bundle_sha256_base64"] == base64.b64encode(hashlib.sha256(bundle).digest()).decode())
    require(digest(config_bytes) == request["config_sha256"])
    import io
    import zipfile
    with zipfile.ZipFile(io.BytesIO(bundle)) as archive:
        require(archive.namelist().count("auth-config.json") == 1 and archive.read("auth-config.json") == config_bytes)
    for key in ("target", "api", "generation", "issuer", "client_id", "identifier", "key_fingerprints"):
        require(cfg[key] == request[key])
    require("aud" in cfg and (cfg["aud"] is None or
                                (type(cfg["aud"]) is str and re.fullmatch(r"[!-~]+", cfg["aud"]))))
    scope = request["edge"]["scope"]
    require(scope["environment"] == "prod" and cfg["stage"] == "prod")
    require(cfg["account"] == scope["account_id"] and cfg["region"] == scope["region"])
    require(request["table_arn"] == f"arn:aws:dynamodb:{cfg['region']}:{cfg['account']}:table/{cfg['table']}")
    require(cfg["table"] == scope["project"] + "-prod-ddb-origin-state")
    require(cfg["issuer"].startswith("https://cognito-idp." + cfg["region"] + ".amazonaws.com/"))
    require(now < cfg["jwks_until"] <= verified["expiry"] and cfg["jwks"]["keys"])
    require(set(cfg["keys"]) == set(cfg["key_fingerprints"]) == {"A", "B"})
    require(len(set(cfg["key_fingerprints"].values())) == 2 and len({k["arn"] for k in cfg["keys"].values()}) == 2)
    for lane, key in cfg["keys"].items():
        require(key["arn"] == verified["key_arns"][lane])
        require(digest(base64.b64decode(key["der"], validate=True)) == cfg["key_fingerprints"][lane])
    require(cfg["cas"] and all(digest(base64.b64decode(v, validate=True)) == k for k, v in cfg["cas"].items()))
    require(verified["duplicate_headers_rejected"] is True and verified["downstream_context_enforced"] is True)
    require(verified["no_test_invoke"] is True and verified["exact_routes"] is True)
    require(verified["edge"]["module"] == 'module.waf_protection["api"]')
    require(verified["edge"]["arn"] == verified["waf_ref"] == verified["regional_acl"])
    require(verified["edge"]["blocked"] is True or verified["reopen_authorized"] is True)
    if request["create_domain"]:
        stage = verified["stage_association"]
        require(stage["arn"] == verified["edge"]["arn"] and stage["generation"] == verified["edge"]["generation"])
        require(stage["blocking_proven"] is True and stage["stage_arn"] == verified["stage_arn"])
    return digest(payload)


def validate_change(before, after, actor):
    """Normalized, independently read control projections on both sides of the proposed plan."""
    require(actor in ("api", "edge"))
    require(before["stage"] == after["stage"] and before["acl"] == after["acl"])
    emergency = {"priority": 0, "action": "block", "field": "uri_path",
                 "op": "GE", "size": 0, "transformation": "NONE"}
    for record in (before, after):
        require(type(record["generation"]) is int and record["generation"] > 0)
        require(type(record["blocked"]) is bool and isinstance(record["rules"], list))
        require(record["association"] == record["acl"] and record["association_writer"] == "api")
        require(record["rules_writer"] == "edge")
        if record["blocked"]:
            require(bool(record["rules"]) and record["rules"][0] == emergency)
    require(after["generation"] >= before["generation"])
    if actor == "api":
        require(before == after)
    if before["blocked"]:
        require(after["blocked"] and before["rules"] == after["rules"])
    if before["rules"] != after["rules"] or before["blocked"] != after["blocked"]:
        require(actor == "edge" and after["generation"] > before["generation"])
    return True
