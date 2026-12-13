# DEV cost-guardrails root (pre-implementation asset)

See `infra/modules/cost_guardrails/README.md`. Committed `cost_guardrails = null`
creates nothing. Provider region is us-east-1 (Budgets / Cost Explorer), with
`allowed_account_ids` set to the root account. Local backend (DEV rule). Not run.


## Root inputs

[local.auto.tfvars.example](local.auto.tfvars.example) is a template. Terraform
does not load it automatically. Only after separate Owner authorization,
place approved non-secret overrides in this directory's untracked
`local.auto.tfvars`. Never commit real environment values or secrets.

| Input | Effective value or default | Source | Replacement or constraint |
| --- | --- | --- | --- |
| `project` | `project` | Root Override | DUMMY / EXTERNAL INPUT. Replace with the approved project name |
| `aws_account_id` | `123456789012` | Root Override | DUMMY / EXTERNAL INPUT. Use the approved DEV account |
| `cost_guardrails` | `null` | Root Override | Keep disabled pending separate approval |
| `monthly_budget.limit_usd` | Required | EXTERNAL INPUT | Approved monthly limit in USD |
| `monthly_budget.tag_filter` | `null` | Root default | Optional. Supply both `key` and `value` |
| `monthly_budget.notifications` | `null` | Root default | Optional list. Each entry requires `type` and `threshold_percent` |
| `anomaly.total_impact_usd` | Required | EXTERNAL INPUT | Approved anomaly threshold in USD |
| `anomaly.email_frequency` | `null` | Root default | Optional approved frequency |
| `notification.sns_topic_arn` | `null` | Root default | Optional approved external SNS destination |
| `notification.email_addresses` | `null` | Root default | Optional set of approved external recipients |

A supplied `cost_guardrails` object requires `monthly_budget`, `anomaly` and
`notification`. The example uses USD 100 and USD 20 for illustration only.
Budget settings, thresholds and recipients require separate approval.
Policy requires `null` today. Terraform input validation does not enforce
that restriction (F-GATE-01 remains open).
