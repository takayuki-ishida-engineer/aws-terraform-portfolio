# dbt release locks (pre-implementation, pass 11)

`dev.json`, `stg.json` and `prod.json` record which dbt image digest each environment
runs, in the same format and with the same DEV -> STG -> PROD rules as the sample
application (`kubernetes/apps/sample-api/releases`). They are `NOT_RELEASED`: no dbt
image has been built (`data/dbt/m2a-artifact-contract.json` is BLOCKED), so no digest
exists and none is invented.

The release unit is `data-workloads` in
[`cicd/promotion/apps.json`](../../../../cicd/promotion/apps.json): image purpose `dbt`
(ECR `<project>-<env>-ecr-dbt` or Artifactory `<project>-<env>-docker-local/dbt`),
schema `data-workloads-release/v1`, render mode `templates`.

| Step | Writer | Change |
| --- | --- | --- |
| DEV build | image-supply-chain candidate, `image_purpose=dbt` (context `images/dbt`, `data/dbt` copied as `project/`) | Signed digest in the job summary; no repository write |
| Record | release-lock candidate, `app=data-workloads` (pull request) | `dev.json`, `rendered/dev/` (Argo CD) and `generated/dev/` (Flux) |
| DEV -> STG -> PROD | promote job, then release-lock with the promoted digest | `stg.json` / `prod.json` with `promoted_from` |
| Reconcile | Flux: `<project>-data-release` applies `generated/<env>/` (ConfigMap `<project>-data-substitutions` with `dbt_image`), then `<project>-data-workloads`. Argo CD: Application on `rendered/<env>/` | None: read-only from Git |
| Rollback | release-lock `action=rollback` with a digest from this environment's history | New lock commit through a pull request |

`settings.example.json` lists the reviewed, non-secret settings the CronJob template
needs (`settings_required` in `apps.json`). The values are illustrations: the
workgroup endpoint, database and schema come from the data-warehouse root outputs of
each environment; `dbt_image` is never a setting, only the lock supplies it.

The EKS dbt runtime stays a selection: the Flux `<project>-data-workloads`
Kustomization is `suspend: true` until the environment selects it instead of the MWAA
task (`data/dags/warehouse_dbt.py`), so the models never run twice.
