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
with `CERT-RETIRE` and step `orphan`: its tags, its fingerprint and its use are checked, never the tag alone.

## Revocation

API Gateway does not check whether a client certificate was revoked. **One certificate alone cannot be refused before it
expires.** Its CA can be refused. The origin client CA issues certificates for CloudFront only, at most the one in use and
its successor, so a new CA replaces both. The means are short lifetimes and the versioned truststore:

1. Stop the rotation (control record `operations` = `stopped`).
2. Create a new origin client CA beside the old one and issue a certificate from it (`authorities` and `previous_ca_pem` of
   the truststore keep both CAs).
3. Switch CloudFront to the new certificate and read it back.
4. Publish a truststore version without the old CA and set this version in the api root. From this moment the old CA and
   all its certificates are refused.
5. For the backend section the same order applies to the CA and the pins of the gateway.

If a private key is exposed, step 4 comes first. The API is then unavailable until step 3 is finished, which is the safe
side.

Until step 4 is active, the old certificate is still accepted. How long that takes is not measured. In that time every
request still needs an access token with its scope and passes the web ACL, and the execute-api endpoint stays disabled.

AWS describes a Lambda authorizer as the place to check a single certificate. It is not used here: a method has exactly one
authorizer, and the user pool authorizer checks the token. A function that does both would be a design of its own.

**The requirement to refuse one certificate is therefore not met.** The switch of the CA and short lifetimes do not replace
it, and accepting the risk does not close it. The boundary of the security baseline keeps `PCA_REVOCATION_DESIGN_PENDING`
until the design is decided.

## Open points

- AWS does not document that the stage presents its client certificate over a VPC link V2 (O-10). The gateway requires it,
  so the call fails closed if it is not presented. Only a readback can decide this.
- Domain names and the DNS zone are external inputs (D-06, D-08).
- `x509.py` needs the pinned `cryptography` package for arm64 in the function artifact. The offline tests use synthetic
  certificates and do not run it.
