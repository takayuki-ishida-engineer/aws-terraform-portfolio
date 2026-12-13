# sumologic_integration (pre-implementation, pass 11)

This module holds Sumo Logic's side of `siem = sumo_logic_cloud_siem`. The in-cluster
collection is `kubernetes/gitops/alternatives/siem/sumologic-values.template.yaml`.

| Resource | Purpose |
| --- | --- |
| `module.role` | `<project>-<env>-role-sumologic`. It trusts Sumo Logic account `926226587429` with external ID `<deployment>:<accountId>` (Sumo Logic documentation). It reads only the CloudTrail prefix and decrypts only through S3 |
| `sumologic_collector` | Hosted collector `<project>-<env>-collector` (UTC) |
| `sumologic_cloudtrail_source` | CloudTrail objects through `AWSRoleBasedAuthentication`. No access key |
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
- Cloud SIEM (CSE) rule content, which follows once the CSE license is confirmed.
