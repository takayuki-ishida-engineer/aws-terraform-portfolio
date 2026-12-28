# certificate_rotation — configuration for the proposed change

**Root Override** — The security baseline maps origin_revocation to origin_control with a dedicated external sender table and immutable package reference.

**Module Default** — Null creates no origin-control resources and grants no origin reads. PROD origin switches and rollbacks then fail closed.

**Origin readback** — Only cert-switch among the rotation roles receives the origin_control target and keyed GetItem access to the two control tables. The operation verifier in the separate approved_operations module needs the same reviewed domain. Neither reader writes control data or checks proof signatures.

**Module Fixed** — Validate the scope and key references. Separate receipt, application, signing lanes, installation and emergency stop. Never grant the installer signing authority.

**Outputs and checks** — origin_review is a design reference only. A current, verified proof and matching generation are required for admission.

Offline source only. Use synthetic examples for later authorized checks. No deployment or live configuration is authorized.
