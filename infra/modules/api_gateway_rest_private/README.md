# api_gateway_rest_private (pre-implementation, pass 10)

REST API private integration over **VPC Link V2**: route resources, Cognito-scoped
methods, HTTPS proxy integrations to the internal NLB, deployment, stage (backend client
certificate, access logs, throttling), Regional WAF association and the Regional origin
domain with inbound mutual TLS. Not planned, applied or tested; the API root input
`rest_private_integration` stays null (M2a).

## Traffic and trust

```text
CloudFront --origin mTLS--> Regional custom domain (truststore version, TLS_1_2, WAF)
  -> REGIONAL REST method (Cognito User Pool authorizer, one access-token scope)
  -> HTTP_PROXY https://<backend.hostname>/... (verify certificate, no skip)
  -> VPC Link V2 ENIs (private app subnets, client SG) -> internal NLB TCP 443
  -> IP target group TCP 8443 -> Istio gateway TLS MUTUAL (client CA + SPKI pins)
  -> application pods (STRICT mesh mTLS)
```

No IGW or NAT is on the path. The three TLS segments are independent controls.

## Effective configuration

| Setting | Value | Category | Source and reason |
| --- | --- | --- | --- |
| VPC link | `aws_apigatewayv2_vpc_link` `<prefix>-vpclink-rest` | Module Fixed | REST private integrations use VPC link V2 (set-up-private-integration.html); immutable, so `create_before_destroy` |
| Link subnets / SG | `vpc_link.subnets` (>= 2 supported AZ IDs), `security_group_ids` | Root Override | AWS AZ ID list for VPC link V2 (ca-central-1: cac1-az1, cac1-az2, checked 2026-12-12) |
| Integration | `HTTP_PROXY`, `VPC_LINK`, `integration_target` = NLB ARN, HTTPS `uri` | Module Fixed | AWS guide passes the LB ARN; the URI sets Host/SNI and the verified name |
| TLS verification | `insecure_skip_verification = false` | Module Fixed | Never disabled |
| Timeout | 29000 ms | Module Default | REST integration maximum without a quota increase |
| Method auth | `COGNITO_USER_POOLS`, one scope per method | Module Fixed | With scopes, API Gateway requires an access token and any one listed scope matches, so tiers are not mixed |
| Identity headers | `X-Authenticated-Subject/Client/Scope` from authorizer claims | Module Fixed | Backend tenant and resource authorization input |
| Stage client certificate | `backend.client_certificate_arn` (ACM) | Root Override | rest-api-acm-client-certificates.html: imported or ACM-managed private certificate; ACM public certificates lack clientAuth since 2025-06-11 |
| Method settings | metrics on, logging ERROR, data trace off | Module Fixed | No body or token logging |
| Throttling | per environment | Root Override | API root matrix |
| Access log | `/<project>/<env>/apigw/rest`, KMS, retention | Root Override | Path-form log group naming |
| X-Ray | on | Module Default | Trace correlation |
| Regional WAF | association when `regional_waf_acl_arn` is set | Root Override | `waf_web_acl` REGIONAL |
| Origin domain | REGIONAL, `TLS_1_2`, mTLS truststore URI + version | Module Fixed / Root Override | Enhanced TLS 1.3 policies cannot enable mTLS |

## Validation

AZ ID membership, NLB (not listener) ARN, ACM (not acm-pca) certificate ARN, same account
and Region, exact backend hostname, explicit methods (no ANY), approved scopes only,
unique path and method, log retention value, REGIONAL WAF ARN.

## Open items

- The ACM client-certificate guide does not say whether the stage certificate is
  presented on VPC Link V2 private integrations. The gateway stays TLS MUTUAL, so the
  failure mode is a refused handshake. If it is confirmed unsupported, the secure
  alternatives are recorded in `docs/preimplementation/pass10-fulfillment.md`; disabling
  verification is never one of them.
- The account-level API Gateway CloudWatch Logs role (`aws_api_gateway_account`) is an
  account singleton and an external prerequisite for access logging.
- A VPC link V2 with no traffic for 60 days becomes INACTIVE and its ENIs are removed;
  the first requests after that fail until ENIs are reprovisioned (AWS guide). The
  Synthetics canary on the API path keeps it active.
