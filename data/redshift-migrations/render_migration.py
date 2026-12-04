"""Render an independently reviewed DAT-01 migration. This module runs no SQL."""

from dataclasses import asdict, dataclass
import re

from operation_contract import digest, plan_copy_restore, require, verify_database_roles


@dataclass(frozen=True)
class Migration:
    database: str
    local_schema: str
    external_schema: str
    glue_database: str
    target_table: str
    copy_job: str
    source_prefix: str
    copy_role_arn: str
    catalog_role_arn: str
    serialization: str


def identifier(value):
    require(isinstance(value, str) and re.fullmatch(r"[a-z][a-z0-9_-]{0,62}", value),
            "invalid-sql-identifier")
    return '"' + value + '"'


def render_target_table(spec, schema_contract, *, expected_schema_sha256):
    """Emit only CREATE TABLE DDL for the independently approved local target."""
    require(isinstance(schema_contract, dict) and digest(schema_contract) == expected_schema_sha256
            and schema_contract.keys() == {"schema", "table", "columns"}
            and (schema_contract["schema"], schema_contract["table"]) == (spec.local_schema, spec.target_table),
            "target-table-schema-binding")
    columns = schema_contract["columns"]
    require(isinstance(columns, list) and 1 <= len(columns) <= 1600, "target-table-columns")
    names, definitions = set(), []
    for column in columns:
        require(isinstance(column, dict) and column.keys() == {"name", "type", "nullable"}
                and type(column["nullable"]) is bool, "target-table-column-shape")
        name = identifier(column["name"])
        require(name not in names, "target-table-duplicate-column")
        names.add(name)
        data_type = column["type"]
        require(isinstance(data_type, str), "target-table-column-type")
        sized = re.fullmatch(r"VARCHAR\(([1-9][0-9]{0,4})\)", data_type)
        decimal = re.fullmatch(r"DECIMAL\(([1-9][0-9]?),([0-9]{1,2})\)", data_type)
        require(data_type in {"SMALLINT", "INTEGER", "BIGINT", "DOUBLE PRECISION", "BOOLEAN",
                              "DATE", "TIMESTAMP", "TIMESTAMPTZ", "SUPER"}
                or (sized is not None and int(sized[1]) <= 65535)
                or (decimal is not None and int(decimal[2]) <= int(decimal[1]) <= 38),
                "target-table-column-type")
        nullability = "" if column["nullable"] else " NOT NULL"
        definitions.append(f"{name} {data_type}{nullability}")
    return (f"CREATE TABLE {identifier(spec.local_schema)}.{identifier(spec.target_table)} "
            f"({', '.join(definitions)});")


def render_migration(*, spec, expected_spec_sha256, observed, expected_readback_sha256, scope,
                     bucket, source_namespace, restore_namespace, role_matrix, role_matrix_sha256,
                     expected_principals, bootstrap_secret_arn, target_schema=None, target_schema_sha256=None):
    """Return phase-ordered SQL text; an executor must still obtain authorization.

    The staging association and any existing COPY JOB are verified by the
    existing restore planner. It supplies the only create decision for a job.
    """
    require(isinstance(spec, Migration) and digest(asdict(spec)) == expected_spec_sha256,
            "migration-spec-digest")
    verify_database_roles(
        role_matrix, expected_sha256=role_matrix_sha256, database=spec.database,
        expected_principals=expected_principals, master_secret=bootstrap_secret_arn,
    )
    require(spec.local_schema != spec.external_schema, "schema-name-collision")
    local, external, table, job, _ = map(
        identifier, (spec.local_schema, spec.external_schema, spec.target_table,
                     spec.copy_job, spec.glue_database)
    )
    require(re.fullmatch(r"[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*/", spec.source_prefix),
            "copy-source-prefix")
    require(re.fullmatch(r"[0-9]{12}", scope["account_id"])
            and re.fullmatch(r"[a-z]{2}(?:-[a-z0-9]+)+-[0-9]+", scope["region"]),
            "redshift-scope")
    role_prefix = f"arn:aws:iam::{scope['account_id']}:role/"
    expected_role = re.escape(role_prefix) + r"[A-Za-z0-9+=,.@_/-]+"
    require(spec.copy_role_arn != spec.catalog_role_arn and all(
        re.fullmatch(expected_role, role) for role in (spec.copy_role_arn, spec.catalog_role_arn)
    ), "copy-and-catalog-role-scope")
    formats = {"PARQUET": "FORMAT AS PARQUET", "JSON_AUTO": "FORMAT AS JSON 'auto'"}
    require(spec.serialization in formats, "copy-serialization")

    decision = plan_copy_restore(
        observed, expected_sha256=expected_readback_sha256, scope=scope,
        approved_bucket=bucket, source_namespace=source_namespace, restore_namespace=restore_namespace,
        job={"name": spec.copy_job, "spec_sha256": expected_spec_sha256},
    )
    if decision != "SQL_MIGRATION_CANDIDATE":
        return {"status": decision, "authorization": False, "phases": {}}

    require((target_schema is None) == (target_schema_sha256 is None), "target-table-schema-binding")
    table_phase = {}
    if target_schema is not None:
        table_phase["target_table"] = (render_target_table(spec, target_schema,
                                                          expected_schema_sha256=target_schema_sha256),)
    application = identifier(expected_principals["application"])
    readonly = identifier(expected_principals["readonly"])
    target = f"{local}.{table}"
    return {
        "status": decision,
        "authorization": False,
        "phases": {
            "schema": (f"CREATE SCHEMA {local};",),
            "external_schema": (
                f"CREATE EXTERNAL SCHEMA {external} FROM DATA CATALOG DATABASE '{spec.glue_database}' "
                f"REGION '{scope['region']}' IAM_ROLE '{spec.catalog_role_arn}' "
                f"CATALOG_ID '{scope['account_id']}';",
            ),
            **table_phase,
            # Run only after the independently reviewed target-table DDL.
            "after_target_table": (
                f"GRANT USAGE ON SCHEMA {local} TO ROLE {application}, ROLE {readonly};",
                f"GRANT SELECT, INSERT, UPDATE ON TABLE {target} TO ROLE {application};",
                f"GRANT SELECT ON TABLE {target} TO ROLE {readonly};",
                f"COPY {target} FROM 's3://{bucket}/{spec.source_prefix}' "
                f"IAM_ROLE '{spec.copy_role_arn}' {formats[spec.serialization]} JOB CREATE {job} AUTO OFF;",
            ),
        },
    }


def execution_manifest(rendered, *, expected_statement_sha256):
    """Prepare a reviewed migration receipt without issuing any database calls."""
    require(rendered.get("authorization") is False
            and rendered.get("status") == "SQL_MIGRATION_CANDIDATE", "migration-not-ready-for-review")
    phases = rendered.get("phases")
    require(isinstance(phases, dict) and tuple(phases) == (
        "schema", "external_schema", "target_table", "after_target_table"
    ), "migration-incomplete-phases")
    ordered = [{"phase": phase, "statements": statements} for phase, statements in phases.items()]
    sha256 = digest(ordered)
    require(sha256 == expected_statement_sha256, "migration-statement-drift")
    return {"schema": "warehouse-migration-review-v1", "statement_sha256": sha256,
            "phases": ordered, "authorization": False}
