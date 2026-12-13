# Committed non-secret DEV values. Credentials belong only in the operator environment.
# DUMMY / EXTERNAL INPUT: tenant endpoints are intentionally unset.
# Supply non-secret endpoints in untracked local.auto.tfvars only after authorization.
project        = "project"      # DUMMY / EXTERNAL INPUT: replace in untracked local.auto.tfvars
aws_account_id = "000000000000" # DUMMY / EXTERNAL INPUT: replace in untracked local.auto.tfvars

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
