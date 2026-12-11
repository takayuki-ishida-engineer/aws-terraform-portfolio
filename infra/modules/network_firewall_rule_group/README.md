# network_firewall_rule_group (pre-implementation, local branch)

Stateful domain ALLOWLIST rule group for the protected egress path of the
distributed inspection model (`infra/modules/vpc` inspection tier). Its ARN feeds the
Closed Draft `network_firewall` module (`configuration.rule_group_arn`) through the
`network-protection` root.

| Setting | Value | Source |
| --- | --- | --- |
| Name | `<prefix>-nfw-egress-allowlist` | Module Fixed |
| Type / generated rules | `STATEFUL` / `ALLOWLIST` | Module Fixed |
| `allowed_domains` | required; reviewed list, leading dot for subdomains | Root Override (required) |
| `home_net_cidrs` | required (VPC or protected subnet CIDRs) | Root Override (required) |
| `target_types` | `TLS_SNI`, `HTTP_HOST` | Module Default |
| `capacity` | 1000 | Module Default |
| `kms_key_arn` | `null` (AWS owned key) | Module Default |

Output: `rule_group_arn`. Environment candidates: `examples/`.

Limits: the allowlist filters HTTP and HTTPS (SNI) only; non-HTTP(S) egress follows
the firewall policy defaults. Encrypted Client Hello or SNI-less TLS cannot be
matched by domain. The reviewed domain list is an environment input; none is assumed.
