"""Plan Redshift restore replay and database bootstrap from pinned readbacks."""
from contextlib import closing, contextmanager
from hashlib import sha256
import json
import re
import sqlite3


def require(valid, reason):
    if not valid:
        raise ValueError(reason)


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def pinned(observed, expected_sha256):
    require(isinstance(observed, dict) and digest(observed) == expected_sha256, "readback-digest")


CAPABILITIES = {
    "bootstrap": {"CREATE_GRANTS", "CREATE_SCHEMA"},
    "migration": {"ALTER_SCHEMA", "CREATE_COPY_JOB"},
    "application": {"SELECT", "INSERT", "UPDATE"},
    "readonly": {"SELECT"},
}


def verify_database_roles(observed, *, expected_sha256, database, expected_principals, master_secret):
    """Verify a reviewed role matrix without retrieving any credential."""
    pinned(observed, expected_sha256)
    require(set(observed) == {"database", "principals", "tls_mode"}
            and observed["database"] == database and observed["tls_mode"] == "verify-full",
            "database-target-or-tls")
    roles = observed["principals"]
    require(isinstance(roles, dict) and set(roles) == set(expected_principals) == set(CAPABILITIES),
            "database-role-inventory")
    identities = set()
    for kind, record in roles.items():
        require(isinstance(record, dict) and set(record) == {"principal", "grants", "auth", "secret_ref"},
                "database-role-shape")
        principal = record["principal"]
        require(isinstance(principal, str) and principal == expected_principals[kind]
                and principal not in identities and isinstance(record["grants"], list)
                and all(isinstance(grant, str) for grant in record["grants"])
                and len(record["grants"]) == len(CAPABILITIES[kind]) and set(record["grants"]) == CAPABILITIES[kind],
                "database-role-isolation")
        identities.add(principal)
        if kind == "bootstrap":
            require(isinstance(master_secret, str) and re.fullmatch(
                        r"arn:aws:secretsmanager:[a-z]{2}(?:-[a-z]+)+-[0-9]+:[0-9]{12}:secret:[a-zA-Z0-9/_+=.@-]+",
                        master_secret
                    ) and record["auth"] == "SERVICE_MANAGED_SECRET" and record["secret_ref"] == master_secret,
                    "database-bootstrap-credential")
        else:
            require(record["auth"] == "IAM" and record["secret_ref"] is None, "database-master-secret-forbidden")
    return {"status": "VERIFIED_OFFLINE", "database": database, "authorization": False}


def plan_copy_restore(observed, *, expected_sha256, scope, approved_bucket, source_namespace, restore_namespace, job):
    """Describe at most one next step, after independent integration/job readback."""
    pinned(observed, expected_sha256)
    require(set(observed) == {"bucket", "region", "bucket_owner", "namespace", "notification_writers",
                             "associated", "jobs"}, "copy-readback-shape")
    require(isinstance(approved_bucket, str) and 3 <= len(approved_bucket) <= 63
            and re.fullmatch(r"[a-z0-9][a-z0-9-]*[a-z0-9]", approved_bucket)
            and approved_bucket.startswith(scope["project"]+"-"+scope["environment"]+"-")
            and (observed["bucket"], observed["region"], observed["bucket_owner"], observed["namespace"])
                == (approved_bucket, scope["region"], scope["account_id"], restore_namespace),
            "copy-source-or-target")
    require(observed["notification_writers"] == ["S3_EVENT_INTEGRATION"]
            and type(observed["associated"]) is bool and isinstance(observed["jobs"], list)
            and all(isinstance(row, dict) and set(row) == {"name", "spec_sha256"} for row in observed["jobs"])
            and isinstance(job, dict) and set(job) == {"name", "spec_sha256"}
            and isinstance(job["name"], str) and re.fullmatch(r"[a-z][a-z0-9_]{0,62}", job["name"])
            and isinstance(job["spec_sha256"], str) and re.fullmatch(r"[a-f0-9]{64}", job["spec_sha256"]),
            "copy-ownership-or-shape")
    matching = [row for row in observed["jobs"] if row["name"] == job["name"]]
    require(len(matching) <= 1 and (not matching or matching == [job]), "copy-job-conflict")
    require(not matching or observed["associated"], "copy-inconsistent-readback")
    if not observed["associated"]:
        return "BLOCKED_EXPECTED_RETAINED_ASSOCIATION" if source_namespace == restore_namespace else "REASSOCIATE_ONLY"
    if matching:
        return "NO_OP"
    if source_namespace == restore_namespace:
        return "BLOCKED_EXPECTED_RETAINED_JOB"
    return "SQL_MIGRATION_CANDIDATE"


class BootstrapJournal:
    """Durable SQL-fixture runner. Live Redshift transactions require an authorized executor."""

    def __init__(self, path):
        self.path = path

    @contextmanager
    def transaction(self):
        with closing(sqlite3.connect(self.path, isolation_level=None, timeout=3)) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                yield db
                db.commit()
            except BaseException:
                db.rollback()
                raise

    def reserve_copy_change(self, observed, *, expected_sha256, scope, approved_bucket,
                            source_namespace, restore_namespace, job):
        """Write an offline intent once for a target, step, and reviewed job."""
        step = plan_copy_restore(observed, expected_sha256=expected_sha256, scope=scope,
                                 approved_bucket=approved_bucket, source_namespace=source_namespace,
                                 restore_namespace=restore_namespace, job=job)
        if step not in ("REASSOCIATE_ONLY", "SQL_MIGRATION_CANDIDATE"):
            return step
        target = digest({"scope":scope,"namespace":restore_namespace,"job":job["name"]})
        with self.transaction() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS copy_intents
                           (target TEXT NOT NULL, step TEXT NOT NULL, job_sha256 TEXT NOT NULL,
                            source_bucket TEXT NOT NULL, PRIMARY KEY (target,step))""")
            previous = db.execute("SELECT job_sha256,source_bucket FROM copy_intents WHERE target=? AND step=?",
                                  (target,step)).fetchone()
            if previous:
                require(previous == (job["spec_sha256"],approved_bucket),"copy-intent-conflict")
                return "COPY_INTENT_ALREADY_RECORDED"
            db.execute("INSERT INTO copy_intents VALUES (?,?,?,?)",
                       (target,step,job["spec_sha256"],approved_bucket))
        return step

    def apply_fixture(self, *, database, version, statements, sql_sha256, role, matrix, reviewed_matrix_sha256):
        """Atomically apply an independently pinned SQL fixture once."""
        require(role == "bootstrap" and matrix.get("database") == database
                and matrix.get("status") == "VERIFIED_OFFLINE"
                and digest(matrix) == reviewed_matrix_sha256, "bootstrap-role-or-target")
        require(type(version) is int and version > 0 and isinstance(statements, tuple)
                and bool(statements) and all(isinstance(statement, str) for statement in statements)
                and digest(statements) == sql_sha256, "bootstrap-manifest")
        with self.transaction() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS bootstrap_history (
                        database_name TEXT NOT NULL, version INTEGER NOT NULL, sha256 TEXT NOT NULL,
                        PRIMARY KEY (database_name, version))""")
            prior = db.execute("SELECT sha256 FROM bootstrap_history WHERE database_name=? AND version=?",
                               (database, version)).fetchone()
            if prior:
                require(prior[0] == sql_sha256, "bootstrap-version-conflict")
                return "NO_OP"
            latest = db.execute("SELECT max(version) FROM bootstrap_history WHERE database_name=?",
                                (database,)).fetchone()[0]
            require(version == (latest or 0) + 1, "bootstrap-version-order")
            for statement in statements:
                # Reject transaction-control, external SQLite attachments and ledger writes.
                require(re.fullmatch(r"CREATE TABLE fixture_[a-z0-9_]+ \([a-z0-9_]+ INTEGER\)", statement)
                        or re.fullmatch(r"INSERT INTO fixture_[a-z0-9_]+ VALUES \([0-9]+\)", statement),
                        "bootstrap-fixture-statement")
                db.execute(statement)
            db.execute("INSERT INTO bootstrap_history VALUES (?,?,?)", (database, version, sql_sha256))
        return "APPLIED_OFFLINE_FIXTURE"
