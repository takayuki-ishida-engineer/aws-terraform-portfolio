#!/usr/bin/env python3
"""Apply the SonarQube project and quality gate of project-config.json (pass 11).

SonarQube has no official or vendor-supported Terraform provider, so the desired state
is applied with the official Web API (documented endpoints, Bearer token):

  api/projects/search, api/projects/create
  api/qualitygates/show, api/qualitygates/create, api/qualitygates/create_condition,
  api/qualitygates/update_condition, api/qualitygates/select
  api/new_code_periods/set

Usage:
  configure_project.py plan  --project <token>                 (default; no network)
  configure_project.py apply --project <token> [--organization <org>]

apply needs SONAR_HOST_URL (https only, certificate verification on) and SONAR_TOKEN
(an administration token) in the environment. Both are operator inputs; the token is
never printed, written or passed on the command line. Use the canonical HTTPS origin because the client
refuses redirects. Existing objects are read first. Nothing is deleted.
"""
import argparse
import json
import os
import re
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

CONFIG = Path(__file__).resolve().with_name("project-config.json")
TOKEN_RE = re.compile(r"^[a-z][a-z0-9-]{0,14}[a-z0-9]$")


class ConfigError(Exception):
    pass


def load(path=CONFIG):
    cfg = json.loads(Path(path).read_text())
    if cfg.get("schema") != "sonarqube-project-config/v1":
        raise ConfigError("schema")
    for c in cfg["quality_gate"]["conditions"]:
        if c["op"] not in ("GT", "LT") or not re.fullmatch(r"[a-z_]+", c["metric"]) or not re.fullmatch(r"[0-9.]+", c["error"]):
            raise ConfigError("condition:" + json.dumps(c))
    if cfg["project"]["visibility"] != "private":
        raise ConfigError("projects stay private")
    return cfg


def desired(cfg, project):
    if not TOKEN_RE.fullmatch(project):
        raise ConfigError("project token")
    fmt = {"project": project}
    gate = cfg["quality_gate"]["name_template"].format(**fmt)
    projects = [
        {
            "key": cfg["project"]["key_template"].format(application=a, **fmt),
            "name": cfg["project"]["name_template"].format(application=a, **fmt),
        }
        for a in cfg["applications"]
    ]
    return {"gate": gate, "conditions": cfg["quality_gate"]["conditions"], "projects": projects,
            "visibility": cfg["project"]["visibility"], "new_code": cfg["new_code_period"]["type"],
            "main_branch": cfg["project"]["main_branch"]}


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Never forward an authenticated API request to a redirect target."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Client:
    def __init__(self, host, token, organization=None):
        if not re.fullmatch(r"https://[a-z0-9.-]+(:[0-9]+)?/?", host):
            raise ConfigError("SONAR_HOST_URL must be an https origin")
        self.host = host.rstrip("/")
        self.token = token
        self.organization = organization
        self.ctx = ssl.create_default_context()  # certificate and hostname verification on
        self.opener = urllib.request.build_opener(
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
        try:
            with self.opener.open(req, timeout=30) as resp:
                body = resp.read()
        except urllib.error.HTTPError as exc:
            if 300 <= exc.code < 400:
                raise ConfigError("SonarQube API redirect refused") from None
            raise
        return json.loads(body) if body else {}


def plan_calls(want, state=None):
    """Return the write calls needed. state None means unknown (plan mode: all writes)."""
    calls = []
    existing_projects = None if state is None else state["projects"]
    for p in want["projects"]:
        if existing_projects is None or p["key"] not in existing_projects:
            calls.append(("POST", "api/projects/create", {"project": p["key"], "name": p["name"], "visibility": want["visibility"], "mainBranch": want["main_branch"]}))
    gate = None if state is None else state["gate"]
    if gate is None:
        calls.append(("POST", "api/qualitygates/create", {"name": want["gate"]}))
        gate = {"conditions": {}}
    for c in want["conditions"]:
        have = gate["conditions"].get(c["metric"])
        if have is None:
            calls.append(("POST", "api/qualitygates/create_condition", {"gateName": want["gate"], "metric": c["metric"], "op": c["op"], "error": c["error"]}))
        elif (have["op"], have["error"]) != (c["op"], c["error"]):
            calls.append(("POST", "api/qualitygates/update_condition", {"id": have["id"], "metric": c["metric"], "op": c["op"], "error": c["error"]}))
    for p in want["projects"]:
        calls.append(("POST", "api/qualitygates/select", {"projectKey": p["key"], "gateName": want["gate"]}))
        calls.append(("POST", "api/new_code_periods/set", {"project": p["key"], "type": want["new_code"]}))
    return calls


def read_state(client, want):
    keys = ",".join(p["key"] for p in want["projects"])
    found = client.call("GET", "api/projects/search", {"projects": keys})
    projects = {c["key"] for c in found.get("components", [])}
    try:
        shown = client.call("GET", "api/qualitygates/show", {"name": want["gate"]})
        gate = {"conditions": {c["metric"]: {"id": c["id"], "op": c["op"], "error": c["error"]} for c in shown.get("conditions", [])}}
    except urllib.error.HTTPError as exc:
        if exc.code != 404:
            raise
        gate = None
    return {"projects": projects, "gate": gate}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("command", nargs="?", default="plan", choices=["plan", "apply"])
    ap.add_argument("--project", required=True)
    ap.add_argument("--organization", help="SonarQube Cloud organization key (not used by SonarQube Server)")
    ap.add_argument("--config", default=str(CONFIG))
    args = ap.parse_args(argv)
    want = desired(load(args.config), args.project)
    if args.command == "plan":
        for method, path, params in plan_calls(want):
            print(method, path, json.dumps(params, sort_keys=True))
        return 0
    host, token = os.environ.get("SONAR_HOST_URL", ""), os.environ.get("SONAR_TOKEN", "")
    if not token:
        raise ConfigError("SONAR_TOKEN is required for apply")
    client = Client(host, token, args.organization)
    calls = plan_calls(want, read_state(client, want))
    for method, path, params in calls:
        client.call(method, path, params)
        print("applied", method, path, params.get("project") or params.get("projectKey") or params.get("name") or params.get("metric"))
    print("changes:", len(calls))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except ConfigError as exc:
        print("refused:", exc, file=sys.stderr)
        sys.exit(2)
