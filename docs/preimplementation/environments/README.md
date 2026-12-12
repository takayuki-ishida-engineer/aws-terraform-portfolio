# DEV / STG / PROD roots and remote State (design candidate, local branch)

Status: design candidate with no execution authority. No STG or PROD configuration
is committed under `infra/services/`; adding one needs an authorized task with the CI
impact map, expected counts and catalog changes. Nothing here runs Terraform,
reads State or contacts AWS.

## Model

[`environments.json`](environments.json) is the single source for the candidate:

| Item | DEV | STG | PROD |
| --- | --- | --- | --- |
| Account | dedicated workload account (Owner input) | dedicated (Owner input) | dedicated (Owner input) |
| Backend | `local` default; S3 optional (untracked override) | S3 required | S3 required |
| State bucket | `<project>-dev-s3-tfstate` | `<project>-stg-s3-tfstate` | `<project>-prod-s3-tfstate` |
| State key | `<project>/<env>/ca-central-1/<root>/terraform.tfstate` (catalog `s3_key_template`) | same | same |
| Locking | S3 native lock file (`use_lockfile = true`), no DynamoDB | same | same |
| State encryption | SSE-S3 (tfstate_bucket module) | SSE-KMS, `kms_key_id` = STG State CMK (Owner input) | SSE-KMS, PROD State CMK (Owner input) |
| Network | 10.40.0.0/16, one AZ active, one NAT | [10.41.0.0/16 candidate](network.stg.tfvars.candidate), two AZ, NAT per AZ | [10.42.0.0/16 candidate](network.prod.tfvars.candidate), two AZ, NAT per AZ |

Decisions taken for the candidate:

- **One State bucket per environment, in that environment's account.** A STG or PROD
  credential never reaches another environment's State. Each bucket is bootstrapped
  by that environment's `tfstate` root with local State, then the root migrates into
  its own bucket.
- **One key per root** from the catalog template, so State stays split by
  environment, Region and service as AGENTS.md requires.
- **No `terraform_remote_state`.** Roots keep exchanging typed inputs
  (`network_reference` and the registry and platform hand-off of
  `scripts/local-workflow/handoff.py`). No root needs read access to another root's
  State, and the State access policy stays one role per environment.
- **STG/PROD State uses a customer managed key.** `encrypt = true` alone makes the S3
  backend request SSE-S3, so the tfbackend carries `kms_key_id`. The local workflow
  accepts exactly five backend settings today; STG/PROD use needs it to accept
  `kms_key_id` as a sixth (recorded in the CI change candidates).
- **Apply order** (`apply_order`): `technology-selection` (resource free), `tfstate`,
  `kms`, `network`, `access`, `security-baseline`, `network-protection`, `registry`,
  `artifactory`, `platform`, `developer-access`, `database`, `vault-config`,
  `serverless-api`, `api`, `edge`, `observability`, `ops-automation`, `backup`,
  `cost-guardrails`, `data-streaming`, `data-warehouse`, `platform-addons`,
  `ec2-service`. Destroy runs in reverse.

## Materializer

`tools/materialize.py --environment stg|prod --out <dir outside the repository>`
copies the git-tracked files of every DEV root (no `tests/`, no local values),
rewrites the environment bindings listed in `environments.json` (`rewrites`,
`path_rewrites`), replaces `backend.tf` with an empty S3 backend, writes
`backend.s3.tfbackend.example` per root and records every remaining DEV token in
`MANIFEST.json`. A path rewrite that no longer matches its source fails the run, so
a DEV change cannot silently produce a wrong STG/PROD copy. `tools/test_materialize.py`
holds offline tests (candidate, not registered in CI, not run).

Open items the materializer cannot decide (`manual_review_markers`): the platform
root's single-AZ worker validation (STG/PROD need two AZs and an authorized platform
change), hand-off values from the applied upstream roots, and DEV wording in READMEs.

## Related patch candidates

- `../ci-patches/0005-tfstate-backend-keys.patch`: the DEV `tfstate` root lists a
  State key for all 19 S3-capable catalog roots instead of the six legacy ones.
- Environment values per unit: [environment candidates](../environment-candidates.md).

Blockers (external): account IDs, State CMKs, confirmed CIDRs (IPAM), the
authorization to add STG/PROD configurations and their CI registration.
