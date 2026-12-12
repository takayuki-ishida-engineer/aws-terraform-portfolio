# sample-api application (pre-implementation, unverified)

Source of the application image for [`kubernetes/apps/sample-api`](../../kubernetes/apps/sample-api/README.md).
It implements that README's application contract. It was written in pass 6 and has not
been built, tested, scanned or pushed. It is a candidate, not a released artifact.

| Contract item | Implementation |
| --- | --- |
| Port 8080 `http` | JDK `HttpServer`, fixed pool of 16 threads, GET/HEAD only (405 otherwise) |
| `/healthz/live` | Always 200 while the process serves |
| `/healthz/ready` | 503 during shutdown, when `/mnt/secrets/app-config` is missing or empty (`APP_SECRET_REQUIRED=true`, default), or when the database check fails; 200 otherwise |
| `/metrics` | Prometheus text 0.0.4; the `route` label comes from a fixed set, so paths never create series |
| Writable `/tmp` only | `-Djava.io.tmpdir=/tmp`; nothing else is written |
| Secret file | Presence check only; the content never reaches logs or responses |
| Database | Optional (`DB_HOST`): IAM authentication token from `RdsUtilities` with the default credential chain (EKS Pod Identity), TLS `sslmode=verify-full` with the Amazon RDS CA bundle, 5 s login timeout, result cached 15 s. One connection is reused for at most 10 minutes (IAM tokens are valid for 15) and re-opened with a fresh token when older, invalid or after a failure; closed on shutdown (pass 7). The master secret is never used |
| Shutdown | SIGTERM fails readiness, then drains for 20 s (below `terminationGracePeriodSeconds: 30`) |
| Image user | Numeric `65532:65532` (distroless `nonroot`) |
| APM | DEV overlay `instrumentation.opentelemetry.io/inject-java` (Application Signals) works with this Java runtime through `JAVA_TOOL_OPTIONS`; no agent is bundled |

## Environment

| Variable | Default | Notes |
| --- | --- | --- |
| `PORT` | `8080` | Must stay 8080 for the manifests |
| `APP_SECRET_FILE` | `/mnt/secrets/app-config` | CSI mount (`components/secrets-aws` or `secrets-vault`) |
| `APP_SECRET_REQUIRED` | `true` | `false` only for local runs without a mount |
| `DB_HOST`, `DB_PORT` (5432), `DB_NAME`, `DB_USER`, `AWS_REGION` | unset | Non-secret; from the database root's client hand-off. `DB_USER` is the IAM-auth database user |
| `DB_SSL_ROOT_CERT` | the RDS global bundle under `/opt/app/rds-ca/` | Baked into the image |
| `OTEL_SERVICE_NAME`, `OTEL_RESOURCE_ATTRIBUTES`, `DEPLOYMENT_ENVIRONMENT` | set by `components/tracing` | Read by the injected OpenTelemetry Java agent, not by the application code (pass 7) |

## Versions and reasons

Read from Maven Central metadata on 2026-12-12: AWS SDK for Java 2 BOM 2.60.4 (`rds`
signer only, URL-connection HTTP client instead of Netty to keep the image small),
PostgreSQL JDBC 42.7.15, JUnit 6.1.3, compiler plugin 3.16.0 (the 4.x line is beta),
surefire 3.6.1, shade 3.6.2, enforcer 3.7.0 (dependency convergence). Java 21 LTS.

## Before adoption (later verification stage)

- Pin both base image digests and the RDS CA bundle checksum (`REQUIRED_*` in the
  `Dockerfile`; the build fails until then).
- `mvn verify` (tests in `src/test`), dependency review, Trivy image scan, SBOM and
  keyless Cosign signature through `cicd/github-actions/image-supply-chain.workflow-candidate.yml`.
- Register the image digest and provenance under the `synthetic-app` purpose of the
  A6 contract (`scripts/supply-chain/m2a-image-contract.json`, currently BLOCKED).
