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
- A aliases to the IPv4 CloudFront distribution;
- deduplicated ACM DNS validation records;
- an Amazon-only CAA record;
- optional query logging to a us-east-1 log group;
- DNSSEC with a PROD design default; the `check` block reports a missing key.

`route53_dns` must stay null (validation), so the Closed Draft activation of this root
is unchanged. The certificate owner supplies ACM records. The composed distribution alone
supplies the viewer target.

## Edge reference candidates (08C-1)

The synthetic distribution stays disabled with IPv6 explicitly false.
`edge_distribution_reference_candidate` exposes the distribution identity,
hosted zone, aliases, IPv6 setting and configured origin when present.
`waf_reference_candidate` separates Regional and global ACL ARNs.
`dns_reference_candidate` reports zone, query logging and viewer and origin
alias names. All three are BLOCKED scoped projections outside edge-ref.

`route53_dns` remains null-only. Nonempty viewer_names must match all
distribution aliases with unique dot-to-hyphen keys and the fixed CloudFront
zone. Optional `api_origin_ref` carries the API candidate scope and origin
for the regional-rest A record. The existing `preimpl_route53_dns` includes
`api_origin_alias_fqdns`. No raw alternate distribution target is accepted.
The PROD DNSSEC check is advisory. Parent delegation, query log resource
policy and DNSSEC signing key ownership remain external (B08G, O-27).

### DNS and ownership order

One DNS owner first handles zone delegation and ACM validation with an
empty viewer list. Issue certificates separately. Bind network, ingress,
logs CMK and versioned truststore before the API stage and Regional custom
domain. Publish its A alias before CloudFront uses that origin. Bind the
distribution and global WAF before publishing viewer aliases. The custom
domain remains the origin Host/SNI. The Regional alias target is never a
viewer invocation URL. The default execute-api endpoint stays disabled.

Edge owns ACL creation. API owns the actual Regional stage association.
Keep the edge producer's `regional_rest_stage_arn` empty for this route.
The historical synthetic association must never share the stage. B09/B10
must bind selection, provenance and exclusive ownership across these steps.
The separate JSON integration fixture cannot own the actual HCL stage.

Viewer TLS, CloudFront origin mTLS, backend TLS MUTUAL and STRICT mesh mTLS
have independent trust boundaries. AWS documents origin mTLS for API Gateway.
The custom domain must request and validate the client certificate. B08F/B11
must establish issuance, rotation, clientAuth EKU, chain, CA exclusivity,
hostnames and versioned PEM access including S3 and KMS permissions.
Imported or private-CA server certificates require ownership verification.
No private material enters Terraform. O-10 remains open because stage
client certificate presentation over VPC Link V2 is unverified. A missing
certificate must fail the handshake. No weaker transport or public fallback.
