#!/usr/bin/env python3
"""Verify the pre-implementation chart and image pins (candidate tool, not run by CI).

Subcommands:
  check PINS                 structural check of kubernetes/gitops/pins.preimplementation.json
  fetch PINS DEST            download every https chart archive into the empty directory
                             DEST and verify its sha256 (HTTPS only; no credentials)
  verify-archive PINS FILE   verify a chart archive pulled separately, for example with
                             `helm pull oci://<ref> --version <v>`, against the https sha256
                             or the OCI chart layer digest

The tool never writes outside DEST, never touches the protected lock files and never
contacts a cluster or a cloud API. Exit status 0 means every checked item matched.
"""
import argparse
import hashlib
import json
import pathlib
import re
import sys
import urllib.parse
import urllib.request

DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")
HEX = re.compile(r"^[0-9a-f]{64}$")
VERSION = re.compile(r"^v?[0-9]+\.[0-9]+\.[0-9]+(?:[-+][0-9A-Za-z.-]+)?$")
NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")
MAX_ARCHIVE_BYTES = 64 * 1024 * 1024
# Image index platforms as registries publish them (os/architecture[/variant]).
PLATFORM = re.compile(r"^(linux|windows)/(amd64|arm64|arm|ppc64le|s390x)(/v[0-9]+)?$")


class PinError(Exception):
    pass


def require(condition, message):
    if not condition:
        raise PinError(message)


def load(path):
    data = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    check(data)
    return data


def check(data):
    """Raise PinError unless the pins document has the reviewed shape."""
    require(isinstance(data, dict), "pins_not_an_object")
    require(data.get("status") == "PREIMPLEMENTATION_PIN_RECORD", "pins_status")
    required = {"helm_https_charts", "oci_charts", "images", "not_verified"}
    require(required <= set(data), "pins_fields")
    seen = set()
    for item in data["helm_https_charts"]:
        require(set(item) >= {"chart", "version", "url", "sha256"}, "https_chart_fields")
        require(NAME.match(item["chart"]) and VERSION.match(item["version"]), "https_chart_name_or_version:" + str(item.get("chart")))
        url = urllib.parse.urlsplit(item["url"])
        require(url.scheme == "https" and url.netloc and not url.username and not url.password and not url.query,
                "https_chart_url:" + item["chart"])
        require(url.path.endswith(".tgz"), "https_chart_archive:" + item["chart"])
        require(HEX.match(item["sha256"]), "https_chart_sha256:" + item["chart"])
        key = ("https", item["chart"], item["version"])
        require(key not in seen, "duplicate_chart:" + item["chart"])
        seen.add(key)
    for item in data["oci_charts"]:
        require(set(item) >= {"chart", "version", "oci_ref", "manifest_digest"}, "oci_chart_fields")
        require(NAME.match(item["chart"]) and VERSION.match(item["version"]), "oci_chart_name_or_version:" + str(item.get("chart")))
        require(item["oci_ref"].startswith("oci://") and "@" not in item["oci_ref"], "oci_ref:" + item["chart"])
        require(DIGEST.match(item["manifest_digest"]), "oci_manifest_digest:" + item["chart"])
        layer = item.get("chart_layer_digest")
        require(layer is None or DIGEST.match(layer), "oci_layer_digest:" + item["chart"])
        key = ("oci", item["chart"], item["version"])
        require(key not in seen, "duplicate_chart:" + item["chart"])
        seen.add(key)
    refs = set()
    for item in data["images"]:
        require(set(item) >= {"ref", "digest"}, "image_fields")
        require(re.match(r"^[a-z0-9.-]+(?::[0-9]+)?/[a-z0-9._/-]+:[A-Za-z0-9._-]+$", item["ref"]), "image_ref:" + str(item.get("ref")))
        require(DIGEST.match(item["digest"]), "image_digest:" + item["ref"])
        for platform, digest in item.get("platforms", {}).items():
            require(PLATFORM.match(platform) and DIGEST.match(digest), "image_platform:" + item["ref"])
        require(item["ref"] not in refs, "duplicate_image:" + item["ref"])
        refs.add(item["ref"])
    require(isinstance(data["not_verified"], list) and all(isinstance(x, str) and x for x in data["not_verified"]), "not_verified")


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


class HttpsOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        require(urllib.parse.urlsplit(newurl).scheme == "https", "redirect_not_https:" + newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(data, dest):
    dest = pathlib.Path(dest)
    require(dest.is_dir() and not any(dest.iterdir()), "destination_not_an_empty_directory")
    opener = urllib.request.build_opener(HttpsOnly())
    results = []
    for item in data["helm_https_charts"]:
        target = dest / pathlib.PurePosixPath(urllib.parse.urlsplit(item["url"]).path).name
        require(target.parent == dest, "archive_name")
        with opener.open(urllib.request.Request(item["url"], headers={"User-Agent": "pin-verifier"}), timeout=60) as response:
            body = response.read(MAX_ARCHIVE_BYTES + 1)
        require(len(body) <= MAX_ARCHIVE_BYTES, "archive_too_large:" + item["chart"])
        target.write_bytes(body)
        actual = hashlib.sha256(body).hexdigest()
        results.append({"chart": item["chart"], "version": item["version"], "file": target.name, "match": actual == item["sha256"]})
    return results


def verify_archive(data, file):
    actual = sha256_file(file)
    name = pathlib.Path(file).name
    for item in data["helm_https_charts"]:
        if pathlib.PurePosixPath(urllib.parse.urlsplit(item["url"]).path).name == name:
            return {"chart": item["chart"], "kind": "https", "match": actual == item["sha256"]}
    for item in data["oci_charts"]:
        if name == "%s-%s.tgz" % (item["chart"], item["version"]):
            expected = item.get("chart_layer_digest")
            require(expected is not None, "oci_layer_digest_not_recorded:" + item["chart"])
            return {"chart": item["chart"], "kind": "oci", "match": "sha256:" + actual == expected}
    raise PinError("archive_not_pinned:" + name)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check").add_argument("pins")
    fetch_parser = sub.add_parser("fetch")
    fetch_parser.add_argument("pins")
    fetch_parser.add_argument("dest")
    verify_parser = sub.add_parser("verify-archive")
    verify_parser.add_argument("pins")
    verify_parser.add_argument("file")
    args = parser.parse_args(argv)
    try:
        data = load(args.pins)
        if args.command == "check":
            result = {"status": "ok", "https_charts": len(data["helm_https_charts"]), "oci_charts": len(data["oci_charts"]), "images": len(data["images"])}
            ok = True
        elif args.command == "fetch":
            result = fetch(data, args.dest)
            ok = all(item["match"] for item in result)
        else:
            result = verify_archive(data, args.file)
            ok = result["match"]
    except (PinError, ValueError, OSError) as error:
        print(json.dumps({"status": "error", "reason": str(error)}))
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
