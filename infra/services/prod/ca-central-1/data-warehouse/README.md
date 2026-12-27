# PROD data warehouse · MWAA delivery

The Root selects PROD in `aws`, `ca-central-1`. The account and project come from `scope`.
The account shape check cannot attest an account. Keep environment-specific inputs outside Git.

| Input or output | Effective value and source |
| --- | --- |
| `operator_inputs.mwaa_delivery` | **Root Override** for the existing v1 channel only. Absent by default. Its typed manifest, three files, policy and independent receipt remain separate. |
| `mwaa_delivery_v2` | **Root Override** defaults to `null` and must stay null. An external review would bind one generation and runtime to exact release, plan, bucket-owner and separately pinned auditor documents. No such release is supplied. |
| `composition.delivery_v2` | **Module Default** is null. The stack has its own closed gate. The Root excludes v1 delivery, version, environment class, MWAA design and legacy configuration from the review input. |
| `candidate_mwaa_delivery` | Existing v1 output. With no delivery it reports `INPUT_REQUIRED` and activation stays `BLOCKED`. |
| `mwaa_v2_review_status` | **Module Fixed** at `HOLD`. It grants no provisioning, publication or execution rights. |

See [the child module](../../../../modules/mwaa_environment/README.md) for the fixed checks and
[the handoff](../../../../../docs/data-services.md#mwaa-delivery-while-b-01-is-open) for the review and stop conditions.
The [ordinary mock](tests/mwaa_delivery_v2.tftest.hcl) covers the closed default.
For DAG-14 the [isolated mock](tests/gated/mwaa_delivery_v2.tftest.hcl) requires the registered
runner to encounter the Root, stack and module gates on a complete synthetic input. Only the
runner's private copy can exercise the checks behind those gates. Matching controls bracket the
Root substitutions. Root failures target `var.mwaa_delivery_v2` and invalid inputs never reach the stack.

The runner accepts stacks as inner gates. The same fixture therefore reads the stack's actual
`delivery_v2.validation[1].condition` from `main.tf.json` and evaluates it with `templatestring` on a
matching input and each isolated substitution. Its first validation remains the null gate.
The child has its own direct suite and the Python delivery boundary has a separate test.
These drafts supply no approved runtime, actual observation or registration result.
