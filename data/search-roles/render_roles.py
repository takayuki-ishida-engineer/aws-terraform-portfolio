"""Render the role requests of the search domain: who may read or write which index. Text only, nothing is sent.

The domain knows IAM roles only as backend roles. Without a mapping the application and the Spark writer reach the domain and
may do nothing; with the master role they could do everything. One operator sends these requests once with the master role over
the private endpoint and reads them back. A change is a new version of the input.

  render_roles.py <input.json>      {"prefix": "project-prod", "roles": {"application": {"arn": .., "indexes": [..]}, "emr_writer": {..}}}
"""
import json
import re
import sys

# Rights per duty: infra/catalog/data-contracts.json, section opensearch.
RIGHTS = {"application": ["read"], "emr_writer": ["create_index", "write"]}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def requests(document):
    need(set(document) == {"prefix", "roles"} and re.fullmatch(r"[a-z][a-z0-9-]{2,30}", document["prefix"]), "frame")
    roles, rows, used = document["roles"], [], {}
    need(roles and set(roles) <= set(RIGHTS) and len({row["arn"] for row in roles.values()}) == len(roles), "roles")
    for duty, row in sorted(roles.items()):
        need(re.fullmatch(r"arn:aws:iam::[0-9]{12}:role/[A-Za-z0-9+=,.@_/-]+", row["arn"]), "role ARN")
        need(row["indexes"] and all(re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,62}", name) for name in row["indexes"]), "exact index names")
        for name in row["indexes"]:
            need(duty != "emr_writer" or used.setdefault(name, duty) == duty, "one writer per index")
        name = f"{document['prefix']}-{duty.replace('_', '-')}"
        rows += [{"method": "PUT", "path": f"/_plugins/_security/api/roles/{name}",
                  "body": {"cluster_permissions": ["indices:data/write/bulk"] if duty == "emr_writer" else [], "index_permissions": [{"index_patterns": sorted(row["indexes"]), "allowed_actions": RIGHTS[duty]}], "tenant_permissions": []}},
                 {"method": "PUT", "path": f"/_plugins/_security/api/rolesmapping/{name}", "body": {"backend_roles": [row["arn"]], "hosts": [], "users": []}},
                 {"method": "GET", "path": f"/_plugins/_security/api/rolesmapping/{name}", "body": None}]
    return rows


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as file:
        print(json.dumps(requests(json.load(file)), indent=2))
