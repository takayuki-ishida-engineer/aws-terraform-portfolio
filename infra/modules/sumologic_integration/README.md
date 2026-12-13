# sumologic_integration (pre-implementation, pass 11)

This module holds Sumo Logic's side of `siem = sumo_logic_cloud_siem`. The in-cluster
collection is `kubernetes/gitops/alternatives/siem/sumologic-values.template.yaml`.

| Resource | Purpose |
| --- | --- |
| `module.role` | `<project>-<env>-role-sumologic`. It trusts Sumo Logic account `926226587429` with external ID `<deployment>:<accountId>` (Sumo Logic documentation). It reads only the CloudTrail prefix and decrypts only through S3 |
| `sumologic_collector` | Hosted collector `<project>-<env>-collector` (UTC) |
| `sumologic_cloudtrail_source` | CloudTrail objects through `AWSRoleBasedAuthentication`. No access key. Includes source-level Cloud SIEM forwarding and system CloudTrail parser |
| `sumologic_partition` | `<project>_<env>_security`: 365-day retention |
| `sumologic_monitor` × 3 | Root user activity, CloudTrail tampering, KMS key deletion. Critical above 0 over 15 min, checked every 5 min |

## Effective configuration

| Setting | Value | Source | Reason |
| --- | --- | --- | --- |
| Retention | 365 days | Module Default | Yearly audit look-back. Effective only with variable-retention accounts |
| Scan interval | 300000 ms | Module Default | Provider default |
| Evaluation delay | 5 min | Module Fixed | CloudTrail delivery latency |
| HTTP sources | none | Module Fixed | Their URLs are credentials, and would be stored in Terraform state |

External inputs:
- the Sumo deployment and organization ID;
- `SUMOLOGIC_ACCESSID` and `SUMOLOGIC_ACCESSKEY` in the operator environment;
- the CloudTrail bucket, prefix and key, taken from the security-baseline root.

NOT_VERIFIED:
- the parse expressions against the CloudTrail JSON as ingested;
- Cloud SIEM entitlement and tenant mapper. Native CSE rules remain unimplemented.

## Cloud SIEM ingestion and activation boundary

The CloudTrail source supplies `_siemForward = "true"` and
`_parser = "/Parsers/System/AWS/CloudTrail"` as source fields. These configure
forwarding to Cloud SIEM and the vendor's CloudTrail system parser. They do not
create native Cloud SIEM Match Rules, guarantee records or signals, or authorize
activation. Existing three log monitors remain Sumo Logic platform monitors.

Cloud SIEM entitlement, the existing mapper/record identity fields and the
account/environment boundary must be established before activation. Native
rules, Signal routing, Security Lake ingestion and possible duplicate detection
remain separate implementation gaps.

**State boundary — ACTIVATION_BLOCKED:** the v3.5.1 polling source provider
schema includes a computed `url`, and the provider writes the returned URL to
state. The URL is documented as an SNS notification endpoint. Role-based AWS
authentication avoids AWS access keys, but does not prove this returned URL is
non-secret. Do not create, refresh, import or apply the source until the URL's
credential semantics and a compliant provisioning strategy are resolved. Never
output or log it. Marking an output sensitive or omitting an output does not
remove a provider-computed value from state.
