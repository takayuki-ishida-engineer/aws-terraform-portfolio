# Committed non-secret DEV values. The AWS account ID and the tenant endpoints are local
# values in the untracked local.auto.tfvars; every SaaS credential is only in the
# operator environment (README, "Secrets").
project = "project" # placeholder

# Disabled until separately approved (M2a).
datadog              = null
newrelic             = null
splunk_observability = null
dynatrace            = null
sumologic            = null
splunk_platform      = null
elastic              = null
pagerduty            = null
grafana              = null
solarwinds           = null
