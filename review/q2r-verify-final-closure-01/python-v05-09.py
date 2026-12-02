"""V05-09 timestamp replay with python-tuf (ngclient), common conditions with the Go harness.

Run only in the already-qualified Python environment (python-tuf 7.0.1 from sigstore-4.5.1.lock.txt),
inside the approved network-none isolation, BEFORE 2026-12-03T07:21:51Z (v845 expiry; python-tuf
uses the current time as reference). Fixtures by fixed digest only:
  root v15/v16, snapshot 166, targets 14, trusted_root (Codex fixed digests),
  timestamp v850 cd8957ad..., timestamp v845 d195f2b0... (sigstore/root-signing@9ae68d39).
Expected: REJECT with tuf.api.exceptions.BadVersionNumberError, message containing
"845" and "850"; cached timestamp stays v850; no snapshot/targets/target request after the
replayed timestamp; no target file written. Exit non-zero on any deviation.
"""
import hashlib, json, os, shutil, sys, tempfile
from tuf.api import exceptions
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


class Offline(FetcherInterface):
    def __init__(self, files):
        self.files, self.requests = files, []

    def _fetch(self, url):
        self.requests.append(url.replace(TARGETS, "/targets").replace(META, ""))
        if url not in self.files:
            raise exceptions.DownloadHTTPError("not found", 404)
        return iter([self.files[url]])


def main(fx):
    data = {}
    for name, digest in FIX.items():
        b = open(os.path.join(fx, name), "rb").read()
        if hashlib.sha256(b).hexdigest() != digest:
            sys.exit("fixture digest mismatch: " + name)
        data[name] = b
    files = {META + "/16.root.json": data["16.root.json"], META + "/timestamp.json": data["timestamp.json"],
             META + "/166.snapshot.json": data["166.snapshot.json"], META + "/14.targets.json": data["14.targets.json"],
             TARGETS + "/6494e21ea73fa7ee769f85f57d5a3e6a08725eae1e38c755fc3517c9e6bc0b66.trusted_root.json":
                 data["6494e21ea73fa7ee769f85f57d5a3e6a08725eae1e38c755fc3517c9e6bc0b66.trusted_root.json"]}
    work = tempfile.mkdtemp()
    meta, tdir = os.path.join(work, "meta"), os.path.join(work, "targets")
    os.makedirs(meta); os.makedirs(tdir)
    open(os.path.join(meta, "root.json"), "wb").write(data["15.root.json"])
    # POS: establish cache with timestamp v850
    up = Updater(meta, META, tdir, TARGETS, Offline(files))
    up.refresh()
    if json.load(open(os.path.join(meta, "timestamp.json")))["signed"]["version"] != 850:
        sys.exit("cache not established at v850")
    # V05-09: replay signed v845 against cached v850
    replay = dict(files); replay[META + "/timestamp.json"] = data["timestamp.v845.json"]
    f = Offline(replay)
    result = {"id": "V05-09", "engine": "python-tuf ngclient"}
    try:
        Updater(meta, META, tdir, TARGETS, f).refresh()
        result.update(outcome="ACCEPT")
    except exceptions.BadVersionNumberError as e:
        result.update(outcome="REJECT", error_type="BadVersionNumberError", error=str(e))
    except Exception as e:  # any other type is a FAIL
        result.update(outcome="REJECT", error_type=type(e).__name__, error=str(e))
    result["requests"] = f.requests
    result["cached_timestamp_version_after"] = json.load(open(os.path.join(meta, "timestamp.json")))["signed"]["version"]
    result["target_files"] = sorted(os.listdir(tdir))
    ok = (result["outcome"] == "REJECT" and result.get("error_type") == "BadVersionNumberError"
          and "845" in result["error"] and "850" in result["error"]
          and result["cached_timestamp_version_after"] == 850 and result["target_files"] == []
          and not any(r.startswith(("/166.snapshot.json", "/14.targets.json", "/targets/")) for r in f.requests))
    result["status"] = "PASS" if ok else "FAIL"
    print(json.dumps(result, indent=1))
    shutil.rmtree(work)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main(sys.argv[1])
