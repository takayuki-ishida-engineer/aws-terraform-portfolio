"""The rendered text only. No database is started or contacted."""
import re
import unittest

import render_bootstrap as bootstrap


class BootstrapTests(unittest.TestCase):
    def test_iam_roles_have_no_password_and_no_wide_right(self):
        text = bootstrap.render("project", "orders", "iam")
        self.assertEqual(re.findall(r"GRANT rds_iam TO (\w+);", text), ["migration", "application", "readonly"])
        self.assertNotRegex(text, r"\bSUPERUSER\b|GRANT rds_superuser|GRANT ALL|\bCREATEROLE\b")
        self.assertNotIn("password", text.lower())
        self.assertIn("REVOKE CREATE ON SCHEMA public FROM PUBLIC;", text)

    def test_vault_creates_members_only(self):
        text = bootstrap.render("project", "orders", "vault")
        self.assertIn("GRANT application, readonly TO vault_admin WITH ADMIN OPTION;", text)
        self.assertEqual(re.findall(r"GRANT rds_iam TO (\w+);", text), ["migration"])
        self.assertIn("CREATE ROLE application NOLOGIN", text)
        self.assertNotIn("vault_admin", bootstrap.render("project", "orders", "iam"))

    def test_a_second_run_creates_nothing(self):
        for line in bootstrap.render("project", "orders", "iam").split("\n"):
            if "CREATE" in line and not line.startswith("REVOKE"):
                self.assertRegex(line, r"IF NOT EXISTS")

    def test_only_the_migration_role_owns_the_schema(self):
        text = bootstrap.render("my-app", "orders", "iam")
        self.assertIn("CREATE SCHEMA IF NOT EXISTS my_app AUTHORIZATION migration;", text)
        self.assertEqual([name for name, row in bootstrap.matrix("iam").items() if "schema owner" in row["rights"]], ["migration"])

    def test_names_cannot_carry_sql(self):
        for project, database, auth in (("project", "orders; DROP", "iam"), ("p'", "orders", "iam"), ("project", "orders", "password")):
            with self.subTest(database=database), self.assertRaises(ValueError):
                bootstrap.render(project, database, auth)


if __name__ == "__main__":
    unittest.main()
