"""Independent check after an approved operation. This role reads live facts and writes one evidence object. It changes nothing.

VERIFIED needs the expected state in the service itself, not the success message of the automation. The raw facts go to the
locked evidence bucket; the workflow gets only the pointer (bucket, key, version, digest).
"""
import base64
from datetime import datetime, timezone
import hashlib
import json
import os

import claim
import origin_state


def redrive(clients, config, operation):
    """A run that stopped early waits for a person, also when every message so far was acknowledged."""
    run, _ = claim.read(clients, config["lock_table"], f"REDRIVE#{operation['operation']}#{operation['attempt']}")
    states = sorted((run or {"messages": {}})["messages"].values())
    facts = {"messages": len(states), "states": sorted(set(states)), "stopped": (run or {}).get("stopped")}
    return facts, facts["stopped"] == "END" and facts["states"] in ([], ["SENT"])


def database(clients, config, operation):
    rows = clients["rds"].describe_db_clusters(DBClusterIdentifier=operation["parameters"]["NewIdentifier"])["DBClusters"]
    facts = {name: rows[0].get(name) for name in ("Status", "StorageEncrypted", "DeletionProtection", "DBSubnetGroup")}
    open_to_all = [m["DBInstanceIdentifier"] for m in clients["rds"].describe_db_instances(
        Filters=[{"Name": "db-cluster-id", "Values": [operation["parameters"]["NewIdentifier"]]}])["DBInstances"] if m["PubliclyAccessible"]]
    return {**facts, "public": open_to_all}, facts["Status"] == "available" and facts["StorageEncrypted"] is True and not open_to_all


def snapshot(clients, config, operation):
    # the name of a cluster snapshot has at most 63 characters (module ssm_automation_runbooks)
    name = f"{operation['target']}-pc-{operation['execution']}"
    row = clients["rds"].describe_db_cluster_snapshots(DBClusterSnapshotIdentifier=name)["DBClusterSnapshots"][0]
    return {"Status": row["Status"], "StorageEncrypted": row["StorageEncrypted"]}, row["Status"] == "available" and row["StorageEncrypted"] is True


def alias(clients, config, operation):
    row = clients["lambda"].get_alias(FunctionName=operation["target"], Name="live")
    return {"FunctionVersion": row["FunctionVersion"]}, row["FunctionVersion"] == operation["parameters"]["Version"]


def fleet(clients, config, operation):
    group = clients["autoscaling"].describe_auto_scaling_groups(AutoScalingGroupNames=[operation["target"]])["AutoScalingGroups"][0]
    wanted = (group.get("LaunchTemplate") or group["MixedInstancesPolicy"]["LaunchTemplate"]["LaunchTemplateSpecification"])["Version"]
    versions = sorted({row.get("LaunchTemplate", {}).get("Version", "none") for row in group["Instances"]})
    healthy = all(row["HealthStatus"] == "Healthy" and row["LifecycleState"] == "InService" for row in group["Instances"])
    return {"wanted": wanted, "versions": versions, "healthy": healthy, "instances": len(group["Instances"])}, healthy and versions == [wanted] and wanted.isdigit()


def rule_gone(clients, config, operation):
    try:
        found = clients["ec2"].describe_security_group_rules(SecurityGroupRuleIds=[operation["parameters"]["RuleId"]])["SecurityGroupRules"]
    except Exception as error:
        if claim.code(error) != "InvalidSecurityGroupRuleId.NotFound":
            raise
        found = []
    return {"rules": len(found)}, not found


def replayed(clients, config, operation):
    row = clients["events"].describe_replay(ReplayName=operation["target"])
    return {"State": row["State"]}, row["State"] == "COMPLETED"


def certificate(clients, config, operation):
    """The function names the state that it left behind; this role reads the same facts from the services."""
    if operation["target"] == "origin-client" and operation.get("runbook") == "CERT-SWITCH":
        if config.get("require_origin_admission") is not True:
            return {"origin": "independent_readback_required"}, False
        try:
            facts, matches = certificate_facts(clients, config, operation)
            arn = facts["parameter"]
            if (not matches or type(facts["version"]) is not int or facts["version"] < 1
                    or type(operation["outputs"]["parameter"]["version"]) is not int
                    or facts["certificates"].get(arn) != "ISSUED" or not arn.startswith("arn:aws:acm:us-east-1:")):
                return facts, False
            pem = clients["acm:us-east-1"].get_certificate(CertificateArn=arn)["Certificate"]
            lines = pem.strip().splitlines()
            if len(lines) < 3 or lines[0] != "-----BEGIN CERTIFICATE-----" or lines[-1] != "-----END CERTIFICATE-----":
                return facts, False
            der = base64.b64decode("".join(lines[1:-1]), validate=True)
            if not der:
                return facts, False
            digest = hashlib.sha256(der).hexdigest()
            state = origin_state.read(clients, config, digest)
            facts["origin"] = {"certificate_sha256": digest, "generation": state["generation"], "applied": state["applied"]}
            return facts, origin_state.admitted(state, digest)
        except Exception:
            return {"origin": "independent_readback_required"}, False
    return certificate_facts(clients, config, operation)


def certificate_facts(clients, config, operation):
    wanted = operation["outputs"]
    row = clients["ssm"].get_parameter(Name=config["certificate_parameters"][operation["target"]])["Parameter"]
    states = {}
    for arn in [*wanted["present"], *wanted["absent"]]:
        try:
            states[arn] = clients["acm:" + arn.split(":")[3]].describe_certificate(CertificateArn=arn)["Certificate"]["Status"]
        except Exception as error:
            if claim.code(error) != "ResourceNotFoundException":
                raise
            states[arn] = "ABSENT"
    fits = {arn: "ISSUED" for arn in wanted["present"]} | {arn: "ABSENT" for arn in wanted["absent"]}
    return {"parameter": row["Value"], "version": row["Version"], "certificates": states}, states == fits and {"value": row["Value"], "version": row["Version"]} == wanted["parameter"]


CHECKS = {"CERT-DUAL": certificate, "CERT-ISSUE": certificate, "CERT-RETIRE": certificate, "CERT-SWITCH": certificate, "RB-07": redrive, "RB-13": database, "RB-14": alias, "RB-16": fleet, "DB-SNAPSHOT": snapshot, "EXPOSURE-CLOSURE": rule_gone, "EVENT-REPLAY": replayed}


def verify(clients, config, message, moment):
    operation = {**message["operation"], "execution": message.get("execution"), "outputs": message.get("outputs")}
    facts, passed = CHECKS[operation["runbook"]](clients, config, operation)
    result = "VERIFIED" if passed else "RECONCILE"
    body = json.dumps({"schema": "operation-evidence-v1", "operation": operation, "checked_at": moment.isoformat(), "facts": facts, "result": result},
                      sort_keys=True, separators=(",", ":"), default=str).encode()
    key = f"operations/{operation['incident']}/{operation['operation']}/{operation['attempt']}.json"
    version = clients["s3"].put_object(Bucket=config["evidence_bucket"], Key=key, IfNoneMatch="*", ContentType="application/json", Body=body)["VersionId"]
    return {"result": result, "reason": "postcondition", "evidence": {"bucket": config["evidence_bucket"], "key": key, "version": version, "sha256": hashlib.sha256(body).hexdigest()}}


def handler(event, context):
    config = {"lock_table": os.environ["LOCK_TABLE"], "evidence_bucket": os.environ["EVIDENCE_BUCKET"], "certificate_parameters": json.loads(os.environ["CERTIFICATE_PARAMETERS"])}
    config["require_origin_admission"] = True
    config.update(project=os.environ.get("PROJECT"), origin_target=os.environ.get("ORIGIN_TARGET"))
    return verify(claim.CLIENTS, config, event, datetime.now(timezone.utc))
