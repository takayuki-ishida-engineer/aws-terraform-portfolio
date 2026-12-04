"""Render a protected-bootstrap workload Namespace on stdout."""

import argparse
import json
import re


def render(name, psa_version):
    if (not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", name)
            or name.startswith("kube-") or name == "default"):
        raise ValueError("a dedicated workload namespace is required")
    if not re.fullmatch(r"v1\.[1-9][0-9]*", psa_version):
        raise ValueError("use an explicitly approved Kubernetes minor version")
    admission = {
        f"pod-security.kubernetes.io/{mode}{suffix}": value
        for mode in ("enforce", "audit", "warn")
        for suffix, value in (("", "restricted"), ("-version", psa_version))
    }
    return {
        "apiVersion": "v1",
        "kind": "Namespace",
        "metadata": {
            "name": name,
            "labels": admission | {"policy.sigstore.dev/include": "true"},
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", required=True)
    parser.add_argument("--psa-version", required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(render(args.name, args.psa_version), indent=2))
    except ValueError as error:
        parser.error(str(error))
