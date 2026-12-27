# api_gateway_rest_private — configuration for the proposed change

**Root Override** — The API root pairs prod_origin_authorization with the regional ACL read back from edge.

**Module Default** — A null production authorization retains the existing isolated contract.

**Module Fixed** — Only this side owns the stage association. Require exact ACL identity and the reviewed production authorizer before publication. Keep the synthetic path separate.

**Outputs and checks** — Keep api_reference_payload unchanged. Return production authorization separately. Origin details require an existing resource.

Offline source only. Use synthetic examples for later authorized checks. No deployment or live configuration is authorized.
