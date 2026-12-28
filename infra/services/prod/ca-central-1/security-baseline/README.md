# security-baseline — configuration for the proposed change

**Root Override** — audit_recording requests either service only with scoped approvals and monitoring evidence. origin_revocation is a separate origin control input.

**Module Default** — The audit module inherits both flags off. The rotation module inherits null origin_control.

**Module Fixed** — Root inputs stay closed. Reject expired, cross-scope or incomplete evidence. Keep recording, Config, event detection and response independently gated.

**Outputs and checks** — Check the audit references and origin_revocation_candidate only in their gated contexts. Read back service health separately.

Offline source only. Use synthetic examples for later authorized checks. No deployment or live configuration is authorized.
