# waf_protection — configuration for the proposed change

**Root Override** — Use api_guard for the regional API ACL and supply the emergency decision from edge.

**Module Default** — No guard is inherited for the viewer or login entry.

**Module Fixed** — Do not associate a REST stage from this module. The API starts blocked. Preserve the priority of emergency denial over normal traffic rules.

**Outputs and checks** — Use the exact ACL ARN in the protected handoff. An ACL ID or a syntactically similar ARN cannot replace it.

Offline source only. Use synthetic examples for later authorized checks. No deployment or live configuration is authorized.
