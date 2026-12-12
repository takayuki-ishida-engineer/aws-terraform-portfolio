# platform_addon_identities (pre-implementation, pass 9)

EKS Pod Identity roles for in-cluster add-ons that design page 1 shows but that had no
AWS identity in source. Nothing here has been planned, applied or verified against AWS.

| Add-on | Role | Binding (default) | Permissions |
| --- | --- | --- | --- |
| `privateca-issuer` | `<prefix>-role-privateca-issuer` | `cert-manager/aws-privateca-issuer` | Describe and GetCertificate on the CA. `IssueCertificate` only with the `EndEntityCertificate/V1` template |
| `policy-controller` | `<prefix>-role-policy-controller` | `cosign-system/policy-controller-webhook` | `ecr:GetAuthorizationToken` (no resource-level permission); image, layer and describe reads on the named repositories only |
| `dbt` | `<prefix>-role-dbt` | given by the root | `redshift-serverless:GetCredentials` and `GetWorkgroup` on one workgroup (IAM credentials, no stored password) |

## Effective configuration

| Setting | Value | Source |
| --- | --- | --- |
| Trust | `pods.eks.amazonaws.com`, `sts:AssumeRole` and `sts:TagSession` | Module Fixed |
| Trust conditions | `aws:SourceAccount` and the Pod Identity session tags: cluster name, namespace and ServiceAccount | Module Fixed |
| Session duration | 1 hour | Module Fixed |
| Association tag | `<cluster>-pod-identity-<addon>`, `service = eks` | Module Fixed |
| Namespaces and ServiceAccounts | as in the table | Module Default; the root may override |

## Inputs and outputs

- Inputs: `expected_scope`, `name_prefix`, `cluster_name`, `privateca_issuer` (`ca_arn`
  in the same account and Region), `policy_controller` (`repository_names`, no
  wildcard), `dbt` (`workgroup_arn` in the same account and Region) and `tags`.
- Outputs: `role_arns`, and `bindings`, which the manifests in
  `kubernetes/platform-security/` and `kubernetes/apps/data-workloads/` must match.

The `eks-pod-identity-agent` add-on (`eks_cluster_addons`) is required. Private nodes
need the `eks-auth` interface endpoint (design page 1, FR-07).
