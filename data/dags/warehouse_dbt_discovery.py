"""Offline discovery for the A3 scheduler image, with an independent local pin."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import stat

from warehouse_dbt_deployment import LIMIT, PackagePin, _instant, inspect_package

MWAA_DAG_DIRECTORY = "/usr/local/airflow/dags"
PACKAGE_FILE = "warehouse-dbt.package.json"


def _read_file(path, limit, *, trusted=False):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= limit:
            raise ValueError("invalid-local-discovery-input")
        if trusted and (info.st_uid not in {0, os.geteuid()} or info.st_mode & 0o022
                        or info.st_nlink != 1):
            raise ValueError("unsafe-discovery-pin-permissions")
        raw = stream.read(limit + 1)
        if len(raw) != info.st_size:
            raise ValueError("incomplete-local-discovery-input")
        return raw


def _unique_pairs(pairs):
    output = {}
    for name, value in pairs:
        if name in output:
            raise ValueError("duplicate-discovery-pin-key")
        output[name] = value
    return output


def _discover(*, delivery_root, trust_root, now, expected_pin_sha256=None):
    """Verify one object against a separately provisioned active-generation pin.

    The scheduler operator provides a protected, local trust directory and an
    independent delivery directory. The result is a discovery descriptor with
    Stage 4 blocked. No Airflow task, payload module or external service runs.
    """
    delivery_root, trust_root = Path(delivery_root), Path(trust_root)
    if (not delivery_root.is_absolute() or not trust_root.is_absolute()
            or delivery_root != delivery_root.resolve(strict=True)
            or trust_root != trust_root.resolve(strict=True)
            or not delivery_root.is_dir() or not trust_root.is_dir()
            or trust_root.is_relative_to(delivery_root) or delivery_root.is_relative_to(trust_root)):
        raise ValueError("delivery-and-trust-roots-must-be-independent")
    trust_info = trust_root.stat()
    if trust_info.st_uid not in {0, os.geteuid()} or trust_info.st_mode & 0o022:
        raise ValueError("unsafe-discovery-trust-directory")

    pin_raw = _read_file(trust_root / "warehouse-dbt.active.json", 8192, trusted=True)
    if expected_pin_sha256 is not None and hashlib.sha256(pin_raw).hexdigest() != expected_pin_sha256:
        raise ValueError("startup-pin-digest-mismatch")
    document = json.loads(pin_raw, object_pairs_hook=_unique_pairs)
    if not isinstance(document, dict) or document.keys() != {
        "schema", "generation", "scope", "package_sha256", "dag_commit", "dag_sha256", "expires_at"
    } or document["schema"] != "warehouse-dbt-active-pin-v1":
        raise ValueError("invalid-discovery-pin")
    pin = PackagePin(document["generation"], document["scope"], document["package_sha256"],
                     document["dag_commit"], document["dag_sha256"], _instant(document["expires_at"]))
    package = _read_file(delivery_root / PACKAGE_FILE, LIMIT)
    verified = inspect_package(package, pin=pin, now=now)
    installed = _read_file(Path(__file__).with_name("warehouse_dbt.py"), LIMIT)
    if hashlib.sha256(installed).hexdigest() != pin.dag_sha256:
        raise ValueError("installed-dag-does-not-match-reviewed-source")
    if pin_raw != _read_file(trust_root / "warehouse-dbt.active.json", 8192, trusted=True):
        raise ValueError("active-generation-changed-during-discovery")
    return verified


def discover(*, delivery_root, trust_root, now, expected_pin_sha256=None):
    verified = _discover(delivery_root=delivery_root, trust_root=trust_root, now=now,
                         expected_pin_sha256=expected_pin_sha256)
    return {
        "dag_id": "a3_warehouse_dbt",
        "generation": verified["generation"],
        "scope": verified["scope"],
        "source": verified["source"],
        "activation": verified["activation"],
    }


def discover_startup(env, now):
    keys = ("V17_WAREHOUSE_DELIVERY_ROOT", "V17_WAREHOUSE_TRUST_ROOT", "V17_WAREHOUSE_PIN_SHA256")
    if not all(env.get(key) for key in keys):
        return None
    if env[keys[0]] != MWAA_DAG_DIRECTORY:
        raise ValueError("discovery-startup-requires-mwaa-dag-directory")
    return _discover(delivery_root=MWAA_DAG_DIRECTORY, trust_root=env[keys[1]], now=now,
                     expected_pin_sha256=env[keys[2]])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--delivery-root", required=True)
    parser.add_argument("--trust-root", required=True)
    args = parser.parse_args()
    try:
        output = discover(delivery_root=args.delivery_root, trust_root=args.trust_root,
                          now=datetime.now(timezone.utc))
    except (OSError, TypeError, ValueError) as error:
        parser.exit(1, f"A3 discovery refused: {error}\n")
    print(json.dumps(output, sort_keys=True))


if __name__ == "__main__":
    main()
