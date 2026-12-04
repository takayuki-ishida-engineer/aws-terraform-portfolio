"""Order-independent path filter proof, without any hosted action."""
import unittest

from draft_large_change import w6_trigger_reservation
from draft_trusted_manifest import Rejected


class Reservation(unittest.TestCase):
    def proof(self, mismatches, matches, **overrides):
        paths = [f"docs/{index}.json" for index in range(mismatches)]
        paths += [f"infra/{index}.tf" for index in range(matches)]
        triggers = {"push": {"branches": ["main"], "paths": ["infra/**"]}, "workflow_dispatch": {}}
        return w6_trigger_reservation(paths, triggers, **({"result_head": "a" * 40, "result_tree": "b" * 40,
                                                          "unchanged_workflow": True} | overrides))

    def test_more_than_300_and_299_nonmatching_forces_a_hit(self):
        proof = self.proof(299, 3)
        self.assertEqual(proof["minimum_matches_in_window"], 1)
        self.assertEqual(proof["path_filter_status"], "ORDER_INDEPENDENT_PATH_MATCH")
        self.assertEqual(proof["execution_status"], "AWAIT_EXACT_OWNER_RUN")

    def test_300_nonmatching_requires_independent_owner_decision(self):
        proof = self.proof(300, 3)
        self.assertEqual(proof["minimum_matches_in_window"], 0)
        self.assertEqual(proof["path_filter_status"], "HOLD_REQUIRES_SCOPED_OWNER_DISPATCH_DECISION")

    def test_no_match_is_not_applicable(self):
        self.assertEqual(self.proof(301, 0)["path_filter_status"], "NOT_APPLICABLE")

    def test_modified_workflow_does_not_get_proof(self):
        with self.assertRaisesRegex(Rejected, "w6-trigger-workflow-not-pinned"):
            self.proof(3, 4, unchanged_workflow=False)
