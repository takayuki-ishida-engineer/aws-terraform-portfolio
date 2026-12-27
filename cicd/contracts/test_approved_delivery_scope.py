"""Read only the repository contracts. No workflow or subprocess execution."""
import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "cicd/promotion"))
import approved_delivery as d  # noqa: E402


def text(path):
    return (ROOT / path).read_text(encoding="utf-8")


class DeliveryScopeTests(unittest.TestCase):
    def test_pinned_consumers_and_single_writer(self):
        for path, digest in d.WORKFLOWS.values():
            self.assertEqual(hashlib.sha256((ROOT / path).read_bytes()).hexdigest(), digest)
            self.assertIn("  workflow_dispatch:", text(path))
            self.assertNotIn("  workflow_call:", text(path))
        build = text(d.WORKFLOWS[d.PROMOTE][0])
        writer = text(d.WORKFLOWS[d.RECORD][0])
        self.assertIn("  promote:", build)
        self.assertIn("  write-release-lock:", writer)
        self.assertIn("check-paths", writer)
        self.assertIn("git commit", writer)
        self.assertNotIn("git commit", build)
        self.assertNotIn("cicd/promotion/release_lock.py", build)
        apps = json.loads(text("cicd/promotion/apps.json"))["apps"]
        self.assertEqual({app: item["image_purpose"] for app, item in apps.items()}, d.PURPOSE)
        for app, item in apps.items():
            self.assertEqual(item["release_dir"], "kubernetes/apps/" + app + "/releases")

    def test_analysis_before_signing_and_attestations_before_verify(self):
        build = text(d.WORKFLOWS[d.PROMOTE][0])
        order = ("  static-analysis:", "run checkov --config-file", "steps.selection.outputs.sonar",
                 "run sonar-scanner", "  build-scan-sign:", "needs: static-analysis",
                 "run: bash cicd/github-actions/scripts/build-image.sh", "trivy image --config",
                 "- name: Push by digest", "--format cyclonedx", "--format cosign-vuln",
                 "cosign sign --yes", "cosign attest --yes --type cyclonedx",
                 "cosign attest --yes --type vuln", "cosign verify --certificate-identity",
                 "for type in cyclonedx vuln", "cosign verify-attestation --type")
        offsets = [build.index(token) for token in order]
        self.assertEqual(offsets, sorted(offsets))
        self.assertNotIn("continue-on-error:", build)
        self.assertIn("inputs.promote_to == ''", build)

    def test_stopped_contract_has_no_credentials_or_dispatch(self):
        doc = text("cicd/github-actions/approved-promotion.workflow-candidate.yml")
        self.assertIn("permissions: {}", doc)
        self.assertIn("if: ${{ false }}", doc)
        self.assertIn("cancel-in-progress: false", doc)
        self.assertIn("needs: promote", doc)
        self.assertIn("needs: readback", doc)
        self.assertIn("needs.promote.result == 'success'", doc)
        self.assertIn("needs.readback.result == 'success'", doc)
        for step in (d.PROMOTE, d.OBSERVE, d.RECORD):
            self.assertEqual(doc.count("- name: " + step + "\n"), 1)
        for token in ("workflow_dispatch:", "uses:", "secret", "id-token:", "write:", "git push",
                      "terraform apply", "kubectl ", "helm ", "curl ", "aws ", "gh "):
            self.assertNotIn(token, doc)

    def test_both_disabled_consumers_bind_the_same_request(self):
        build = text(d.WORKFLOWS[d.PROMOTE][0])
        writer = text(d.WORKFLOWS[d.RECORD][0])
        for workflow in (build, writer):
            for name in ("adopted", "approved_tree", "approved_digest", "correlation"):
                self.assertIn("      " + name + ":\n        description:", workflow)
                self.assertIn("inputs." + name, workflow)
            self.assertIn('git rev-parse HEAD^{tree}', workflow)
            self.assertIn('if: ${{ false', workflow)
        promote = build.split("\n  promote:\n", 1)[1]
        self.assertIn("needs: static-analysis", promote)
        self.assertIn("needs.static-analysis.result == 'success'", promote)
        self.assertIn("inputs.promote_to == 'stg'", promote)
        self.assertIn("!inputs.deploy", promote)
        self.assertIn('"${promoted##*@}" == "$APPROVED_DIGEST"', promote)
        self.assertIn("inputs.environment != 'prod'", writer)

    def test_writer_checks_all_states_before_push_and_reads_response_back(self):
        writer = text(d.WORKFLOWS[d.RECORD][0])
        self.assertIn('branch="release/${APP}/${TARGET_ENVIRONMENT}/${CORRELATION}"', writer)
        self.assertNotIn("${GITHUB_RUN_ID}-${GITHUB_RUN_ATTEMPT}", writer)
        order = ('--data-urlencode "state=all"', 'git/matching-refs/heads/$branch', 'git switch -c',
                 'push "https://github.com/', 'git/ref/heads/$branch', '.head.sha == $sha',
                 '.base.sha == $base', 'api -X POST', '| check_proposal)', 'api "$repo/pulls/$number"',
                 'echo "proposal=$number"')
        offsets = [writer.index(token) for token in order]
        self.assertEqual(offsets, sorted(offsets))
        self.assertEqual(writer.count("api -X POST"), 1)
        self.assertIn('.head.repo.full_name == $repo and .base.repo.full_name == $repo', writer)

    def test_existing_closed_delivery_paths(self):
        registry = text("infra/services/prod/ca-central-1/registry/delivery.tf")
        self.assertIn("var.delivery.promotion == null", registry)
        self.assertIn('var.delivery.eks.mode == "gitops"', registry)
        module = text("infra/modules/delivery_pipeline/main.tf")
        self.assertIn("buildspec-deploy.yml", module)
        build = text("infra/modules/delivery_pipeline/buildspec-deploy.yml")
        self.assertIn("Current application security observation required", build)
        self.assertIn("rollout status deployment", build.split("gitops)", 1)[1])
        self.assertIn('raise ValueError("B10_OPERATION_AUTHORIZATION_PENDING")',
                      text("cicd/promotion/selection_contract.py"))

    def test_renderer_uses_exactly_one_approved_source_expression(self):
        renderer = text("scripts/platform-bootstrap/render_workloads.py")
        self.assertEqual(renderer.count('"sourceRepos":'), 1)
        self.assertEqual(renderer.count('"repoURL":'), 1)
        self.assertIn('"sourceRepos": [repository],', renderer)
        self.assertIn('"source": {"repoURL": repository, "targetRevision": revision, "path": source_path}', renderer)
