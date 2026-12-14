# DEV private ECR registry

Creates the private ECR repositories that the Kubernetes runtime pulls its images
from, so node egress stays closed (finding F18, Step 1 item 6b-B1). The renderer
already references `<account>.dkr.ecr.ca-central-1.amazonaws.com/<project>-dev-ecr-<purpose>@<digest>`
(item 6b-B2). The operator copies the pinned images in with the mirror script
[`mirror_images.py`](../../../../../scripts/local-workflow/README.md#image-mirror-mirror_imagespy)
(B3, code only, never run against AWS). Nothing here is created in AWS until an operator applies the root
from a workstation, under the separately approved Live controls.

## Selected infrastructure

| Item | Value | Source |
| --- | --- | --- |
| Module | [`ecr_repository`](../../../../modules/ecr_repository/README.md) | Root selection |
| Repositories | One per purpose in [`kubernetes/images.lock.json`](../../../../../kubernetes/images.lock.json), the only image inventory: `<project>-dev-ecr-istio-pilot`, `<project>-dev-ecr-istio-proxy`, `<project>-dev-ecr-lbc` | Root Override (`purposes`, read from the lock) |
| Private visibility, `IMMUTABLE` tags, `AES256`, repository-level `scan_on_push = false`, no repository or lifecycle policy | Fixed protections | Module Fixed |
| Registry-level scanning (basic, or enhanced with Amazon Inspector) | Not managed or read. The account's existing configuration applies and may scan the images and charge for it. Changing it is a separate security decision; see the [module README](../../../../modules/ecr_repository/README.md#image-scanning) | Outside this root (NOT_TESTED) |
| `force_delete` | `false`; `true` only through the teardown switch | Root Override (`force_delete`, default `false`) of the Module Default `false` |
| Account and Region guard | `allowed_account_ids = [aws_account_id]`, Region `ca-central-1`, and the module's postcondition on each repository's Region, registry ID, ARN and URL | Root Fixed, Module Fixed |
| Image lock contract | Output precondition: lock version 1, registry `ca-central-1`, repository `${project}-dev-ecr-${purpose}`, digest references, each purpose once | Root Fixed |
| Extra tags | `var.tags`, default `{}` | Root Override (pass-through) |
| Provider | `ca-central-1`, `default_tags` `project`, `env = dev`, `managed = terraform` | Root Fixed |
| Backend | `local`; the optional S3 backend uses key `<project>/dev/ca-central-1/registry/terraform.tfstate` | Root Fixed (examples tracked) |
| Terraform / AWS provider | `~> 1.17.0` / `~> 6.72.0`, committed lock | Root Fixed |

## Input values

`terraform.tfvars` holds the placeholders `project = "project"` and
`aws_account_id = "123456789012"`. Copy `local.auto.tfvars.example` to the untracked
`local.auto.tfvars`, and use the same `project` and `aws_account_id` as the other DEV
roots. `tags` (optional) may not set `project`, `env`, `service`, `managed` or `Name`.
The repositories come from the image lock, not from a variable. The
[local workflow](../../../../../scripts/local-workflow/README.md) preflight refuses a
plan or apply while a placeholder remains, and refuses any live run in CI or a cloud
session.

## Outputs

| Output | Description |
| --- | --- |
| `registry` | `host` (`<account>.dkr.ecr.ca-central-1.amazonaws.com`) and `repositories`: per locked purpose, the repository `name`, `arn` and `repository_url`. No credentials or tokens |
| `delivery` | Pre-implementation candidate (unverified): `github_publish_role_arn` (the GitHub variable `ECR_PUBLISH_ROLE_ARN`), `deploy_project_name`, `deploy_role_arn`, `eks_access` and `security_group_id` of the optional [`delivery_pipeline`](../../../../modules/delivery_pipeline/README.md). `null` while `var.delivery = null` (default), which creates nothing |

## Use

Apply after `network` and before `platform`:

```bash
python3 scripts/local-workflow/run.py registry apply
```

Teardown ([runbook §7](../../../../../docs/dev-runbook.md#7-teardown)):
1. Set `force_delete = true` in `local.auto.tfvars`.
2. Apply:

   ```bash
   python3 scripts/local-workflow/run.py registry apply
   ```

3. Destroy:

   ```bash
   python3 scripts/local-workflow/run.py registry destroy
   ```

## Verification (offline)

`tests/registry.tftest.hcl` runs 7 mock-provider plans: 2 positive plans and 5
rejected inputs. `tests/check_root.py` does the following:
- checks the actual plans with the module's checks;
- re-proves `kubernetes/images.lock.json` with the Kubernetes validator's own lock
  check;
- requires the repositories and the output to be exactly the lock's purposes;
- rejects a run without `project` or `aws_account_id`.

With `--self-test` it requires 12 semantic mutations and 4 capture failures to be
rejected. The mutations include an extra, missing or renamed repository, a lock with
an extra or missing purpose or a tag-based contract, and a leaking output. Full CI
also mock-plans the committed values, checks the preflight and the backend examples,
and runs all of these. No AWS API is called.

Not tested:
- creating the repositories in real AWS;
- the pull through the ECR endpoints and S3 over NAT;
- the registry's effective scanning configuration and the Amazon Inspector billing
  conditions (future Live verification);
- the emulator lifecycle. This root is outside the Step 2 rehearsal's `all`, and no
  emulator evidence covers it: its lifecycle is NOT_TESTED, never PASS.

## Source integration constraints

The same repository module owns the three locked platform mirrors and any future A6 registrations. The registry output and mirror role use only actual locked repositories, including under a future JFrog selection. Application delivery selects distinct actual ARNs only from registered purposes. A6 requires an empty set today, so application delivery cannot proceed. O-06 and O-12 remain unresolved and JFrog-only publishing and authenticated pulls await B09/B11.

BOUND_OFFLINE describes manifest syntax and digest only. Repository binding requires registration and proves neither publication nor attestation. B10 must independently provide inventory_sha256 and project locked repositories into artifact-ref v1. DEV retains AES256. Data CMK selection stays closed. Encryption is immutable and adoption requires a separate migration decision, artifact preservation and provisioning identity grant rights. No automatic deletion or publication.

## Scoped selection candidate (B09B)

Application release purposes are synthetic-app and dbt. Selected ECR publishing is limited to their exact registered repository outputs. Artifactory uses an independently approved host and project/environment docker-local prefix with zero application ECR ARNs. Platform mirrors and Flink, Spark and operations Lambda ECR requirements stay independent. No repository registration follows from selection. Delivery remains null under M2a, including Artifactory. Scoped delivery is GitOps-only with no public egress or DEV cross-environment promotion. The Artifactory CodeBuild readback role cannot publish or start builds.

The optional technology_selection_reference is compared with independently configured scope. A null reference preserves independent baseline inputs. effective_selection_candidate remains BLOCKED with activation_permitted=false. BOUND_OFFLINE describes input consistency only. V1 digest metadata cannot establish provenance. B10 trusted selection and Q3 activation remain pending.
