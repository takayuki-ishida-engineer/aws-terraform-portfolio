# DEV external-services root (pre-implementation asset, pass 11)

Wires the SaaS options of the Technology Selection (`infra/modules/technology_selection`)
to their vendor modules. Every vendor block is `null` in the committed
`terraform.tfvars` and refused by an M2a validation, so this root creates nothing until a
separate Owner authorization. Local backend (DEV rule). Not run: no plan, no test and no
provider was contacted in pass 11.

## Selected infrastructure

| Block | Module | Vendor objects | AWS objects |
| --- | --- | --- | --- |
| `datadog` | `datadog_integration` | AWS account integration, logs index `<project>-dev-main`, 4 monitors, optional 3 Cloud SIEM rules | `<project>-dev-role-datadog` (+ read / deny policies) |
| `newrelic` | `newrelic_integration` | AWS link account (PULL), cloud integrations, alert policy, 4 NRQL conditions | `<project>-dev-role-newrelic` |
| `splunk_observability` | `splunk_observability_integration` | AWS integration, 4 detectors | `<project>-dev-role-splunkobs` |
| `dynatrace` | `dynatrace_integration` | AWS credentials, management zone, alerting profile | `<project>-dev-role-dynatrace` |
| `sumologic` | `sumologic_integration` | collector, CloudTrail source, partition (365 d), 3 monitors | `<project>-dev-role-sumologic` |
| `splunk_platform` | `splunk_platform_config` | indexes (logs 90 d, security 365 d), analyst role, optional saved searches | none |
| `elastic` | `elastic_stack_config` | ILM policy, analyst role, optional detection rules | none |
| `pagerduty` | `pagerduty_service` | escalation policy, service | none |
| `grafana` | `grafana_alerting` | data source, folder, rule group, optional SNS contact point | none |
| `solarwinds` | `solarwinds_observability_config` | metric alerts (empty by default) | none |

SonarQube (Web API, `cicd/sonarqube/configure_project.py`), Vault
(`vault-config` root) and Artifactory (`artifactory` root) are configured elsewhere.
AppDynamics and BMC Helix have no Terraform path here (see
`docs/preimplementation/pass11-fulfillment.md`).

## Effective values

| Value | Source | Effective value |
| --- | --- | --- |
| `environment`, `region` | Root Override (locals) | `dev`, `ca-central-1` |
| vendor blocks | Root Override (`terraform.tfvars`) | `null` (M2a) |
| `aws_account_id` | Root Override (local value, untracked `local.auto.tfvars`) | none committed; the AWS provider allows only that account |
| `endpoints.datadog_api_url` | Root default | `https://api.datadoghq.com/` (US1; set per site) |
| `endpoints.newrelic_region` | Root default | `US` |
| other endpoints | Root Override (local values) | none committed; https only |
| `splunk` `insecure_skip_verify` | Module Fixed in this root | `false` (the provider default is `true`) |
| `elasticstack` `insecure` | Module Fixed in this root | `false` |
| thresholds, retention, intervals | Module Default | see each module README |

## Secrets

Credentials come only from the operator environment: `DD_API_KEY` / `DD_APP_KEY`,
`NEW_RELIC_API_KEY`, `SFX_AUTH_TOKEN`, `DYNATRACE_API_TOKEN`, `SUMOLOGIC_ACCESSID` /
`SUMOLOGIC_ACCESSKEY`, `SPLUNK_AUTH_TOKEN`, `ELASTICSEARCH_API_KEY`, `PAGERDUTY_TOKEN`,
`GRAFANA_AUTH`, and the SolarWinds Observability API token (its variable name is
EXTERNAL_SPECIFICATION_REQUIRED). Objects whose creation returns a secret into State are
not managed: the PagerDuty Events API integration key, Splunk HEC tokens, Sumo Logic
HTTP source URLs, Grafana service account tokens, SolarWinds API tokens, Datadog API /
application keys and the New Relic license key. Operators create them in the vendor
console and register them in Secrets Manager (approach A).

## Blockers

Vendor contracts and tenants, the per-site Datadog and Dynatrace AWS principals, the
New Relic and Sumo Logic account IDs, PagerDuty schedule IDs, and the provider lock
file (protected-file candidate). Metric names, attribute paths and query syntax in the
modules are NOT_VERIFIED against a live tenant.
