# E071/E072 distribution design review

REVIEWABLE DESIGN, CONDITIONAL. DELIVERY AND ACTIVATION HOLD. Fixed implementation 6c82df30e6a9d9e7d8909a5b892b0c42e5929349.

## Independent review of the submitted design

Accept separating binding, delivery, discovery and runtime activation. Preserve E071 mwaa-ref, data-warehouse:mwaa-ready to data-warehouse:dag, B-01/V-01. Preserve E072 dbt-execution-ref, platform-addons:workloads to data-warehouse:dag, predicate mwaa_dbt, B-01/B-05/B-07/V-01. Both require the canonical project/environment/partition/account/region. Producer BLOCKED/null and Consumer INPUT_REQUIRED remain.

The fixed binder scripts/ci/draft_interface_binding.py:76–156 verifies an externally supplied digest, 30-minute Trusted Context retrieval age, reviewed Source Commit, scopes, roles, payload digest, State lineage/registry, gates, and unexpired approval and OFFLINE evidence. At :176–192 a Terraform output snapshot can corroborate a verified envelope. READY_OFFLINE is a scoped binder result. In the DAG Builder, role_arn syntax validation is insufficient to prove ServiceAccount/IRSA binding or Pod admission. E071's MWAA execution role is a separate identity.

AWS documents a periodic S3 object sync preserving hierarchy into scheduler and worker DAG folders. Treat delivery as asynchronous and per-object. Per-file immutability and signed verification alone cannot guarantee atomic cutover. Paused alone is insufficient to prevent execution.

## Codex additions proposed for separate approval

| Stage | Proposed contract | Boundary |
|---|---|---|
| 1 Bind | Supply trusted expected scope and independently sourced context digest to the existing binder. Bind both reviewed envelopes, payloads, states and predicate. Unresolved inputs block; explicitly false with no E072 envelope does not register A3. | Preserve existing gates and OFFLINE evidence class. |
| 2 Package/deliver | Offline build with generation, immutable manifest, canonical signed metadata, Source and inventory digests, envelope and payload digests, separate trust anchor. Propose a single immutable package object, independently delivered active-generation anchor. | Need exact package format, key provisioning, Writer and storage identity decision. Pin all executable files before Airflow can import them. |
| 3 Discover | Preinstalled trusted loader and independent scope-bound key/active generation pin or minimum floor. Verify signed metadata and exact Source locally before loading any payload-driven executable. Reject partial sync, duplicate or mixed generations, missing slots, unknown signatures and expired/revoked generations. No stale fallback. | Raw unverified executables must be outside automatic discovery. No network, AWS or secrets at import. Actual import/worker compatibility remains NOT_TESTED. |
| 4 Activate | Separately approve exact generation and runtime authorization. Require fail-closed scheduling/worker admission and Pod/credential boundaries. | BLOCKED. |

Readiness requires trusted local UTC and consistent timestamps. Apply the earliest expiry of context retrieval +30m, both envelopes, approval, evidence, package and trusted anchor. Preserve the binder's exact 30-minute age rule and reject at the proposed effective discovery deadline. Slow synchronization can render a package ineligible; any alternative freshness model needs a separate policy decision. Require active-generation pin independent of S3 payload, scoped signer and delivery roles, reviewed canonical byte format, duplicate-key rejection, and rotation/revocation/rollback rules. The detached signature or independent package digest covers metadata. Metadata self-digests and self-supplied keys are insufficient. Read raw envelope digests and canonical payload digests as distinct checks.

### Expiry and revocation

Discovery refusal prevents new registration. A previously Serialized DAG may remain visible and scheduled. Before activation, require an operational freeze that disables scheduling/manual runs for the generation, denies new worker launch/Pod admission and role assumption, revokes authorization, inventories stale serialized entries/queued tasks/pods and reconciles them via the approved control plane. Require a documented revocation bound plus fail-closed behavior when local anchor currency is unavailable. Queued tasks must hit an execution/admission gate. Running tasks and previously issued credentials require independent cancellation/isolation and credential/access removal as appropriate. Confirm terminal state and retain teardown obligations before re-registering a newly approved generation. Propagation, Runtime revocation and teardown remain NOT_TESTED.
