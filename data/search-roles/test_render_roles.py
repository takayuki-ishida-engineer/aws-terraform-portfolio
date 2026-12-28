"""The rendered role requests. Nothing is sent."""
import json
from pathlib import Path
import unittest

import render_roles

ARN = "arn:aws:iam::000000000000:role/project-prod-role-%s"
INPUT = {"prefix": "project-prod", "roles": {"application": {"arn": ARN % "search", "indexes": ["orders-v1"]}, "emr_writer": {"arn": ARN % "emr-serverless", "indexes": ["orders-v1"]}}}


class RoleTests(unittest.TestCase):
    def test_reader_and_writer_get_their_own_rights(self):
        rows = render_roles.requests(INPUT)
        bodies = {row["path"].rsplit("/", 1)[1]: row["body"] for row in rows if "/roles/" in row["path"]}
        self.assertEqual(bodies["project-prod-application"]["index_permissions"][0]["allowed_actions"], ["read"])
        self.assertEqual(bodies["project-prod-application"]["cluster_permissions"], [])
        self.assertEqual([row["method"] for row in rows], ["PUT", "PUT", "GET"] * 2)

    def test_rights_match_the_catalog(self):
        catalog = json.loads((Path(__file__).resolve().parents[2] / "infra/catalog/data-contracts.json").read_text(encoding="utf-8"))
        self.assertEqual({name: row["index_permissions"] for name, row in catalog["opensearch"]["roles"].items()}, render_roles.RIGHTS)

    def test_wide_or_mixed_input_is_refused(self):
        application = INPUT["roles"]["application"]
        for roles in ({"application": {**application, "indexes": ["*"]}}, {"application": {**application, "indexes": []}}, {"application": {**application, "arn": "*"}}, {"admin": application},
                      {"application": application, "emr_writer": application}, {}):
            with self.subTest(roles=roles), self.assertRaises(ValueError):
                render_roles.requests({"prefix": "project-prod", "roles": roles})


if __name__ == "__main__":
    unittest.main()
