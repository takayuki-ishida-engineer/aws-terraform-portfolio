# Committed non-secret DEV values. Real values (account ID, notification email)
# belong only in the untracked local.auto.tfvars.
project        = "project"      # DUMMY / EXTERNAL INPUT: replace in untracked local.auto.tfvars
aws_account_id = "123456789012" # DUMMY / EXTERNAL INPUT: replace in untracked local.auto.tfvars

# Disabled until separately approved. Example shape (put real values locally):
# cost_guardrails = {
#   monthly_budget = { limit_usd = 100, tag_filter = { key = "project", value = "project" } }
#   anomaly        = { total_impact_usd = 20 }
#   notification   = { email_addresses = ["operator@example.invalid"] }
# }
cost_guardrails = null
