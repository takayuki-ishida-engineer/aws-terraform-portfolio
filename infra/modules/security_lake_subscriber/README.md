# AWS Security Lake S3/SQS subscriber candidate

For a newly approved Elastic Security or Splunk Enterprise Security reader
only. No parent integration, source enablement, queue management, parser or
credentials are included. AWS native security, audit and retention remain
independent. Security Lake OCSF/Parquet requires a compatible reader and
mapping. A CloudWatch Logs JSON or generic HTTP Firehose route cannot decode
it by assumption.

## Parent contract

After separate PR-S and protected source approval, bind the existing
security_lake module through the security stack and DEV security-baseline
root. Preserve fixture and operational gates. Do not create a parallel root.

1. Derive one SIEM from canonical selection. Pass scope (catalog project,
   dev/stg/prod environment, aws partition, lake account_id and ca-central-1).
   Null configuration yields an empty subscriber_candidate map.
2. At lake-ready, match data_lake_arn exactly to the parent's actual lake.
   Use direct module references within a root and approved security-lake-ref
   and vendor-destination-ref contracts where cross-root binding is needed.
   ARN validation alone cannot bind the regional API to a lake. Add explicit
   parent module depends_on for the lake and enabled sources.
3. Confirm the enabled subset of CLOUD_TRAIL_MGMT, VPC_FLOW, ROUTE53 and
   SH_FINDINGS, AWS source version 2.0 and actual OCSF compatibility. Pass
   those source_names, vendor, reviewed subscriber_account_id and non-secret
   STS external_id. Verify reader identity, service-managed role, SQS, S3
   prefixes and KMS policies. Organization coverage remains pending O-09.
4. Review deterministic name collisions before creation. Both resources
   prevent destruction. Changing selection or removing sources requires
   separate retention and retirement approval.

The candidate entry reports vendor, lake, subscriber ID/ARN/status, role,
bucket, sorted sources, version and SQS mode. notification_endpoint contains
only same-scope sqs_arn and sqs_url. Any other response blocks the receipt.
Provider-computed subscriber_endpoint persists in state before output checks.
Never switch to HTTPS, adopt existing subscribers, or import or refresh an
HTTPS subscriber here. Provider response and state scope are NOT_VERIFIED.
No output establishes delivery or readiness.

## Vendor continuation for B06B/B06C

- [Elastic Security](https://www.elastic.co/docs/reference/integrations/amazon_security_lake)
  uses Elastic Agent and an ingest pipeline. Confirm package version, license,
  ECK/Fleet ownership and workload identity. Reconcile the documented OCSF
  v1.1.0 package and dedicated stream with actual records, CF-32 roles and
  KQL. Avoid duplicate raw CloudTrail and Elastic Cloud substitutions.
- [Splunk ES](https://splunk.github.io/splunk-add-on-for-amazon-web-services/SecurityLake/)
  needs the AWS Add-on SQS-based S3 Parquet input. Require a supported
  temporary role reader or owned adapter with scoped SQS/S3/KMS access and
  External ID intact. No static keys. Bind the security index, sourcetype,
  CIM and native ES correlations separately from generic saved searches.
- [Datadog](https://docs.datadoghq.com/integrations/amazon-security-lake/)
  requires site-specific HTTPS and DD-API-KEY under separate runtime secret
  custody outside Terraform. Implement a SIEM-only AWS integration with
  metrics off and scoped bucket, prefix and KMS reads. Reconcile the shared
  data-plane deny through approved access. No blanket S3 grants or SQS fallback.
- [Sumo Logic](https://www.sumologic.com/help/docs/send-data/hosted-collectors/amazon-aws/amazon-security-lake-source/)
  requires the subscriber role before vendor Source creation, then secure
  HTTPS notification binding through an externally owned API process.
  Keep generated URLs out of Terraform, state, logs and outputs. No placeholder
  endpoint or overlapping direct CloudTrail. Bind CSE after source mapping.
