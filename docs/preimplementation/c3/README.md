# C3 workload contract candidate (pass 10)

The C3 contract files (`kubernetes/platform-bootstrap/inventory.json`,
`kubernetes/gitops/projects/m2a-workloads.json`, the bootstrap boundary policy and
`scripts/platform-bootstrap/render_workloads.py`) are writer-owned by PR-C in the
protected `docs/step3/qualification/main-fu-registry.json`. This branch therefore
changes only the renderer hardening directly; the contract values are a candidate.

| File | Role |
| --- | --- |
| [`../ci-patches/0015-c3-workload-contract.patch`](../ci-patches/0015-c3-workload-contract.patch) | Candidate patch: 12 workload kinds in `inventory.json`, `allowed_workload_namespaces` = `${project}-app`, `${project}-data` (status stays `BLOCKED`). `git apply --check` passed on this branch. |
| [`m2a-workloads.candidate.json`](m2a-workloads.candidate.json) | The same contract as a reviewable JSON candidate. |

The kinds come from the actual workload manifests under `kubernetes/apps/**`
(namespaced only, no cluster-scoped kinds, nothing the bootstrap layer owns such as
Namespace, Role, Secret or PeerAuthentication). No wildcards. The renderer
(`render_workloads.py`) is the single source of the AppProject and Application: the
earlier `kubernetes/gitops/argocd/{appproject-workloads,application-sample-api}.template.yaml`
duplicates were removed. It fails closed while `allowed_workload_namespaces` is null,
while no `RELEASED` release lock exists, or when an Application source path is
outside `kubernetes/apps/<app>/releases/rendered/<env>/`. Sync is manual only.

Integration: PR-C (the writer) applies the patch; the contract status changes only by
a formal Owner decision. Nothing here is such a decision.
