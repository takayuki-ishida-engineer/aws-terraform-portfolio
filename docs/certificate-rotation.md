# Client certificates of the API path

Three TLS sections, three trust decisions. A certificate of one section is worthless in the others.

| Section | Presents | Verifies | CA |
|---|---|---|---|
| origin-client | CloudFront (certificate in us-east-1) | Regional API domain, truststore with an exact object version | origin client CA |
| backend-client | API Gateway stage | Istio ingress gateway, CA and SPKI pins | backend client CA |
| mesh | workloads | sidecars and gateway | subordinate CA of `private_ca` |

The execute-api endpoint is disabled, so a direct call without the origin certificate reaches nothing. A valid certificate
alone is not enough either: every method needs an access token with its scope.

## Rotation

1. A weekly run issues a new certificate when the one in use has fewer than 60 days left. Nobody uses it yet.
2. The consumer accepts both certificates. For the API domain this is already true, because the CA is the same. The gateway
   gets the second pin by pull request. The digest of the readback goes into `CERT-DUAL`.
3. `CERT-SWITCH` writes the reference parameter. The rotation then prints the reference object (status `READY`, exact
   parameter version, digest of the receipt).
4. The reference object goes to the edge root (`origin_certificate_ref`) or the api root (`certificate_ref`) by pull
   request. Terraform alone changes the distribution and the stage.
5. After the readback of the consumer `CERT-RETIRE` deletes the old certificate. It refuses while any AWS resource uses it.

Rollback before step 5: `CERT-SWITCH` with step `rollback`, then the older reference object. The new certificate is removed
with `CERT-RETIRE` and step `abandon`.

Steps 2, 3 and 5 are approved operations (`docs/approved-operations.md`). Every step writes one receipt that nobody can
change or delete, and each receipt names the digest of the one before it. The older FORMAT 1 receipts stay as they are.

## Differences

A daily run compares receipts, certificates and parameters. A crash between an effect and its receipt, a manual change, an
unknown certificate with the tags of the rotation and an early expiry raise an alarm. Nothing is repaired by itself. The
same operation with a new approval finds a finished effect and only adds the receipt. An unknown certificate is removed
with `CERT-RETIRE` and step `orphan`: its tags, its fingerprint, its use and the reference parameter are checked, never the
tag alone. A certificate that the parameter names stays.

## Origin switch and rollback

In PROD, before writing SSM or completing a missing receipt, cert-switch reads the domain, ledger head and
retirement marker for the selected DER SHA-256 in one TransactGetItems. Rollback selects the old leaf.
The domain must be running, not pending, and at the same positive generation as the head. Received, applied,
head sequence and head applied must agree. The leaf needs an approved slot and no retirement marker.
Missing settings, incomplete reads and conflicting records stop the operation. No proof is read here.

DynamoDB and the SSM write are separate operations. The independent verifier reads again after the switch.
A later revocation can therefore require reconciliation. The authorizer still enforces proof signature and expiry.

## Origin denial and CA retirement

The portfolio has no live authorization path. A disabled production proposal replaces Cognito-only authentication
for the eleven REST methods with a REQUEST authorizer. Its identity source is the origin certificate from API
Gateway plus a verified access token. TLS can still succeed after an individual leaf is rejected at request
authorization. Retiring an ACM object or rolling a parameter back cannot clear a denial.

The external sender durably records the first receipt time, monotonic sequence and request digest before submitting
a KMS-signed request. It pauses its heartbeat on any unknown outcome. It never signs a healthy heartbeat across a gap.
Only the sender writes the separate sender row. Each heartbeat goes through the same authenticated intake as
revocations at least every five seconds. A stalled sender, an unavailable read or a sequence mismatch prevents
renewal. The issuer never acknowledges itself. A retry keeps the original ID, target, leaf, generation, sequence
and first receipt time. Use a fresh signed envelope within the intake window. A saved acceptance is not completion.

The state table uses two keys per origin. The bare domain holds protected control data. Only the proof,
signature and absolute deadline belong under `proof#<domain>`. The registrar must supply a clean control record without
inline proof fields. Never migrate a live item in place, use an inline proof as fallback or authorize a mixed
deployment. The registrar and sender remain external prerequisites. Intake atomically advances the sequence,
marks the target pending and deletes only the separate proof. Each installer rechecks the sender, ledger head
and protected control item in the same transaction that conditionally updates the distinct proof key. The
authorizer reads both items in one transaction, rejects an incomplete or ambiguous pair, then verifies the
signature and its binding to the live control data. No ordinary read or cached response substitutes for this pair.

First application creates the immutable retirement marker and removes only that leaf. A different, valid next
request for the same retired leaf has its own receipt. Require an earlier positive sequence, a consistent original
time, the same marker at commit and an absent leaf in the protected map. The new receipt references the first
sequence and time. In either case atomically consume the next sequence, advance both generations together,
clear pending, reset the ledger pulse and mark the request applied. A conflict, a contradictory marker, a
reappearing retired leaf or an uncertain outcome cannot clear pending by itself. Stop healthy pulses and escalate.
Read back the sender, head, control, proof, receipt and marker before deciding whether to retry the same request.
Never overwrite a marker, skip a sequence or manually clear pending. After completion require a new heartbeat and
a fresh generation-bound proof before any surviving certificate can work.

An independently approved registrar must enforce monotonic generation, lifetime, chain, purpose, serial, registered
DER and CA hashes, two slots and permanent retirement history. No registration or restart principal is provisioned
here. Registration and revocation both invalidate previous proofs. All routes stay closed until a new valid proof.
The two Standard workflows run only in a future authorized environment. Start them five seconds apart, wait ten
seconds per round and replace each after 100 rounds using an independently authorized controller. A missed handoff
never extends the deadline. Observe both lanes, pending requests, clock skew, authorization errors and actual denials.
The 60-second target for new authorization decisions includes 45 seconds of maximum freshness and 15 seconds
for skew and delays. Existing sessions and WAF propagation are separate measurements.

The edge owner controls the regional API web ACL, its emergency block and generation. Only the API owner associates
the stage. Create the blocking ACL before the stage. Verify each association and the first blocking rule independently
before publishing a domain. At first creation check only existing routes. After publication check both direct and
CloudFront access. If renewal, intake or state is suspect, halt issuance and flag the target as stopped.
Ask the exclusive edge operator to enforce the blocking generation and confirm both routes. Recovery requires
reconciled records, a new generation, independent approval, a new proof and readback. Replacing TLS trust for
an issuer incident is a separate operation.

### CA replacement in a separately authorized deployment

1. Stop the rotation (control record `operations` = `stopped`).
2. Create a new origin client CA beside the old one and issue a certificate from it (`authorities` and `previous_ca_pem` of
   the truststore keep both CAs). Prefer distinct subjects. For identical subjects, the client certificate
   must verify under exactly one pinned issuer. Stop the switch on ambiguity or a failed policy check.
3. Switch CloudFront to the new certificate and read it back.
4. Publish a truststore version without the old CA and set this version in the api root. From this moment the old CA and
   all its certificates are refused.
5. For the backend section the same order applies to the CA and the pins of the gateway.

If a private key is exposed, step 4 comes first. The API is then unavailable until step 3 is finished, which is the safe
side.

Until the truststore change propagates, keep the block in place. The backend-client CA and viewer
certificate are outside this control. No real deployment or network verification is permitted here.

### Access token audience in the signed configuration

The exact bytes of auth-config.json must include an explicit aud member. Select its value in the
independently reviewed handoff before packaging the bundle. Use one fixed nonempty resource string
(printable ASCII without whitespace) for resource binding. The token must carry exactly that string.
For an explicitly approved unbound client only, use JSON null in the configuration and require the
claim to be absent from the access token. A missing configuration member, a null token claim,
an array or a different value fails closed. Never derive this choice from the incoming token.
Changing the choice requires new configuration and bundle digests and a fresh signed receipt.

Both modes retain the trusted issuer, fixed RS256 key selection, expiry, access-token type,
client ID and exact scope checks, as well as the independent certificate and control checks.
Synthetic issuer and decoder fixtures do not establish signature validity. Verify both modes
with the pinned offline dependencies before accepting the handoff.
