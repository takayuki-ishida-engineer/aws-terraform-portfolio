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
denies. The owner's applied policy must retain those denies and TLS, then prohibit mutations by any principal
under all three generation prefixes. All nine VersionIds and digests must match. The seven synchronized
keys must also be current. The separately pinned auditor record (`seal_json` and `seal_sha256`) binds this
policy, owner digest, plan, role and generation, with no effective writes left to the four writers.
The freeze precedes both observations. Both observations must cover the whole remaining review window.
An offline digest comparison cannot attest the issuer, effective AWS permissions or patch coverage.

The [PROD Root](../../services/prod/ca-central-1/data-warehouse/README.md) has a separate input.
Keep real release documents outside Git. The ordinary fixture covers the closed boundary.
The [isolated fixture](tests/gated/mwaa_delivery_v2.tftest.hcl) uses only synthetic inputs. Its matching
controls bracket one-field substitutions. The registered runner must first observe the real null gate
and retain it in the repository. A matching fixture still grants no execution rights.
