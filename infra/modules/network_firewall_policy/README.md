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
passes its ARN here. The Closed Draft `network_firewall` module is unchanged: it
builds its own default-order policy and admits only the offline fixture. Patch
candidate `docs/preimplementation/ci-patches/0004-network-firewall-policy-arn.patch`
shows how it would accept `firewall_policy_arn` instead, after authorization.

Behaviour notes: with `aws:drop_established`, TCP and TLS handshakes reach the
stateful engine so the SNI and Host allowlist can match; established flows that no
pass rule matches are dropped and alerted. Non-HTTP(S) egress is dropped unless a
customer rule group passes it. A pass-by-default policy is rejected by validation.

Evidence (read 2026-12-12): Terraform `aws_networkfirewall_firewall_policy` and
`aws_networkfirewall_rule_group` documentation for provider 6.72.0; AWS Network
Firewall Developer Guide (strict evaluation order, AWS managed domain list and
threat signature rule groups).

Not verified: actual allow and drop behaviour, managed group capacity totals and
cost; nothing was planned, applied or run.
