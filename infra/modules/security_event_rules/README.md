# security_event_rules — configuration for the proposed change

**Root Override** — The caller supplies enabled and the regional targets.

**Module Default** — No implicit activation is added.

**Module Fixed** — Disabled rules remain DISABLED. Enabled rules tagged read_only include CloudTrail read management events in both regional paths. Other enabled rules retain ENABLED. Check each pattern against the approved event inventory.

**Outputs and checks** — The existing rule references are unchanged. Rule state alone does not establish delivery.

Offline source only. Use synthetic examples for later authorized checks. No deployment or live configuration is authorized.
