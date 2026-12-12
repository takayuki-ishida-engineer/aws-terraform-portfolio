# Protected-bootstrap security objects (pre-implementation, pass 9)

Cluster-scoped security objects for design page 1. Under `m2a-bootstrap-boundary.json`
they belong to the protected bootstrap, never to the GitOps workloads project, whose
`clusterResourceWhitelist` is empty. Nothing here is installed, rendered in CI or
verified on a cluster.

| File | Design frame | What it does |
| --- | --- | --- |
| `awspcaclusterissuer.template.yaml` | cert-manager + AWS PCA Issuer | `AWSPCAClusterIssuer ${project}-pca` -> AWS Private CA (`${pca_arn}`); the controller uses Pod Identity |
| `approver-policy.template.yaml` | cert-manager + AWS PCA Issuer | `CertificateRequestPolicy`: PCA issuer only, ECDSA P-256, at most 90 days, exact DNS names; `use` bound to the cert-manager controller only |
| `certificate-lbc-webhook.template.yaml` | Admission webhook | The AWS Load Balancer Controller webhook serving certificate from Private CA. The Secret name is unchanged and `webhook_ca_bundle` becomes the CA chain |
| `clusterimagepolicy.template.yaml` | Admission Security | policy-controller enforces a keyless Cosign signature from the GitHub Actions image workflow on `main`, plus a CycloneDX attestation, for `<project>-<env>-ecr-*` images |
| `namespace-istio-cni-system.template.yaml` | istio-cni-system | Privileged Pod Security confined to the CNI node agent namespace |

## Add-ons and pins

| Add-on | Values | Chart pin (`kubernetes/gitops/pins.preimplementation.json`) |
| --- | --- | --- |
| cert-manager | `kubernetes/addons/cert-manager` | v1.21.3, sha256 verified |
| approver-policy | `kubernetes/addons/approver-policy` | v0.29.0, sha256 verified |
| aws-privateca-issuer | `kubernetes/addons/privateca-issuer` | v1.14.0, sha256 verified |
| policy-controller | `kubernetes/addons/policy-controller` | 0.10.8 (app 0.13.1), sha256 verified |
| istio-cni | `kubernetes/addons/istio-cni` | Istio 1.32.0 at the vendored commit; values read; no archive digest |

## Certificate source decision

The gateway backend certificate (`<project>-gateway-tls`) is **not** moved to Private
CA. The REST API private integration verifies the backend certificate
(`insecure_skip_verification = false`). API Gateway trusts only publicly trusted CAs for
that check, so a Private CA leaf would break the request path. Private CA issues the
cluster-internal webhook certificate instead, where the API server trusts the
`caBundle` explicitly.

## Open connections (recorded, not guessed)

- `${pca_arn}`: the `private_ca` module output.
- `${github_repository}` and `${ecr_registry}`: environment inputs.
- istio-cni needs an `install-cni` mirror entry in `kubernetes/images.lock.json`
  (protected).
- istiod `cni.enabled` and the untaint controller are connected in
  `kubernetes/tools/render.py`. They are gated on `install` in
  `kubernetes/addons/istio-cni/m2a-selection.json` (false), so the reviewed render
  output and the runtime field set are unchanged until that selection is approved.
