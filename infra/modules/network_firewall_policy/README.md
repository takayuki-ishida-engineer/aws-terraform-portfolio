# network_firewall_policy (pre-implementation, local branch)

Strict-order, deny-by-default AWS Network Firewall policy that connects the reviewed
egress allowlist rule group (`network_firewall_rule_group` with
`rule_order = "STRICT_ORDER"`) and optional AWS managed strict-order threat rule
groups. Architecture 01 "Network Firewall — firewall + reviewed FQDN allowlist".

| Setting | Value | Source |
| --- | --- | --- |
| Name | `<prefix>-nfw-policy-egress` | Module Fixed |
| Stateless default and fragment actions | `aws:forward_to_sfe` | Module Fixed |
| Stateful rule order | `STRICT_ORDER` | Module Fixed |
| `stateful_rule_groups` | required; customer stateful groups with unique priorities | Root Override (required) |
| `managed_threat_rule_groups` | `[]` | Module Default |
| Managed group ARN and priority | `arn:aws:network-firewall:<region>:aws-managed:stateful-rulegroup/<name>`, highest customer priority + 100 per group | Module Fixed |
| `stateful_default_actions` | `aws:drop_established`, `aws:alert_established` (exactly one drop action is required) | Module Default |
| `stream_exception_policy` | `REJECT` | Module Default |
| `tcp_idle_timeout_seconds` | 350 | Module Default |
| `home_net_cidrs` | `[]` (each rule group's HOME_NET applies) | Module Default |
| `kms_key_arn` | `null` (AWS owned key) | Module Default |

Outputs: `firewall_policy_arn`, `firewall_policy_name`, `rule_group_references`.
Environment candidates: `examples/`.

Wiring: the `network-protection` root holds the M2a Closed Draft input
`network_firewall_policy` (default `null`). When set together with
`network_firewall_rule_group`, the root builds the rule group in strict order and
passes its ARN here. The Closed Draft `network_firewall` already has an optional
external policy ARN field. Only the offline synthetic fixture is admitted.
No firewall instances or actual attachment result. Patch 0004 remains unadopted.

## O-23 scoped policy

Null `o23_scope` preserves generic strict policy behavior, including optional
managed groups. A declared AWS partition, ca-central-1 region and account
require the matching provider region and one same-scope priority-10 group.
Use the same canonical protected IPv4 HOME_NET in both modules, a scoped KMS
key or the AWS-owned key, and DROP or REJECT for stream exceptions. The
350-second default and 60–6000 second range remain. Verify key ownership,
policy, capacity and attachment independently.

O-23 uses TLS_SNI only with `aws:drop_established` then
`aws:alert_established`. This permits handshake processing but fragmented
application data may be dropped before matching. SNI is client-asserted.
This cannot establish DNS-to-IP binding, port restrictions, certificate
validity or resistance to SNI manipulation and ECH. No interception or
resolved-IP validation is enabled. A domain pass may prevent later threat
signatures from inspecting the flow. O-23 excludes managed groups pending
an approved evaluation order. Generic strict policies alone do not qualify.

Evidence (read 2026-12-12): Terraform `aws_networkfirewall_firewall_policy` and
`aws_networkfirewall_rule_group` documentation for provider 6.72.0; AWS Network
Firewall Developer Guide (strict evaluation order, AWS managed domain list and
threat signature rule groups).

Not verified: actual allow and drop behaviour, managed group capacity totals and
cost; nothing was planned, applied or run.
