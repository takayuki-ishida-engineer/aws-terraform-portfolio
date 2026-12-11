# cost_guardrails (pre-implementation asset)

Account-level detective cost controls from Architecture 01 ("Budgets / Cost
Anomaly Detection — account-level / new candidate"). Local-branch asset: not
reviewed, not run in CI, not adopted. The DEV root
`infra/services/dev/ca-central-1/cost-guardrails/` commits `cost_guardrails = null`,
so it creates nothing until values are set locally after approval.

| Resource | Name | Notes |
| --- | --- | --- |
| `aws_budgets_budget.monthly` | `<prefix>-budget-monthly` | COST / MONTHLY / USD; default notifications ACTUAL > 80 %, FORECASTED > 100 %; optional cost allocation tag filter |
| `aws_ce_anomaly_monitor.services` | `<prefix>-anomaly-services` | DIMENSIONAL / SERVICE |
| `aws_ce_anomaly_subscription.alerts` | `<prefix>-anomaly-alerts` | Total impact ≥ threshold USD; SNS → IMMEDIATE, email → DAILY/WEEKLY |

| Input | Category | Value |
| --- | --- | --- |
| `monthly_budget.limit_usd` | Root Override (required) | Alert threshold, not a hard limit or sizing approval |
| `monthly_budget.notifications` | Module Default | ACTUAL 80 %, FORECASTED 100 % |
| `anomaly.total_impact_usd` | Root Override (required) | |
| `anomaly.email_frequency` | Module Default | `DAILY` |
| `notification` | Root Override (required) | Exactly one: SNS topic ARN or 1–10 emails (local values only) |

`required_topic_policy_statements` lists the SNS topic policy statements for
`budgets.amazonaws.com` and `costalerts.amazonaws.com`; the topic owner applies
them. This module never edits the topic.

Open items: `budget` and `anomaly` are new resource-type tokens not yet in
`docs/deployment-configuration.md` section 4; the us-east-1 provider choice for
Budgets / Cost Explorer, the tag filter behaviour and per-environment amounts
are unverified; a budget action (automatic stop) is intentionally not included.
