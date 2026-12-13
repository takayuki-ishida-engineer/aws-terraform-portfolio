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

Pass 11: the release pull request also carries the two generated trees, both written by
`release_lock.py --app sample-api` and the only other paths `check-paths` allows:

- `rendered/<env>/`: the Argo CD tree, from `render`;
- `generated/<env>/`: the Flux tree, from `generate`. It holds a `kustomization.yaml` and a
  `substitutions.yaml` that has one ConfigMap, `<project>-app-substitutions`. The
  `<project>-app-release` Kustomization applies it into `flux-system` as
  `<project>-release-reconciler` (a Role limited to ConfigMaps).

Locks are per application: the dbt unit has its own locks under
[`kubernetes/apps/data-workloads/releases`](../../data-workloads/releases/README.md). A
sample-api release cannot touch them, and a dbt release cannot touch these. Rollback is
`release_lock.py rollback --app sample-api --environment <env> --digest <released digest>`
in the same writer workflow, or a reviewed revert.

The locks change only through reviewed pull requests to the protected branch. CodeBuild
and the GitOps controllers never write Git. `settings.example.json` shows the reviewed,
non-secret settings the substitutions need; real environment values are environment
inputs kept outside the repository (or in a reviewed per-environment file at
adoption), never credentials or secret values.
