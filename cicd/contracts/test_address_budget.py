"""Offline tests of the static address budget."""
import copy
from pathlib import Path
import unittest

import address_budget as subject

ROOT = Path(__file__).resolve().parents[2]


class AddressBudgetTests(unittest.TestCase):
    def setUp(self):
        self.table = subject.load(ROOT)

    def changed(self, edit):
        table = copy.deepcopy(self.table)
        edit(table)
        return subject.check(table, ROOT)

    def row(self, table, module):
        return next(row for row in table["rows"] if row["module"] == module)

    def test_all_shares_fit_the_network_plan(self):
        self.assertEqual(subject.check(self.table, ROOT), [])
        self.assertGreater(subject.share(self.table, "private", "platform"), 0)

    def test_a_table_that_does_not_fit_is_refused(self):
        cases = {
            "more than the peak": (lambda t: t["rows"][0]["addresses"].update(recovery=60), "recovery needs more"),
            "another reserve": (lambda t: t["tiers"]["private"].update(free_ipv4=16), "other peak or reserve"),
            "a consumer without a share": (lambda t: t["rows"].remove(self.row(t, "emr_serverless")), "emr_serverless: takes addresses"),
            "a stale exception": (lambda t: t["outside"].update(context="none"), "context: no longer takes addresses"),
            "a consumer in both lists": (lambda t: t["outside"].update(emr_serverless="none"), "in the table and outside"),
            "an unknown root": (lambda t: t["rows"][0].update(root="other"), "unknown root or module"),
            "a phase left out": (lambda t: t["rows"][0]["addresses"].pop("recovery"), "fields"),
            "a page that proves nothing": (lambda t: t["rows"][0].update(source="own estimate"), "basis"),
            "a smaller node share": (lambda t: self.row(t, "eks_zonal_node_groups")["addresses"].update(scale=11), "karpenter"),
        }
        for name, (edit, reason) in cases.items():
            with self.subTest(name):
                self.assertTrue(any(reason in problem for problem in self.changed(edit)))

    def test_the_node_pool_counts_its_smallest_instance(self):
        pool = {"cpu_limit": "48", "instance_cpu_above": "7", "zones": ["a", "b"]}
        self.assertEqual(subject.pool_nodes(pool), 3)
        self.assertEqual(subject.pool_nodes(pool | {"instance_cpu_above": "1"}), 12)
        self.assertEqual(subject.pool_nodes(pool | {"zones": ["a"]}), 6)


if __name__ == "__main__":
    unittest.main()
