# Committed non-secret DEV values. The Vault address and CA path are local values in
# the untracked local.auto.tfvars; the token is only in the operator environment.
project = "project" # placeholder

# Disabled until separately approved. Example shape:
# vault_platform_config = {
#   applications = { "project-app" = { service_account = "project-application" } }
# }
vault_platform_config = null
