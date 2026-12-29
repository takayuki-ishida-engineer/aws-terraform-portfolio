"""The approval policy of the Vault certificate admits that certificate and nothing wider. Offline text only."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[2]
CERTIFICATE = "kubernetes/gitops/vault/certificate.template.yaml"
POLICY = "kubernetes/gitops/vault/approver-policy.template.yaml"
BASE = "kubernetes/platform-bootstrap/security/approver-policy.template.yaml"


def text_of(path):
    return re.sub(r"^ *#.*\n", "", (ROOT / path).read_text(encoding="utf-8"), flags=re.M)


def items(text, key):
    """The scalars of every block list below one key."""
    found = re.findall(rf"^( *){key}:\n((?:\1 *- .+\n)+)", text, re.M)
    return [value for _, block in found for value in re.findall(r'- "?([^"\n]+)"?', block)]


def scalars(text, key):
    return re.findall(rf'^ *(?:- )?{key}: "?([^"\n]+?)"?$', text, re.M)


def findings(certificate, policy):
    request, role, binding = policy.split("\n---\n")
    name = scalars(request, "name")[0]
    issuer = [scalars(certificate, key)[-1:] for key in ("group", "kind", "name")]
    checks = {
        "kinds": [scalars(part, "kind")[0] for part in (request, role, binding)] == ["CertificateRequestPolicy", "ClusterRole", "ClusterRoleBinding"],
        "issuer": [scalars(request, "group"), scalars(request, "kind")[1:], scalars(request, "name")[1:]] == issuer,
        "namespace": items(request, "matchNames") == scalars(certificate, "namespace") == ["vault"],
        "names": items(request, "values") == items(certificate, "dnsNames") and len(items(request, "values")) == 7,
        "usages": items(request, "usages") == items(certificate, "usages") == ["server auth", "client auth"],
        "duration": scalars(request, "maxDuration") == scalars(certificate, "duration") == ["2160h"],
        "key": scalars(request, "algorithm") == scalars(certificate, "algorithm") == ["ECDSA"]
        and scalars(request, "minSize") == scalars(request, "maxSize") == scalars(certificate, "size") == ["256"],
        "role": f'resourceNames: ["{name}"]' in role and 'verbs: ["use"]' in role and role.count("- apiGroups:") == 1,
        "binding": scalars(binding, "name") == [name + "-use", name + "-use", "cert-manager"] and scalars(role, "name") == [name + "-use"]
        and scalars(binding, "namespace") == ["cert-manager"] and scalars(binding, "kind")[1:] == ["ClusterRole", "ServiceAccount"],
    }
    return [key for key, passed in checks.items() if not passed]


class VaultCertificatePolicyTests(unittest.TestCase):
    def test_the_committed_certificate_is_admitted_exactly(self):
        self.assertEqual(findings(text_of(CERTIFICATE), text_of(POLICY)), [])

    def test_each_difference_is_found(self):
        certificate, policy = text_of(CERTIFICATE), text_of(POLICY)
        for reason, old, new in (("names", "- vault-active.vault.svc\n", '- "*"\n'), ("names", "        - vault-internal\n", ""),
                                 ("usages", "      - client auth\n", "      - client auth\n      - cert sign\n"),
                                 ("namespace", "        - vault\n  allowed", '        - "*"\n  allowed'),
                                 ("issuer", "${pca_cluster_issuer_name}", "*"), ("duration", "2160h", "8760h"),
                                 ("key", "minSize: 256", "minSize: 224"), ("role", '["${project}-vault-tls"]', '["*"]'),
                                 ("binding", "name: cert-manager", "name: default")):
            with self.subTest(reason=reason, new=new):
                self.assertIn(old, policy)
                self.assertIn(reason, findings(certificate, policy.replace(old, new)))
        self.assertIn("names", findings(certificate.replace("- vault-internal\n", "- other.invalid\n"), policy))

    def test_the_base_policy_stays_narrow(self):
        base = text_of(BASE)
        self.assertEqual(items(base, "values"), ["aws-load-balancer-webhook-service.kube-system.svc",
                                                 "aws-load-balancer-webhook-service.kube-system.svc.cluster.local"])
        self.assertEqual(items(base, "usages"), ["server auth", "digital signature"])


if __name__ == "__main__":
    unittest.main()
