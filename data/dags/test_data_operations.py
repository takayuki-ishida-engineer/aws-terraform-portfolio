"""The three job functions with small service doubles. No AWS call and no Airflow."""
import hashlib
import unittest

import data_operations as jobs

RULES, SQL = "Rules = [ IsComplete \"id\" ]", ["CREATE TABLE a (id int)"]


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


class Service:
    """Answers from a table; a list is used up step by step. Every call is noted."""

    def __init__(self, **answers):
        self.answers, self.calls = answers, []

    def __getattr__(self, name):
        def call(**arguments):
            self.calls.append((name, arguments))
            answer = self.answers[name]
            answer = (answer.pop(0) if len(answer) > 1 else answer[0]) if isinstance(answer, list) else answer
            if isinstance(answer, Exception):
                raise answer
            return answer
        return call

    def names(self):
        return [name for name, _ in self.calls]


class QualityTests(unittest.TestCase):
    def run_it(self, states=("RUNNING", "SUCCEEDED"), results=("PASS",), partition="dt='1'", seen="dt='1'", **changes):
        source = {"GlueTable": {"AdditionalOptions": {"pushDownPredicate": seen}}}
        self.glue = Service(get_data_quality_ruleset={"Ruleset": RULES}, start_data_quality_ruleset_evaluation_run={"RunId": "r"},
                            get_data_quality_ruleset_evaluation_run=[{"Status": s, "ResultIds": ["x"] if results else [], "DataSource": source} for s in states],
                            get_data_quality_result={"RuleResults": [{"Name": f"rule-{n}", "Result": r} for n, r in enumerate(results)]})
        return jobs.data_quality(self.glue, **{"database": "db", "table": "orders", "partition": partition, "ruleset": "rs", "ruleset_sha256": sha(RULES), "role_arn": "role",
                                               "dbt_tables": {"db.facts"}, "run_key": "1", "sleep": lambda seconds: None, **changes})

    def test_pass_needs_a_result(self):
        self.assertEqual(self.run_it()["rules"], 1)
        for arguments, reason in (({"results": ()}, "NO_RESULT"), ({"results": ("PASS", "FAIL")}, "RULES_FAILED:rule-1"), ({"results": ("ERROR",)}, "RULES_FAILED"), ({"states": ("FAILED",)}, "FAILED"),
                                  ({"states": ("NEW",)}, "NEW"), ({"seen": "dt='2'"}, "NO_RESULT_FOR_THIS_PARTITION"), ({"states": ("RUNNING",)}, "TIMEOUT")):
            with self.subTest(reason=reason), self.assertRaisesRegex(jobs.JobFailed, reason):
                self.run_it(**arguments)

    def test_one_owner_per_table_and_the_reviewed_rules(self):
        with self.assertRaisesRegex(jobs.JobFailed, "TABLE_OF_DBT"):
            self.run_it(table="facts")
        self.assertEqual(self.glue.calls, [])
        with self.assertRaisesRegex(jobs.JobFailed, "OTHER_RULESET"):
            self.run_it(ruleset_sha256="0" * 64)
        self.assertNotIn("start_data_quality_ruleset_evaluation_run", self.glue.names())

    def test_same_run_uses_the_same_token(self):
        self.run_it()
        first = dict(self.glue.calls)["start_data_quality_ruleset_evaluation_run"]["ClientToken"]
        self.run_it()
        self.assertEqual(dict(self.glue.calls)["start_data_quality_ruleset_evaluation_run"]["ClientToken"], first)


class MigrationTests(unittest.TestCase):
    checksum = sha("\n".join(SQL))

    def run_it(self, before, after=None, states=("STARTED", "FINISHED"), statements=SQL, version="v1"):
        records = [{"Records": [[{"stringValue": row}] for row in rows]} for rows in (before, after if after is not None else [self.checksum])]
        self.data = Service(execute_statement={"Id": "q"}, batch_execute_statement={"Id": "m"}, get_statement_result=records,
                            describe_statement=[{"Status": "FINISHED"}] + [{"Status": s} for s in states] + [{"Status": "FINISHED"}])
        return jobs.migration(self.data, workgroup="wg", database="db", version=version, statements=statements, checksum=self.checksum, run_key="1", sleep=lambda seconds: None)

    def test_new_version_is_applied_once(self):
        self.assertEqual(self.run_it([])["status"], "APPLIED")
        rows = dict(self.data.calls)["batch_execute_statement"]["Sqls"]
        self.assertEqual((rows[0], rows[-1]), ("LOCK TABLE migration_ledger", SQL[0]))
        self.assertEqual(self.run_it([self.checksum])["status"], "ALREADY_APPLIED")
        self.assertNotIn("batch_execute_statement", self.data.names())

    def test_problems_stop_the_migration(self):
        for arguments, reason in (({"before": ["other"]}, "VERSION_WITH_OTHER_CHECKSUM"), ({"before": [], "statements": ["DROP TABLE a"]}, "OTHER_SQL"), ({"before": [], "states": ("FAILED",)}, "FAILED"),
                                  ({"before": [], "after": []}, "LEDGER_DIFFERS"), ({"before": [], "version": "v1'; DROP"}, "NAME")):
            with self.subTest(reason=reason), self.assertRaisesRegex(jobs.JobFailed, reason):
                self.run_it(**arguments)


class SparkTests(unittest.TestCase):
    contract = {"release_label": "emr-spark-8.2.0", "execution_timeout_minutes": 1, "entry_point": "s3://bucket/job.py"}

    def run_it(self, states=("RUNNING", "SUCCESS"), application=None):
        self.emr = Service(get_application={"application": application or {"releaseLabel": "emr-spark-8.2.0"}}, start_job_run={"jobRunId": "j"},
                           get_job_run=[{"jobRun": {"state": s}} for s in states], cancel_job_run={})
        return jobs.spark_job(self.emr, application_id="a", execution_role_arn="role", contract=self.contract, manifest_uri="s3://bucket/m", run_key="1", sleep=lambda seconds: None)

    def test_success_and_cleanup(self):
        self.assertEqual(self.run_it(), {"job": "j"})
        self.assertNotIn("cancel_job_run", self.emr.names())
        for states in (("RUNNING",), ("FAILED",)):
            with self.subTest(states=states), self.assertRaises(jobs.JobFailed):
                self.run_it(states)
            self.assertEqual(self.emr.names()[-1], "cancel_job_run")

    def test_other_release_or_image_starts_nothing(self):
        for application in ({"releaseLabel": "emr-7.0.0"}, {"releaseLabel": "emr-spark-8.2.0", "imageConfiguration": {"imageUri": "x"}}):
            with self.subTest(application=application), self.assertRaisesRegex(jobs.JobFailed, "OTHER_RELEASE"):
                self.run_it(application=application)
            self.assertNotIn("start_job_run", self.emr.names())


if __name__ == "__main__":
    unittest.main()
