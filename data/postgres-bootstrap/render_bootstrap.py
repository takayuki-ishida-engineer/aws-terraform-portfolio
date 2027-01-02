"""Render the first SQL of a PostgreSQL database: roles, rights and the check of both. Offline, text only.

Who runs it: one operator with the service-managed bootstrap secret and verify-full TLS, after an approved change. The
network route is not decided, so running it is on hold (docs/data-services.md, "Who changes what"). The secret never
leaves that session and no application ever reads it. The script can run again without a second effect. A later change of a role is a new version of this file, never a manual command.

  render_bootstrap.py --project <token> --database <name> --auth iam|vault

  migration    owns the schema and changes definitions
  application  reads and writes rows
  readonly     reads rows
With iam the three roles get rds_iam and no password. With vault a fourth role `vault_admin` may create short-lived members
of `application`; Vault rotates its password right after the first use (rotate-root).
"""
import argparse
import re

ROLES = ("migration", "application", "readonly")


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def matrix(auth):
    """Role, login, way to sign in and rights. The same table is the input of the readback."""
    need(auth in ("iam", "vault"), "auth")
    direct = "rds_iam" if auth == "iam" else "none, membership only"
    rows = {"migration": {"login": True, "sign_in": "rds_iam", "rights": ["schema owner"]},
            "application": {"login": auth == "iam", "sign_in": direct, "rights": ["delete", "insert", "select", "update"]},
            "readonly": {"login": auth == "iam", "sign_in": direct, "rights": ["select"]}}
    return rows | ({"vault_admin": {"login": True, "sign_in": "password, rotated by Vault", "rights": ["create role", "grant application", "grant readonly"]}} if auth == "vault" else {})


def render(project, database, auth):
    need(re.fullmatch(r"[a-z]([a-z0-9-]{0,8}[a-z0-9])?", project) and re.fullmatch(r"[a-z][a-z0-9_]{0,62}", database), "name")
    schema, roles = project.replace("-", "_"), matrix(auth)
    lines = ["\\set ON_ERROR_STOP on", "BEGIN;", f"REVOKE ALL ON DATABASE {database} FROM PUBLIC;", "REVOKE CREATE ON SCHEMA public FROM PUBLIC;"]
    for name, row in roles.items():
        attributes = ("LOGIN" if row["login"] else "NOLOGIN") + " NOSUPERUSER NOCREATEDB NOREPLICATION" + (" CREATEROLE" if name == "vault_admin" else " NOCREATEROLE")
        lines.append(f"DO $do$ BEGIN IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = '{name}') THEN CREATE ROLE {name} {attributes}; END IF; END $do$;")
        lines.append(f"GRANT CONNECT ON DATABASE {database} TO {name};")
        if row["sign_in"] == "rds_iam":
            lines.append(f"GRANT rds_iam TO {name};")
    # The bootstrap user needs the membership only to hand over the schema.
    lines += ["GRANT migration TO CURRENT_USER;", f"CREATE SCHEMA IF NOT EXISTS {schema} AUTHORIZATION migration;", f"GRANT USAGE ON SCHEMA {schema} TO application, readonly;",
              f"ALTER DEFAULT PRIVILEGES FOR ROLE migration IN SCHEMA {schema} GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO application;",
              f"ALTER DEFAULT PRIVILEGES FOR ROLE migration IN SCHEMA {schema} GRANT USAGE, SELECT ON SEQUENCES TO application;",
              f"ALTER DEFAULT PRIVILEGES FOR ROLE migration IN SCHEMA {schema} GRANT SELECT ON TABLES TO readonly;", "REVOKE migration FROM CURRENT_USER;"]
    if auth == "vault":
        lines.append("GRANT application, readonly TO vault_admin WITH ADMIN OPTION;")
    names = ", ".join(f"'{name}'" for name in roles)
    lines += ["CREATE EXTENSION IF NOT EXISTS pg_stat_statements;",
              f"SELECT rolname, rolcanlogin, rolsuper, rolcreaterole, pg_has_role(rolname, 'rds_iam', 'member') AS iam FROM pg_roles WHERE rolname IN ({names}) ORDER BY 1;", "COMMIT;"]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for option in ("project", "database", "auth"):
        parser.add_argument("--" + option, required=True)
    options = parser.parse_args()
    print(render(options.project, options.database, options.auth), end="")
