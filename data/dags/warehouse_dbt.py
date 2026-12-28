"""A3 DAG constructor for the DAT-01 / E072 dbt execution route.

The deployment assembly must supply an independently verified dbt-execution-ref,
the approved ECR repository and the scoped Kubernetes connection. No DAG is
registered without that binding, and Airflow parameters cannot override it.
"""

from datetime import datetime, timedelta, timezone
import json
import os
import re


def _dns_subdomain(value):
    return (
        len(value) <= 253
        and all(
            re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
            for label in value.split(".")
        )
    )


def build_warehouse_dbt_dag(
    execution_ref, *, image_repository, kubernetes_conn_id, account_id, region, timeout_seconds,
    runtime_blocked=False, dbt_vars=None,
):
    """Build the paused DAG after the deployment owner has approved the bindings."""
    fields = {"namespace", "service_account", "image_digest", "role_arn"}
    if (
        not isinstance(execution_ref, dict)
        or execution_ref.keys() != fields
        or not all(isinstance(value, str) for value in execution_ref.values())
    ):
        raise ValueError("dbt-execution-ref must contain the exact bound fields")
    if not re.fullmatch(r"[0-9]{12}", account_id) or not re.fullmatch(r"[a-z]{2}(?:-[a-z0-9]+)+-[0-9]+", region):
        raise ValueError("invalid deployment account or region")
    if not _dns_subdomain(execution_ref["service_account"]) or (
        "." in execution_ref["namespace"] or not _dns_subdomain(execution_ref["namespace"])
    ):
        raise ValueError("invalid Kubernetes namespace or ServiceAccount")
    if not re.fullmatch(rf"arn:aws:iam::{account_id}:role/[A-Za-z0-9+=,.@_/-]+", execution_ref["role_arn"]):
        raise ValueError("dbt role must belong to the deployment account")
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", execution_ref["image_digest"]):
        raise ValueError("dbt image must be pinned by SHA-256")
    prefix = f"{account_id}.dkr.ecr.{region}.amazonaws.com/"
    if not image_repository.startswith(prefix) or not re.fullmatch(
        r"[a-z0-9]+(?:[._/-][a-z0-9]+)*", image_repository.removeprefix(prefix)
    ):
        raise ValueError("dbt image repository must be in the bound account and Region without a tag")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", kubernetes_conn_id) or type(timeout_seconds) is not int or timeout_seconds <= 0:
        raise ValueError("the scoped Kubernetes connection and positive execution timeout are required")

    from airflow.sdk import DAG
    from airflow.providers.cncf.kubernetes.operators.pod import KubernetesPodOperator

    operator = KubernetesPodOperator
    if runtime_blocked:
        class BlockedWarehousePod(KubernetesPodOperator):
            def execute(self, context):
                raise RuntimeError("E072 Stage 4 activation is blocked")

            def execute_complete(self, context, event=None):
                raise RuntimeError("E072 Stage 4 activation is blocked")

            def resume_execution(self, *args, **kwargs):
                raise RuntimeError("E072 Stage 4 activation is blocked")

            def on_kill(self):
                # No pod was authorized, and cancellation must not access Kubernetes.
                return None

        operator = BlockedWarehousePod

    # E072 binds the dedicated ServiceAccount and its IRSA role. The DAG uses
    # that account without creating RBAC, fetching AWS credentials or using
    # the dbt Python dependency set in the MWAA scheduler.
    with DAG(
        dag_id="a3_warehouse_dbt",
        schedule=None,
        start_date=datetime(2026, 1, 1, tzinfo=timezone.utc),
        catchup=False,
        is_paused_upon_creation=True,
        max_active_runs=1,
    ) as dag:
        operator(
            task_id="dbt_build",
            name="a3-warehouse-dbt",
            namespace=execution_ref["namespace"],
            service_account_name=execution_ref["service_account"],
            image=f'{image_repository}@{execution_ref["image_digest"]}',
            cmds=["dbt"],
            arguments=["build"] if dbt_vars is None else [
                "build", "--vars", json.dumps(dbt_vars, sort_keys=True, separators=(",", ":")),
            ],
            kubernetes_conn_id=kubernetes_conn_id,
            in_cluster=False,
            execution_timeout=timedelta(seconds=timeout_seconds),
            retries=0,
            on_finish_action="delete_pod",
            # The namespace accepts only restricted Pods, and its NetworkPolicy selects this label.
            labels={"app.kubernetes.io/name": "dbt"},
            automount_service_account_token=False,
            security_context={"runAsNonRoot": True, "runAsUser": 65532, "runAsGroup": 65532, "fsGroup": 65532, "seccompProfile": {"type": "RuntimeDefault"}},
            container_security_context={"allowPrivilegeEscalation": False, "readOnlyRootFilesystem": True, "capabilities": {"drop": ["ALL"]}},
            env_vars={"DBT_TARGET_PATH": "/tmp/target", "DBT_LOG_PATH": "/tmp/logs", "DBT_SEND_ANONYMOUS_USAGE_STATS": "false"},
            volumes=[{"name": "scratch", "emptyDir": {"sizeLimit": "1Gi"}}],
            volume_mounts=[{"name": "scratch", "mountPath": "/tmp"}],
            do_xcom_push=False,
            get_logs=True,
        )
    return dag


def _register_startup_candidate(environment, now):
    # Airflow imports this file as its discovery entry. With no independently
    # provisioned startup inputs, no DAG is present.
    from warehouse_dbt_discovery import discover_startup

    state = discover_startup(environment, now)
    if state is None:
        return None
    return build_warehouse_dbt_dag(
        state["edges"]["E072"]["payload"],
        image_repository=state["deployment"]["image_repository"],
        kubernetes_conn_id=state["deployment"]["kubernetes_connection_ref"],
        account_id=state["scope"]["account_id"],
        region=state["scope"]["region"],
        timeout_seconds=300,
        runtime_blocked=True,
        dbt_vars=state["deployment"]["dbt_vars"] if state["scope"]["environment"] == "prod" else None,
    )


if os.environ.get("V17_WAREHOUSE_PIN_SHA256"):
    dag = _register_startup_candidate(os.environ, datetime.now(timezone.utc))
