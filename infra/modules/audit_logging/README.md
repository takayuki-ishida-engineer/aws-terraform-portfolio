# audit_logging — configuration for the proposed change

**Root Override** — The PROD security stack forwards audit_recording with independent cloudtrail and config choices.

**Module Default** — Both switches default to false.

**Module Fixed** — Only the prepared PROD account in ca-central-1 can select a recorder. Reject a requested service without its matching prepared configuration. The synthetic path remains off.

**Outputs and checks** — Existing outputs identify the resources only. Obtain actual recording and delivery status independently.

Offline source only. Use synthetic examples for later authorized checks. No deployment or live configuration is authorized.
