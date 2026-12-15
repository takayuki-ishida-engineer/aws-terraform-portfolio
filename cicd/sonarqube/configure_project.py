#!/usr/bin/env python3
"""Plan SonarQube project and quality gate changes offline. Activation is blocked."""
import argparse
import hashlib
import json
import re
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
from decimal import Decimal, InvalidOperation
from pathlib import Path

ACTIVATION_ALLOWED = False
MAX_RESPONSE_BYTES = 2 * 1024 * 1024
CONFIG = Path(__file__).resolve().with_name("project-config.json")
TOKEN_RE = re.compile(r"^[a-z][a-z0-9-]{0,14}[a-z0-9]$")


class ConfigError(Exception):
    pass




def require(valid):
    if not valid:
        raise ConfigError("Invalid or inconsistent SonarQube configuration or metadata")


def fields(obj, required, optional=()):
    require(isinstance(obj, dict) and set(required) <= obj.keys() <= set(required).union(optional))


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result)
        result[key] = value
    return result


def reject_constant(_):
    raise ConfigError("Invalid JSON number")


def decode(data):
    try:
        obj = json.loads(data, object_pairs_hook=unique_object, parse_constant=reject_constant)
    except (ValueError, RecursionError):
        raise ConfigError("Invalid SonarQube JSON") from None
    require(isinstance(obj, dict))
    return obj


def threshold(value):
    require(isinstance(value, str) and re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", value))
    try:
        number = Decimal(value)
    except InvalidOperation:
        raise ConfigError("Invalid threshold") from None
    require(number.is_finite() and number >= 0)
    return number


def conditions_by_metric(records, existing=False):
    require(isinstance(records, list))
    result = {}
    ids = set()
    for item in records:
        fields(item, ["metric", "op", "error"] + (["id"] if existing else []))
        metric = item["metric"]
        require(nonempty(metric) and re.fullmatch(r"[a-z_]+", metric) and metric not in result)
        require(item["op"] in ("GT", "LT"))
        threshold(item["error"])
        if existing:
            require(nonempty(item["id"]) and item["id"] not in ids)
            ids.add(item["id"])
        result[metric] = item
    return result


def load(path=CONFIG):
    cfg = decode(Path(path).read_bytes())
    fields(cfg, ["schema", "project", "applications", "new_code_period", "quality_gate"], ["comment"])
    require(cfg["schema"] == "sonarqube-project-config/v1")
    project = cfg["project"]
    fields(project, ["key_template", "name_template", "visibility", "main_branch"])
    require(project["visibility"] == "private" and project["main_branch"] == "main")
    fields(cfg["new_code_period"], ["type"], ["reason"])
    require(cfg["new_code_period"]["type"] == "PREVIOUS_VERSION")
    gate = cfg["quality_gate"]
    fields(gate, ["name_template", "conditions"], ["reason"])
    require(conditions_by_metric(gate["conditions"]))
    apps = cfg["applications"]
    require(isinstance(apps, list) and apps)
    require(all(valid_key(a) for a in apps) and len(set(apps)) == len(apps))
    return cfg


def valid_key(value):
    return nonempty(value) and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", value)


def render(template, project, application=None):
    require(nonempty(template))
    value = template.replace("{project}", project)
    if application is not None:
        value = value.replace("{application}", application)
    require(nonempty(value) and "{" not in value and "}" not in value)
    return value


def desired(cfg, project):
    if not isinstance(project, str) or not TOKEN_RE.fullmatch(project):
        raise ConfigError("project token")
    gate = render(cfg["quality_gate"]["name_template"], project)
    projects = [
        {
            "key": render(cfg["project"]["key_template"], project, app),
            "name": render(cfg["project"]["name_template"], project, app),
        }
        for app in cfg["applications"]
    ]
    require(all(valid_key(p["key"]) for p in projects))
    require(len({p["key"] for p in projects}) == len(projects))
    return {"gate": gate, "conditions": cfg["quality_gate"]["conditions"], "projects": projects,
            "visibility": cfg["project"]["visibility"], "new_code": cfg["new_code_period"]["type"],
            "main_branch": cfg["project"]["main_branch"]}


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Never forward an authenticated API request to a redirect target."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _operator(host):
    module = sys.modules.get("handoff")
    path = Path(__file__).resolve().parents[2] / "scripts/local-workflow/handoff.py"
    require(module is not None and path.resolve(strict=True) == path and Path(module.__file__) == path
            and type(host) is module.TrustedVendorOperationHost)
    return host


class Client:
    def __init__(self, host, token=None, organization=None, *, operator=None):
        if not re.fullmatch(r"https://[a-z0-9.-]+(:[0-9]+)?/?", host):
            raise ConfigError("SONAR_HOST_URL must be an https origin")
        self.host = host.rstrip("/")
        require(ACTIVATION_ALLOWED and token is None)
        self.operator = _operator(operator)
        self.token = self.operator.credentials(self, "sonar", self.host, organization)
        self.organization = organization
        self.ctx = ssl.create_default_context()  # certificate and hostname verification on
        self.opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}),
            _NoRedirect(), urllib.request.HTTPSHandler(context=self.ctx)
        )

    def call(self, method, path, params):
        params = dict(params)
        if self.organization:
            params["organization"] = self.organization
        data = urllib.parse.urlencode(params)
        url = self.host + "/" + path + ("?" + data if method == "GET" else "")
        req = urllib.request.Request(url, data=None if method == "GET" else data.encode(), method=method)
        req.add_unredirected_header("Authorization", "Bearer " + self.token)
        req.add_header("Accept", "application/json")
        if method == "POST":
            req.add_header("Content-Type", "application/x-www-form-urlencoded")
        try:
            if method != "GET":
                require(ACTIVATION_ALLOWED and method == "POST")
                self.operator.before_send(self,self.host,method,path,dict(params=params,body_sha256=hashlib.sha256(data.encode()).hexdigest()))
            else:
                self.operator.before_read(self, self.host, self.organization)
            with self.opener.open(req, timeout=30) as resp:
                body = resp.read(MAX_RESPONSE_BYTES + 1)
                if len(body) > MAX_RESPONSE_BYTES:
                    raise ConfigError("SonarQube response too large")
        except urllib.error.HTTPError as exc:
            if 300 <= exc.code < 400:
                raise ConfigError("SonarQube API redirect refused") from None
            raise
        return decode(body) if body else {}


def validate_state(want, state):
    fields(state, ["schema", "projects", "gate"])
    require(state["schema"] == "sonarqube-state/v1")
    projects, gate = state["projects"], state["gate"]
    names = {p["key"]: p["name"] for p in want["projects"]}
    require(isinstance(projects, dict) and projects.keys() <= names.keys())
    for key, p in projects.items():
        fields(p, ["name", "visibility", "gate_name", "gate_default",
                   "new_code_type", "new_code_inherited"])
        require(p["name"] == names[key] and p["visibility"] == "private")
        require(nonempty(p["gate_name"]) and nonempty(p["new_code_type"]))
        require(type(p["gate_default"]) is bool and type(p["new_code_inherited"]) is bool)
        require(gate is not None or p["gate_name"] != want["gate"])
    if gate is None:
        return {}
    fields(gate, ["name", "is_built_in", "is_default", "conditions"])
    require(gate["name"] == want["gate"])
    require(gate["is_built_in"] is False and gate["is_default"] is False)
    existing = conditions_by_metric(gate["conditions"], existing=True)
    require(existing.keys() <= {c["metric"] for c in want["conditions"]})
    return existing


def validate_ownership(want, state, ownership):
    fields(ownership, ["schema", "project_keys", "gate_name", "gate_exclusive_reviewed"])
    require(ownership["schema"] == "sonarqube-ownership/v1")
    keys = ownership["project_keys"]
    require(isinstance(keys, list) and all(valid_key(k) for k in keys))
    require(len(keys) == len(set(keys)))
    require(state["projects"].keys() <= set(keys) <= {p["key"] for p in want["projects"]})
    require(ownership["gate_name"] in (None, want["gate"]))
    require(type(ownership["gate_exclusive_reviewed"]) is bool)
    if state["gate"] is not None:
        require(ownership["gate_name"] == want["gate"] and ownership["gate_exclusive_reviewed"])


def plan_calls(want, state=None, ownership=None):
    """Return ordered proposals. Without metadata assume hypothetical creation of all objects."""
    if state is None:
        require(ownership is None)
        projects, gate, conditions = {}, None, {}
    else:
        conditions = validate_state(want, state)
        validate_ownership(want, state, ownership)
        projects, gate = state["projects"], state["gate"]

    calls = []
    for p in want["projects"]:
        if p["key"] not in projects:
            calls.append(("POST", "api/projects/create", {
                "project": p["key"], "name": p["name"],
                "visibility": want["visibility"], "mainBranch": want["main_branch"],
            }))
    if gate is None:
        calls.append(("POST", "api/qualitygates/create", {"name": want["gate"]}))
    for c in want["conditions"]:
        have = conditions.get(c["metric"])
        params = {"metric": c["metric"], "op": c["op"], "error": c["error"]}
        if have is None:
            calls.append(("POST", "api/qualitygates/create_condition", {"gateName": want["gate"], **params}))
        elif have["op"] != c["op"] or threshold(have["error"]) != threshold(c["error"]):
            calls.append(("POST", "api/qualitygates/update_condition", {"id": have["id"], **params}))
    for p in want["projects"]:
        have = projects.get(p["key"])
        if have is None or have["gate_name"] != want["gate"] or have["gate_default"]:
            calls.append(("POST", "api/qualitygates/select", {"projectKey": p["key"], "gateName": want["gate"]}))
    for p in want["projects"]:
        have = projects.get(p["key"])
        if have is None or have["new_code_type"] != want["new_code"] or have["new_code_inherited"]:
            calls.append(("POST", "api/new_code_periods/set", {"project": p["key"], "type": want["new_code"]}))
    return calls


def _selected_assignments(client, gate, page):
    require(type(page) is int and page >= 1 and nonempty(gate))
    return client.call("GET", "api/qualitygates/search", {
        "gateName": gate, "selected": "selected", "page": page, "pageSize": 100,
    })


def _compare_assignments(pages, independent_keys, ownership, projects):
    """Compare independently decoded Server pages without inferring global visibility."""
    keys = set()
    total = None
    for expected, (number, size, found, rows) in enumerate(pages, 1):
        require(type(number) is int and number == expected and size == 100
                and type(found) is int and 0 <= found <= len(ownership["project_keys"])
                and (total is None or total == found) and (number == 1 or len(keys) < found))
        total = found
        require(type(rows) is list and len(rows) == min(100, total - len(keys)))
        for row in rows:
            key = row["key"]
            require(row["selected"] is True and valid_key(key) and key not in keys)
            keys.add(key)
    require(len(keys) == total == len(independent_keys)
            and keys == set(independent_keys) and keys <= set(ownership["project_keys"]))
    require(keys == {key for key, project in projects.items()
                     if project["gate_name"] == ownership["gate_name"] and project["gate_default"] is False})


def read_state(client, want):
    """Candidate only. Search completeness depends on confirmed administrator visibility."""
    keys = [p["key"] for p in want["projects"]]
    found = client.call("GET", "api/projects/search", {"projects": ",".join(keys), "ps": 100})
    components = found.get("components")
    paging = found.get("paging")
    require(isinstance(components, list) and isinstance(paging, dict))
    require(type(paging.get("total")) is int and paging["total"] == len(components))
    projects = {}
    for component in components:
        require(isinstance(component, dict))
        key = component.get("key")
        require(key in keys and key not in projects)
        assignment = client.call("GET", "api/qualitygates/get_by_project", {"project": key}).get("qualityGate")
        require(isinstance(assignment, dict) and type(assignment.get("default")) is bool)
        require(assignment["default"] is False or assignment.get("name") != want["gate"])
        period = client.call("GET", "api/new_code_periods/show", {"project": key})
        require(period.get("projectKey") == key)
        projects[key] = {
            "name": component.get("name"), "visibility": component.get("visibility"),
            "gate_name": assignment.get("name"), "gate_default": assignment.get("default"),
            "new_code_type": period.get("type"), "new_code_inherited": period.get("inherited"),
        }
    try:
        shown = client.call("GET", "api/qualitygates/show", {"name": want["gate"]})
    except urllib.error.HTTPError as exc:
        if exc.code != 404:
            raise
        raise ConfigError("Quality gate absence requires independent visibility") from None
    else:
        require(shown.get("isBuiltIn") is False and shown.get("isDefault") is False)
        records = shown.get("conditions")
        require(isinstance(records, list) and all(isinstance(c, dict) for c in records))
        gate = {
            "name": shown.get("name"), "is_built_in": shown.get("isBuiltIn"),
            "is_default": shown.get("isDefault"),
            "conditions": [{k: c.get(k) for k in ("id", "metric", "op", "error")} for c in records],
        }
    state = {"schema": "sonarqube-state/v1", "projects": projects, "gate": gate}
    validate_state(want, state)
    return state


def reconcile(client, want, ownership):
    require(ACTIVATION_ALLOWED and type(client) is Client)
    state = read_state(client,want)
    calls = plan_calls(want,state,ownership)
    if not calls:
        return "NO_CHANGE"
    client.operator.verify_inventory(client,state,want)
    method,path,params = calls[0]
    client.call(method,path,params)
    return client.operator.after_readback(client,read_state(client,want))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("command", nargs="?", default="plan", choices=["plan", "apply"])
    ap.add_argument("--project", required=True)
    ap.add_argument("--organization", help="Reserved organization key (Cloud compatibility unverified)")
    ap.add_argument("--config", default=str(CONFIG))
    ap.add_argument("--state", help="Offline normalized state JSON")
    ap.add_argument("--ownership", help="Offline ownership metadata JSON")
    args = ap.parse_args(argv)
    if args.command == "apply" and not ACTIVATION_ALLOWED:
        raise ConfigError("SonarQube activation is blocked pending separate authorization and API compatibility review")
    if args.command == "apply":
        # B11 must establish live ownership, exclusive assignments and writer locking.
        # Offline metadata must never supply that authority.
        raise ConfigError("Live SonarQube ownership and writer contract unavailable")
    if (args.state is None) != (args.ownership is None):
        raise ConfigError("Offline state and ownership must be supplied together")
    want = desired(load(args.config), args.project)
    if args.state is None:
        calls = plan_calls(want)
    else:
        state = decode(Path(args.state).read_bytes())
        ownership = decode(Path(args.ownership).read_bytes())
        calls = plan_calls(want, state, ownership)
    for method, path, params in calls:
        print(method, path, json.dumps(params, sort_keys=True))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except ConfigError as exc:
        print("refused:", exc, file=sys.stderr)
        sys.exit(2)
    except (urllib.error.HTTPError, urllib.error.URLError, OSError, ValueError, KeyError, TypeError):
        print("refused: SonarQube input or API failure", file=sys.stderr)
        sys.exit(2)
