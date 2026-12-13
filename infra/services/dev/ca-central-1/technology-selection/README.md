# DEV technology-selection root (pre-implementation asset)

Resource-free root. Edit only the top of `terraform.tfvars`; every
selectable value and its meaning is listed there. The root validates the
selection through `infra/modules/technology_selection` and outputs
`technology_selection_reference` for later consumption by other roots.

- No provider, no AWS credentials, no resources. Local backend (DEV rule).
- Selections never activate anything. Existing Closed Draft roots keep
  `configuration = null` and their gates.
- Not run: `terraform init/validate/plan` and CI were intentionally not executed
  for this asset (code-only pre-implementation task).

Effective values (DEV): see the module README table; every OR value is null in
the tfvars, so the Module Default (DEV environment default) applies.


## Root inputs

[local.auto.tfvars.example](local.auto.tfvars.example) is a template. Terraform
does not load it automatically. Only after separate Owner authorization,
place approved non-secret overrides in this directory's untracked
`local.auto.tfvars`. Never commit real environment values or secrets.

| Input | Effective value or default | Source | Replacement or constraint |
| --- | --- | --- | --- |
| `apm` | `null` | Module Default | OR. Use the DEV default |
| `log_analytics` | `null` | Module Default | OR. Use the DEV default |
| `gitops` | `null` | Module Default | OR. Use the DEV default |
| `artifact_registry` | `null` | Module Default | OR. Use the DEV default |
| `event_streaming` | `null` | Module Default | OR. Use the DEV default |
| `metrics_storage` | `null` | Module Default | OR. Use the DEV default |
| `visualization` | `null` | Module Default | OR. Use the DEV default |
| `secrets_management` | `null` | Module Default | OR. Use the DEV default |
| `relational_database` | `null` | Module Default | OR. Use the DEV default |
| `ai_search` | `null` | Module Default | OR. Use the DEV default |
| `siem` | `null` | Module Default | OR. Use the DEV default |
| `opentelemetry_adot` | `true` | Root Override | AND |
| `prometheus_collector` | `true` | Root Override | AND |
| `kustomize` | `false` | Root Override | AND |
| `sonarqube` | `false` | Root Override | AND |
| `trivy` | `true` | Root Override | AND |
| `pagerduty` | `false` | Root Override | AND |
| `vault_dynamic_credentials` | `false` | Root Override | OPTIONAL |
| `solarwinds_observability` | `false` | Root Override | OPTIONAL |
| `bmc_helix` | `false` | Root Override | OPTIONAL |

The committed `terraform.tfvars` defines the selection inputs and allowed
values. The example mirrors those values and has no authority of its own.
For all 11 OR inputs, `null` selects the DEV value in the
[module README](../../../../modules/technology_selection/README.md).
The six AND and three OPTIONAL values are explicit committed overrides.
CONTEXT items have no selectors. Consumer and renderer integration remains
incomplete. Selection grants no activation authority.
