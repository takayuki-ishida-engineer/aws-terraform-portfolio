"""The three job functions with small service doubles. No AWS call and no Airflow."""
import hashlib
from unittest.mock import Mock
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
    def run_it(self, states=("RUNNING", "SUCCEEDED"), results=("PASS",), partition="dt='1'", seen="dt='1'",
               run_override=None, result_override=None, **changes):
        source = {"GlueTable": {"DatabaseName": "db", "TableName": "orders", "AdditionalOptions": {"pushDownPredicate": seen}}}
        summary = {"RunId": "r", "Role": "role", "RulesetNames": ["rs"], "ResultIds": ["x"] if results else [],
                   "DataSource": source, **(run_override or {})}
        result = {"ResultId": "x", "RulesetEvaluationRunId": "r", "RulesetName": "rs", "DataSource": source,
                  "RuleResults": [{"Name": f"rule-{n}", "Result": r} for n, r in enumerate(results)],
                  **(result_override or {})}
        self.glue = Service(get_data_quality_ruleset={"Name": "rs", "Ruleset": RULES},
                            start_data_quality_ruleset_evaluation_run={"RunId": "r"},
                            get_data_quality_ruleset_evaluation_run=[dict(summary, Status=s) for s in states],
                            get_data_quality_result=result)
        return jobs.data_quality(self.glue, **{"database": "db", "table": "orders", "partition": partition,
                                               "ruleset": "rs", "ruleset_sha256": sha(RULES), "role_arn": "role",
                                               "dbt_tables": {"db.facts"}, "required_rules": ["rule-0"],
                                               "run_key": "1", "sleep": lambda seconds: None, **changes})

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

    def test_run_and_result_have_to_describe_this_evaluation(self):
        for change in ({"RunId": None}, {"RunId": "other"}, {"RulesetNames": []}, {"RulesetNames": ["rs", "rs"]},
                       {"RulesetNames": ["other"]}, {"Role": "other"}, {"ResultIds": []}, {"ResultIds": [""]},
                       {"ResultIds": ["x", "x"]}, {"ResultIds": ["x", "second"]}):
            with self.subTest(run=change), self.assertRaises(jobs.JobFailed):
                self.run_it(run_override=change)
            self.assertNotIn("get_data_quality_result", self.glue.names())
        for field in ("ResultId", "RulesetEvaluationRunId", "RulesetName"):
            for other in (None, "other"):
                with self.subTest(field=field, value=other), self.assertRaises(jobs.JobFailed):
                    self.run_it(result_override={field: other})
        for key in ("run_override", "result_override"):
            for change in ({"DatabaseName": "other"}, {"TableName": "other"}, {"AdditionalOptions": {}},
                           {"AdditionalOptions": {"pushDownPredicate": "dt='2'"}}):
                table = {"DatabaseName": "db", "TableName": "orders",
                         "AdditionalOptions": {"pushDownPredicate": "dt='1'"}, **change}
                with self.subTest(key=key, change=change), self.assertRaises(jobs.JobFailed):
                    self.run_it(**{key: {"DataSource": {"GlueTable": table}}})

    def test_every_expected_rule_exactly_once(self):
        required = ["rule-1", "rule-0"]
        self.assertEqual(self.run_it(results=("PASS", "PASS"), required_rules=required)["rules"], 2)
        good = {"Name": "rule-0", "Result": "PASS"}
        for rows in ([], [good], [good, good], [good, dict(good, Name="other")],
                     [good, {"Name": "rule-1"}], [good, dict(good, Name="rule-1", Result="FAIL")]):
            with self.subTest(rows=rows), self.assertRaises(jobs.JobFailed):
                self.run_it(required_rules=required, result_override={"RuleResults": rows})
        for names in ([], ["x", "x"], ["  "]):
            with self.assertRaises(ValueError):
                self.run_it(required_rules=names)
            self.assertEqual(self.glue.calls, [])

    def test_inconsistent_aggregates_and_extra_sources_are_refused(self):
        totals = {"TotalRulesProcessed": 1, "TotalRulesPassed": 1, "TotalRulesFailed": 0}
        self.assertEqual(self.run_it(result_override={"AggregatedMetrics": totals, "Score": 1.0})["result_id"], "x")
        for change in ({"Score": 0.5}, {"Score": True}, {"AggregatedMetrics": None},
                       {"AggregatedMetrics": {"TotalRulesProcessed": 2}}, {"AggregatedMetrics": {"TotalRulesPassed": 0}},
                       {"AggregatedMetrics": {"TotalRulesFailed": 1}}):
            with self.subTest(change=change), self.assertRaises(jobs.JobFailed):
                self.run_it(result_override=change)
        for change in ({"AdditionalDataSources": {"other": {}}}, {"ErrorString": "partial result"}):
            with self.assertRaises(jobs.JobFailed):
                self.run_it(run_override=change)

    def test_same_run_uses_the_same_token(self):
        self.run_it()
        first = dict(self.glue.calls)["start_data_quality_ruleset_evaluation_run"]["ClientToken"]
        self.run_it()
        self.assertEqual(dict(self.glue.calls)["start_data_quality_ruleset_evaluation_run"]["ClientToken"], first)


class MigrationTests(unittest.TestCase):
    checksum = jobs.migration_checksum(SQL)

    def run_it(self, before, after=None, states=("STARTED", "FINISHED"), statements=SQL, version="v1",
               checksum=None, before_page=None, batch_status=None):
        records = [{"Records": [[{"stringValue": row}] for row in rows]} for rows in (before, after if after is not None else [self.checksum])]
        if before_page is not None:
            records[0].update(before_page)
        batches = [{"Id": "m", "Status": state, "ExecutionMode": "TRANSACTION", **(batch_status or {})} for state in states]
        self.data = Service(execute_statement=[{"Id": "read"}, {"Id": "check"}], batch_execute_statement={"Id": "m"},
                            get_statement_result=records, describe_statement=[
                                {"Id": "read", "Status": "FINISHED"}, *batches, {"Id": "check", "Status": "FINISHED"}])
        return jobs.migration(self.data, workgroup="wg", database="db", version=version, statements=statements, checksum=checksum or self.checksum, run_key="1", sleep=lambda seconds: None)

    def test_new_version_is_applied_once(self):
        self.assertEqual(self.run_it([])["status"], "APPLIED")
        rows = dict(self.data.calls)["batch_execute_statement"]["Sqls"]
        self.assertEqual((rows[0], rows[-1]), ("LOCK TABLE migration_ledger", SQL[0]))
        self.assertEqual(dict(self.data.calls)["batch_execute_statement"]["ExecutionMode"], "TRANSACTION")
        self.assertEqual(self.run_it([self.checksum])["status"], "ALREADY_APPLIED")
        self.assertNotIn("batch_execute_statement", self.data.names())

    def test_structured_ledger_and_only_unambiguous_legacy_rows(self):
        first = ["SELECT 1\n", "SELECT 2"]
        other = ["SELECT 1", "\nSELECT 2"]
        legacy = sha("\n".join(first))
        self.assertEqual(legacy, sha("\n".join(other)))
        current = jobs.migration_checksum(first)
        self.assertNotEqual(current, jobs.migration_checksum(other))
        self.assertEqual(self.run_it([current], statements=first, checksum=current)["status"], "ALREADY_APPLIED")
        self.assertEqual(self.run_it([sha(SQL[0])])["status"], "ALREADY_APPLIED")
        self.assertNotIn("batch_execute_statement", self.data.names())
        for statements in (first, other, ["\n".join(first)]):
            with self.assertRaisesRegex(jobs.JobFailed, "UNKNOWN_LEGACY"):
                self.run_it([legacy], statements=statements, checksum=jobs.migration_checksum(statements))
            self.assertNotIn("batch_execute_statement", self.data.names())
        for rows, page in (([self.checksum] * 2, {}), ([], {"NextToken": "more"}),
                           ([], {"TotalNumRows": 1}), ([], {"Records": [[{"isNull": True}]]})):
            with self.assertRaises(jobs.JobFailed):
                self.run_it(rows, before_page=page)
            self.assertNotIn("batch_execute_statement", self.data.names())

    def test_competing_claim_even_with_same_checksum_aborts_before_ddl(self):
        # Both readers saw no row. The losing batch fails at the locked scalar claim, never retries.
        self.assertEqual(self.run_it([])["status"], "APPLIED")
        winner = dict(self.data.calls)["batch_execute_statement"]
        for statements in (SQL, ["CREATE TABLE b (id int)"]):
            checksum = jobs.migration_checksum(statements)
            with self.assertRaisesRegex(jobs.JobFailed, "FAILED"):
                self.run_it([], statements=statements, checksum=checksum, states=("FAILED",))
            self.assertEqual(self.data.names().count("batch_execute_statement"), 1)
            self.assertEqual(self.data.names().count("execute_statement"), 1)
            loser = dict(self.data.calls)["batch_execute_statement"]
            self.assertEqual(loser["ClientToken"] == winner["ClientToken"], statements == SQL)
            self.assertEqual(loser["Sqls"], [
                "LOCK TABLE migration_ledger",
                "INSERT INTO migration_ledger (version, checksum) "
                f"SELECT 'v1', (SELECT CAST('{checksum}' AS VARCHAR(64)) "
                "UNION ALL SELECT checksum FROM migration_ledger WHERE version = 'v1')",
                *statements,
            ])

    def test_ambiguous_statement_or_auto_commit_stops_before_readback(self):
        for change in ({"Id": None}, {"Id": "other"}, {"ExecutionMode": "AUTO_COMMIT"}):
            with self.subTest(change=change), self.assertRaisesRegex(jobs.JobFailed, "AMBIGUOUS_STATEMENT"):
                self.run_it([], batch_status=change)
            self.assertEqual(self.data.names().count("execute_statement"), 1)
        for value in (None, "", " "):
            with self.assertRaisesRegex(jobs.JobFailed, "MISSING_STATEMENT"):
                jobs.statement_id({"Id": value})

    def test_problems_stop_the_migration(self):
        for arguments, reason in (({"before": ["other"]}, "VERSION_WITH_OTHER_CHECKSUM"), ({"before": [], "statements": ["DROP TABLE a"]}, "OTHER_SQL"), ({"before": [], "states": ("FAILED",)}, "FAILED"),
                                  ({"before": [], "after": []}, "LEDGER_DIFFERS"), ({"before": [], "version": "v1'; DROP"}, "NAME")):
            with self.subTest(reason=reason), self.assertRaisesRegex(jobs.JobFailed, reason):
                self.run_it(**arguments)


class SparkTests(unittest.TestCase):
    role = "arn:aws:iam::000000000000:role/fixture-spark"
    bucket = "s3://fixture-prod-s3-data-artifacts/"
    manifest = bucket + "contracts/" + sha("contract") + "/contract.json"
    contract = {"release_label": "emr-spark-8.2.0", "execution_timeout_minutes": 1,
                "entry_point": bucket + "spark/" + sha("entry") + "/validate_parquet.py",
                "entry_point_version_id": "entry-version", "entry_point_sha256": sha("entry"),
                "contract_filename": "contract.json", "contract_version_id": "contract-version",
                "contract_sha256": sha("contract")}

    def run_it(self, states=("RUNNING", "SUCCESS"), application=None, job="j", seen=None):
        seen = {"applicationId": "a", "jobRunId": "j"} if seen is None else seen
        self.emr = Service(get_application={"application": application or {"releaseLabel": "emr-spark-8.2.0"}}, simulate_staged_job={"jobRunId": job},
                           get_job_run=[{"jobRun": {**seen, "state": s}} for s in states], cancel_job_run={})
        return jobs.spark_job(self.emr, application_id="a", execution_role_arn=self.role, contract=self.contract, manifest_uri=self.manifest, run_key="1", sleep=lambda seconds: None)

    def test_success_and_cleanup(self):
        self.assertEqual(self.run_it(), {"job": "j"})
        self.assertNotIn("cancel_job_run", self.emr.names())
        for states in (("RUNNING",), ("FAILED",)):
            with self.subTest(states=states), self.assertRaises(jobs.JobFailed):
                self.run_it(states)
            self.assertEqual(self.emr.names()[-1], "cancel_job_run")

    def test_only_the_answer_of_this_job_counts(self):
        for seen in ({}, {"jobRunId": "j"}, {"applicationId": "a"}, {"applicationId": "a", "jobRunId": "other"}, {"applicationId": "b", "jobRunId": "j"}):
            with self.subTest(seen=seen), self.assertRaisesRegex(jobs.JobFailed, "OTHER_JOB"):
                self.run_it(states=("SUCCESS",), seen=seen)
            self.assertEqual(self.emr.calls[-1], ("cancel_job_run", {"applicationId": "a", "jobRunId": "j"}))
        for job in (None, "", " "):
            with self.subTest(job=job), self.assertRaisesRegex(jobs.JobFailed, "MISSING_JOB"):
                self.run_it(job=job, seen={"applicationId": "a", "jobRunId": job})
            self.assertEqual(self.emr.names()[-1], "simulate_staged_job")

    def test_only_an_offline_staged_handoff(self):
        self.run_it()
        handoff = dict(self.emr.calls)["simulate_staged_job"]["handoff"]
        self.assertEqual(handoff["entry_point_arguments"], ["--contract", "contract.json", "--reviewed-sha256", sha("contract")])
        self.assertEqual(handoff["entry_point_version_id"], "entry-version")
        self.assertEqual(handoff["contract_object"]["version_id"], "contract-version")
        self.assertNotIn("start_job_run", self.emr.names())
        client = Mock(spec=["get_application", "start_job_run"])
        with self.assertRaisesRegex(jobs.JobFailed, "HOLD"):
            jobs.spark_job(client, application_id="a", execution_role_arn=self.role, contract=self.contract,
                           manifest_uri=self.manifest, run_key="1")
        self.assertEqual(client.mock_calls, [])

    def test_other_release_or_image_starts_nothing(self):
        for application in ({"releaseLabel": "emr-7.0.0"}, {"releaseLabel": "emr-spark-8.2.0", "imageConfiguration": {"imageUri": "x"}}):
            with self.subTest(application=application), self.assertRaisesRegex(jobs.JobFailed, "OTHER_RELEASE"):
                self.run_it(application=application)
            self.assertNotIn("start_job_run", self.emr.names())
            self.assertNotIn("simulate_staged_job", self.emr.names())


if __name__ == "__main__":
    unittest.main()
