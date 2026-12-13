# Datadog Security Lake subscriber candidate

Source only. No operational writer is assigned. Terraform must never manage
this HTTPS subscriber or its notification. Computed endpoints and ordinary
sensitive authorization fields persist in state. Existing SQS ownership
stays separate. This candidate creates neither IAM roles nor policies.

## Interface and stages

Design syntax only, with no execution authorized here:

```text
configure_datadog_subscriber.py [plan] [--config PATH]
configure_datadog_subscriber.py create-subscriber --config PATH
configure_datadog_subscriber.py create-notification --config PATH
```

The default offline plan reads the synthetic example. Only strict UTF-8 JSON
up to 64 KiB with the exact example fields is supported. Null external inputs
produce EXTERNAL_INPUT_REQUIRED. OFFLINE_PREVIEW means metadata is complete,
without checking identity, authority or live state. No network or SDK is
needed. The site and selected version 2.0 source names are the only displayed
configuration values. Keep actual operator metadata outside the repository.

Both creation modes are blocked before reading operator files or credentials.
ACTIVATION_ALLOWED is fixed false and trusted_context also refuses every
operation. There is no override. Future integration requires all of the following.

- O-13/O-21 assignment of a single writer for both objects, the existing
  operator guard, fresh scoped selection and Handoff, operation-specific
  approval, expiry and revocation, exclusion of concurrent writers and
  independent caller role and client binding. Each stage needs its own approval.
- Confirm the producer account, region, active native sources, actual bucket,
  non-rollup scope, reviewed vendor principal and account-link External ID.
  Shared accounts need explicit owner separation. Require Cloud SIEM and Log
  Management, native field mapping and disjoint event coverage. Never fall back
  to duplicate CloudTrail collection. Deduplicate notifications and records.
- Approved pinned boto3/botocore tooling, short-lived operator session,
  verified regional TLS endpoints, private egress controls and scoped IAM.
  B11 must establish exact EventBridge destination trust, invoke permissions,
  PassRole and Secrets Manager/KMS rights. No proxy or custom endpoint.

The subscriber stage inspects regional conflicts and requires approval even
for nonoverlapping subscribers. Matching names grant no ownership. Creation
returns only status and UUID. Record ownership independently through the
approved process before any notification stage. Fresh identity, tags and
scope checks can establish OWNED_SUBSCRIBER_MATCH only for a recorded ID.

The notification stage requires a ready S3 subscriber, independent fresh
absence evidence and exclusive access. An existing endpoint or inconclusive
status requires EXISTING_NOTIFICATION_REVIEW_REQUIRED. Read one AWSCURRENT
SecretString with the sole api_key field in memory only after approval.
The site selects a fixed Datadog POST target. No key belongs in Terraform,
arguments, environment, local files, logs or evidence. Review AWS request,
service event and SDK logging for credential exposure before activation.
Block activation on leakage. EventBridge connection storage in service-owned
Secrets Manager is expected. NOTIFICATION_CREATED_UNVERIFIED cannot establish
delivery or key equality.

No automatic retries, adoption, updates, rollback, deletion or SQS conversion.
Timeouts, conflicts or ambiguous write responses mean UNKNOWN_RESULT and
require independent reconciliation before another mutation. Rotation,
replacement and drift recovery need separate approval and implementation.
GetSubscriber cannot prove the configured key.
