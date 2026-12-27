# MWAA environment · delivery inputs

The caller provides `scope` and the AWS provider. The module owns no provider configuration.

| Setting | Source | Effect |
| --- | --- | --- |
| `configuration` | **Module Default** `null` | Existing synthetic fixture route only. |
| `prepared_configuration` | **Module Default** `null` | Must remain null. An offline review cannot provision an environment. |
| `delivery` | **Module Default** `null` | Existing v1 delivery. The `delivery_binding` output stays blocked and `mwaa_reference_candidate` is absent by default. |
| `delivery_v2` | **Module Default** `null` | The gate rejects every non-null value. No resource or IAM attachment consumes this input. |
| `delivery_v2_review_status` | **Module Fixed** | `HOLD` for PROD, null elsewhere. |

The v2 review requires the same PROD scope, generation, Airflow, Python, managed build, environment,
constraints, provider inventory, Lock, requirements and B-01 receipt across the release and plan.
The module reconstructs the nine destinations, four writer policies, restricted reads and 14 publication
denies. The independent owner observation must include the additional TLS deny, required protections,
current versions and digests, and cover the whole review lifetime. A document digest alone cannot
establish the signer's authority, the absence of other permissions or an AWS patch.

The [PROD Root](../../services/prod/ca-central-1/data-warehouse/README.md) has a separate input.
Keep real release documents outside Git. The module fixture represents only the closed boundary.
