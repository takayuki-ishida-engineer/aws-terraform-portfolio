# pagerduty_service (pre-implementation, pass 11)

This module holds PagerDuty's side of the AND selection `pagerduty`: the escalation
policy and the service that Alertmanager pages. The Alertmanager side is in
`kubernetes/gitops/alternatives/pagerduty/alertmanagerconfig.template.yaml`.

| Resource | Purpose |
| --- | --- |
| `pagerduty_escalation_policy` | `<project>-<env>-escalation`: the input rules in order, repeated twice |
| `pagerduty_service` | `<project>-<env>`: constant urgency, auto-resolve after 4 h, re-trigger 30 min after acknowledgement, transient alerts paused 5 min |

## Effective configuration

| Setting | Value | Source | Reason |
| --- | --- | --- | --- |
| Urgency | high | Module Default | PROD paging. DEV and STG pass `low` |
| Auto-resolve | 14400 s | Module Fixed | Closes stale incidents that Alertmanager did not resolve |
| Acknowledgement timeout | 1800 s | Module Fixed | Re-triggers forgotten acknowledgements |
| Auto-pause transient alerts | on, 300 s | Module Fixed | Suppresses flapping alerts |
| Escalation loops | 2 | Module Fixed | One repeat before the policy ends |
| Minimum escalation delay | 5 min | Module validation | PagerDuty minimum for multi-level rules |

The Events API v2 integration key is not managed here, because it would be stored in
Terraform state. The operator adds the integration in PagerDuty and registers the key
in Secrets Manager (approach A).

External inputs:
- schedule, user and team IDs;
- `PAGERDUTY_TOKEN` in the operator environment.
