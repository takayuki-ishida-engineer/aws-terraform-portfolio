"""Generations of every mirrored image: the digest in use, the digests kept for a rollback, and their signature objects.

kubernetes/image-generations.json is the only place that approves an image for a private repository. The raw indexes stay
in two separate locks: images.lock.json for the three runtime images and addon-images.lock.json for the add-ons.
Nothing here pulls, copies, signs or deletes an image.
"""
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
TABLE = "kubernetes/image-generations.json"
CORE, ADDONS = "kubernetes/images.lock.json", "kubernetes/addon-images.lock.json"
PINS, POLICY = "kubernetes/gitops/pins.preimplementation.json", "cicd/mirror/mirror-policy.json"
FIELDS = {"lock", "group", "source", "tag", "active", "previous", "referrers", "approved", "used_by"}
PREVIOUS = {"digest", "tag", "children", "until"}
OBJECTS = {"signature", "sbom", "provenance"}
PURPOSE = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")
DIGEST = re.compile(r"sha256:[0-9a-f]{64}")
DAY = re.compile(r"20\d\d-[01]\d-[0-3]\d")
SHA = re.compile(r"[0-9a-f]{64}")


def read(path, root=ROOT):
    return json.loads((Path(root) / path).read_text(encoding="utf-8"))


def recorded(root=ROOT):
    """{(source, tag): (place, digest)} of the two locks and of the pin record."""
    found = {(row["source"], row["tag"]): (path, row["digest"]) for path in (CORE, ADDONS) for row in read(path, root)["images"]}
    for row in read(PINS, root)["images"]:
        source, tag = row["ref"].replace("registry-1.docker.io/", "docker.io/").rsplit(":", 1)
        found.setdefault((source, tag), (None, row["digest"]))
    return found


def objects(row):
    """Every digest that belongs to one image: active, earlier generations, their children and their signature objects."""
    earlier = {item["digest"]: item["tag"] for item in row["previous"]}
    children = {digest for item in row["previous"] for digest in item["children"]}
    signed = {digest for names in row["referrers"].values() for digest in names.values() if digest}
    return earlier, children, signed


def problems(document, images, policy):
    found, groups = [], {}
    if document.get("schema") != "image-generations-v1" or set(document) != {"schema", "status", "about", "rules", "images", "managed_by_aws"}:
        return ["fields"]
    limit, kept = document["rules"]["images_per_group"], document["rules"]["previous_kept"]
    for purpose, row in document["images"].items():
        if not PURPOSE.fullmatch(purpose) or len(purpose) > 40 or set(row) != FIELDS or not row["used_by"]:
            found.append(purpose + ":fields")
            continue
        groups.setdefault(row["group"], []).append(purpose)
        if images.get((row["source"], row["tag"])) != (row["lock"], row["active"]):
            found.append(purpose + ":the digest or its lock differs from the record")
        earlier, children, signed = objects(row)
        wrong = [item for item in row["previous"] if set(item) != PREVIOUS or not DAY.fullmatch(item["until"])]
        if wrong or len(row["previous"]) > kept or row["active"] in earlier or len(earlier) != len(row["previous"]):
            found.append(purpose + ":previous generations")
        if not all(DIGEST.fullmatch(digest) for digest in [row["active"], *earlier, *children, *signed]):
            found.append(purpose + ":digest")
        if set(row["referrers"]) - {row["active"], *earlier} or any(set(names) != OBJECTS for names in row["referrers"].values()):
            found.append(purpose + ":referrers")
        if row["approved"] and row["group"] != "core":
            if row["lock"] is None:
                found.append(purpose + ":approved without a committed index")
            entry = policy.get(row["source"], {})
            if entry.get("allowed") is not True:
                found.append(purpose + ":approved against the mirror policy")
            elif entry.get("mode") == "publisher_key" and not entry.get("key_sha256"):
                found.append(purpose + ":approved without the recorded publisher key")
            if not row["referrers"].get(row["active"], {}).get("signature"):
                found.append(purpose + ":approved without the signature of the publisher")
    found += [f"{group}:more than {limit} images" for group, names in groups.items() if len(names) > limit]
    if any(not value.strip() for row in document["managed_by_aws"] for value in row.values()):
        found.append("managed_by_aws")
    return found


def weak_keys(policy):
    """Publisher keys that nobody could notice when they change, and a skipped transparency log without a decision."""
    found = []
    for source, row in sorted(policy.items()):
        if row.get("mode") == "publisher_key":
            if "key_sha256" not in row or (row["key_sha256"] is not None and not SHA.fullmatch(str(row["key_sha256"]))):
                found.append(source + ":publisher key without its SHA-256")
            skips = row.get("transparency_log_checked") is not True or "--insecure-ignore-tlog" in row["extra_verify_flags"]
            if row["allowed"] is True and skips and not row.get("owner_decision"):
                found.append(source + ":transparency log skipped without a decision")
    return found


def check(root=ROOT):
    policy = read(POLICY, root)["images"]
    return problems(read(TABLE, root), recorded(root), policy) + weak_keys(policy)


def retained(purpose, document=None):
    """{digest: tag or None} that a repository may hold besides the active image. None marks a child or a signature object."""
    row = (document or read(TABLE))["images"].get(purpose)
    if row is None:
        return {}
    earlier, children, signed = objects(row)
    return dict.fromkeys(children | signed) | earlier


def approved(document=None):
    return sorted(purpose for purpose, row in (document or read(TABLE))["images"].items() if row["approved"])


if __name__ == "__main__":
    issues = check()
    print("\n".join(issues) or "ok")
    raise SystemExit(bool(issues))
