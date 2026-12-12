# DEV network-protection draft

This root composes `dns_firewall`, `network_firewall`. Its input and output contracts are in [main.tf.json](main.tf.json) and [operator-contract.tf.json](operator-contract.tf.json).

| Value | Effective configuration | Source |
|---|---|---|
| Region and scope | DEV, ca-central-1, synthetic committed account | Root override in `terraform.tfvars` |
| State | Local and per-root | Root fixed in `backend.tf` |
| Tool declarations | Terraform 1.17.0 and AWS Provider 6.72.0 | Root fixed in `versions.tf` |
| Resource configuration | Null | Root fixed for the draft in `features.auto.tfvars` and validation |
| Operator contract | Typed optional input; unresolved values require scoped evidence | Root input |

Terraform supplies the default project, environment and managed tags. Child modules supply resource-specific Name and service tags on supported resources.

The root remains an offline candidate. Provider lock adoption, real scope binding and any use requiring the operator workflow remain subject to Q3 and the original gates.

## Pre-implementation drafts (local branch)

`network-firewall-rule-group.tf` adds two M2a Closed Draft inputs beside the
main-owned contract. Both default to `null` and validation refuses any other value,
so nothing is created and the activation state is unchanged.

| Input | Module | Effective value | Source |
|---|---|---|---|
| `network_firewall_rule_group` | `network_firewall_rule_group` | Null; when set: rule order `DEFAULT_ACTION_ORDER`, or `STRICT_ORDER` together with the policy | Root fixed for the draft |
| `network_firewall_policy` | `network_firewall_policy` | Null; when set: strict order, `aws:drop_established` + `aws:alert_established`, `REJECT`, 350 s, rule group at priority 10 | Root fixed for the draft; Module Defaults |

Outputs `network_firewall_rule_group_candidate` and `network_firewall_policy_candidate`
are empty maps. The firewall itself would take `firewall_policy_arn` only after patch
candidate `docs/preimplementation/ci-patches/0004-network-firewall-policy-arn.patch`.
