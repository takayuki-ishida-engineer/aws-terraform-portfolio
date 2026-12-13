# Settings classification (pre-implementation passes 7 and 8, local branch)

Every remaining placeholder, `REQUIRED_*` pin, `TBD` and `null` in the
pre-implementation assets falls into one of the classes below. Values that can be
derived from an official source or from the design were chosen in pass 7 or earlier
passes. Nothing here activates anything. Closed Draft activation controls and
intentional safety nulls (class E) are **not** unimplemented values and were not
changed.

| Class | Meaning | Who resolves it |
| --- | --- | --- |
| A | Chosen from an official source (vendor documentation, release endpoint, reviewed lock) | Done; change when the source changes |
| B | Chosen by design (architecture, Technology Selection default, module validation) | Done; change with a design decision |
| C | Allocated only in the real environment (account IDs, IPAM ranges, ARNs and IDs of applied resources, DNS names) | Owner / operator at environment creation; placeholders fail validation |
| D | External contract input (vendor endpoint, tenant, credential, licence) | Owner and vendor; secret values never pass through Terraform (approach A) |
| E | Intentional safety null or Closed Draft activation control (M2a `== null`, `activation = BLOCKED`, `enable_* = false`) | A separate Owner activation decision; never "filled in" |
| F | Version or digest pin that needs the official artifact and checksum at adoption | The adopting change, from the vendor release page |
| G | Adoption approval: the value is designed, but choosing it changes risk, cost or an irreversible control (pass 8) | Owner decision |
| H | Out of scope: deliberately not set (AGENTS.md, MASTER_POLICY section 15) | Not resolved in this portfolio |

Pass 8 category names map to these classes: official specification = A; design
decision = B; external environment input = C; external vendor specification = D and F
(F when it is an artifact pin); adoption approval = G; intentional safety null = E;
out of scope = H. Choosing a candidate version (A, F) is separate from formal
supply-chain closure, which still needs the reviewed lock and checksum change.

## A. Chosen from official sources

| Setting | Value | Source | Environment difference / change condition |
| --- | --- | --- | --- |
| Kubernetes client in CodeBuild and the developer image | 1.35.12, SHA-256 `8f92535a…09917e6` | `dl.k8s.io/release/stable-1.35.txt` and its `kubectl.sha256` (read 2026-12-12) | Same everywhere; follows the platform `kubernetes_version` (1.35) |
| Helm in CodeBuild and the developer image | 3.22.1, archive SHA-256 `896cf636…dd6da0ea` | `kubernetes/dependencies.lock.json` (reviewed, `checksum_url` on get.helm.sh) | Same everywhere; follows the lock |
| AppDynamics OTLP export | OTLP/HTTP only, `otlphttp` exporter, header `x-api-key`, resource attributes `appdynamics.controller.account/host/port(443)`, `service.name`, `service.namespace` | help.splunk.com AppDynamics SaaS 26.11.0 (read 2026-12-12) | Route `otis_direct` DEV only (OTIS ends 2027); `otig_gateway` STG/PROD |
| RDS IAM token lifetime and connection renewal | token 15 min; connection reused at most 10 min | RDS IAM database authentication documentation | Same everywhere |
| Amazon Time Sync endpoint | `169.254.169.123` | EC2 documentation | Same everywhere |
| GitHub OIDC issuer and audience | `https://token.actions.githubusercontent.com`, `sts.amazonaws.com` | GitHub OIDC hardening guide, IAM user guide | Same everywhere |
| Build image of the sample application (pass 8 candidate) | `maven:3.9-eclipse-temurin-21@sha256:99e61abc…f8278320` (OCI index) | hub.docker.com tag API (last_updated 2026-09-26, read 2026-12-12) | Same everywhere (built once in DEV); the tag moves, so it is re-read at adoption |
| EBS CSI volume tags | `tagSpecification_N` `key=value` parameters | aws-ebs-csi-driver `docs/parameters.md` (read 2026-12-11) | Same; values per environment |
| AWS Backup continuous backup retention ceiling | 35 days | AWS Backup point-in-time recovery limits | Module validation |
| Sigstore endpoints for keyless verification | `rekor.sigstore.dev`, `fulcio.sigstore.dev`, `tuf-repo-cdn.sigstore.dev` | Sigstore public-good instance | Same everywhere (firewall allowlist input) |

## B. Chosen by design

| Setting | DEV | STG | PROD | Reason |
| --- | --- | --- | --- | --- |
| VPC CIDR | 10.40.0.0/16 (committed) | 10.41.0.0/16 | 10.42.0.0/16 | Non-overlapping per environment so peering, Transit Gateway or VPN can be added; **must still be confirmed against the real IPAM / corporate ranges (class C check)** |
| Inspection subnets | — | 10.41.20.0/28, 10.41.20.16/28 | 10.42.20.0/28, 10.42.20.16/28 | One /28 per AZ is the documented firewall endpoint subnet size |
| Database subnets | — | 10.41.30.0/24, 10.41.31.0/24 | 10.42.30.0/24, 10.42.31.0/24 | Two AZs (Multi-AZ Aurora) |
| Node groups | 1 AZ, t3 | m6i.large 2/2/4 per two AZs | m6i.xlarge 2/2/6 | Capacity and AZ resilience grow with environment |
| sample-api replicas / HPA / PDB | 1 / 1-3 / maxUnavailable 1 | 2 / 2-6 / minAvailable 1 | 3 / 3-12 / minAvailable 2 | Availability during voluntary disruption |
| Log retention (CodeBuild, adapter, host logs) | 30 d | 90 d | 365 d | Audit horizon per environment |
| Event adapter | dedupe TTL 3600 s, redrive 5, DLQ 14 d, HTTP timeout 5 s, batch 10 / 5 s, concurrency 2 | same | same | Bounded retry and duplicate suppression; endpoint rate limits are class D |
| AppDynamics sampling | 100 % | 10 % | 10 % | Cost and volume; Owner may adjust by volume |
| AppDynamics export collector | 2 replicas, queue 2000 | 2 replicas, queue 2000 | 3 replicas, queue 5000 | Survives one Pod loss; buffers during short vendor outages |
| CodeBuild | SMALL, 20 / 60 min, one concurrent build | same, CMK | same, CMK | Verify and deploy only |
| Promotion | none (build here) | from DEV | from STG | Build once, promote the same digest |
| Developer access schedule | Mon-Fri 08-19 America/Toronto (candidate) | none | none | Developer access is DEV-only |
| Encryption keys | AWS managed / AWS owned | customer managed | customer managed | Key ownership in STG/PROD |
| Backup daily retention (pass 8) | 7 d | 14 d | 35 d | backup-recovery.md section 3 |
| Backup monthly retention | none | none | 365 d | Yearly look-back for PROD |
| State bucket continuous backup | none (versioning) | 14 d | 35 d | S3 point-in-time restore |
| Recovery point deletion deny | off | on | on | Cleanup in DEV, protection elsewhere |
| Backup schedule / windows | 05:00 UTC, start 60 min, completion 8 h (monthly 12 h) | same | same | Outside the business-hours scheduler window |
| Elasticsearch SLM retention | 14 d | 14 d | 35 d | Matches the snapshot tier |
| Release history kept per environment lock | 10 | 10 | 10 | Matches Helm `--history-max 10` |
| GitOps notifications | errors to Alertmanager | errors + release info | errors + release info | Audit trail of releases |

## C. Real-environment allocation (not invented)

AWS account IDs per environment; confirmation that 10.41/16 and 10.42/16 are free in
the organisation's IPAM; firewall HOME_NET where it differs from the VPC CIDR
(Architecture 01 "CIDR TBD", `infra/modules/vpc/README.md`); IDs of applied resources
passed by typed hand-off (VPC, subnets, cluster, topics, keys, roles); DNS names and
certificates; operator CIDRs; GitHub environment names and reviewers (Owner settings).

## D. External contract inputs

| Item | Needed from |
| --- | --- |
| AppDynamics controller account, host, OTLP endpoint (region), API key Secret, OTIG package | Splunk AppDynamics tenant owner |
| BMC Helix event endpoint, authentication flow, payload mapping, rate limits | BMC tenant owner (documentation refused automated access) |
| Datadog, New Relic, Splunk Observability, Sumo Logic, SolarWinds tokens | Vendor tenants, stored as named Kubernetes / Secrets Manager secrets |
| SonarQube server URL and token; Artifactory host, user and read token | Owner |
| Sample application base image digests, RDS CA bundle checksum | Image owner at adoption (class F) |

## E. Intentional safety nulls and activation controls (unchanged)

Every pre-implementation root input behind an M2a `== null` validation (observability,
data-warehouse, platform-addons, ops-automation, network protection, developer-access
`instance_schedule`, registry `delivery`, network `inspection` / `database_tier`);
`new_purposes = []` (A6); `technology_selection.activation.activation_permitted = false`;
`m2a-ami-contract.json` (A5 BLOCKED); EventBridge Scheduler schedules created
`DISABLED`; `allow_internet_https = false`; DEV `delivery.promotion = null`.

## G. Adoption approval (pass 8)

Vault Lock mode and bounds (governance recommended for PROD; compliance is
irreversible); restore testing schedules (cost of restored copies); Audit Manager
framework (needs AWS Config recording); candidate patch 0013 (Core artifact bucket
noncurrent expiry, 30-3650 days to be chosen); activation of any M2a input (class E
until decided); the release-writer CI job permissions (`contents: write`,
`pull-requests: write`).

## H. Out of scope

Cross-Region and cross-account backup copies, logically air-gapped vaults, DR
orchestration (AGENTS.md); measured RPO/RTO and real restore drills (no real AWS);
real AWS/EKS deployment of any value here.

## F. Pins at adoption

Pass 11 status: the workflow candidates pin Cosign, Trivy, Checkov, Skopeo and the
SonarQube scanner by official image digest (`cicd/tool-images.lock.json`) and use no
third-party action (`REQUIRED_SHA_PIN` is gone); the dbt image has a hash-locked
wheel-only lock (`images/dbt/requirements.lock`). Still open: the Cosign binary version
and checksum in the CodeBuild deploy buildspec (release checksums are on
github.com/sigstore, outside the pass 11 GitHub scope); k9s and PostgreSQL client in the developer image; sample-api
runtime image digest (`gcr.io/distroless/java21-debian12:nonroot`, not readable from
the gcr.io tag list in pass 8) and the RDS CA checksum (computed at adoption from
`truststore.pki.rds.amazonaws.com/global/global-bundle.pem`, which AWS rotates, so the
checksum changes with the bundle; not fetched here because this pass makes no request
to AWS endpoints); snapshot-controller and EBS CSI add-on versions
(`aws eks describe-addon-versions` for the cluster version); Alertmanager Service name
of the kube-prometheus-stack release; Elastic Stack version for the IRSA repository
mount; Packer source AMI and RPM manifest (A5); the `ansible.posix`
collection; AppDynamics OTIG image (vendor download portal).
