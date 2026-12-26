"""Offline AppDynamics preview and activation-blocked Controller reconciliation."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import ssl
import sys
import threading
import time
import urllib.parse
import urllib.request

ACTIVATION_ALLOWED = False
DEFAULT_CONFIG = Path(__file__).with_name("controller-config.json")
RULES = {"error-ratio": ("percent", 5), "p95-latency": ("ms", 1000)}
OBJECTS = {**dict.fromkeys(RULES, "health-rules"), "policy": "policies"}
FIXED = {
    "schema": "appdynamics-controller-config/v1",
    "selection": "splunk_appdynamics",
    "evaluation_minutes": 10,
    "wait_after_violation_minutes": 5,
}
EXTERNAL = ("application_id", "application_name", "notification_action_name")


def require(condition):
    if not condition:
        raise ValueError("Invalid input, ownership conflict or unexpected Controller response")


def unique_object(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs))
    return result


def reject_constant(_):
    raise ValueError("Invalid JSON number")


def decode(raw):
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object,
                      parse_constant=reject_constant)


def load_config(path):
    config = decode(Path(path).read_bytes())
    validate_config(config)
    return config


def positive(value):
    return type(value) is int and value > 0


def text(value):
    return isinstance(value, str) and bool(value.strip()) and value.isprintable()


def exact(obj, keys):
    require(isinstance(obj, dict) and set(obj) == set(keys))


def validate_config(config, require_external=False):
    exact(config, {*FIXED, *EXTERNAL, "project", "environment", "rules", "owned_ids"})
    for key, expected in FIXED.items():
        require(type(config[key]) is type(expected) and config[key] == expected)
    project = config["project"]
    require(text(project) and re.fullmatch(r"[a-z][a-z0-9-]{0,14}[a-z0-9]", project))
    require(config["environment"] in ("dev", "stg", "prod"))
    exact(config["rules"], RULES)
    exact(config["owned_ids"], OBJECTS)
    ids = config["owned_ids"]
    for value in ids.values():
        require(value is None or positive(value))
    require(ids["error-ratio"] is None or ids["error-ratio"] != ids["p95-latency"])
    missing = []
    if project in {"project", "dummy", "placeholder", "example"}:
        missing.append("project")

    def external(name, value):
        if value is None:
            missing.append(name)
        elif name == "application_id":
            require(positive(value))
        else:
            require(text(value) and value == value.strip())
            if (re.search(r"[<>]|\$\{|EXTERNAL[ _-]INPUT|PLACEHOLDER", value, re.I)
                    or value.lower() in {"dummy", "example", "tbd", "todo", "unset", "changeme"}):
                missing.append(name)

    for key in EXTERNAL:
        external(key, config[key])
    for key, (unit, threshold) in RULES.items():
        rule = config["rules"][key]
        exact(rule, ("unit", "critical_threshold", "metric_path"))
        require(rule["unit"] == unit and type(rule["critical_threshold"]) is int
                and rule["critical_threshold"] == threshold)
        external(f"rules.{key}.metric_path", rule["metric_path"])
    if require_external:
        require(not missing)
    return missing


def health_rule(project, environment, key, rule):
    return {
        "name": f"{project}-{environment}-{key}",
        "enabled": False,
        "useDataFromLastNMinutes": 10,
        "waitTimeAfterViolation": 5,
        "scheduleName": "Always",
        "affects": {
            "affectedEntityType": "BUSINESS_TRANSACTION_PERFORMANCE",
            "affectedBusinessTransactions": {"businessTransactionScope": "ALL_BUSINESS_TRANSACTIONS"},
        },
        "evalCriterias": {
            "criticalCriteria": {
                "conditionAggregationType": "ALL",
                "conditions": [{
                    "name": key,
                    "shortName": "A",
                    "evaluateToTrueOnNoData": False,
                    "evalDetail": {
                        "evalDetailType": "SINGLE_METRIC",
                        "metricAggregateFunction": "VALUE",
                        "metricPath": rule["metric_path"],
                        "metricEvalDetail": {
                            "metricEvalDetailType": "SPECIFIC_TYPE",
                            "compareCondition": "GREATER_THAN_SPECIFIC_VALUE",
                            "compareValue": rule["critical_threshold"],
                        },
                    },
                    "triggerEnabled": False,
                    "minimumTriggers": 0,
                }],
                "evalMatchingCriteria": {"matchType": "ANY_NODE"},
            },
            "warningCriteria": None,
        },
    }


def policy(project, environment, notification_action_name):
    return {
        "name": f"{project}-{environment}-apm-notify",
        "enabled": False,
        "executeActionsInBatch": True,
        "actions": [{"actionName": notification_action_name, "actionType": "EMAIL"}],
        "events": {
            "healthRuleEvents": {
                "healthRuleEventTypes": ["HEALTH_RULE_OPEN_CRITICAL", "HEALTH_RULE_UPGRADED"],
                "healthRuleScope": {
                    "healthRuleScopeType": "SPECIFIC_HEALTH_RULES",
                    "healthRules": [f"{project}-{environment}-error-ratio", f"{project}-{environment}-p95-latency"],
                },
            },
        },
        "selectedEntities": {"selectedEntityType": "ANY_ENTITY"},
    }


def build_desired(config):
    validate_config(config)
    scope = config["project"], config["environment"]
    desired = {key: health_rule(*scope, key, config["rules"][key]) for key in RULES}
    desired["policy"] = policy(*scope, config["notification_action_name"])
    return desired


def activation_gate():
    if not ACTIVATION_ALLOWED:
        raise PermissionError("Controller activation is blocked")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def origin(value):
    require(text(value) and value.isascii() and re.fullmatch(
        r"https://[A-Za-z0-9.-]+(?::[0-9]+)?/?", value))
    parsed = urllib.parse.urlsplit(value)
    require(parsed.scheme == "https" and parsed.path in ("", "/") and
            not (parsed.username or parsed.password or parsed.query or parsed.fragment))
    require(parsed.port is None or 1 <= parsed.port <= 65535)
    require(parsed.hostname and len(parsed.hostname) <= 253 and all(
        re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", part)
        for part in parsed.hostname.split(".")))
    return value.rstrip("/")


_RATE_LOCK = threading.Lock()
_NEXT_CALL = 0.0
LIMIT = 2 * 1024 * 1024
OAUTH = "/controller/api/oauth/access_token"
APPLICATIONS = "/controller/rest/applications?output=JSON"
RESOURCE = re.compile(r"/controller/alerting/rest/v1/applications/[1-9][0-9]*/"
                      r"(health-rules|policies)(/[1-9][0-9]*)?")


def _operator(host):
    module = sys.modules.get("handoff")
    path = Path(__file__).resolve().parents[2] / "scripts/local-workflow/handoff.py"
    require(module is not None and path.resolve(strict=True) == path and Path(module.__file__) == path
            and type(host) is module.TrustedVendorOperationHost)
    return host


class Client:
    def __init__(self, config, *, host=None):
        activation_gate()
        validate_config(config, require_external=True)
        self.app_id = config["application_id"]
        self.origin = origin(os.environ["APPD_CONTROLLER_URL"])
        self.host = _operator(host)
        client, account, secret = self.host.credentials(self, "appd", self.origin, self.app_id)
        for part in (client, account):
            require(text(part) and not re.search(r"[\s@]", part))
        require(text(secret))
        self.form = urllib.parse.urlencode({
            "grant_type": "client_credentials", "client_id": client + "@" + account,
            "client_secret": secret,
        }).encode("ascii")
        self.opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}), NoRedirect(),
            urllib.request.HTTPSHandler(context=ssl.create_default_context()))
        self.token = None
        self.refresh_at = 0.0

    def _send(self, method, path, body=None):
        activation_gate()
        match = RESOURCE.fullmatch(path)
        if path == APPLICATIONS:
            require(method == "GET")
        else:
            require(match and path.startswith(f"/controller/alerting/rest/v1/applications/{self.app_id}/"))
            require(method in ("GET", "PUT" if match[2] else "POST"))
        headers = {"Accept": "application/json"}
        if body is not None:
            headers["Content-Type"] = "application/json"
        expected = 201 if method == "POST" else 200
        with _RATE_LOCK:
            delay = _NEXT_CALL - time.monotonic()
            if delay > 0:
                time.sleep(delay)
            if not self.token or time.monotonic() >= self.refresh_at:
                self.token = None
                started = time.monotonic()
                doc = self._exchange("POST", OAUTH, self.form, {
                    "Accept": "application/json", "Content-Type": "application/x-www-form-urlencoded"
                }, 200)
                require(isinstance(doc, dict))
                token, ttl = doc.get("access_token"), doc.get("expires_in")
                require(text(token) and token.isascii() and not re.search(r"\s", token))
                require(type(ttl) in (int, float) and math.isfinite(ttl) and ttl > 0)
                self.refresh_at = started + ttl - min(30, ttl / 2)
                self.token = token
                time.sleep(1)
            require(time.monotonic() < self.refresh_at)
            headers["Authorization"] = "Bearer " + self.token
            return self._exchange(method, path, body, headers, expected)

    def _exchange(self, method, path, body, headers, expected):
        global _NEXT_CALL
        activation_gate()
        if path == OAUTH:
            require(method == "POST" and body is self.form)
        elif path == APPLICATIONS:
            require(method == "GET")
        else:
            match = RESOURCE.fullmatch(path)
            require(match and path.startswith(f"/controller/alerting/rest/v1/applications/{self.app_id}/"))
            require(method in ("GET", "PUT" if match[2] else "POST"))
        request = urllib.request.Request(self.origin + path, data=body, headers=headers, method=method)
        try:
            if path != OAUTH and method != "GET":
                kind = path.split("/")[-1] if not match[2] else path.split("/")[-2]
                self.host.before_send(self, self.origin, method, kind, {
                    "path":path, "body_sha256":hashlib.sha256(body).hexdigest()})
                require(time.monotonic() < self.refresh_at)
            else:
                self.host.before_read(self, self.origin, self.app_id)
            with self.opener.open(request, timeout=30) as response:
                require(response.status == expected)
                raw = response.read(LIMIT + 1)
                require(len(raw) <= LIMIT)
                return decode(raw)
        except Exception:
            self.token = None
            raise RuntimeError("Controller request failed") from None
        finally:
            _NEXT_CALL = time.monotonic() + 1

    def applications(self):
        return self._send("GET", APPLICATIONS)

    def resource(self, collection, object_id=None, desired=None):
        require(collection in ("health-rules", "policies"))
        path = f"/controller/alerting/rest/v1/applications/{self.app_id}/{collection}"
        if object_id is not None:
            require(positive(object_id))
            path += f"/{object_id}"
        if desired is None:
            return self._send("GET", path)
        require(desired["enabled"] is False)
        return self._send("POST" if object_id is None else "PUT", path,
                          json.dumps(desired, allow_nan=False).encode("utf-8"))


def inventory(items):
    require(isinstance(items, list))
    names, ids = {}, set()
    for item in items:
        require(isinstance(item, dict) and positive(item.get("id")) and text(item.get("name")))
        name, number = item["name"], item["id"]
        require(name not in names and number not in ids)
        names[name] = number
        ids.add(number)
    return names, ids


# Ignore only documented defaults at their exact locations.
CRITICAL = "evalCriterias.criticalCriteria"
DEFAULTS = {
    CRITICAL: {"conditionExpression": (None,)},
    CRITICAL + ".evalMatchingCriteria": {"value": (None,)},
    "events": {"otherEvents": ([],), "anomalyEvents": (None, []), "customEvents": ([],)},
}
OMITTABLE = {
    "evalCriterias.warningCriteria": None,
    CRITICAL + ".conditions[].triggerEnabled": False,
    CRITICAL + ".conditions[].minimumTriggers": 0,
}


def equivalent(actual, wanted, path=""):
    require(type(actual) is type(wanted))
    if isinstance(wanted, dict):
        for key in actual.keys() - wanted.keys():
            require(any(type(actual[key]) is type(v) and actual[key] == v for v in DEFAULTS.get(path, {}).get(key, ())))
        same = True
        for key, value in wanted.items():
            field = f"{path}.{key}" if path else key
            if key not in actual:
                require(field in OMITTABLE)
            if not equivalent(actual[key] if key in actual else OMITTABLE[field], value, field):
                same = False
        return same
    if isinstance(wanted, list):
        require(len(actual) == len(wanted))
        return all([equivalent(a, b, path + "[]") for a, b in zip(actual, wanted)])
    return actual == wanted


def identity(doc, name, number):
    require(isinstance(doc, dict) and positive(doc.get("id")))
    require(doc.get("name") == name and doc.get("enabled") is False)
    require(number is None or doc["id"] == number)
    return doc["id"]


def reconcile(client, config):
    activation_gate()
    validate_config(config, require_external=True)
    require(client.app_id == config["application_id"])
    apps, _ = inventory(client.applications())
    require(apps.get(config["application_name"]) == client.app_id)
    desired = build_desired(config)
    catalogs = {kind: inventory(client.resource(kind)) for kind in dict.fromkeys(OBJECTS.values())}
    pending = []
    for key, kind in OBJECTS.items():
        payload = desired[key]
        name = payload["name"]
        number = catalogs[kind][0].get(name)
        require(number == config["owned_ids"][key])
        operation = "CREATE"
        if number is not None:
            current = client.resource(kind, number)
            identity(current, name, number)
            fields = {k: v for k, v in current.items() if k != "id"}
            if kind == "policies":
                events = fields.get("events")
                require(type(events) is dict and events.get("anomalyEvents") in (None, []))
                if "anomalyEvents" in events:
                    fields["events"] = {k: v for k, v in events.items() if k != "anomalyEvents"}
                require("anomalyEvents" not in payload["events"])
                payload = dict(payload, events=dict(payload["events"]))
                for key in ("otherEvents", "customEvents"):
                    if key in events:
                        require(type(events[key]) is list and not events[key])
                        payload["events"][key] = []
            operation = "NOOP" if equivalent(fields, payload) else "UPDATE"
        pending.append((kind, payload, number, operation))

    # Emit each accepted identity immediately so a later failure cannot hide it.
    for kind, payload, number, operation in pending:
        if operation != "NOOP":
            client.host.verify_inventory(client, (apps,catalogs[kind][0],number),payload)
            result = client.resource(kind, number, payload)
            accepted = identity(result, payload["name"], number)
            if number is None:
                known_ids = catalogs[kind][1]
                require(accepted not in known_ids)
                known_ids.add(accepted)
            detail = client.resource(kind, accepted)
            identity(detail,payload["name"],accepted)
            require(equivalent({k:v for k,v in detail.items() if k != "id"},payload))
            return client.host.after_readback(client,detail)
        print(json.dumps({"kind": kind, "name": payload["name"], "id": number,
                          "operation": operation}), flush=True)


class SafeParser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "Invalid Controller arguments.\n")


def main(argv=None):
    parser = SafeParser(allow_abbrev=False)
    parser.add_argument("operation", nargs="?", choices=("plan", "apply"), default="plan")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    args = parser.parse_args(argv)
    try:
        if args.operation == "apply":
            activation_gate()
        config = load_config(args.config)
        if args.operation == "apply":
            validate_config(config, require_external=True)
            reconcile(Client(config), config)
        else:
            desired = build_desired(config)
            print(json.dumps({
                "scope": [config["environment"], "dedicated application", "all business transactions"],
                "required_fields": validate_config(config),
                "thresholds": {key: {"unit": unit, "critical_threshold": value}
                               for key, (unit, value) in RULES.items()},
                "preview": [{"kind": kind, "name": desired[key]["name"],
                             "operation": "CREATE candidate" if config["owned_ids"][key] is None
                             else "UPDATE or NOOP candidate"} for key, kind in OBJECTS.items()],
            }, indent=2))
        return 0
    except Exception:
        print("Activation blocked." if args.operation == "apply" and not ACTIVATION_ALLOWED
              else "Controller configuration stopped. Check inputs and ownership before retrying.",
              file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
