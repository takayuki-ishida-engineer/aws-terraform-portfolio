"""Read-only managed Argo CD capability readback (Batch 11B B7, DUET-11B-203). Not executed here.

Emits the argo-readiness v1 payload that the E060 check of selection_contract compares:
capability_arn, capability_type, capability_generation, namespace, projects, evidence_refs
and reader_id. The ARN, type and Argo CD namespace come from the EKS capability description,
the projects from the AppProjects in that namespace. capability_generation is the reader
generation registered for this reader in the trusted context (independent_readers), and
evidence_refs are the evidence records the output will be registered under; both are inputs,
never derived here.

Only read calls are made (AWS CLI describe, kubectl get) with the caller's own environment;
this file holds no credential, endpoint or account value.
"""
import argparse
import json
import re
import subprocess
import sys

READER_ID = re.compile(r"[a-z0-9][a-z0-9-]{2,63}")
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,99}")
EVIDENCE_REF = re.compile(r"EV-[A-Z0-9-]{3,60}")


def run(command):
    done = subprocess.run(command, capture_output=True, text=True, check=False)
    if done.returncode != 0:
        raise RuntimeError(command[0] + " " + command[1] + " failed")
    return json.loads(done.stdout or "{}")


def collect(cluster, capability, generation, evidence_refs, reader_id):
    described = run(["aws", "eks", "describe-capability", "--cluster-name", cluster,
                     "--capability-name", capability, "--output", "json"])["capability"]
    namespace = described["configuration"]["argoCd"]["namespace"]
    projects = run(["kubectl", "get", "appprojects.argoproj.io", "--namespace", namespace, "-o", "json"])
    return dict(capability_arn=described["arn"], capability_type=described["type"],
                capability_generation=generation, namespace=namespace,
                projects=sorted(p["metadata"]["name"] for p in projects.get("items", [])),
                evidence_refs=sorted(set(evidence_refs)), reader_id=reader_id)


# 11B B7 | Phase 04: confirm the DescribeCapability response fields (capability.arn, .type,
# .configuration.argoCd.namespace) against the EKS API before the output is registered.
def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0], allow_abbrev=False)
    parser.add_argument("--reader-id", required=True)
    parser.add_argument("--cluster-name", required=True)
    parser.add_argument("--capability-name", required=True)
    parser.add_argument("--generation", required=True, type=int)
    parser.add_argument("--evidence-ref", action="append", required=True)
    args = parser.parse_args(argv)
    if (READER_ID.fullmatch(args.reader_id) is None or NAME.fullmatch(args.cluster_name) is None
            or NAME.fullmatch(args.capability_name) is None or args.generation < 1
            or not all(EVIDENCE_REF.fullmatch(ref) for ref in args.evidence_ref)):
        parser.error("invalid reader id, names, generation or evidence reference")
    output = collect(args.cluster_name, args.capability_name, args.generation, args.evidence_ref, args.reader_id)
    json.dump(output, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
