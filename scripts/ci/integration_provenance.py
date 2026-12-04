#!/usr/bin/env python3
"""CI-INT method (b): authenticate release bytes before running Terraform.

Fixed CORE R-C02 T1-T3 pins; no Terraform invocation or network access here.
The workflow acquires the four exact public inputs using its existing curl.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

PRIMARY = "C874011F0AB405110D02105534365D9472D7468F"
SIGNER = "374EC75B485913604A831CC7C820C6D5CD27AB87"
ARCHIVE = "terraform_1.17.0_linux_amd64.zip"
ARCHIVE_SHA256 = "c168cab7c637a8769fdb90089ddd19de701bc6ff8aca64dc2e2185fe46f59f67"
GPG_BINARY_PINS = {
    "/usr/bin/gpg": "403e04c779ad9fab3895c405f8c53d35ab59fa8e3b8bbe3437f61bc41f468dd4",
    "/usr/bin/gpgv": "f14d026b9eae172c432e015bce227483293b4966f2f3fdcfa582f71d3dbb2ae8",
}
PINS = {
    "hashicorp_pgp_public.asc": "c2f5bc1163bd8d15a711616b587bcede212d045a5b8b52df01c74095897cd065",
    "terraform_1.17.0_SHA256SUMS": "8a324f66c91b6d741e88eed20f655bcf4d92dbe34bdcc894d085dfaf3d432abd",
    "terraform_1.17.0_SHA256SUMS.72D7468F.sig": "a60e7fe7227eb40282357e73728d902deaa5c2532bd4cd878352ac3737a543e3",
}


class ProvenanceError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise ProvenanceError(message)


def sha256(path):
    require(path.is_file() and not path.is_symlink(), "missing_or_unsafe_file:" + str(path))
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_status(status):
    records = [line.split()[1:] for line in status.splitlines() if line.startswith("[GNUPG:]")]
    bad = {"BADSIG", "ERRSIG", "EXPKEYSIG", "REVKEYSIG", "NO_PUBKEY", "EXPSIG", "FAILURE", "NODATA"}
    require(not any(row and row[0] in bad for row in records), "invalid_signature_status")
    valid = [row for row in records if row and row[0] == "VALIDSIG"]
    good = [row for row in records if row and row[0] == "GOODSIG"]
    require(len(valid) == 1 and len(good) == 1 and len(valid[0]) == 11, "missing_or_ambiguous_signature")
    require(valid[0][1] == SIGNER and valid[0][-1] == PRIMARY
            and good[0][1] == SIGNER[-16:], "wrong_manifest_signer")
    return {"primary_fingerprint": PRIMARY, "signing_fingerprint": SIGNER}


def manifest_digest(text, archive, expected):
    rows = []
    for line in text.splitlines():
        match = re.fullmatch(r"([a-f0-9]{64})  ([A-Za-z0-9_.-]+)", line)
        require(match is not None, "invalid_manifest_line")
        rows.append(match.groups())
    names = [name for _, name in rows]
    require(len(names) == len(set(names)), "duplicate_manifest_entry")
    matches = [digest for digest, name in rows if name == archive]
    require(matches == [expected], "wrong_or_missing_archive_manifest_entry")
    return matches[0]


def bind_archive(archive, expected, executable, runner_temp):
    actual_archive = sha256(archive)
    require(actual_archive == expected, "archive_digest_mismatch")
    with zipfile.ZipFile(archive) as package:
        matches = [info for info in package.infolist() if info.filename == "terraform"]
        require(len(matches) == 1 and not matches[0].is_dir(), "missing_or_duplicate_archive_binary")
        with package.open(matches[0]) as stream:
            extracted_sha256 = hashlib.file_digest(stream, "sha256").hexdigest()
    require(executable.is_absolute() and executable == executable.resolve(strict=True)
            and executable.name == "terraform" and executable.is_relative_to(runner_temp)
            and os.access(executable, os.X_OK), "unsafe_installed_executable_path")
    installed_sha256 = sha256(executable)
    require(installed_sha256 == extracted_sha256, "installed_binary_digest_mismatch")
    return {"archive_sha256": actual_archive, "archive_binary_sha256": extracted_sha256,
            "installed_binary_sha256": installed_sha256, "installed_path": str(executable)}


def install_archive(archive, expected, directory, runner_temp):
    """Install only the binary from the authenticated release archive."""
    require(directory == directory.resolve(strict=True) and directory.is_relative_to(runner_temp),
            "unsafe_install_directory")
    binary_dir = directory / "bin"
    require(sha256(archive) == expected, "archive_digest_mismatch")
    with zipfile.ZipFile(archive) as package:
        matches = [item for item in package.infolist() if item.filename == "terraform"]
        require(len(matches) == 1 and not matches[0].is_dir(), "missing_or_duplicate_archive_binary")
        binary_dir.mkdir(mode=0o700)
        executable = binary_dir / "terraform"
        try:
            with package.open(matches[0]) as source, executable.open("xb") as output:
                shutil.copyfileobj(source, output, length=1024 * 1024)
            executable.chmod(0o700)
            return bind_archive(archive, expected, executable, runner_temp)
        except BaseException:
            executable.unlink(missing_ok=True)
            binary_dir.rmdir()
            raise


def authenticate(directory):
    for path, digest in GPG_BINARY_PINS.items():
        require(sha256(Path(path)) == digest, "unqualified_gpg_binary:" + path)
    for name, pin in PINS.items():
        require(sha256(directory / name) == pin, "trust_input_digest_mismatch:" + name)
    with tempfile.TemporaryDirectory(prefix="gpg-", dir=directory) as home:
        env = {"PATH": "/usr/bin:/bin", "GNUPGHOME": home, "LANG": "C"}
        keyring = str(Path(home) / "publisher.gpg")
        subprocess.run(["/usr/bin/gpg", "--batch", "--no-tty", "--no-options", "--output", keyring,
                        "--dearmor", str(directory / "hashicorp_pgp_public.asc")],
                       env=env, check=True, capture_output=True, timeout=30)
        result = subprocess.run(["/usr/bin/gpgv", "--status-fd", "1", "--keyring", keyring,
                                 str(directory / "terraform_1.17.0_SHA256SUMS.72D7468F.sig"),
                                 str(directory / "terraform_1.17.0_SHA256SUMS")],
                                env=env, check=True, capture_output=True, text=True, timeout=30)
        return verify_status(result.stdout)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--install", action="store_true", help="install verified Terraform and register its bin directory")
    args = parser.parse_args(argv)
    try:
        require(os.environ.get("RUNNER_OS") == "Linux" and os.environ.get("RUNNER_ARCH") == "X64", "unqualified_platform")
        root = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
        directory = args.directory.resolve(strict=True)
        require(directory.is_relative_to(root), "unsafe_provenance_directory")
        signer = authenticate(directory)
        expected = manifest_digest((directory / "terraform_1.17.0_SHA256SUMS").read_text(encoding="ascii"), ARCHIVE, ARCHIVE_SHA256)
        if args.install:
            record = install_archive(directory / ARCHIVE, expected, directory, root)
            bin_dir = str(Path(record["installed_path"]).parent)
            require("\n" not in bin_dir and "\r" not in bin_dir, "unsafe_github_path_entry")
            with Path(os.environ["GITHUB_PATH"]).open("a", encoding="utf-8") as path_file:
                path_file.write(bin_dir + "\n")
        else:
            installed = shutil.which("terraform")
            require(installed is not None, "terraform_not_on_path")
            record = bind_archive(directory / ARCHIVE, expected, Path(installed), root)
        print("CI_TERRAFORM_PROVENANCE=" + json.dumps({"schema": 1, "method": "b", "version": "1.17.0",
              "archive": ARCHIVE, "status": "passed", "run_id": os.environ["GITHUB_RUN_ID"],
              "run_attempt": os.environ["GITHUB_RUN_ATTEMPT"], "job": os.environ["GITHUB_JOB"],
              "trust_pins": PINS, "gpg_binary_pins": GPG_BINARY_PINS, **signer, **record}, sort_keys=True))
        return 0
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, subprocess.SubprocessError) as exc:
        print("Terraform provenance refused: " + str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
