"""Offline ordering contract. No process, dispatch, network, credential or write adapter."""
from dataclasses import dataclass
import re
from threading import Lock


REPO = "https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio"
IDENTITY = REPO + "/.github/workflows/image-supply-chain.yml@refs/heads/main"
PROMOTE = "image-supply-chain/promote"
OBSERVE = "registry/readback"
RECORD = "release-lock/write-release-lock"
WORKFLOWS = {
    PROMOTE: ("cicd/github-actions/image-supply-chain.workflow-candidate.yml",
              "c48d6201ad813c366d191969809d88bc406cf63425983e6e3fa49918c5b7ebe3"),
    RECORD: ("cicd/github-actions/release-lock.workflow-candidate.yml",
             "5c9fae56cc7592ebf2891d59c7bac33d72d18a6d9757f8242acd4af4fcac586f"),
}
ARGO = "eks_argocd_capability"
FLUX = "flux_cd"
PURPOSE = {"sample-api": "synthetic-app", "data-workloads": "dbt"}


class Hold(ValueError):
    """A failed condition produces no new instruction."""


def require(ok, reason):
    if not ok:
        raise Hold(reason)


def hexadecimal(value, length):
    return (type(value) is str and len(value) == length and value != "0" * length
            and re.fullmatch("[0-9a-f]+", value))


@dataclass(frozen=True)
class Release:
    project: str
    region: str
    app: str
    environment: str
    action: str
    correlation: str
    decision: str
    adopted: str
    tree: str
    digest: str
    source: str
    target: str
    registry: str
    target_account: str
    authority: str
    engine: str
    signature_hash: str
    sbom_hash: str
    scan_hash: str
    sonar_required: bool
    issued: int
    expires: int


@dataclass(frozen=True)
class Observation:
    """Independently authenticated facts required in a future integration."""
    approved: Release
    main: str
    tested_tree: str
    ci: str
    security: str
    review: str
    owner: str
    eligible_digest: str
    signer: str
    signature_hash: str
    sbom_hash: str
    scan_hash: str
    authority: str
    promotion_workflow_hash: str
    lock_workflow_hash: str
    stages: tuple
    prior_digest: str = ""
    prior_decision: str = ""


@dataclass(frozen=True)
class Receipt:
    release: Release
    producer: str
    outcome: str
    image_ref: str
    signature_hash: str
    sbom_hash: str
    scan_hash: str
    # A release-lock proposal has one PR number, never an adoption result.
    proposal: int = 0
    changed_paths: tuple = ()
    proposal_head: str = ""


@dataclass(frozen=True)
class Request:
    consumer: str
    release: Release

    def envelope(self):
        r = self.release
        path, digest = WORKFLOWS.get(self.consumer, (None, None))
        return dict(repository=REPO, commit=r.adopted, tree=r.tree, subject=r.digest,
                    correlation=r.correlation, decision=r.decision, expires=r.expires, producer=self.consumer,
                    path=path, sha256=digest, inputs=self.inputs(), activation=False)

    def inputs(self):
        r = self.release
        binding = dict(correlation=r.correlation, adopted=r.adopted,
                       approved_tree=r.tree, approved_digest=r.digest)
        if self.consumer == PROMOTE:
            return dict(app=r.app, registry=r.registry, deploy=False,
                        promote_to=r.environment, promote_from_ref=r.source, **binding)
        if self.consumer == OBSERVE:
            return dict(image_ref=r.target, signer=IDENTITY, digest=r.digest)
        require(self.consumer == RECORD, "unknown_consumer")
        return dict(app=r.app, environment=r.environment, action=r.action,
                    image_ref=r.target if r.action == "release" else "",
                    digest=r.digest if r.action == "rollback" else "", git_commit="", **binding)


def approved(r, observed, now):
    require(type(r) is Release and type(observed) is Observation, "missing_evidence")
    require(r == observed.approved, "approval_binding")
    require(all(type(value) is str for key, value in vars(r).items() if key not in ("issued", "expires", "sonar_required")),
            "field_type")
    require(all(type(value) is int for value in (now, r.issued, r.expires))
            and 0 < r.issued <= now < r.expires, "expiry")
    require(re.fullmatch(r"OD-[A-Z0-9]+(?:-[A-Z0-9]+)*", r.decision)
            and re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", r.correlation), "identity")
    require(r.environment in ("stg", "prod") and r.app in PURPOSE and r.engine in (ARGO, FLUX)
            and r.action in ("release", "rollback"), "scope")
    # PROD delivery.tf prohibits a promotion role. No input or earlier receipt can override it.
    require(r.environment != "prod", "prod_promotion_closed")
    require(re.fullmatch(r"[a-z]([a-z0-9-]{0,8}[a-z0-9])?", r.project)
            and re.fullmatch(r"[0-9]{12}", r.target_account), "target")
    require(re.fullmatch(r"[a-z]{2}(-[a-z]+)+-[0-9]", r.region), "region")
    require(hexadecimal(r.adopted, 40) and hexadecimal(r.tree, 40)
            and r.adopted == observed.main and r.tree == observed.tested_tree, "source_changed")
    require((observed.ci, observed.security, observed.review, observed.owner)
            == ("success", "current", "unconditional-pass", "approved"), "missing_approval")
    require(type(r.sonar_required) is bool, "scanner_selection")
    stages = ("checkov",) + (("sonar",) if r.sonar_required else ()) + (
        "build", "trivy", "push-by-digest", "sbom", "sign", "attest-sbom", "attest-vuln", "verify")
    require(observed.stages == tuple((s, "success") for s in stages), "supply_chain")
    require(r.digest.startswith("sha256:") and hexadecimal(r.digest[7:], 64)
            and observed.eligible_digest == r.digest, "digest")
    evidence = (r.signature_hash, r.sbom_hash, r.scan_hash)
    require(all(hexadecimal(value, 64) for value in evidence)
            and observed.signer == IDENTITY
            and evidence == (observed.signature_hash, observed.sbom_hash, observed.scan_hash), "attestations")
    require(r.authority == observed.authority, "authority_changed")
    require(observed.promotion_workflow_hash == WORKFLOWS[PROMOTE][1]
            and observed.lock_workflow_hash == WORKFLOWS[RECORD][1], "workflow_changed")
    purpose = PURPOSE[r.app]
    if r.registry == "ecr":
        host = ".dkr.ecr." + r.region + ".amazonaws.com/"
        source_id = r.source.split(".", 1)[0]
        require(re.fullmatch(r"[0-9]{12}", source_id) and source_id != r.target_account, "source_account")
        source = source_id + host + r.project + "-dev-ecr-" + purpose
        target = r.target_account + host + r.project + "-stg-ecr-" + purpose
        require(re.fullmatch("arn:aws:iam::" + r.target_account
                             + r":role/[a-z0-9-]+-role-github-promote", r.authority), "role")
    else:
        host = r.source.split("/", 1)[0]
        require(r.registry == "artifactory" and len(host) <= 253 and "." in host
                and all(re.fullmatch(r"[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?", x)
                        for x in host.split(".")), "registry")
        source = host + "/" + r.project + "-dev-docker-local/" + purpose
        target = host + "/" + r.project + "-stg-docker-local/" + purpose
        require(re.fullmatch(r"jfrog-mapping:[a-zA-Z0-9._-]+", r.authority), "mapping")
    require(r.source == source + "@" + r.digest and r.target == target + "@" + r.digest, "image_route")
    if r.action == "rollback":
        require(r.digest == observed.prior_digest and observed.prior_decision != r.decision
                and type(observed.prior_decision) is str
                and re.fullmatch(r"OD-[A-Z0-9]+(?:-[A-Z0-9]+)*", observed.prior_decision), "rollback")


def gitops_source(release, *, adopted_lock_commit, source, source_repos, engine):
    """Compare selected readback to the separately adopted lock revision, never the build SHA by default."""
    require(hexadecimal(adopted_lock_commit, 40) and engine == release.engine, "revision")
    require(release.app in PURPOSE and release.environment in ("stg", "prod"), "workload")
    base = "kubernetes/apps/" + release.app + "/releases/"
    if engine == ARGO:
        path = base + "rendered/" + release.environment
        if release.app == "sample-api":
            path += "/overlays/" + release.environment
        require(source_repos == [REPO] and source == {
            "repoURL": REPO, "targetRevision": adopted_lock_commit, "path": path
        }, "argo_source")
    else:
        require(engine == FLUX and source_repos == [REPO] and source == {
            "url": REPO, "commit": adopted_lock_commit, "path": base + "generated/" + release.environment
        }, "flux_release_source")
    return "READBACK_ONLY"


def writer_paths(release, producer, paths):
    """Compare paths in the proposed Git change, not the path list from the caller."""
    require(producer == RECORD and type(paths) is tuple and paths
            and all(type(p) is str for p in paths) and len(paths) == len(set(paths)), "writer")
    prefix = "kubernetes/apps/" + release.app + "/releases/"
    lock = prefix + release.environment + ".json"
    trees = ("rendered", "generated") if release.engine == FLUX else ("rendered",)
    roots = tuple(prefix + tree + "/" + release.environment + "/" for tree in trees)
    require(lock in paths, "release_lock_missing")
    for path in paths:
        require(path == lock or (path.startswith(roots) and path.endswith(".yaml")
                                 and all(re.fullmatch(r"[A-Za-z0-9_.-]+", p) and p not in (".", "..")
                                         for p in path.split("/"))), "writer_scope")


class Coordinator:
    """Serialize requests per app and target. Memory is valid for one offline scenario only."""

    def __init__(self):
        self._mutex = Lock()
        self._requests = {}
        self._busy = {}
        self._time = 0

    def step(self, release, observed, now, *, receipt=None, reconcile=False):
        with self._mutex:
            approved(release, observed, now)
            require(now >= self._time and type(reconcile) is bool, "observation_order")
            self._time = now
            key = release.correlation
            slot = (release.app, release.environment)
            sequence = (PROMOTE, OBSERVE, RECORD) if release.action == "release" else (OBSERVE, RECORD)
            if key not in self._requests:
                require(receipt is None and not reconcile, "unsolicited_receipt")
                require(slot not in self._busy, "busy")
                self._busy[slot] = key
                self._requests[key] = (release, 0, "pending", None)
                return Request(sequence[0], release)
            original, index, state, previous = self._requests[key]
            require(release == original, "correlation_conflict")
            if receipt is None or receipt == previous:
                return None
            require(state != "proposed" and self._busy.get(slot) == key, "closed")
            require(type(receipt) is Receipt and receipt.release == release
                    and receipt.producer == sequence[index], "unexpected_receipt")
            require(state == "pending" or (state == "unknown" and reconcile), "manual_resolution")
            if receipt.outcome != "success":
                state = "unknown" if receipt.outcome == "unknown" else "held"
                self._requests[key] = (release, index, state, receipt)
                return None
            # A success report from the expected step is evidence, even if it contradicts
            # the approved values. Keep the reservation held unless every check below passes.
            self._requests[key] = (release, index, "held", receipt)
            require((receipt.image_ref, receipt.signature_hash, receipt.sbom_hash, receipt.scan_hash)
                    == (release.target, release.signature_hash, release.sbom_hash, release.scan_hash),
                    "readback_mismatch")
            last = index == len(sequence) - 1
            require(type(receipt.proposal) is int and
                    (receipt.proposal > 0 if last else receipt.proposal == 0), "proposal_count")
            require((hexadecimal(receipt.proposal_head, 40) and receipt.proposal_head != release.adopted)
                    if last else receipt.proposal_head == "", "proposal_head")
            if last:
                writer_paths(release, receipt.producer, receipt.changed_paths)
            else:
                require(receipt.changed_paths == (), "non_writer")
            if last:
                # Keep the slot until independent disposition of the PR. No auto-merge or unlock.
                self._requests[key] = (release, index, "proposed", receipt)
                return None
            self._requests[key] = (release, index + 1, "pending", receipt)
            return Request(sequence[index + 1], release)


class OfflinePort:
    """Produce one inert, pinned envelope per accepted transition. No live transport."""

    def __init__(self):
        self._coordinator = Coordinator()
        self.calls = []

    def accept(self, release, observed, now, *, receipt=None, reconcile=False):
        result = self._coordinator.step(release, observed, now, receipt=receipt, reconcile=reconcile)
        if result is None:
            return None
        message = result.envelope()
        self.calls.append(message)
        return message
