"""Start and follow three asynchronous data jobs from a workflow: Glue data quality, Redshift migration, EMR Serverless.

Plain functions with a client as input, so that the DAG and the offline tests use the same code. Every job follows one rule:
start once with a fixed token, note the job ID, poll until a final state, judge the result. A job that never ran, that ended
without a result or whose result belongs to another input is a failure, never a pass. A run is never started again on a guess.

The DAG file imports this module. The execution role needs only the calls below (infra/catalog/data-contracts.json).
"""
import hashlib
import json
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
def data_quality(glue, *, database, table, partition, ruleset, ruleset_sha256, role_arn, dbt_tables, run_key, timeout_seconds=1800, sleep=time.sleep):
    """Evaluate one ruleset on one partition. Tables that dbt tests are refused, so that one rule has one owner."""
    if f"{database}.{table}" in dbt_tables:
        raise JobFailed("glue:TABLE_OF_DBT")
    text = glue.get_data_quality_ruleset(Name=ruleset)["Ruleset"]
    if hashlib.sha256(text.encode()).hexdigest() != ruleset_sha256:
        raise JobFailed("glue:OTHER_RULESET")
    run = glue.start_data_quality_ruleset_evaluation_run(
        DataSource={"GlueTable": {"DatabaseName": database, "TableName": table, "AdditionalOptions": {"pushDownPredicate": partition}}}, Role=role_arn, RulesetNames=[ruleset],
        NumberOfWorkers=5, Timeout=timeout_seconds // 60, ClientToken=token("glue", database, table, partition, ruleset_sha256, run_key))["RunId"]

    def read():
        row = glue.get_data_quality_ruleset_evaluation_run(RunId=run)
        return row, row["Status"]
    row = follow("glue", read, timeout_seconds, sleep)
    results = [glue.get_data_quality_result(ResultId=name) for name in row.get("ResultIds", [])]
    rules = [rule for result in results for rule in result.get("RuleResults", [])]
    options = row["DataSource"]["GlueTable"].get("AdditionalOptions", {})
    if not rules or options.get("pushDownPredicate") != partition:
        raise JobFailed("glue:NO_RESULT_FOR_THIS_PARTITION")
    failed = sorted(rule["Name"] for rule in rules if rule["Result"] != "PASS")
    if failed:
        raise JobFailed("glue:RULES_FAILED:" + ",".join(failed))
    return {"run": run, "rules": len(rules), "partition": partition}


# --- Redshift migration ---------------------------------------------------------------------------------------------------
def migration(data, *, workgroup, database, version, statements, checksum, run_key, timeout_seconds=1800, sleep=time.sleep):
    """One migration version in one transaction. The ledger row is written first and locks the version (unique key is checked)."""
    if hashlib.sha256("\n".join(statements).encode()).hexdigest() != checksum:
        raise JobFailed("redshift:OTHER_SQL")
    known = select(data, workgroup, database, "SELECT checksum FROM migration_ledger WHERE version = :version", [{"name": "version", "value": version}], token("read", version, run_key), timeout_seconds, sleep)
    if known:
        if known != [[checksum]]:
            raise JobFailed("redshift:VERSION_WITH_OTHER_CHECKSUM")
        return {"version": version, "status": "ALREADY_APPLIED"}
    rows = ["LOCK TABLE migration_ledger", f"INSERT INTO migration_ledger (version, checksum) VALUES ('{quoted(version)}', '{quoted(checksum)}')", *statements]
    name = data.batch_execute_statement(WorkgroupName=workgroup, Database=database, Sqls=rows, StatementName="migration-" + version, ClientToken=token("migration", version, checksum))["Id"]
    follow("redshift", lambda: described(data, name), timeout_seconds, sleep)
    after = select(data, workgroup, database, "SELECT checksum FROM migration_ledger WHERE version = :version", [{"name": "version", "value": version}], token("check", version, run_key), timeout_seconds, sleep)
    if after != [[checksum]]:
        raise JobFailed("redshift:LEDGER_DIFFERS")
    return {"version": version, "status": "APPLIED", "statement": name}


def quoted(text):
    if not all(letter.isalnum() or letter in "._-" for letter in text):
        raise JobFailed("redshift:NAME")
    return text


def described(data, name):
    row = data.describe_statement(Id=name)
    return row, row["Status"]


def select(data, workgroup, database, sql, parameters, client_token, timeout_seconds, sleep):
    name = data.execute_statement(WorkgroupName=workgroup, Database=database, Sql=sql, Parameters=parameters, ClientToken=client_token)["Id"]
    follow("redshift", lambda: described(data, name), timeout_seconds, sleep, 2)
    return [[next(iter(field.values())) for field in row] for row in data.get_statement_result(Id=name)["Records"]]


# --- EMR Serverless -----------------------------------------------------------------------------------------------------------
def spark_job(emr, *, application_id, execution_role_arn, contract, manifest_uri, run_key, sleep=time.sleep):
    """`contract` is the row emr_serverless of the data contracts: release, image policy and longest run time."""
    application = emr.get_application(applicationId=application_id)["application"]
    if application["releaseLabel"] != contract["release_label"] or application.get("imageConfiguration"):
        raise JobFailed("emr:OTHER_RELEASE_OR_IMAGE")
    minutes = contract["execution_timeout_minutes"]
    job = emr.start_job_run(applicationId=application_id, executionRoleArn=execution_role_arn, executionTimeoutMinutes=minutes, clientToken=token("emr", application_id, manifest_uri, run_key),
                            jobDriver={"sparkSubmit": {"entryPoint": contract["entry_point"], "entryPointArguments": ["--manifest", manifest_uri]}})["jobRunId"]

    def read():
        row = emr.get_job_run(applicationId=application_id, jobRunId=job)["jobRun"]
        return row, row["state"]
    try:
        follow("emr", read, minutes * 60 + 300, sleep)
    except JobFailed:
        emr.cancel_job_run(applicationId=application_id, jobRunId=job)
        raise
    return {"job": job}
