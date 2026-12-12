# DEV edge draft

This root composes `waf_web_acl`, `cloudfront_distribution`. Its input and output contracts are in [main.tf.json](main.tf.json) and [operator-contract.tf.json](operator-contract.tf.json).

| Value | Effective configuration | Source |
|---|---|---|
| Region and scope | DEV, ca-central-1, synthetic committed account | Root override in `terraform.tfvars` |
| State | Local and per-root | Root fixed in `backend.tf` |
| Tool declarations | Terraform 1.17.0 and AWS Provider 6.72.0 | Root fixed in `versions.tf` |
| Resource configuration | Null | Root fixed for the draft in `features.auto.tfvars` and validation |
| Operator contract | Typed optional input; unresolved values require scoped evidence | Root input |

Terraform supplies the default project, environment and managed tags. Child modules supply resource-specific Name and service tags on supported resources.

The root remains an offline candidate. Provider lock adoption, real scope binding and any use requiring the operator workflow remain subject to Q3 and the original gates.

Pass 6 (pre-implementation, unverified): the root `configuration` type now matches the
`infra/stacks/edge` contract (`cloudfront_distribution.origin_client_cert_arn`, the
origin mutual-TLS client certificate, and the optional `waf_web_acl.viewer_host`).
The earlier type omitted both, so the typed null could not convert to the stack input.
The value stays null under the same validation; no resource is enabled.

Pass 9 (pre-implementation, unverified): `preimpl-route53-dns.tf` adds the public DNS
leg of the viewer path (Users -> Route 53, DNS only) through
[`route53_dns`](../../../../modules/route53_dns/README.md). It covers:
- a created or existing public zone;
- A/AAAA aliases to the CloudFront distribution;
- deduplicated ACM DNS validation records;
- an Amazon-only CAA record;
- optional query logging to a us-east-1 log group;
- DNSSEC with a PROD design default; the `check` block reports a missing key.

`route53_dns` must stay null (validation), so the Closed Draft activation of this root
is unchanged. The distribution domain and the validation records are environment
inputs; they are never guessed.
