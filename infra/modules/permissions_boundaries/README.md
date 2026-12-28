# permissions_boundaries — configuration for the proposed change

**Root Override** — The existing caller selects the person policy.

**Module Default** — No additional grants or role defaults.

**Module Fixed** — Keep the person boundary restrictive for API method test invocation. The boundary does not grant API invocation. Review other identities and enforcement separately.

**Outputs and checks** — Existing boundary identifiers remain unchanged. Never put credentials into policy arguments or outputs.

Offline source only. Use synthetic examples for later authorized checks. No deployment or live configuration is authorized.
