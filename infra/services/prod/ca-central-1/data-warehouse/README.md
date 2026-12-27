# PROD data warehouse · MWAA delivery

The Root selects PROD in `aws`, `ca-central-1`. The account and project come from `scope`.
The account shape check cannot attest an account. Keep environment-specific inputs outside Git.

| Input or output | Effective value and source |
| --- | --- |
| `operator_inputs.mwaa_delivery` | **Root Override** for the existing v1 channel only. Absent by default. Its typed manifest, three files, policy and independent receipt remain separate. |
| `mwaa_delivery_v2` | **Root Override** defaults to `null` and must stay null. An external review would bind one generation and runtime to exact release, plan and bucket-owner documents. No such release is supplied. |
| `composition.delivery_v2` | **Module Default** is null. The stack has its own closed gate. The Root excludes v1 delivery, version, environment class, MWAA design and legacy configuration from the review input. |
| `candidate_mwaa_delivery` | Existing v1 output. With no delivery it reports `INPUT_REQUIRED` and activation stays `BLOCKED`. |
| `mwaa_v2_review_status` | **Module Fixed** at `HOLD`. It grants no provisioning, publication or execution rights. |

See [the child module](../../../../modules/mwaa_environment/README.md) for the fixed checks and
[the handoff](../../../../../docs/data-services.md#mwaa-delivery-while-b-01-is-open) for the review and stop conditions.
The synthetic mock inputs in `tests/mwaa_delivery_v2.tftest.hcl` represent no approved runtime or real receipt.
