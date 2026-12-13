# Offline SonarQube reconciliation

`configure_project.py --project demo` defaults to network-free plan mode.
The checked-in project-config.json defines three private projects on main,
four gate conditions and explicit PREVIOUS_VERSION periods. Without metadata
the proposal assumes all objects are absent. The 14 proposed POSTs are
hypothetical. No actual operation count or server state is known.

Use `--config` for a local desired configuration. For a comparison supply
both files, for example
`configure_project.py plan --project demo --state state.json --ownership ownership.json`.
Use only non-secret metadata. Keep real tenant files out of the repository.
The following synthetic pair illustrates a partially configured installation.

```json
{
  "schema": "sonarqube-state/v1",
  "projects": {
    "demo-sample-api": {"name":"demo sample-api","visibility":"private","gate_name":"demo-gate","gate_default":false,"new_code_type":"PREVIOUS_VERSION","new_code_inherited":false}
  },
  "gate": {
    "name":"demo-gate", "is_built_in":false,"is_default":false,
    "conditions": [{"id":"synthetic-condition-1","metric":"new_coverage","op":"LT","error":"80"}]
  }
}
```

```json
{
  "schema": "sonarqube-ownership/v1",
  "project_keys": ["demo-sample-api"],
  "gate_name": "demo-gate",
  "gate_exclusive_reviewed": true
}
```

All shown fields are required with exact types and no extra fields. Omitted
desired projects and a null gate mean confirmed absence. Never use omission
for unknown state. Project keys must belong to the desired set. Each present
project requires explicit ownership, the exact desired name and private
visibility. Assignment names and period types are nonempty strings. Default
and inherited flags must be JSON booleans. A missing gate cannot be assigned.

Ownership lists unique desired keys. gate_name may be null for an absent gate.
An existing gate requires the exact desired and owned name, exclusive review,
and false built-in and default flags. Conditions require unique nonempty
string IDs and unique desired metrics, GT or LT and finite nonnegative decimal
strings. Extra conditions are refused. Decimal equivalents compare equal.
The planner proposes missing objects, missing or changed conditions, then
explicit gate assignments and periods as needed. A matching owned state
yields no calls. There is no deletion, adoption or global default change.

## Activation boundary

Apply is blocked before credentials, file access or network activity. Neither
ownership metadata nor a review flag proves identity, control or authorization.
The HTTPS client and reader are candidates only. Redirects are refused and
responses are limited to 2 MiB. Only a 404 from qualitygates/show represents
an absent gate. Complete paging alone cannot establish administrative visibility.
The reserved --organization option does not establish Cloud compatibility.

Before separate activation approval, B11 and Phase 04 must establish the
product, edition, version and API fields, administrative scope, live ownership
with stable identifiers where available, all gate associations, exclusive
writer and lock, post-write reconciliation and pipeline gate enforcement.
Verify scanner project-version linkage to releases independently of
PREVIOUS_VERSION. Concurrent changes and partial failures preclude any
remote idempotence guarantee. B12 owns tests. No runtime behavior is verified.
