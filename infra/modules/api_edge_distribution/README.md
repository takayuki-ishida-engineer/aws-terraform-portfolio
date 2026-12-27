# api_edge_distribution — configuration for the proposed change

**Root Override** — Use the regional origin and certificate references admitted by the edge root.

**Module Default** — No new activation default.

**Module Fixed** — Keep the execute-api endpoint disabled. Forward the approved authentication inputs to the origin. A distribution cannot substitute for the regional ACL at the API stage.

**Outputs and checks** — Existing distribution identifiers convey no authorization or live delivery guarantee.

Offline source only. Use synthetic examples for later authorized checks. No deployment or live configuration is authorized.
