# DEV data-warehouse draft

This root composes `redshift_serverless`, `glue_catalog`, `emr_serverless`, `mwaa_environment`, `glue_data_quality`, `opensearch`. Its input and output contracts are in [main.tf.json](main.tf.json) and [operator-contract.tf.json](operator-contract.tf.json).

| Value | Effective configuration | Source |
|---|---|---|
| Region and scope | DEV, ca-central-1, synthetic committed account | Root override in `terraform.tfvars` |
| State | Local and per-root | Root fixed in `backend.tf` |
| Tool declarations | Terraform 1.17.0 and AWS Provider 6.72.0 | Root fixed in `versions.tf` |
| Resource configuration | Null | Root fixed for the draft in `features.auto.tfvars` and validation |
| Operator contract | Typed optional input; unresolved values require scoped evidence | Root input |

Terraform supplies the default project, environment and managed tags. Child modules supply resource-specific Name and service tags on supported resources.

The root remains an offline candidate. Provider lock adoption, real scope binding and any use requiring the operator workflow remain subject to Q3 and the original gates.

## Pre-implementation drafts (local branch)

`preimpl-ai-search.tf` adds the M2a Closed Draft input `ai_search_collection` beside
the main-owned contract. It defaults to `null` and validation refuses any other value.

| Input | Module | Effective value | Source |
|---|---|---|---|
| `ai_search_collection` | `opensearch_serverless_collection` (purpose `vector`, VECTORSEARCH) | Null; when set: private VPC endpoint, no public access, no dashboards, standby replicas on | Root fixed for the draft; Module Defaults |

The A4 data-search domain (`configuration.opensearch`, module `opensearch`) is
unchanged; the vector collection has its own name, encryption, network and data
access policies. Output `ai_search_collection_candidate` is an empty map.
