"""Offline transition cases. Synthetic observations are never authorizations."""
from dataclasses import replace
import unittest

import approved_delivery as d


def release():
    digest = "sha256:" + "a" * 64
    return d.Release(
        project="demo", region="ca-central-1", app="sample-api", environment="stg", action="release",
        correlation="trace-1", decision="OD-TEST-1", adopted="b" * 40, tree="c" * 40,
        digest=digest, source="000000000000.dkr.ecr.ca-central-1.amazonaws.com/demo-dev-ecr-synthetic-app@" + digest,
        target="111111111111.dkr.ecr.ca-central-1.amazonaws.com/demo-stg-ecr-synthetic-app@" + digest,
        registry="ecr", target_account="111111111111",
        authority="arn:aws:iam::111111111111:role/demo-stg-role-github-promote",
        engine=d.ARGO, signature_hash="d" * 64, sbom_hash="e" * 64, scan_hash="f" * 64,
        sonar_required=True, issued=100, expires=200)


def evidence(r):
    return d.Observation(r, r.adopted, r.tree, "success", "current", "unconditional-pass", "approved",
                         r.digest, d.IDENTITY, r.signature_hash, r.sbom_hash, r.scan_hash, r.authority,
                         d.WORKFLOWS[d.PROMOTE][1], d.WORKFLOWS[d.RECORD][1],
                         tuple((s, "success") for s in (
                             "checkov", "sonar", "build", "trivy", "push-by-digest", "sbom",
                             "sign", "attest-sbom", "attest-vuln", "verify")))


def reply(r, producer, **changes):
    item = d.Receipt(r, producer, "success", r.target, r.signature_hash, r.sbom_hash, r.scan_hash)
    return replace(item, **changes)


class ApprovedDeliveryTests(unittest.TestCase):
    def setUp(self):
        self.r = release()
        self.o = evidence(self.r)
        self.port = d.OfflinePort()

    def send(self, producer, **changes):
        return self.port.accept(self.r, self.o, 125, receipt=reply(self.r, producer, **changes))

    def test_order_digest_and_one_proposal(self):
        r = self.r
        first = self.port.accept(r, self.o, 110)
        binding = dict(correlation=r.correlation, adopted=r.adopted, approved_tree=r.tree,
                       approved_digest=r.digest)
        self.assertEqual(first["inputs"], dict(app=r.app, registry="ecr", deploy=False,
                                               promote_to="stg", promote_from_ref=r.source, **binding))
        self.assertEqual(first["path"], d.WORKFLOWS[d.PROMOTE][0])
        self.assertIsNone(self.port.accept(r, self.o, 110))
        self.assertEqual(self.send(d.PROMOTE)["inputs"]["image_ref"], r.target)
        self.assertIsNone(self.send(d.PROMOTE))
        last = self.send(d.OBSERVE)
        self.assertEqual(last["inputs"], dict(app=r.app, environment="stg", action="release",
                                              image_ref=r.target, digest="", git_commit="", **binding))
        self.assertEqual(last["path"], d.WORKFLOWS[d.RECORD][0])
        paths = ("kubernetes/apps/sample-api/releases/stg.json",
                 "kubernetes/apps/sample-api/releases/rendered/stg/deployment.yaml")
        for _ in range(2):
            self.assertIsNone(self.send(d.RECORD, proposal=9, changed_paths=paths, proposal_head="4" * 40))
        with self.assertRaises(d.Hold):
            self.send(d.RECORD, proposal=10, changed_paths=paths, proposal_head="4" * 40)
        self.assertEqual([m["producer"] for m in self.port.calls], [d.PROMOTE, d.OBSERVE, d.RECORD])
        for message in self.port.calls:
            self.assertEqual((message["activation"], message["commit"], message["tree"], message["subject"],
                              message["correlation"]), (False, r.adopted, r.tree, r.digest, r.correlation))

    def test_unknown_or_incomplete_proposal_is_not_receipted(self):
        paths = ("kubernetes/apps/sample-api/releases/stg.json",)
        for number, head in ((0, "4" * 40), (True, "4" * 40), (9, ""), (9, self.r.adopted)):
            with self.subTest(number=number, head=head):
                self.port = d.OfflinePort()
                self.port.accept(self.r, self.o, 110)
                self.send(d.PROMOTE)
                self.send(d.OBSERVE)
                with self.assertRaises(d.Hold):
                    self.send(d.RECORD, proposal=number, proposal_head=head, changed_paths=paths)
                with self.assertRaisesRegex(d.Hold, "manual_resolution"):
                    self.send(d.RECORD, proposal=7, proposal_head="4" * 40, changed_paths=paths)
                self.assertEqual(len(self.port.calls), 3)

    def test_artifactory_and_other_application(self):
        r = replace(self.r, app="data-workloads", registry="artifactory", authority="jfrog-mapping:demo",
                    source="registry.example.invalid/demo-dev-docker-local/dbt@" + self.r.digest,
                    target="registry.example.invalid/demo-stg-docker-local/dbt@" + self.r.digest)
        self.assertEqual(self.port.accept(r, evidence(r), 100)["inputs"]["registry"], "artifactory")

    def test_invalid_or_incomplete_authority(self):
        for key in ("ci", "security", "owner", "review", "main", "tested_tree", "signer", "signature_hash",
                    "sbom_hash", "scan_hash", "authority", "eligible_digest", "lock_workflow_hash",
                    "promotion_workflow_hash"):
            with self.subTest(field=key), self.assertRaises(d.Hold):
                self.port.accept(self.r, replace(self.o, **{key: "unavailable"}), 105)
        for now in (99, 200, True):
            with self.assertRaises(d.Hold):
                self.port.accept(self.r, self.o, now)
        with self.assertRaises(d.Hold):
            self.port.accept(replace(self.r, correlation="trace-2"), self.o, 105)
        self.assertFalse(self.port.calls)

    def test_all_selected_gates_must_succeed_in_order(self):
        stages = self.o.stages
        for n, (name, _) in enumerate(stages):
            for outcome in ("cancelled", "failed", "skipped", "unknown"):
                changed = stages[:n] + ((name, outcome),) + stages[n+1:]
                with self.subTest(stage=name, result=outcome), self.assertRaises(d.Hold):
                    self.port.accept(self.r, replace(self.o, stages=changed), 110)
        for changed in (stages[::-1], stages[:1] + stages[2:], stages + stages[:1]):
            with self.assertRaises(d.Hold):
                self.port.accept(self.r, replace(self.o, stages=changed), 110)
        self.assertFalse(self.port.calls)
        other = replace(self.r, sonar_required=False)
        obs = replace(evidence(other), stages=stages[:1] + stages[2:])
        self.assertEqual(self.port.accept(other, obs, 110)["producer"], d.PROMOTE)

    def test_prod_and_unapproved_routes_are_closed(self):
        for change in (dict(environment="prod"), dict(environment="dev"), dict(registry="unknown"),
                       dict(region="us-east-1"), dict(source=self.r.target), dict(target=self.r.source), dict(authority=""),
                       dict(action="manual"), dict(engine="helm"), dict(engine="both")):
            r = replace(self.r, **change)
            with self.subTest(change=change), self.assertRaises(d.Hold):
                self.port.accept(r, evidence(r), 105)
        self.assertFalse(self.port.calls)

    def test_readback_required_for_failed_cancelled_or_unknown(self):
        for failure in ("failure", "cancelled", "unknown"):
            for step in (d.PROMOTE, d.OBSERVE, d.RECORD):
                with self.subTest(outcome=failure, step=step):
                    self.port = d.OfflinePort()
                    self.port.accept(self.r, self.o, 101)
                    if step != d.PROMOTE:
                        self.send(d.PROMOTE)
                    if step == d.RECORD:
                        self.send(d.OBSERVE)
                    count = len(self.port.calls)
                    self.assertIsNone(self.send(step, outcome=failure))
                    self.assertIsNone(self.port.accept(self.r, self.o, 125))
                    with self.assertRaises(d.Hold):
                        self.send(step)
                    self.assertEqual(len(self.port.calls), count)

    def test_unknown_proposal_reconciles_without_resending(self):
        self.port.accept(self.r, self.o, 101)
        self.send(d.PROMOTE)
        self.send(d.OBSERVE)
        self.send(d.RECORD, outcome="unknown")
        readback = reply(self.r, d.RECORD, proposal=7, proposal_head="4" * 40, changed_paths=("kubernetes/apps/sample-api/releases/stg.json",))
        self.assertIsNone(self.port.accept(self.r, self.o, 126, receipt=readback, reconcile=True))
        self.assertEqual(len(self.port.calls), 3)

    def test_wrong_order_late_and_expired(self):
        with self.assertRaises(d.Hold):
            self.send(d.RECORD)
        self.port = d.OfflinePort()
        self.port.accept(self.r, self.o, 110)
        with self.assertRaises(d.Hold):
            self.send(d.OBSERVE)
        self.send(d.PROMOTE)
        with self.assertRaises(d.Hold):
            self.port.accept(self.r, self.o, 109, receipt=reply(self.r, d.OBSERVE))
        with self.assertRaises(d.Hold):
            self.port.accept(self.r, self.o, 200, receipt=reply(self.r, d.OBSERVE))
        self.assertEqual(len(self.port.calls), 2)

    def test_readback_mismatch_has_no_release_call(self):
        for changes in (dict(image_ref=self.r.source), dict(signature_hash="a" * 64),
                        dict(sbom_hash="a" * 64), dict(scan_hash="a" * 64), dict(proposal=8),
                        dict(changed_paths=("lock",))):
            with self.subTest(field=tuple(changes)):
                self.port = d.OfflinePort()
                self.port.accept(self.r, self.o, 101)
                self.send(d.PROMOTE)
                with self.assertRaises(d.Hold):
                    self.send(d.OBSERVE, **changes)
                self.assertEqual(len(self.port.calls), 2)
                self.assert_held(d.OBSERVE, 2)

    def assert_held(self, step, count, **changes):
        for reconcile in (False, True):
            with self.assertRaisesRegex(d.Hold, "manual_resolution"):
                self.port.accept(self.r, self.o, 127, receipt=reply(self.r, step, **changes),
                                 reconcile=reconcile)
        second = replace(self.r, correlation="trace-2")
        with self.assertRaisesRegex(d.Hold, "busy"):
            self.port.accept(second, evidence(second), 128)
        self.assertEqual(len(self.port.calls), count)

    def test_promotion_mismatch_keeps_target_reserved(self):
        self.port.accept(self.r, self.o, 101)
        with self.assertRaisesRegex(d.Hold, "readback_mismatch"):
            self.send(d.PROMOTE, signature_hash="9" * 64)
        self.assert_held(d.PROMOTE, 1)

    def test_unknown_then_contradiction_cannot_reconcile_again(self):
        self.port.accept(self.r, self.o, 101)
        self.send(d.PROMOTE)
        self.send(d.OBSERVE, outcome="unknown")
        with self.assertRaisesRegex(d.Hold, "readback_mismatch"):
            self.port.accept(self.r, self.o, 126, receipt=reply(self.r, d.OBSERVE, image_ref=self.r.source),
                             reconcile=True)
        self.assert_held(d.OBSERVE, 2)

    def test_writer_scope_mismatch_keeps_proposal_held(self):
        self.port.accept(self.r, self.o, 101)
        self.send(d.PROMOTE)
        self.send(d.OBSERVE)
        lock = "kubernetes/apps/sample-api/releases/stg.json"
        with self.assertRaisesRegex(d.Hold, "writer_scope"):
            self.send(d.RECORD, proposal=7, proposal_head="4" * 40, changed_paths=(lock, "README.md"))
        self.assert_held(d.RECORD, 3, proposal=7, proposal_head="4" * 40, changed_paths=(lock,))

    def test_rollback_conflicting_observation_prevents_record(self):
        self.r = replace(self.r, action="rollback")
        self.o = replace(evidence(self.r), prior_digest=self.r.digest, prior_decision="OD-OLDER")
        self.port.accept(self.r, self.o, 101)
        with self.assertRaisesRegex(d.Hold, "readback_mismatch"):
            self.send(d.OBSERVE, scan_hash="9" * 64)
        for reconcile in (False, True):
            with self.assertRaisesRegex(d.Hold, "manual_resolution"):
                self.port.accept(self.r, self.o, 127, receipt=reply(self.r, d.OBSERVE), reconcile=reconcile)
        self.assertEqual(len(self.port.calls), 1)

    def test_serialization_and_correlation_conflict(self):
        self.port.accept(self.r, self.o, 101)
        for changed in (replace(self.r, decision="OD-OTHER"), replace(self.r, correlation="trace-2")):
            with self.assertRaises(d.Hold):
                self.port.accept(changed, evidence(changed), 105)
        self.assertEqual(len(self.port.calls), 1)

    def test_other_writers_are_rejected(self):
        paths = ("kubernetes/apps/sample-api/releases/stg.json",)
        for producer in ("approved-promotion", "build", d.PROMOTE, "CodeBuild", "bot", "direct-push", "manual"):
            with self.assertRaises(d.Hold):
                d.writer_paths(self.r, producer, paths)
        d.writer_paths(replace(self.r, engine=d.FLUX), d.RECORD,
                       paths + ("kubernetes/apps/sample-api/releases/generated/stg/kustomization.yaml",))
        for path in ("README.md", "kubernetes/apps/sample-api/releases/generated/stg/kustomization.yaml", "kubernetes/apps/sample-api/releases/prod.json",
                     "kubernetes/apps/sample-api/releases/rendered/stg/../other.yaml",
                     "kubernetes/apps/data-workloads/releases/stg.json"):
            with self.assertRaises(d.Hold):
                d.writer_paths(self.r, d.RECORD, paths + (path,))

    def test_rollback_is_separately_approved_and_verified(self):
        r = replace(self.r, action="rollback")
        for prior in ("", r.decision):
            with self.assertRaises(d.Hold):
                self.port.accept(r, replace(evidence(r), prior_digest=r.digest, prior_decision=prior), 105)
        o = replace(evidence(r), prior_digest=r.digest, prior_decision="OD-OLDER")
        self.assertEqual(self.port.accept(r, o, 105)["producer"], d.OBSERVE)
        message = self.port.accept(r, o, 106, receipt=reply(r, d.OBSERVE))
        self.assertEqual(message["inputs"]["action"], "rollback")
        self.assertEqual(message["inputs"]["digest"], r.digest)

    def test_single_argo_repo_and_separate_flux_readback(self):
        revision = "a" * 40
        source = dict(repoURL=d.REPO, targetRevision=revision,
                      path="kubernetes/apps/sample-api/releases/rendered/stg/overlays/stg")
        read = dict(adopted_lock_commit=revision, engine=d.ARGO, source=source, source_repos=[d.REPO])
        self.assertEqual(d.gitops_source(self.r, **read), "READBACK_ONLY")
        for bad in (dict(source_repos=[d.REPO, d.REPO]), dict(source_repos=["*"]),
                    dict(source=source | {"repoURL": "https://example.invalid/other"}),
                    dict(source=source | {"targetRevision": self.r.adopted}), dict(engine=d.FLUX)):
            with self.assertRaises(d.Hold):
                d.gitops_source(self.r, **(read | bad))
        flux = dict(url=d.REPO, path="kubernetes/apps/sample-api/releases/generated/stg", commit=revision)
        self.assertEqual(d.gitops_source(replace(self.r, engine=d.FLUX),
                                         **(read | dict(source=flux, engine=d.FLUX))), "READBACK_ONLY")
