"""Offline CloudTrail source intent and gated, single-writer Source API client."""
import argparse
import hashlib
import base64
import json
import os
from pathlib import Path
import re
import ssl
import sys
import time
import urllib.error
import urllib.request

ACTIVATION_ALLOWED = False
EXAMPLE = Path(__file__).with_name("cloudtrail-source-config.example.json")
DEPLOYMENTS = ("au", "ca", "ch", "de", "esc", "eu", "fed", "jp", "kr", "us1", "us2")
ORIGINS = {
    "ca": "https://api.ca.sumologic.com",
    "us1": "https://api.sumologic.com",
    "us2": "https://api.us2.sumologic.com",
    "eu": "https://api.eu.sumologic.com",
}
FIELDS = {
    "schema", "project", "environment", "deployment", "collector_id", "name",
    "category", "bucket_name", "path_expression", "role_arn", "scan_interval_ms",
    "owned_source_id",
}
PATTERNS = {
    "bucket_name": r"[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]",
    "path_expression": r"([A-Za-z0-9!_.'()-]+/)+\*",
    "role_arn": r"arn:aws:iam::[0-9]{12}:role/[A-Za-z0-9+=,.@_/-]{1,512}",
}
MAX_RESPONSE = 2 * 1024 * 1024


class Refused(Exception):
    """Only fixed, non-sensitive diagnostics may cross the CLI boundary."""


def require(ok, reason="INVALID_CONFIG"):
    if not ok:
        raise Refused(reason)


def gate():
    require(ACTIVATION_ALLOWED, "ACTIVATION_BLOCKED")


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs))
    return obj


def invalid_constant(_):
    raise Refused("INVALID_JSON")


def decode(raw):
    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                          parse_constant=invalid_constant)
    except Exception:
        raise Refused("INVALID_JSON") from None


def identifier(value):
    require(type(value) in (str, int) and re.fullmatch(r"[1-9][0-9]*", str(value)),
            "INVALID_ID")
    return str(value)


def validate_config(data, complete=False):
    require(isinstance(data, dict) and set(data) == FIELDS)
    cfg = data.copy()
    require(cfg["schema"] == "sumologic-cloudtrail-source/v1")
    project, env = cfg["project"], cfg["environment"]
    require(isinstance(project, str) and re.fullmatch(r"[a-z][a-z0-9-]{0,14}[a-z0-9]", project))
    require(env in ("dev", "stg", "prod") and cfg["deployment"] in DEPLOYMENTS)
    require(cfg["name"] == f"{project}-{env}-cloudtrail")
    require(cfg["category"] == f"{project}/{env}/aws/cloudtrail")
    require(type(cfg["scan_interval_ms"]) is int and cfg["scan_interval_ms"] >= 60000)
    for key in ("collector_id", "owned_source_id"):
        if cfg[key] is not None:
            cfg[key] = identifier(cfg[key])
    for key, pattern in PATTERNS.items():
        value = cfg[key]
        if value is not None:
            require(isinstance(value, str) and re.fullmatch(pattern, value))
    if complete:
        require(not missing_inputs(cfg), "EXTERNAL_INPUT_REQUIRED")
        require(cfg["deployment"] in ORIGINS, "UNSUPPORTED_DEPLOYMENT")
    return cfg


def missing_inputs(cfg):
    return [k for k in ("collector_id", *PATTERNS) if cfg[k] is None]


def load_config(path):
    with path.open("rb") as stream:
        raw = stream.read(65537)
    require(len(raw) <= 65536)
    return validate_config(decode(raw))


def build_desired(config):
    cfg = validate_config(config, complete=True)
    return {"api.version": "v1", "source": {
        "name": cfg["name"],
        "category": cfg["category"],
        "description": f"CloudTrail of {cfg['project']}-{cfg['environment']} (role-based access)",
        "sourceType": "Polling",
        "contentType": "AwsCloudTrailBucket",
        "scanInterval": cfg["scan_interval_ms"],
        "paused": True,
        "fields": {"_siemForward": "true", "_parser": "/Parsers/System/AWS/CloudTrail"},
        "thirdPartyRef": {"resources": [{
            "serviceType": "AwsCloudTrailBucket",
            "path": {"type": "S3BucketPathExpression", "bucketName": cfg["bucket_name"],
                     "pathExpression": cfg["path_expression"]},
            "authentication": {"type": "AWSRoleBasedAuthentication", "roleARN": cfg["role_arn"]},
        }]},
    }}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _operator(host):
    module = sys.modules.get("handoff")
    path = Path(__file__).resolve().parents[2] / "scripts/local-workflow/handoff.py"
    require(module is not None and path.resolve(strict=True) == path and Path(module.__file__) == path
            and type(host) is module.TrustedVendorOperationHost)
    return host


class Client:
    def __init__(self, config, *, host=None):
        gate()
        self.config = validate_config(config, complete=True)
        self.origin = ORIGINS[self.config["deployment"]]
        self.base = "/api/v1/collectors/" + self.config["collector_id"]
        self.host = _operator(host)
        access_id, key = self.host.credentials(self, "sumo", self.origin, self.config["collector_id"])
        require(access_id and key and ":" not in access_id and all(
            v.isprintable() and v.strip() == v for v in (access_id, key)), "AUTH_REQUIRED")
        self.auth = "Basic " + base64.b64encode(f"{access_id}:{key}".encode()).decode("ascii")
        self.opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}), NoRedirect(),
            urllib.request.HTTPSHandler(context=ssl.create_default_context()))
        self.next_request = 0.0
        self.post_attempted = False

    def request(self, operation):
        gate()
        paths = {"collector": "", "list": "/sources", "create": "/sources"}
        owned = self.config["owned_source_id"]
        if owned:
            paths["detail"] = "/sources/" + identifier(owned)
        require(operation in paths, "INVALID_OPERATION")
        body = None
        if operation == "create":
            require(not owned and not self.post_attempted, "CREATE_REFUSED")
            self.post_attempted = True
            body = json.dumps(build_desired(self.config)).encode()
        try:
            request = urllib.request.Request(self.origin + self.base + paths[operation], data=body)
            request.add_unredirected_header("Authorization", self.auth)
            request.add_header("Accept", "application/json")
            if body is not None:
                request.add_header("Content-Type", "application/json")
            delay = self.next_request - time.monotonic()
            if delay > 0:
                time.sleep(delay)
            if operation == "create":
                self.host.before_send(self,self.origin,"POST","sources",{
                    "path":self.base + paths[operation],"body_sha256":hashlib.sha256(body).hexdigest()})
            else:
                self.host.before_read(self, self.origin, self.config["collector_id"])
            with self.opener.open(request, timeout=30) as response:
                require(response.status in ((200, 201) if body else (200,)), "UNEXPECTED_STATUS")
                require(not any(response.headers.get(k) for k in (
                    "Link", "Content-Range", "X-Next-Page", "X-Next-Token", "X-Sumo-Next-Token"
                )), "PAGINATION_UNSUPPORTED")
                raw = response.read(MAX_RESPONSE + 1)
                require(len(raw) <= MAX_RESPONSE, "RESPONSE_TOO_LARGE")
                doc = decode(raw)
                require(isinstance(doc, dict), "INVALID_RESPONSE")
                if operation == "list":
                    require(set(doc) <= {"api.version", "sources"}, "INCOMPLETE_LIST")
                    require(isinstance(doc.get("sources"), list), "INVALID_LIST")
                    for header in ("X-Total-Count", "X-Sumo-Total-Count"):
                        total = response.headers.get(header)
                        require(total is None or total == str(len(doc["sources"])), "INCOMPLETE_LIST")
                return doc
        except urllib.error.HTTPError as exc:
            raise Refused(f"{operation} HTTP_{exc.code // 100}xx") from None
        except Exception:
            raise Refused(f"{operation} REQUEST_FAILED") from None
        finally:
            self.next_request = time.monotonic() + 1


def identical(actual, expected):
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(
            identical(actual[k], v) for k, v in expected.items())
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(
            identical(a, b) for a, b in zip(actual, expected))
    return actual == expected


def reconcile(client, config):
    gate()
    cfg = validate_config(config, complete=True)
    require(identical(client.config, cfg), "SCOPE_MISMATCH")
    desired = build_desired(cfg)["source"]
    collector = client.request("collector").get("collector")
    require(isinstance(collector, dict) and identifier(collector.get("id")) == cfg["collector_id"]
            and collector.get("name") == f"{cfg['project']}-{cfg['environment']}-collector"
            and collector.get("collectorType") == "Hosted", "COLLECTOR_MISMATCH")

    listing = client.request("list")
    require(set(listing) <= {"api.version", "sources"} and isinstance(listing.get("sources"), list),
            "INCOMPLETE_LIST")
    by_id = {}
    matches = []
    for item in listing["sources"]:
        require(isinstance(item, dict) and isinstance(item.get("name"), str)
                and item["name"].strip(), "INVALID_LIST")
        number = identifier(item.get("id"))
        require(number not in by_id, "DUPLICATE_ID")
        by_id[number] = item["name"]
        if item["name"] == cfg["name"]:
            matches.append(number)

    owned = cfg["owned_source_id"]
    if owned is None:
        require(not matches, "OWNERSHIP_CONFLICT")
        try:
            client.host.verify_inventory(client,(collector,by_id),desired)
            created = client.request("create").get("source")
            require(isinstance(created, dict) and created.get("name") == cfg["name"]
                    and created.get("sourceType") == "Polling" and created.get("paused") is True)
            number = identifier(created.get("id"))
            require(number not in by_id)
        except Exception:
            raise Refused("UNKNOWN_CREATE_RESULT") from None
        return {"status": client.host.after_readback(client,number), "source_id": number}

    require(matches == [owned], "OWNERSHIP_CONFLICT")
    source = client.request("detail").get("source")
    require(isinstance(source, dict) and identifier(source.get("id")) == owned, "OWNERSHIP_CONFLICT")
    # Ignore only server-owned metadata. Never copy the computed endpoint.
    managed = {k: v for k, v in source.items() if k not in {"id", "url", "alive", "lastUpdated"}}
    require(identical(managed, desired), "DRIFT_REFUSED")
    return {"status": "NO_CHANGE", "source_id": owned}


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "INVALID_ARGUMENTS\n")


def main(argv=None):
    parser = Parser(allow_abbrev=False)
    parser.add_argument("mode", nargs="?", choices=("plan", "apply"), default="plan")
    parser.add_argument("--config", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.mode == "apply":
            gate()
            require(args.config is not None, "EXTERNAL_INPUT_REQUIRED")
            cfg = validate_config(load_config(args.config), complete=True)
            result = reconcile(Client(cfg), cfg)
        else:
            cfg = load_config(args.config or EXAMPLE)
            missing = missing_inputs(cfg)
            status = "EXTERNAL_INPUT_REQUIRED" if missing else "OFFLINE_PREVIEW"
            if cfg["deployment"] not in ORIGINS:
                status = "UNSUPPORTED_DEPLOYMENT"
            result = {"status": status, "offline": True, "missing": missing, "paused": True,
                      "intent": "RECONCILE" if cfg["owned_source_id"] else "CREATE",
                      "deployment": cfg["deployment"], "scan_interval_ms": cfg["scan_interval_ms"]}
        print(json.dumps(result))
        return 0
    except Refused as error:
        print(str(error), file=sys.stderr)
    except Exception:
        print("SOURCE_OPERATION_FAILED", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
