# DEV external-services root (pre-implementation asset, pass 11)

Each candidate vendor block connects to its own module. Technology Selection
outputs do not control these blocks. Every vendor block is `null` in the committed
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
| `solarwinds` | `solarwinds_observability_config` | `alerts` (Root Override, default `{}`), with metric names from the external tenant metric catalog | none |

SonarQube (Web API, `cicd/sonarqube/configure_project.py`), Vault
(`vault-config` root) and Artifactory (`artifactory` root) are configured elsewhere.
AppDynamics and BMC Helix have no Terraform path here (see
`docs/preimplementation/pass11-fulfillment.md`).

## Effective values

| Value | Source | Effective value |
| --- | --- | --- |
| `environment`, `region` | Root Override (locals) | `dev`, `ca-central-1` |
| vendor blocks | Root Override (`terraform.tfvars`) | `null` (M2a) |
| `aws_account_id` | Root Override (`terraform.tfvars`) | DUMMY `000000000000`, the sole allowed AWS account. Replace only in untracked `local.auto.tfvars` under separate authorization |
| `endpoints.datadog_api_url` | Root default | `null`. Datadog requires an explicit HTTPS URL |
| `endpoints.newrelic_region` | Root default | `null`. New Relic requires explicit `US` or `EU` |
| `endpoints.splunk_management` | Root default | `null`. HTTPS required when supplied |
| other endpoints | Root Override (local values) | none committed. URL inputs require HTTPS |
| `splunk` `insecure_skip_verify` | Module Fixed in this root | `false` (the provider default is `true`) |
| `elasticstack` `insecure` | Module Fixed in this root | `false` |
| thresholds, retention, intervals | Module Default | see each module README |

The account restriction applies to the AWS provider only. Provider initialization
and configuration for unselected vendors are NOT_VERIFIED. Providers may apply
internal defaults to unset inputs. M2a remains in force.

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
