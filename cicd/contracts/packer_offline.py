"""The only Packer call that may run without a cloud: a syntax check of a committed template with synthetic values.

`packer validate` without -syntax-only and `packer build` ask AWS for images and credentials. They belong to an operator
workstation in an approved phase and are refused here, whatever wraps them.
    python3 cicd/contracts/packer_offline.py packer/ec2-service.pkr.hcl <values.json>
"""
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
CREDENTIALS = re.compile(r"AWS_(?!EC2_METADATA_DISABLED$)|PKR_VAR_|PACKER_(?!NO_COLOR$)|HCP_|GITHUB_TOKEN$|.*_PROXY$|.*_proxy$")
# A synthetic value: a dummy ID of zeros, a name under example.invalid, or a plain word. Never a real account or image.
REAL_VALUE = re.compile(r"(?<![0-9a-f])(?!0{12}(?![0-9]))\d{12}(?![0-9a-f])|(?:ami|subnet|sg|vpc)-(?!0{7,16}\d?(?![0-9a-f]))[0-9a-f]{8,17}|AKIA|ASIA|BEGIN ")


class PackerRefused(ValueError):
    """The call would leave the offline boundary."""


def require(condition, reason):
    if not condition:
        raise PackerRefused(reason)


def command(packer, template, values, environment):
    """(argument list, clean environment) of the syntax check, or a refusal."""
    path = Path(template)
    require(re.fullmatch(r"packer/[a-z0-9-]+\.pkr\.hcl", str(path)) is not None and (ROOT / path).is_file(), "template")
    require(not [name for name in environment if CREDENTIALS.match(name)], "environment")
    document = json.loads(Path(values).read_text(encoding="utf-8"))
    require(isinstance(document, dict) and document, "values")
    require(not REAL_VALUE.search(json.dumps(document)), "real_value")
    clean = {"PATH": environment.get("PATH", "/usr/bin:/bin"), "HOME": "/nonexistent", "CHECKPOINT_DISABLE": "1", "PACKER_NO_COLOR": "1",
             "AWS_EC2_METADATA_DISABLED": "true"}
    return [packer, "validate", "-syntax-only", "-var-file=" + str(Path(values).resolve()), str(ROOT / path)], clean


def refuse_other(arguments):
    """For wrappers and reviews: is this exact argument list the offline syntax check?"""
    require(len(arguments) == 5 and arguments[1:3] == ["validate", "-syntax-only"] and arguments[3].startswith("-var-file=")
            and re.search(r"/packer/[a-z0-9-]+\.pkr\.hcl$", arguments[4]) is not None, "only_syntax_check")


def run(packer, template, values, environment=None, start=subprocess.run):
    arguments, clean = command(packer, template, values, dict(os.environ if environment is None else environment))
    refuse_other(arguments)
    return start(arguments, env=clean, cwd=ROOT, check=False, timeout=60).returncode


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: packer_offline.py packer/<template>.pkr.hcl <values.json>")
    try:
        raise SystemExit(run("packer", sys.argv[1], sys.argv[2]))
    except PackerRefused as refusal:
        raise SystemExit("Refused (" + str(refusal) + ")")
