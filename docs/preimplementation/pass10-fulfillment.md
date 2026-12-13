# Pass 10 fulfillment: final design decisions and implementation (R5)

Branch `claude/preimpl-option-c-20261211`, pre-implementation only.
- Nothing here was planned, applied, tested, rendered, installed or reviewed. No
  Terraform command, mock test, Helm or Kustomize render, Kubernetes validation or CI
  run was executed (pass 10 instruction 12).
- Every M2a input added in pass 10 is null by validation, and every Closed Draft keeps
  its activation state. Formal governance stays MASTER POLICY v18.3 with the
  repository controls. No Owner decision, security exception approval, activation or
  gate change is recorded or implied here.
- Protected files are unchanged. Their changes exist only as candidate patches or
  candidate workflows (section "Protected-file candidates").

## Design baseline

| Rank | Source | Use |
| --- | --- | --- |
| 1 | `Portfolio_Architecture_Complete_20261212_R5.drawio`, page 1 | Target architecture: 329 labeled nodes and 128 edges (41 labeled) parsed; the R4 → R5 label difference (30 changed labels) drove this pass |
| 1 | Pass 10 instruction | Ten items below; wins with R5 over older sources |
| 2 | Technology Selection Matrix, Architecture Design Notes, PDFs, detailed specification, task contracts | Cross-check, unchanged decisions |
| 3 | Official AWS, Istio, Sigstore and Argo CD documentation (checked 2026-12-12, cited in the source comments) | Values and limits |
| 4 | Existing source and the pass 9 record ([pass9-fulfillment.md](pass9-fulfillment.md)) | Kept where it already met the design |

## Classification vocabulary (remaining items)

| Class | Meaning |
| --- | --- |
| IMPLEMENTATION_GAP | Source is still missing or incomplete on this branch |
| EXTERNAL_DEPENDENCY | The interface is implemented; a value, system, identity or contract lives outside the repository |
| PROTECTED_INTEGRATION_WAIT | Needs a protected or writer-owned file; a candidate patch or workflow exists |
| ACTIVATION_WAIT | Source done; activation needs an Owner decision (M2a input, Closed Draft, add-on install, selection) |
| VERIFICATION_DEFERRED | Not tested in this pass (instruction 12); for the verification stage |
| ENVIRONMENT_VALUE_DEFERRED | STG/PROD or account-specific value; the parameter exists |

## 1. Results per item

### Item 2: API Gateway REST and VPC Link V2

| Element | Implementation | Value and reason |
| --- | --- | --- |
| REGIONAL REST API, Cognito authorizer, WAF | Core `api_gateway_rest` and `cognito_auth` (unchanged) + new `infra/modules/api_gateway_rest_private` via `api/preimpl-rest-private-integration.tf` (input `rest_private_integration`, null) | The Core API root is reused; the private integration is additive |
| VPC Link V2 | `aws_apigatewayv2_vpc_link` in the private app subnets, restricted to the AWS-published V2 AZ IDs for ca-central-1 (`cac1-az1`, `cac1-az2`); dedicated client SG; create-before-destroy | AWS documents supported AZ IDs per Region; a link goes INACTIVE after 60 days without traffic (runbook note) |
| Integration | `HTTP_PROXY`, `https://<backend_hostname>`, `connection_type = VPC_LINK`, `integration_target` = internal NLB ARN, `tls_config.insecure_skip_verification = false` | REST private integration with V2 uses the NLB ARN as target; verification never disabled |
| Path | Internal NLB TCP 443 → IP target group TCP 8443 → Istio ingress gateway (TLS termination, SPKI) → STRICT mesh mTLS | `private_ingress` and `eks_platform` (unchanged); no IGW or NAT on the path |
| Segments | CloudFront origin mTLS (edge stack), API Gateway → backend TLS with the stage client certificate (ACM ARN), mesh mTLS | Independent segments; each has its own trust anchor |
| Authorization | One scope per method: GET/HEAD → `<id>/read`, POST/PUT/PATCH/DELETE → `<id>/write`, `admin/{proxy+}` → `<id>/admin`; precondition: every route scope is approved | Cognito accepts a token when any listed scope matches, so one scope per method keeps the tiers separate |
| Stage | Access log group (path form, KMS), method settings: logging ERROR, no data trace, throttling; matrix DEV 50/100 req/s 30 d, STG 200/400 90 d, PROD 1000/2000 365 d | Cost and audit grow with the environment |
| Undetermined | Whether API Gateway presents the stage client certificate to a V2 private integration | **OPEN, fail closed**: the backend requires the client certificate, so a missing certificate fails the request; no insecure fallback. No new V1/V2 selection was made |

### Item 3: Cognito

The Core `cognito_auth` module already meets R5: Managed Login v2 with branding,
authorization code only (implicit flow off), public client with
`generate_secret = false`, `enable_token_revocation = true`, an HTTPS callback and
logout allowlist (loopback only through an explicit DEV opt-in), and
`mfa_configuration` ON or OPTIONAL. Password and token lifetimes are validated.
- **PKCE S256.** The client enforces it. Cognito verifies `code_verifier` whenever a
  `code_challenge` was sent, and no user pool setting that requires PKCE is documented
  (checked 2026-12-12). The SPA client requirement is recorded in the API root comment.
  There is no frontend in scope.
- **Scope candidate per environment** (values of `var.scopes` and
  `var.approved_scope_names`): `read` ("Read approved records"), `write` ("Write
  approved records"), `admin` ("Administer approved records").
  - DEV approves read and write.
  - STG and PROD approve read, write and admin once the admin routes are adopted.
  - Admin stays unapproved until an admin client exists.
- **Authorization boundary.** Tenant membership and resource-level authorization stay
  in the application.
- **Not used.** Identity Pool: no browser AWS credentials. M2M client credentials: no
  machine client exists.

### Item 4: Isolated DB subnets

- **`vpc_database_tier`.**
  - New `purpose` token (route table name).
  - `reserved_cidrs`: an overlap precondition against every existing VPC subnet.
  - Optional S3 gateway endpoint association.
  - AZ ID output.
- **Network root.**
  - The database tier is checked against the private, public and firewall CIDRs.
  - No default route, no IGW or NAT association.
- **CIDRs.** Reference 10.40.0.0/16; DB A 10.40.20.0/24, DB B 10.40.21.0/24.
  - These sit outside the app (10.40.1–2.0/24), public (10.40.10–11.0/24) and firewall
    ranges.
  - They appear only as commented examples in `local.auto.tfvars.example`.
  - The real CIDRs are environment parameters.
- **Access.** At least 2 AZs, no public access, and access only from the app security
  group. KMS, TLS and IAM DB auth stay with the existing database modules.

### Item 5: Redshift Serverless

New `infra/modules/redshift_serverless_warehouse`, wired through
`data-warehouse/preimpl-redshift-warehouse.tf` (input `redshift_warehouse`, null).
- **Variants.**
  - Two AZs with EVR off (≥ 3 free IPs per subnet).
  - Three or more supported AZs with EVR on.
  - Preconditions check the AZ count, the subnet size against the base RPU (AWS table:
    4–64 RPU → /27, 128 → /26, 256 → /25, 512 → /24, 1024 → /23) and the S3 prefix list
    that EVR needs.
- **Security, both variants.**
  - `publicly_accessible = false`; port 5439 only from approved security groups.
  - Egress only with EVR (S3 prefix list 443).
  - Namespace CMK; `manage_admin_password` (no password in Terraform).
  - `require_ssl`; user activity logging; log exports.
  - IAM role trusting redshift and redshift-serverless with `aws:SourceAccount`, scoped
    to one S3 prefix; KMS use only via S3.
  - Usage limit.
- **Environment matrix.**

  | Env | Base / max RPU | RPU-hours | Breach action | EVR | Reason |
  | --- | --- | --- | --- | --- | --- |
  | DEV | 8 / 32 | 150 | deactivate | off (2 AZ) | Cost cap |
  | STG | 8 / 64 | 400 | deactivate | on (3 AZ) | Production-like |
  | PROD | 16 / 128 | 3000 | emit-metric | on (3 AZ) | Never stop production queries |

- **EVR-off exception.** The module output `security_exception` reads `REDSHIFT-EVR-OFF-2AZ`,
  `EXCEPTION_REQUIRED`, approval `NOT_RECORDED`. No approval was created.
- **OPEN / NOT_VERIFIED.** Provider 6.72 documentation still says the workgroup needs
  subnets in 3 AZs, so the 2-AZ variant is unverified. Supported AZ IDs are not
  published per Region and are an operator input.
- **Scope.** EKS and the application stay on 2 AZs.
- **Activation.** The single-activation `check` keeps the Closed Draft
  `redshift_serverless` and the new module mutually exclusive.

### Item 6: Istio CNI and add-on image lock

- **istio-cni** values: `chained: true` on the VPC CNI (`/opt/cni/bin`,
  `/etc/cni/net.d`). The image is `${image_ref:install-cni}`; the Istio chart takes a
  value containing "/" as the full reference.
- **Raw OCI indexes.** Eight raw OCI indexes were added under
  `kubernetes/image-manifests/`. Each file's SHA-256 equals its digest, as fetched
  from the official registries.

  | Purpose | Image | Version |
  | --- | --- | --- |
  | install-cni | Istio install-cni | 1.32.0 |
  | cert-manager-controller | cert-manager controller | v1.21.3 |
  | cert-manager-webhook | cert-manager webhook | v1.21.3 |
  | cert-manager-cainjector | cert-manager cainjector | v1.21.3 |
  | cert-manager-acmesolver | cert-manager acmesolver | v1.21.3 |
  | approver-policy | approver-policy | v0.29.0 |
  | privateca-issuer | aws-privateca-issuer | v1.14.0 |
  | policy-controller | Sigstore policy-controller | v0.13.1 |

- **Lock patch.** Candidate patch 0014 adds the eight entries to the existing protected
  lock; there is no second lock mechanism.
  - `common.py` and `validate.py` accept them as optional add-on entries; core entries
    stay mandatory.
- **Values resolution.** New `kubernetes/tools/addon_values.py` resolves
  `${image_repository|digest|ref|tag_digest:<purpose>}` from the lock. It fails closed
  on a missing entry, an unresolved placeholder or a foreign purpose, and renders with
  `--no-hooks`: the only hook is an unpinned post-delete cleanup.
- **PKI separation.** The Private CA (PCA Issuer) signs cluster-internal webhook
  certificates only. The API backend server certificate stays on a publicly trusted CA,
  because API Gateway verifies backends against public CAs.

### Item 7: Supply chain

- **Chain.** Source → build → Trivy scan → CycloneDX SBOM → ECR → Cosign keyless sign +
  SBOM/vuln attestations → release lock PR → Argo CD (or Flux) → policy-controller
  admission.
- **Workflow candidates** (`cicd/github-actions/`):
  - `image-supply-chain` (rewritten): main only, validated inputs, pinned installers,
    self-verification with the signer identity, concurrency per environment and purpose.
  - `image-mirror` (new): third-party images are verified against upstream signatures
    when `UPSTREAM_SIGNERS_JSON` names them, copied with `--preserve-digests`, digest
    checked, then signed and attested by the mirror workflow identity.
- **Admission.** `ClusterImagePolicy` is split so that no image matches two policies:
  - application images: the signer workflow `image-supply-chain.yml@refs/heads/main`,
    CycloneDX + vuln attestations;
  - mirrored mesh images: the signer `image-mirror.yml@refs/heads/main`, mirror
    provenance attestation.

  `no-match-policy: deny`. The bootstrap exemption (platform namespaces unlabelled) is
  documented and minimal. This also fixes the pass 9 gap: the injected sidecar would
  have matched no policy.
- **IAM.** Mirror role `<prefix>-role-github-mirror` writes only the mirror repositories;
  the publish role stays excluded from them.
- **Separation.** The credential-free CI stays separate: the candidates are
  `workflow_dispatch` only.

### Item 8: Argo CD and C3

- **Tooling.** The Argo CD / Flux choice is kept (OR, one per environment).
- **Renderer.** `scripts/platform-bootstrap/render_workloads.py` is the single source of
  the AppProject and Application. The duplicate pass 9 templates were removed.
  - **AppProject.**
    - Source repository restricted; `sourceNamespaces` = Argo CD namespace.
    - One destination per allowed namespace.
    - No cluster-scoped resources (`clusterResourceWhitelist: []`, blacklist `*`).
    - The namespaced kind allowlist comes from the contract.
    - Manual-sync-only deny window; read-only role.
  - **Application.**
    - Release-lock annotations (path, sha, digest); no `automated` block.
    - `CreateNamespace=false`, ServerSideApply, PruneLast, FailOnSharedResource.
    - The source path must sit under `kubernetes/apps/<app>/releases/rendered/<env>/`.
  - **Fails closed** while `allowed_workload_namespaces` is null or no RELEASED lock
    exists.
- **Contract candidate (patch 0015 + `c3/m2a-workloads.candidate.json`).**
  - Twelve namespaced kinds from the actual manifests: ConfigMap, Service,
    ServiceAccount, Deployment, CronJob, HorizontalPodAutoscaler, PodDisruptionBudget,
    NetworkPolicy, VirtualService, AuthorizationPolicy, PodMonitor,
    SecretProviderClass.
  - Namespaces `${project}-app`, `${project}-data`; no wildcard.
  - Status stays `BLOCKED`.

### Item 9: Release lock

- **`release_lock.py`** (existing tool):
  - `rollback` to a digest from the environment's own history (not the current one;
    DEV needs the stored source);
  - `check-paths`: only `releases/<env>.json` and `releases/rendered/<env>/**.yaml`;
    `..`, empty and absolute paths refused.
  - Tests added (not run).
- **Release-lock workflow candidate** (the only lock writer):
  - main only; environment `release-<env>`; concurrency `release-lock-<env>`.
  - Cosign verify and verify-attestation of the locked digest.
  - Exact-path staging, check-paths and a porcelain check.
  - GitHub App token: new branch `release/<env>/<run>-<attempt>`, pull request through
    `gh api`; never merges, never pushes `main`.
- **Promotion.** The same digest moves DEV → STG → PROD; promote copies by digest.
- **Roles.** Verification role `<prefix>-role-github-release`: read-only ECR on the
  application repositories.
- **Not performed** (as instructed): no release, registry push, OIDC AssumeRole or lock
  PR was created.

### Item 10: Backup

| Target | Native | AWS Backup | Status |
| --- | --- | --- | --- |
| RDS / Aurora | Automated backups + PITR (owner of PITR) | Daily snapshot, tag `standard`, no continuous backup (avoids PITR duplication) | IMPLEMENTED_CANDIDATE |
| EBS / PVC | CSI VolumeSnapshots (snapshot controller, VolumeSnapshotClass) | Daily via StorageClass tags | IMPLEMENTED_CANDIDATE |
| S3 | Versioning | `app-data`, `data-raw` tagged `standard` (pass 10); derived buckets versioning only | IMPLEMENTED_CANDIDATE |
| DynamoDB | PITR | Daily, tag `standard` | IMPLEMENTED_CANDIDATE |
| Redshift Serverless | Automatic recovery points | Namespace tag `standard` (pass 10) | IMPLEMENTED_CANDIDATE; restore testing coverage NOT_VERIFIED (pass 11 correction: excluded from restore testing, manual runbook R13) |
| OpenSearch / Elastic | Automated + manual snapshots, ECK SLM | n/a (not supported) | IMPLEMENTED_EXTERNAL_INPUT_REQUIRED |
| MSK / Kafka | Replication, replay, S3 sink | n/a (no MSK backup) | EXTERNAL_SPECIFICATION_REQUIRED (replay contract) |
| Vault | Raft snapshot CronJob (pass 10) | PVC daily via tags | IMPLEMENTED_EXTERNAL_INPUT_REQUIRED (Vault-side role) |
| Artifactory | Vendor | n/a | EXTERNAL (interface and constraints only) |
| Terraform State | Versioning + noncurrent expiry | Continuous (S3 PITR) STG/PROD | IMPLEMENTED_CANDIDATE |

- **Connections.** Tags → selection → plan → vault (CMK) with the backup IAM role;
  restore testing then accepts Redshift as a type. *Pass 11 correction:* `backup_protection`
  now refuses the Redshift type, and Redshift Serverless uses the manual runbook R13
  (see [pass 11](pass11-fulfillment.md)).
- **Notifications.** EventBridge job-state rule and vault notifications go to the
  encrypted SNS topic, with a failure alarm.
- **Candidate schedule.** Daily at 05:00 UTC; the Vault job runs at 04:30.
- **Candidate retention (DEV / STG / PROD).** 7 / 14 / 35 days, plus PROD monthly
  365 days. Reason: DEV is cheap, and PROD covers a monthly close.
- **RPO / RTO candidates.** In `backup-recovery.md` section 4 (design targets,
  unmeasured).
- **Pending.** Vault Lock, the air-gapped vault and restore testing activation remain
  APPROVAL_BLOCKED.

### Item 11: Common gaps fixed in this pass

- The pass 9 ClusterImagePolicy would have rejected the injected istio-proxy sidecar;
  it now has the mirror policy.
- The pass 9 Argo CD templates duplicated the renderer with a different kind list; they
  were removed.
- The REST private integration did not exist (pass 9: "V2 undecided"). It is now a
  module, with the open V2 client certificate question failing closed.
- The DB tier had no overlap check, and the warehouse tier did not exist.
- S3 buckets, the Redshift namespace and Vault had no AWS Backup selection path.

## 2. Sources added or changed (pass 10 commits)

| Commit | Scope |
| --- | --- |
| `eb6035c` | `infra/modules/api_gateway_rest_private/*`, `api/preimpl-rest-private-integration.tf` |
| `78d3654` | `infra/modules/vpc_database_tier/*`, `network/data-tier.tf`, `network/local.auto.tfvars.example` |
| `55b6fd8` | `infra/modules/redshift_serverless_warehouse/*`, `data-warehouse/preimpl-redshift-warehouse.tf`, STG/PROD network candidates, naming token |
| `095b37b` | Image manifests (8), `common.py`, `validate.py`, `addon_values.py`, `render.py`, add-on values, ClusterImagePolicy, supply chain and mirror workflow candidates, `delivery_pipeline/mirror.tf`, registry wiring, patch 0014 |
| `ac2ff2d` | `release_lock.py` + tests, release-lock workflow candidate, `delivery_pipeline/release.tf`, registry wiring, `render_workloads.py`, Argo CD template removal, patch 0015, C3 candidate |
| `ea9a41b` | `s3_purpose_buckets` backup tier, storage root, `backup_protection` restore testing types, Vault Raft snapshot job, `backup-recovery.md` |
| this commit | This record, `ci-change-candidates.md`, patch 0007 (490 rules), `option-c-preimplementation.md` |

## 3. R5 fulfillment

Every R5 label that changed from R4 is mapped below. Unchanged labels keep their pass 9
mapping ([pass9-fulfillment.md](pass9-fulfillment.md)).

| R5 label (abridged) | Implementation | Status |
| --- | --- | --- |
| REGIONAL REST API; VPC Link V2*; V2 ENI / dedicated SG; private REST integration / TLS | Item 2 | IMPLEMENTED; ACTIVATION_WAIT; V2 client certificate OPEN |
| Origin HTTPS / mTLS* | Edge stack (unchanged), segment documented | IMPLEMENTED (Closed Draft) |
| Cognito User Pool / Code + PKCE (S256); User Pool authorizer / scopes; Cognito application authentication | Item 3 | IMPLEMENTED (Core); ENVIRONMENT_VALUE_DEFERRED (scope values) |
| Workforce identity separate from Cognito | Identity Center unchanged | EXTERNAL_DEPENDENCY |
| Isolated Private DB Subnet A 10.40.20.0/24; DB B 10.40.21.0/24; no internet default route; ≥2 AZ subnet group | Item 4 | IMPLEMENTED; ENVIRONMENT_VALUE_DEFERRED (CIDRs) |
| Redshift Serverless 2 AZ EVR off* / 3 AZ EVR on*; warehouse subnet candidates; free IP / RPU checks | Item 5 | IMPLEMENTED; exception approval NOT_RECORDED; 2-AZ NOT_VERIFIED |
| redshift-serverless* endpoint candidate | `vpc` interface endpoint allowlist (pass 9) | IMPLEMENTED |
| Istio CNI chained / privileged DS* | Item 6 | IMPLEMENTED; ACTIVATION_WAIT (install false); PROTECTED_INTEGRATION_WAIT (0014) |
| Add-on image supply chain; lock entries pending; PCA issues internal webhook certs | Item 6 | IMPLEMENTED; PROTECTED_INTEGRATION_WAIT (0014) |
| Webhook / cainjector grouped; issuer scope; lock + approval* | cert-manager values (pass 9) + item 6 | IMPLEMENTED; ACTIVATION_WAIT (S6) |
| GitHub Actions build / SBOM / sign / promote*; signed release and restricted GitOps; signature / attestation checks; scoped admission | Items 7–9 | IMPLEMENTED (candidates); PROTECTED_INTEGRATION_WAIT (`.github/**`) |
| Argo CD capability restricted / manual sync* | Item 8 | IMPLEMENTED; PROTECTED_INTEGRATION_WAIT (0015, PR-C) |
| AWS Backup plan / vault (CD); tag-based selection; restore testing supported types* (CD); recovery and notifications | Item 10 | IMPLEMENTED; ACTIVATION_WAIT (Vault Lock, air-gap, restore testing) |
| Design selections & integration conditions; production target notes | This record | Recorded |

Result: every R5 page 1 item has source or a recorded external, protected or approval
dependency. No R5 item is an open IMPLEMENTATION_GAP except those listed in section 4.

## 4. New gaps

| Gap | Class |
| --- | --- |
| VPC Link V2 stage client certificate presentation | VERIFICATION_DEFERRED (OPEN, fail closed) |
| Redshift 2-AZ variant against provider 6.72 (documentation says 3 AZs) | VERIFICATION_DEFERRED |
| Redshift Serverless coverage of restore testing type "Redshift" | VERIFICATION_DEFERRED (pass 11: no longer needed; type excluded, runbook R13) |
| Istio install-cni archive digest (the GCS index refused anonymous listing) | EXTERNAL_DEPENDENCY |
| Upstream publisher signer identities per add-on | EXTERNAL_DEPENDENCY |
| Registry offline test, runtime evidence and mirror tests for the add-on lock entries | PROTECTED_INTEGRATION_WAIT |
| Impact map and Full CI counts for the pass 10 paths | PROTECTED_INTEGRATION_WAIT (CI alignment deferred) |
| Vault-side Kubernetes auth role and snapshot policy | EXTERNAL_DEPENDENCY |
| Backup role decrypt grants in the data and Redshift key policies | ENVIRONMENT_VALUE_DEFERRED |

## 5. Protected-file candidates

| Protected file | Candidate |
| --- | --- |
| `kubernetes/images.lock.json` | Patch 0014 (8 add-on entries) |
| `infra/catalog/ownership.json`, `test_int00_contracts.py` | Patch 0007 (490 rules) |
| `.github/workflows/` (new release-lock, image-mirror, image-supply-chain) | `cicd/github-actions/*.workflow-candidate.yml` |
| `scripts/ci/impact_map.json`, `tests/expected-counts.json`, Full CI step | Patches 0001 / 0002 need regeneration (CI_ALIGNMENT_DEFERRED) |
| `scripts/local-workflow/mirror_images.py` and tests | Add-on case (described in `ci-change-candidates.md` section 10); 0011 unchanged |
| Writer-owned C3 files (`inventory.json`, `m2a-workloads.json`) | Patch 0015 (PR-C) |

## 6. External dependencies and pending approvals

- **External:**
  - Account IDs, KMS key ARNs, the ACM client certificate ARN and the backend hostname.
  - Redshift supported AZ IDs.
  - GitHub App `RELEASE_APP_ID` and its private key (never in the repository), plus
    `RELEASE_SETTINGS_JSON` and `UPSTREAM_SIGNERS_JSON`.
  - GitHub environments `image-publish`, `image-mirror-<env>`, `release-<env>` and
    `promote-<env>`.
  - `REQUIRED_SHA_PIN` action pins and installer versions.
  - The Vault-side role and policy; the Artifactory vendor backup.
- **Owner approvals:**
  - Activation of `rest_private_integration` and `redshift_warehouse`.
  - The Redshift EVR-off security exception.
  - Add-on adoption (S6/S8, istio-cni install).
  - Patches 0014, 0015 and 0007.
  - The workflow candidates (CI change, high risk).
  - The C3 contract status; Vault Lock; the air-gapped vault; restore testing cost.

## 7. Hand-off to verification and CI

Run in the verification stage (not run here):
- **Terraform.** `terraform fmt -check` and `validate`, then the mock tests:
  - `api_gateway_rest_private`: 4 runs;
  - `redshift_serverless_warehouse`: 5 runs;
  - the changed `vpc_database_tier`, `s3_purpose_buckets` and `backup_protection`;
  - the API, network, data-warehouse, storage, registry and backup roots with null
    inputs.
- **Python.** `cicd/promotion/test_release_lock.py` (new `RollbackAndPaths` class) and
  the kubernetes tools tests, with and without patch 0014.
- **Rendering.** `render_workloads.py` with the candidate contract. `addon_values.py`,
  then Helm templates with `--no-hooks` and kubeconform for the add-ons and the Vault
  snapshot job.
- **Patches.** `git apply --check` for 0007, 0014 and 0015 on the target base.
- **CI.** Regenerate the impact map and the Full CI counts.
