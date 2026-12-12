# Environment release locks (pre-implementation, pass 8)

`dev.json`, `stg.json` and `prod.json` record which image digest each environment runs.
They are `NOT_RELEASED`: no application image has been built, so no digest exists and
none is invented. [`cicd/promotion/release_lock.py`](../../../../cicd/promotion/release_lock.py)
validates and writes them.

| Step | Writer | Change |
| --- | --- | --- |
| DEV build (chain 1-7) | Release writer job of the image workflow (pull request) | `record --environment dev` with the built digest, source commit and signature identity |
| DEV -> STG (8-9) | Promote job for `promote-stg` (pull request) | `record --environment stg` with the promoted digest, which must be a DEV release |
| STG -> PROD (10-11) | Promote job for `promote-prod` (pull request) | `record --environment prod`, which must be a STG release |
| Reconcile (15-16) | Flux (`release` Kustomization applies the generated substitutions ConfigMap) or Argo CD (pre-rendered tree) | None: read-only from Git |
| Rollout proof (16) | CodeBuild deploy project, gitops mode (read-only) | None |
| Rollback (18) | Reviewer | Revert the lock commit; the previous digest is in `history` and still in the registry (immutable tags, no expiry) |

The locks change only through reviewed pull requests to the protected branch. CodeBuild
and the GitOps controllers never write Git. `settings.example.json` shows the reviewed,
non-secret settings the substitutions need; real environment values are environment
inputs kept outside the repository (or in a reviewed per-environment file at
adoption), never credentials or secret values.
