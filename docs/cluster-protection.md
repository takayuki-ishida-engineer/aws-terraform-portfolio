# Protection of the cluster

## Who may do what

`infra/catalog/cluster-access.json` is the one table of rights in the cluster. The protected bootstrap renders its roles,
bindings and admission policies with `kubernetes/platform-bootstrap/admission/render_admission.py`.

EKS gives the role of the managed Argo CD more than this project needs: it may create, change and delete every namespace,
create custom resource definitions and write Applications in the whole cluster
([AWS list](https://docs.aws.amazon.com/eks/latest/userguide/access-policy-permissions.html), read on 2026-12-25). These
access policies cannot be reduced. The admission policies take the rights back, and the module `argocd_delivery` accepts no
capability without their readback:

| Policy | Refuses |
|---|---|
| protected-namespaces | creating or deleting a namespace and changing its security labels, except by the bootstrap |
| protected-definitions | custom resource definitions by anybody but the bootstrap and the EKS add-on manager; Argo CD only its own three |
| argocd-applications | another project than `workloads`, several sources, plugins, ApplicationSets, changes of AppProjects |
| argo-workload-destinations | another cluster or namespace (`scripts/platform-bootstrap/render_workloads.py`) |
| workload-subresources | exec, attach, port forward and debug containers in workload namespaces, except the break-glass group |
| system-agent-* | anything but the named agent in a privileged namespace |
| responder-scope | changes beyond the two permitted Pod label keys (`app`, `response`) and the node scheduling flag. The procedure below uses only `response` on the Pod |

If the effective rights differ from the table at the readback, Argo CD is not used.

## Incident in a Pod

1. Use the responder group to preserve the Pod, event and log evidence. Check the responder's authority before changing anything.
2. When authorized, set only `response=quarantine` as the incident marker. Leave `app` unchanged. The `app` selector affects routing. Avoid unintended changes to Service membership. Assume `project-app` can still receive Service traffic until replacement and endpoint removal are verified. Escalate residual exposure immediately. Admission still allows an `app` change as an outer limit. This procedure does not authorize it.
   Do not infer Service removal, a ReplicaSet replacement or traffic isolation from the marker.
3. Under the separately authorized incident procedure, cordon the node, suspend application synchronization
   and replace the workload with a trusted image after evidence capture. Cordon does not isolate a running Pod.
   Do not isolate a shared node as part of the Pod procedure. If the identity is suspect, follow the
   role-session procedure in `docs/threat-response.md`. Check shared users and obtain authorization before
   applying a deny. Do not rely on a marker for containment while awaiting that decision.
4. Check Service endpoints, identity and access restrictions, effective ingress and egress and existing flows
   separately. Record and escalate every remaining exposure. Keep containment unconfirmed until verified.

NP-3 remains on hold. Read back `np2b`, verify compatibility and obtain a separate Owner decision before
enforcement. Until then, assume traffic continues. Even with enforcement, the policy `response-quarantine`
adds no grants and cannot subtract other grants. In `project-data`, `app.kubernetes.io/name=dbt` can still
select the dbt Pod for permitted egress. The responder cannot change that selector label. Do not claim that
either the marker or an `app` change blocks those connections.

## Add-ons

`kubernetes/addons/contracts.json` holds one contract per add-on: writer, namespace, identity, definitions, leases, storage
and readiness. The tool `kubernetes/tools/addon_contract.py` compares

- a render of the locked chart before it is committed (no hook, digest pins of the private registry that the caller names, no
  write right in another namespace, no insecure TLS flag),
- the readback of the cluster before the next bootstrap step (anything unread is not ready),
- the leftovers after a removal. Order: Applications, finalizers, leftovers, capability, access entry. A deleted capability
  alone is not a finished cleanup, because EKS keeps all objects and the access entry. Any other state of the capability is
  a finding too. Before its deletion exactly `capability_not_deleted` and its access entry are expected.

Alertmanager is ephemeral: silences are lost with the Pod. Managed Prometheus stores metrics only and replaces neither
silences nor the state of Grafana.

## Profiles

`infra/catalog/cluster-profiles.json` gives Helm values, manifests and policy bundles the same profile as Terraform. The
strict profile needs a customer managed key for Kubernetes Secrets, signature verification and the goal of NetworkPolicy
enforcement. The goal is recorded as open while the effective contract is `np1-v5`.

PROD accepts the strict profile only. Its `platform` root therefore needs two external inputs from the kms root:
`cluster_kms_key_arn` (key `eks-secrets`) and `cluster_log_kms_key_arn` (key `logs`). Without them the plan stops. The key for
Secrets belongs to a new cluster: on an existing one EKS can add it but never take it back or change it.

## Open points

- The rendered inventory of `np2b` and of every add-on chart belongs to the verification phase.
- The DaemonSet of the CloudWatch add-on is not known before the installation. Its namespace stays closed until then.
- The Argo CD capability needs the AWS access policies above. Their content can change; the readback compares it each time.
