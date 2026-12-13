# Sumo Logic CloudTrail source candidate

**ACTIVATION_BLOCKED / NOT_VERIFIED.** This complementary polling source is
outside Terraform. The provider's computed SNS URL is potentially sensitive.
Its authentication semantics remain unresolved. Never expose or persist it.
No state migration, source adoption, SNS subscription or live operation is
authorized. Prior Terraform ownership requires separate migration approval
and state custody review before assigning a single external writer.

## Offline intent

The default plan reads the synthetic example and reports
`EXTERNAL_INPUT_REQUIRED`. A complete non-secret `--config` can preview
create or reconcile intent without authentication, network access or a
remote comparison. The 64 KiB JSON contract matches the Terraform candidate
output. Collector and owned source IDs are positive decimal values. Keep
actual handoffs outside Git. No URL, credential or activation field belongs
in this input. The API candidate supports only ca, us1, us2 and eu.

## Future ownership contract

The fixed `ACTIVATION_ALLOWED = False` gate rejects apply before credentials,
client creation or network access. Future use requires separate approval,
an explicit validated handoff and exclusive ownership. Only the operator
environment supplies `SUMOLOGIC_ACCESSID` and `SUMOLOGIC_ACCESSKEY` for
Basic authentication. The client uses verified HTTPS, fixed deployment
origins, no proxy or redirects, a 30-second timeout, a 2 MiB response
limit and at least one second between requests. Never log request or
response content. The client writes no credentials, endpoints or state.

The [Source API](https://www.sumologic.com/help/docs/api/collector-management/source-api/)
candidate checks the hosted collector ID and derived name, then lists
sources and refuses incomplete inventories. Without an owned ID, a name
collision blocks creation. A single POST requests a paused CloudTrail
poller with the exact bucket, prefix, role ARN, scan interval, SIEM
forwarding and system CloudTrail parser. Only status and source ID are
returned on success. Record that ID through an approved handoff. An
uncertain result requires operator reconciliation before another attempt.
There is no automatic retry.

With an owned ID, the exact name and ID must agree in the inventory.
A detail GET must match the complete managed configuration, including
paused state and authentication fields. Only an exact match yields
`NO_CHANGE`. Drift or conflicting settings stop processing. There is no
PUT, DELETE or resume path. A full field-preserving update contract with
ETag handling or separately approved manual resolution remains pending.

Security Lake is the planned primary path in B06. Do not duplicate raw
CloudTrail scope without approved routing and deduplication. Licensing,
record mappings and B10 readiness evidence remain prerequisites.
