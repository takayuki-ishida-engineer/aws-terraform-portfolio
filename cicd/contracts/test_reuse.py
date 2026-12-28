"""Offline tests of the fixed value list: the Source agrees, a new fixed value is named, comments and tests are free."""
from pathlib import Path
import unittest

import reuse as subject

ROOT = Path(__file__).resolve().parents[2]
REASON = "A reviewed reason of enough length."
CLEAN = {"infra/modules/sample/main.tf": 'resource "x" "y" {\n  name = "${var.project}-${var.environment}-x"\n}\n'}


def table(**kinds):
    return {"schema": "fixed-values-v1", "status": "x", "about": "x", "region": {}, "account": {}, "project": {}} | kinds


class ReuseTests(unittest.TestCase):
    def found(self, text, path="infra/modules/sample/main.tf", **kinds):
        return subject.problems(table(**kinds), subject.fixed({path: text}))

    def test_committed_source_agrees(self):
        self.assertEqual(subject.check(ROOT), [])

    def test_names_from_inputs_are_free(self):
        self.assertEqual(subject.problems(table(), subject.fixed(CLEAN)), [])

    def test_each_kind_of_fixed_value_is_named(self):
        self.assertEqual(self.found('region = "eu-west-1"\n'), ["region:new place:infra/modules/sample:eu-west-1"])
        self.assertEqual(self.found('name = "sample-prod-queue"\n'), ["project:new place:infra/modules/sample:sample-prod-q"])
        self.assertEqual(self.found('owner = "444455556666"\n'), ["account:new place:infra/modules/sample:444455556666", "account:not a dummy:infra/modules/sample"])
        listed = {"account": {REASON: ["infra/modules/sample"]}}
        self.assertEqual(self.found('owner = "444455556666"\n', **listed), ["account:not a dummy:infra/modules/sample"])
        self.assertEqual(self.found('owner = "000000000000"\n', **listed), [])

    def test_an_example_account_is_only_a_refused_value(self):
        path = "cicd/sample/tool.py"
        listed = table(account={REASON: [path]})
        for text, accepted in (('ok = account not in ("000000000000", "111122223333", "123456789012")\n', True),
                               ('ok = account not in ("111122223333",)\nTARGET = "111122223333"\n', False),
                               ('ok = account in ("111122223333", "123456789012")\n', False), ('ACCOUNT = "123456789012"\n', False),
                               ('ok = arn not in ("arn:aws:iam::123456789012:root",)\n', False)):
            with self.subTest(text):
                self.assertEqual(subject.problems(listed, subject.fixed({path: text}), {path: subject.refused(path, text)}),
                                 [] if accepted else ["account:not a dummy:" + path])
        # Terraform and data files never name one.
        self.assertEqual(subject.refused("infra/modules/sample/main.tf", 'owner = "123456789012"\n'), set())
        self.assertTrue(subject.EXAMPLES.isdisjoint(subject.DUMMIES))
        self.assertEqual({name for name, text in subject.read().items() if not subject.SKIP.search(name) and subject.refused(name, text)},
                         {"cicd/promotion/handoff_binding.py"})

    def test_the_list_only_shrinks(self):
        listed = {"region": {REASON: ["infra/modules/sample"]}}
        self.assertEqual(self.found('region = "ca-central-1"\n', **listed), [])
        self.assertEqual(self.found("x = 1\n", **listed), ["region:entry without a use:infra/modules/sample"])
        self.assertEqual(self.found('region = "ca-central-1"\n', region={"short": ["infra/modules/sample"]}), ["region:listed twice or without a reason"])

    def test_comments_docstrings_and_tests_may_name_an_example(self):
        self.assertEqual(self.found('# ca-central-1, account 444455556666\nx = 1 # us-east-1\n'), [])
        self.assertEqual(self.found('"""Runs in ca-central-1."""\nX = 1\n', "ops/sample/tool.py"), [])
        self.assertEqual(self.found('region = "ca-central-1"\n', "infra/modules/sample/tests/sample.tftest.hcl"), [])


if __name__ == "__main__":
    unittest.main()
