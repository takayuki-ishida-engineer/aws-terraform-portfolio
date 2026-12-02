"""Historical TUF fixture verification for python-tuf 7.0.1.

Adapted from python-v05-09.py at 0dc90dac24d28d677421a72ce56beb39942f2f49.
Original SHA-256: 0528ea4ab3957492d579f205bc638385c9c36474f630b3a932ce4a1caccc4872.
The fetcher serves fixed bytes. Signature, version, expiry and target checks
are provided by the real Updater. Fixed times apply only to these test objects.
"""
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from tuf.api import exceptions
from tuf.api.metadata import Metadata, Root, Snapshot, Timestamp
from tuf.ngclient import Updater
from tuf.ngclient.fetcher import FetcherInterface

META = "https://tuf-repo-cdn.sigstore.dev"
TARGETS = META + "/targets"
FIX = {
    "15.root.json": "73747011d0857ada15479a16c4cae0f3ed03aac698b523b97e1de314ac9d9ca8",
    "16.root.json": "27aea7e372aa7864065174f0661784fcf8b0e28b1dbfebeada31a0f1fb19167f",
    "166.snapshot.json": "6d61405faa993ba3d07556b79d1e319627cdc06ff879a7b5700967dc25d1d224",
    "14.targets.json": "6a697f7f8908c8ab26c11786ecb490b54acec97fa8c802e399f065f8a0cc1acd",
    "timestamp.json": "cd8957adb281007fbdde44e43e81a0d6a1d163caac8372e5f617b4972cf388de",
    "timestamp.v845.json": "d195f2b0e441b91432816fadb78c80f6d12e6b3bab2f445ec1c2c43676e3b3fc",
    "6494e21ea73fa7ee769f85f57d5a3e6a08725eae1e38c755fc3517c9e6bc0b66.trusted_root.json":
        "6494e21ea73fa7ee769f85f57d5a3e6a08725eae1e38c755fc3517c9e6bc0b66",
}
TARGET_SHA256 = FIX["6494e21ea73fa7ee769f85f57d5a3e6a08725eae1e38c755fc3517c9e6bc0b66.trusted_root.json"]
TARGET_NAME = "trusted_root.json"
TARGET_FIXTURE = f"{TARGET_SHA256}.{TARGET_NAME}"


class Offline(FetcherInterface):
    def __init__(self, files):
        self.files = files
        self.requests = []

    def _fetch(self, url):
        if not url.startswith(META + "/"):
            raise ValueError("unexpected fixture origin")
        self.requests.append(url.removeprefix(META))
        if url not in self.files:
            raise exceptions.DownloadHTTPError("not found", 404)
        return iter([self.files[url]])


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def client(meta, dest, fetcher, bootstrap, reference_time):
    updater = Updater(str(meta), META, str(dest), TARGETS, fetcher=fetcher, bootstrap=bootstrap)
    # Per-instance clock for the historical fixture. Never change a system clock
    # or any freshness control used outside this scratch harness.
    updater._trusted_set.reference_time = reference_time
    return updater


def cache_bytes(meta):
    return {name: (meta / name).read_bytes() for name in ("timestamp.json", "snapshot.json")
            if (meta / name).is_file()}


def checked_fixtures(fixture_dir, reference_time):
    data = {name: (fixture_dir / name).read_bytes() for name in FIX}
    require(all(digest(raw) == FIX[name] for name, raw in data.items()), "fixture digest mismatch")
    roots = [Metadata.from_bytes(data[f"{version}.root.json"]) for version in (15, 16)]
    for root, version in zip(roots, (15, 16), strict=True):
        require(isinstance(root.signed, Root) and root.signed.version == version, "root fixture identity")
    snapshot_bytes = data["166.snapshot.json"]
    snapshot = Metadata.from_bytes(snapshot_bytes)
    require(isinstance(snapshot.signed, Snapshot) and snapshot.signed.version == 166, "snapshot identity")

    identity = {}
    for name, version in (("timestamp.json", 850), ("timestamp.v845.json", 845)):
        metadata = Metadata.from_bytes(data[name])
        require(isinstance(metadata.signed, Timestamp) and metadata.signed.version == version,
                "timestamp fixture identity")
        roots[1].signed.verify_delegate("timestamp", metadata.signed_bytes, metadata.signatures)
        require(not metadata.signed.is_expired(reference_time), "timestamp invalid at reference time")
        reference = metadata.signed.snapshot_meta
        require(reference.version == snapshot.signed.version, "snapshot reference mismatch")
        reference.verify_length_and_hashes(snapshot_bytes)
        identity[str(version)] = {"sha256": digest(data[name]), "bytes": len(data[name]),
                                 "expires": metadata.signed.expires.isoformat(),
                                 "snapshot_version": reference.version,
                                 "snapshot_binding": "version",
                                 "signature_verified_with_root": 16}
    return data, identity


def exercise(case, root, files, data, valid_time):
    meta = root / "metadata"
    dest = root / "targets"
    meta.mkdir(parents=True)
    dest.mkdir()
    initial = Offline(files)
    case_id = case["id"]
    reference = datetime.fromisoformat(case["reference_time"])
    if case_id == "V05-10":
        fetcher = initial
        run = client(meta, dest, fetcher, data["15.root.json"], reference)
    else:
        initial_run = client(meta, dest, initial, data["15.root.json"], valid_time)
        initial_run.refresh()
        require((meta / "root.json").read_bytes() == data["16.root.json"], "cached root v16 mismatch")
        require(cache_bytes(meta) == {"timestamp.json": data["timestamp.json"],
                                      "snapshot.json": data["166.snapshot.json"]}, "seed cache mismatch")
        if case_id == "POS-01":
            info = initial_run.get_targetinfo(TARGET_NAME)
            require(info is not None and info.hashes.get("sha256") == TARGET_SHA256, "signed target digest mismatch")
            downloaded = Path(initial_run.download_target(info, str(dest / TARGET_NAME)))
            target_digest = digest(downloaded.read_bytes())
            require(target_digest == case["target_sha256"], "verified target digest mismatch")
            require(initial.requests == case["requests"], "positive fetch sequence mismatch")
            return {"id": case_id, "outcome": "ACCEPT", "requests": initial.requests,
                    "root_version": 16, "timestamp_version": 850, "snapshot_version": 166,
                    "target_sha256": target_digest, "status": "PASS"}
        replay = dict(files)
        if case_id == "V05-09":
            replay[META + "/timestamp.json"] = data["timestamp.v845.json"]
        fetcher = Offline(replay)
        # Explicit None is the 7.0.1 API for bootstrapping from the already
        # verified cached root. Bootstrap root bytes are compared immediately above.
        run = client(meta, dest, fetcher, None, reference)

    before = cache_bytes(meta)
    try:
        run.refresh()
    except (exceptions.BadVersionNumberError, exceptions.ExpiredMetadataError) as exc:
        require(type(exc).__name__ == case["error_type"] and str(exc) == case["reason"],
                f"{case_id} unexpected refusal type or reason")
    else:
        raise ValueError(f"{case_id} accepted negative")
    after = cache_bytes(meta)
    require(before == after and sorted(before) == case["cache_members"], f"{case_id} cache changed")
    require(fetcher.requests == case["requests"], f"{case_id} unexpected fetch sequence")
    require(not list(dest.iterdir()), f"{case_id} target path written")
    return {"id": case_id, "outcome": "REJECT", "error_type": case["error_type"], "reason": case["reason"],
            "requests": fetcher.requests, "target_files": [],
            "cache_sha256_before": {key: digest(raw) for key, raw in before.items()},
            "cache_sha256_after": {key: digest(raw) for key, raw in after.items()}, "status": "PASS"}


def main(fixture_dir, cases):
    require([case["id"] for case in cases] == ["POS-01", "V05-09", "V05-08", "V05-10"], "unexpected TUF case set")
    valid_time = datetime.fromisoformat(cases[0]["reference_time"]).astimezone(timezone.utc)
    data, identities = checked_fixtures(fixture_dir, valid_time)
    files = {META + "/" + name: data[name] for name in ("16.root.json", "166.snapshot.json",
                                                        "14.targets.json", "timestamp.json")}
    files[TARGETS + "/" + TARGET_FIXTURE] = data[TARGET_FIXTURE]
    with TemporaryDirectory(prefix="fixed-tuf-") as scratch:
        results = [exercise(case, Path(scratch) / case["id"], files, data, valid_time) for case in cases]
    return {"results": results, "timestamp_fixtures": identities}
