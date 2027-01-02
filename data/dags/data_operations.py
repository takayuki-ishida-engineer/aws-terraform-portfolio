"""Offline job adapters. Callers provide doubles. There is no client factory or live Spark submitter.

A missing identity, partial result or uncertain transaction must stop the caller.
Do not replay a job after an ambiguous outcome.
"""
import hashlib
import json
import re
import time

FINAL = {"glue": {"SUCCEEDED"}, "redshift": {"FINISHED"}, "emr": {"SUCCESS"}}
RUNNING = {"glue": {"STARTING", "RUNNING", "STOPPING"}, "redshift": {"SUBMITTED", "PICKED", "STARTED"}, "emr": {"SUBMITTED", "PENDING", "SCHEDULED", "RUNNING", "QUEUED"}}


class JobFailed(Exception):
    pass


def token(*parts):
    """Same input, same token: a repeated task finds the job that already runs."""
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()[:36]


def follow(kind, read, timeout_seconds, sleep=time.sleep, step=15):
    """Poll until a final state. Unknown states and the end of the time are failures."""
    waited = 0
    while True:
        answer, state = read()
        if state in FINAL[kind]:
            return answer
        if state not in RUNNING[kind]:
            raise JobFailed(f"{kind}:{state}")
        if waited >= timeout_seconds:
            raise JobFailed(f"{kind}:TIMEOUT")
        sleep(step)
        waited += step


# --- Glue data quality --------------------------------------------------------------------------------------------------
def rule_inventory(names):
    """Names fixed by the data owner before the run, never inferred from results."""
    if (type(names) is not list or not 1 <= len(names) <= 2048
            or not all(type(name) is str and 1 <= len(name) <= 255 and name == name.strip() for name in names)
            or len(set(names)) != len(names)):
        raise ValueError("quality rule inventory")
    return set(names)


def _same_table(source, database, table, role_arn):
    return (type(source) is dict and source.get("DatabaseName") == database and source.get("TableName") == table
            and ("CatalogId" not in source or role_arn.startswith(f"arn:aws:iam::{source['CatalogId']}:role/")))


def _quality_source(row, database, table, partition, role_arn):
    source = row.get("DataSource")
    glue_table = source.get("GlueTable") if type(source) is dict and set(source) == {"GlueTable"} else None
    if (not _same_table(glue_table, database, table, role_arn)
            or set(glue_table) - {"DatabaseName", "TableName", "CatalogId", "AdditionalOptions"}
            or glue_table.get("AdditionalOptions") != {"pushDownPredicate": partition}):
        raise JobFailed("glue:NO_RESULT_FOR_THIS_PARTITION")
    return glue_table


def data_quality(glue, *, database, table, partition, ruleset, ruleset_sha256, role_arn, dbt_tables,
                 required_rules, run_key, timeout_seconds=1800, sleep=time.sleep):
    """Bind one Glue evaluation to its single result. dbt package evidence is reviewed separately."""
    if f"{database}.{table}" in dbt_tables:
        raise JobFailed("glue:TABLE_OF_DBT")
    expected = rule_inventory(required_rules)
    definition = glue.get_data_quality_ruleset(Name=ruleset)
    text = definition.get("Ruleset")
    if (definition.get("Name") != ruleset or type(text) is not str or not text
            or hashlib.sha256(text.encode()).hexdigest() != ruleset_sha256):
        raise JobFailed("glue:OTHER_RULESET")
    target = definition.get("TargetTable")
    if target is not None and not _same_table(target, database, table, role_arn):
        raise JobFailed("glue:OTHER_TARGET")
    run = glue.start_data_quality_ruleset_evaluation_run(
        DataSource={"GlueTable": {"DatabaseName": database, "TableName": table,
                                  "AdditionalOptions": {"pushDownPredicate": partition}}},
        Role=role_arn, RulesetNames=[ruleset], NumberOfWorkers=5, Timeout=timeout_seconds // 60,
        ClientToken=token("glue", database, table, partition, ruleset, ruleset_sha256, role_arn, sorted(expected), run_key)
    ).get("RunId")
    if type(run) is not str or not run.strip():
        raise JobFailed("glue:MISSING_RUN")

    def read():
        row = glue.get_data_quality_ruleset_evaluation_run(RunId=run)
        if row.get("RunId") != run:
            raise JobFailed("glue:OTHER_RUN")
        return row, row.get("Status")

    row = follow("glue", read, timeout_seconds, sleep)
    source = _quality_source(row, database, table, partition, role_arn)
    ids = row.get("ResultIds")
    if (row.get("RulesetNames") != [ruleset] or row.get("Role") != role_arn
            or row.get("AdditionalDataSources") or row.get("ErrorString")
            or type(ids) is not list or len(ids) != 1 or type(ids[0]) is not str or not ids[0].strip()):
        raise JobFailed("glue:NO_RESULT_FOR_THIS_RUN")
    result = glue.get_data_quality_result(ResultId=ids[0])
    if (result.get("ResultId") != ids[0] or result.get("RulesetEvaluationRunId") != run
            or result.get("RulesetName") != ruleset
            or _quality_source(result, database, table, partition, role_arn) != source):
        raise JobFailed("glue:OTHER_RESULT")
    rules = result.get("RuleResults")
    if not isinstance(rules, list) or not rules or not all(
            type(rule) is dict and type(rule.get("Name")) is str for rule in rules):
        raise JobFailed("glue:NO_RESULT")
    failed = sorted(rule["Name"] for rule in rules if rule.get("Result") != "PASS")
    if failed:
        raise JobFailed("glue:RULES_FAILED:" + ",".join(failed))
    if len(rules) != len(expected) or {rule["Name"] for rule in rules} != expected:
        raise JobFailed("glue:INCOMPLETE_OR_DUPLICATE_RULES")
    # Glue can also report aggregates. A contradictory summary invalidates a list of PASS rows.
    if "Score" in result and (type(result["Score"]) not in (int, float) or result["Score"] != 1):
        raise JobFailed("glue:PARTIAL_SCORE")
    totals = result.get("AggregatedMetrics", {})
    counts = {"TotalRulesProcessed": len(expected), "TotalRulesPassed": len(expected), "TotalRulesFailed": 0}
    if type(totals) is not dict or any(type(totals[key]) not in (int, float) or totals[key] != count
                                       for key, count in counts.items() if key in totals):
        raise JobFailed("glue:INCONSISTENT_TOTALS")
    return {"run": run, "result_id": ids[0], "rules": len(rules), "partition": partition}


# --- Redshift migration ---------------------------------------------------------------------------------------------------
def migration_checksum(statements):
    """An ordered JSON array in a domain disjoint from legacy SQL text."""
    if (type(statements) is not list or not 1 <= len(statements) <= 38
            or not all(type(s) is str and s.strip() and "\x00" not in s for s in statements)):
        raise ValueError("migration statements")
    array = json.dumps(statements, ensure_ascii=False, separators=(",", ":")).encode()
    return hashlib.sha256(b"migration-ledger-v2\x00" + array).hexdigest()


def transaction_only(statements):
    """Reject mixed submissions before the batch call. This is not a general SQL parser."""
    # Release SQL must also match the independent DAT-01 renderer at review time.
    for text in statements:
        sql = text.strip()
        if sql.endswith(";"):
            sql = sql[:-1]
        if (not sql or ";" in sql or "--" in sql or "/*" in sql or "*/" in sql
                or not re.match(r"^(?:CREATE (?:EXTERNAL SCHEMA|SCHEMA|TABLE)|GRANT) ", sql, re.ASCII)):
            raise JobFailed("redshift:NOT_TRANSACTION_DDL")


def migration(data, *, workgroup, database, version, statements, checksum, run_key, timeout_seconds=1800, sleep=time.sleep):
    """The first read is an optimization only. Claim or abort under the batch's table lock."""
    if type(version) is not str or not re.fullmatch(r"[A-Za-z0-9._-]{1,64}", version):
        raise JobFailed("redshift:NAME")
    if type(statements) is not list:
        raise JobFailed("redshift:OTHER_SQL")
    sql = statements.copy()
    if migration_checksum(sql) != checksum:
        raise JobFailed("redshift:OTHER_SQL")

    def ledger(phase):
        return select(data, workgroup, database, "SELECT checksum FROM migration_ledger WHERE version = :version",
                      [{"name": "version", "value": version}],
                      token(phase, workgroup, database, version, checksum, run_key), timeout_seconds, sleep)

    # The whole release must never be mistaken for an already-applied DDL batch.
    if any(re.search(r"(?:^|;)\s*COPY\b", statement, re.IGNORECASE) for statement in sql):
        raise JobFailed("redshift:MIXED_COPY_JOB")
    known = ledger("read")
    if known:
        # Only a single line has an unambiguous inverse under the old newline join.
        legacy = len(sql) == 1 and "\n" not in sql[0] and "\r" not in sql[0]
        if known == [[checksum]] or (legacy and known == [[hashlib.sha256(sql[0].encode()).hexdigest()]]):
            return {"version": version, "status": "ALREADY_APPLIED"}
        raise JobFailed("redshift:VERSION_WITH_OTHER_CHECKSUM_OR_UNKNOWN_LEGACY")

    transaction_only(sql)
    # Redshift uniqueness constraints are informational. In the same transaction as the
    # DDL, a scalar subquery MUST produce exactly one row. UNION ALL retains even an
    # identical competing claim, so any existing version aborts before user SQL runs.
    claim = ("INSERT INTO migration_ledger (version, checksum) "
             f"SELECT '{version}', (SELECT CAST('{checksum}' AS VARCHAR(64)) "
             f"UNION ALL SELECT checksum FROM migration_ledger WHERE version = '{version}')")
    name = statement_id(data.batch_execute_statement(
        WorkgroupName=workgroup, Database=database, Sqls=["LOCK TABLE migration_ledger", claim, *sql],
        ExecutionMode="TRANSACTION", StatementName="migration-" + version,
        ClientToken=token("migration-v2", workgroup, database, version, checksum)
    ))
    follow("redshift", lambda: described(data, name, batch=True), timeout_seconds, sleep)
    if ledger("check") != [[checksum]]:
        raise JobFailed("redshift:LEDGER_DIFFERS")
    return {"version": version, "status": "APPLIED", "statement": name}


def statement_id(response):
    name = response.get("Id")
    if type(name) is not str or not name.strip():
        raise JobFailed("redshift:MISSING_STATEMENT")
    return name


def described(data, name, *, batch=False):
    row = data.describe_statement(Id=name)
    # A request for a transaction is not confirmation of the completed batch.
    if row.get("Id") != name:
        raise JobFailed("redshift:AMBIGUOUS_STATEMENT")
    if batch and ("ExecutionMode" in row or row.get("Status") == "FINISHED") and row.get("ExecutionMode") != "TRANSACTION":
        raise JobFailed("redshift:AMBIGUOUS_STATEMENT")
    return row, row.get("Status")


def select(data, workgroup, database, sql, parameters, client_token, timeout_seconds, sleep):
    name = statement_id(data.execute_statement(WorkgroupName=workgroup, Database=database, Sql=sql,
                                               Parameters=parameters, ClientToken=client_token))
    follow("redshift", lambda: described(data, name), timeout_seconds, sleep, 2)
    result = data.get_statement_result(Id=name)
    rows = result.get("Records")
    if (result.get("NextToken") or type(rows) is not list or type(result.get("TotalNumRows", 0)) is not int
            or result.get("TotalNumRows", len(rows)) != len(rows)
            or any(type(row) is not list or len(row) != 1 or type(row[0]) is not dict
                   or row[0].keys() != {"stringValue"} or type(row[0]["stringValue"]) is not str for row in rows)):
        raise JobFailed("redshift:AMBIGUOUS_LEDGER")
    return [[row[0]["stringValue"]] for row in rows]


# --- EMR Serverless -----------------------------------------------------------------------------------------------------------
def spark_handoff(execution_role_arn, contract, manifest_uri):
    """Project the exact warehouse_processing_candidate.spark_job shape, without submitting it."""
    if (type(contract) is not dict or set(contract) != {
            "release_label", "entry_point", "execution_timeout_minutes", "entry_point_version_id",
            "entry_point_sha256", "contract_filename", "contract_version_id", "contract_sha256"}
            or contract["release_label"] != "emr-spark-8.2.0"
            or type(contract["execution_timeout_minutes"]) is not int
            or not 1 <= contract["execution_timeout_minutes"] <= 120
            or type(contract["contract_filename"]) is not str
            or not re.fullmatch(r"[A-Za-z0-9_-]+[.]json", contract["contract_filename"])
            or type(execution_role_arn) is not str
            or not re.fullmatch(r"arn:aws:iam::[0-9]{12}:role/[A-Za-z0-9+=,.@_/-]+", execution_role_arn)):
        raise ValueError("Spark contract")
    bucket = None
    for prefix, uri, name in (("entry_point", contract["entry_point"], "validate_parquet.py"),
                              ("contract", manifest_uri, contract["contract_filename"])):
        version, sha = contract[prefix + "_version_id"], contract[prefix + "_sha256"]
        match = re.fullmatch(r"s3://([a-z0-9][a-z0-9-]{1,61}[a-z0-9])/(.+)", uri) if type(uri) is str else None
        if (not match or bucket is not None and bucket != match[1]
                or not re.fullmatch(r"(?:[A-Za-z0-9_-][A-Za-z0-9._-]*/)*[A-Za-z0-9_-][A-Za-z0-9._-]*", match[2])
                or len(match[2]) > 1024 or type(sha) is not str or not re.fullmatch(r"[a-f0-9]{64}", sha)
                or not match[2].endswith(f"/{sha}/{name}")
                or type(version) is not str or not re.fullmatch(r"[A-Za-z0-9._~+/-]{1,1024}", version) or version == "null"):
            raise ValueError("Spark artifact coordinates")
        bucket = match[1]
    filename = contract["contract_filename"]
    return {"entry_point": contract["entry_point"], "entry_point_version_id": contract["entry_point_version_id"],
            "entry_point_sha256": contract["entry_point_sha256"], "execution_role_arn": execution_role_arn,
            "contract_object": {"bucket_arn": "arn:aws:s3:::" + bucket, "key": manifest_uri.split("/", 3)[3],
                                "version_id": contract["contract_version_id"], "sha256": contract["contract_sha256"],
                                "staged_filename": filename},
            "entry_point_arguments": ["--contract", filename, "--reviewed-sha256", contract["contract_sha256"]]}


def spark_job(emr, *, application_id, execution_role_arn, contract, manifest_uri, run_key, sleep=time.sleep):
    """Offline adapter only. There is no mapping from current S3 objects to a live Spark submission."""
    handoff = spark_handoff(execution_role_arn, contract, manifest_uri)
    if not callable(getattr(emr, "simulate_staged_job", None)):
        raise JobFailed("emr:STAGED_HANDOFF_ON_HOLD")
    application = emr.get_application(applicationId=application_id)["application"]
    if application["releaseLabel"] != contract["release_label"] or application.get("imageConfiguration"):
        raise JobFailed("emr:OTHER_RELEASE_OR_IMAGE")
    minutes = contract["execution_timeout_minutes"]
    job = emr.simulate_staged_job(applicationId=application_id, handoff=handoff, executionTimeoutMinutes=minutes,
                                  clientToken=token("emr", application_id, handoff, minutes, run_key))["jobRunId"]
    if type(job) is not str or not job.strip():
        raise JobFailed("emr:MISSING_JOB")

    def read():
        row = emr.get_job_run(applicationId=application_id, jobRunId=job)["jobRun"]
        if (row.get("applicationId"), row.get("jobRunId")) != (application_id, job):
            raise JobFailed("emr:OTHER_JOB")
        return row, row["state"]
    try:
        follow("emr", read, minutes * 60 + 300, sleep)
    except JobFailed:
        emr.cancel_job_run(applicationId=application_id, jobRunId=job)
        raise
    return {"job": job}
