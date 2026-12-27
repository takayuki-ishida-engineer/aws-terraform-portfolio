# api — configuration for the proposed change

**Root Override** — Supply prod_origin_authorization alongside rest_private_integration and the exact regional ACL record.

**Module Default** — The production extension is absent by default.

**Module Fixed** — Keep the production gate closed. Own the stage association only here. Require readback before origin publication. Do not weaken the existing null path.

**Outputs and checks** — Use prod_origin_authorization separately from the locked legacy reference. No domain value is available before creation.

Offline source only. Use synthetic examples for later authorized checks. No deployment or live configuration is authorized.
