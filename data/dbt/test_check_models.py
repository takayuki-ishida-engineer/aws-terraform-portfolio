"""The text check on the project of this repository and on small wrong models."""
from pathlib import Path
import tempfile
import unittest

import check_models

SOURCES = "version: 2\nsources:\n  - name: raw\n    tables:\n      - name: orders\n"
GOOD = "with recent as (select id, total from {{ source('raw', 'orders') }})\nselect id, total from recent"


class ModelTests(unittest.TestCase):
    def check(self, **models):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "models").mkdir()
            Path(folder, "models", "sources.yml").write_text(SOURCES, encoding="utf-8")
            for name, text in models.items():
                Path(folder, "models", name + ".sql").write_text(text, encoding="utf-8")
            return check_models.problems(folder)

    def test_repository_project_is_clean(self):
        self.assertEqual(check_models.problems(Path(__file__).resolve().parent), [])

    def test_good_models(self):
        self.assertEqual(self.check(a=GOOD, b="-- drop is only a word here\nselect id from {{ ref('a') }} where note = 'delete'"), [])

    def test_wrong_models_name_their_reason(self):
        for text, reason in (("select * from {{ source('raw', 'orders') }}", "columns"), ("select o.* from {{ source('raw', 'orders') }} o", "columns"),
                             ("select id from public.orders", "neither"), ("select id from {{ source('raw', 'missing') }}", "not declared"),
                             ("select id from {{ ref('missing') }}", "does not exist"), ("delete from {{ source('raw', 'orders') }}", "only selects"),
                             ("select id from {{ source('raw', 'orders') }}; select id from {{ source('raw', 'orders') }}", "only selects"),
                             ("select array_agg(id) as ids from {{ source('raw', 'orders') }}", "Redshift"), ("select id from {{ ref('a') }}", "itself"), ("select id from {{ source('raw', 'orders') }", "brackets")):
            with self.subTest(text=text):
                self.assertTrue(any(reason in line for line in self.check(a=text)), self.check(a=text))

    def test_circle_over_two_models(self):
        self.assertIn("a: depends on itself", self.check(a="select id from {{ ref('b') }}", b="select id from {{ ref('a') }}"))


if __name__ == "__main__":
    unittest.main()
