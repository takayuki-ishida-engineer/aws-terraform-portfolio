"""Client certificates of the two API sections: issue, observe, switch, retire. One function role per duty.

  issue    generates the key in memory, asks the CA of the section for a client certificate and imports both into ACM.
           The key exists only inside this call and in ACM. It is never written, logged or returned.
  observe  compares receipts, live certificates and the reference parameter every day, and records DUAL with an approval.
  switch   writes the reference parameter: the new certificate or, for a rollback, the old one.
  retire   deletes a certificate that no AWS resource uses and that is not referenced any more.

Every step after `issue` is an approved operation (infra/catalog/runbooks.json, CERT-...). Receipts are objects of the
locked evidence bucket (certificates/<section>/<number>.json), written once and never replaced.

A crash between an effect and its receipt shows up as a difference. The same operation with a new approval then finds the
finished effect and writes only the missing receipt; no effect is repeated.
"""
import base64
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
import re

import chain
import claim
import origin_state

RENEW_BEFORE = timedelta(days=60)  # leaf lifetime 90 days, so a new certificate every 30 days
WARN_BEFORE = timedelta(days=45)
RULES = {"authority_arn", "template_arn", "leaf_days", "common_name", "region", "parameter_name"}


def load(environment=os.environ):
    config = {name.lower(): environment[name] for name in ("PROJECT", "ENVIRONMENT", "EVIDENCE_BUCKET", "RECORD_TABLE")}
    config["sections"] = json.loads(environment["SECTIONS"])
    chain.need(set(config["sections"]) <= set(chain.SECTIONS) and all(set(row) == RULES for row in config["sections"].values()), "settings")
    if config["environment"] == "prod":
        config["origin_target"] = environment.get("ORIGIN_TARGET")
    return config


# --- receipts ---------------------------------------------------------------------------------------------------------
def read_chain(clients, config, section):
    rows, token = [], {}
    while True:
        page = clients["s3"].list_objects_v2(Bucket=config["evidence_bucket"], Prefix=f"certificates/{section}/", **token)
        rows += [(item["Key"], json.loads(clients["s3"].get_object(Bucket=config["evidence_bucket"], Key=item["Key"])["Body"].read())) for item in page.get("Contents", [])]
        if not page.get("IsTruncated"):
            break
        token = {"ContinuationToken": page["NextContinuationToken"]}
    rows = [row for _, row in sorted(rows, key=lambda pair: pair[0])]
    chain.verify(rows)
    return rows


def store(clients, config, key, document):
    clients["s3"].put_object(Bucket=config["evidence_bucket"], Key=key, IfNoneMatch="*", ContentType="application/json",
                             Body=json.dumps(document, sort_keys=True, separators=(",", ":")).encode())


def write(clients, config, row):
    store(clients, config, f"certificates/{row['section']}/{row['sequence']:08d}.json", row)
    return row


# --- live state -------------------------------------------------------------------------------------------------------
def describe(clients, region, arn):
    """Certificate detail, or None when ACM does not know the ARN any more."""
    try:
        return clients["acm:" + region].describe_certificate(CertificateArn=arn)["Certificate"]
    except Exception as error:
        if claim.code(error) != "ResourceNotFoundException":
            raise
        return None


def strangers(clients, config, section, rows):
    """Certificates that carry the tags of this section and stand in no receipt: left over from a crash, or foreign."""
    acm, known, found, token = clients["acm:" + config["sections"][section]["region"]], {}, [], {}
    for row in rows:
        known.update({row[name]["certificate_arn"]: row[name]["certificate_sha256"] for name in ("old", "new") if row[name]})
    wanted = {"project": config["project"], "env": config["environment"], "rotation": section}
    while True:
        page = acm.list_certificates(**token)
        for item in page.get("CertificateSummaryList", []):
            arn = item["CertificateArn"]
            if arn in known or not wanted.items() <= {tag["Key"]: tag.get("Value") for tag in acm.list_tags_for_certificate(CertificateArn=arn)["Tags"]}.items():
                continue
            body = re.search(r"-----BEGIN CERTIFICATE-----(.+?)-----END CERTIFICATE-----", acm.get_certificate(CertificateArn=arn)["Certificate"], re.S)[1]
            fingerprint = hashlib.sha256(base64.b64decode("".join(body.split()))).hexdigest()
            found.append({"certificate_arn": arn, "certificate_sha256": fingerprint, "twice": fingerprint in known.values()})
        if not page.get("NextToken"):
            return found
        token = {"NextToken": page["NextToken"]}


def observe(clients, config, section, moment):
    """Differences between receipts and live state. The answer is evidence, not a decision."""
    rules, rows = config["sections"][section], read_chain(clients, config, section)
    last, differences = rows[-1] if rows else None, []
    parameter = clients["ssm"].get_parameter(Name=rules["parameter_name"])["Parameter"]
    used = chain.reference(rows, rules["parameter_name"]) if any(row["state"] in ("ACTIVE", "ROLLED_BACK") for row in rows) else None
    if (parameter["Value"], parameter["Version"]) != ((used["certificate_arn"], used["parameter_version"]) if used else (chain.SENTINEL, 1)):
        differences.append("parameter")
    for name in ("old", "new"):
        if last and last[name]:
            detail, gone = describe(clients, rules["region"], last[name]["certificate_arn"]), (name, last["state"]) in {("old", "RETIRED"), ("new", "ABANDONED")}
            if gone != (detail is None) or (detail and detail["Status"] != "ISSUED"):
                differences.append(name + "_certificate")
    if strangers(clients, config, section, rows):
        differences.append("unknown_certificate")
    if used and chain.utc(used["not_after"]) - moment < WARN_BEFORE:
        differences.append("expires_soon")
    return {"section": section, "state": last and last["state"], "receipt_sha256": last and chain.digest(last), "reference": used, "parameter": parameter["Value"],
            "parameter_version": parameter["Version"], "differences": differences, "status": "BLOCKED" if differences else "MATCHES"}


# --- issue ------------------------------------------------------------------------------------------------------------
def issue(clients, config, crypto, section, moment, rotation, early=False):
    rules, rows = config["sections"][section], read_chain(clients, config, section)
    last = rows[-1] if rows else None
    old = chain.in_use(last)
    if not chain.ended(last) or (old and not early and chain.utc(old["not_after"]) - moment > RENEW_BEFORE):
        return None  # a rotation is open, or it is not time yet
    chain.need("unknown_certificate" not in observe(clients, config, section, moment)["differences"], "unknown_certificate")
    authority = {"CertificateAuthorityArn": rules["authority_arn"]}
    secret, request = crypto.new_request(rules["common_name"])
    issued = clients["acm-pca"].issue_certificate(Csr=request, SigningAlgorithm="SHA256WITHRSA", TemplateArn=rules["template_arn"],
                                                  Validity={"Type": "DAYS", "Value": rules["leaf_days"]}, IdempotencyToken=chain.digest(rotation)[:36], **authority)
    clients["acm-pca"].get_waiter("certificate_issued").wait(CertificateArn=issued["CertificateArn"], **authority)
    answer = clients["acm-pca"].get_certificate(CertificateArn=issued["CertificateArn"], **authority)
    facts = crypto.facts(answer["Certificate"], secret)
    chain.need(facts["common_name"] == rules["common_name"] and facts["client_auth_only"] and facts["key_matches"] and not facts["is_authority"]
               and answer["CertificateChain"].count("-----BEGIN CERTIFICATE-----") == 2
               and timedelta(0) < chain.utc(facts["not_after"]) - moment <= timedelta(days=rules["leaf_days"] + 1), "issued_certificate")
    tags = {"project": config["project"], "env": config["environment"], "service": "acm", "rotation": section}
    arn = clients["acm:" + rules["region"]].import_certificate(
        Certificate=answer["Certificate"].encode(), PrivateKey=secret, CertificateChain=answer["CertificateChain"].encode(),
        Tags=[{"Key": key, "Value": value} for key, value in tags.items()])["CertificateArn"]
    del secret
    new = {"certificate_arn": arn, **{name: facts[name] for name in ("certificate_sha256", "spki_sha256", "not_after")}}
    return write(clients, config, chain.successor(rows, "PREPARED", section=section, rotation_id=rotation, transition_id=rotation + "-issue", old=old, new=new, created_at=claim.iso(moment)))


# --- approved steps -----------------------------------------------------------------------------------------------------
def ready(clients, config, operation, moment, states, finished):
    """Chain and live state for one approved step. `finished` are the differences that this step itself leaves after a crash."""
    row = claim.claimed(clients, config, operation, moment)
    rows, seen = read_chain(clients, config, operation["target"]), observe(clients, config, operation["target"], moment)
    chain.need(rows and rows[-1]["state"] in states and chain.digest(rows[-1]) == operation["parameters"]["receipt_sha256"], "another_state_was_approved")
    chain.need(set(seen["differences"]) <= {"expires_soon"} | finished, "live_state_differs")
    approval = {"operation": operation["operation"], "requester": row["requester"], "approver": row["approver"], "request_sha256": row["request_sha256"]}
    return rows, seen, {"approval": approval, "fence": max(operation["fence"], rows[-1]["fence"]), "transition_id": operation["operation"], "created_at": claim.iso(moment)}


def expected(live, present, absent):
    """Live state that the independent check of the operation has to find."""
    return {"parameter": {"value": live["parameter"], "version": live["parameter_version"]}, "present": [row["certificate_arn"] for row in present if row],
            "absent": [row["certificate_arn"] for row in absent if row]}


def dual(clients, config, operation, moment):
    rows, seen, common = ready(clients, config, operation, moment, {"PREPARED"}, set())
    write(clients, config, chain.successor(rows, "DUAL", route_evidence_sha256=operation["parameters"]["evidence_sha256"], **common))
    return expected(seen, [rows[-1]["new"], rows[-1]["old"]], [])


def origin_target(approved, target):
    """This predicate cannot re-register a retired leaf or activate an origin."""
    chain.need(origin_state.admitted(approved, target["certificate_sha256"]), "origin_admission_unconfirmed")


def switch(clients, config, operation, moment):
    rollback = operation["parameters"]["step"] == "rollback"
    rows, seen, common = ready(clients, config, operation, moment, {"ACTIVE"} if rollback else {"DUAL"}, {"parameter"})
    last, name = rows[-1], config["sections"][operation["target"]]["parameter_name"]
    target = last["old"] if rollback else last["new"]
    chain.need(target is not None and chain.utc(target["not_after"]) > moment + timedelta(days=1), "target_certificate_expires")
    if operation["target"] == "origin-client":
        chain.need(config.get("environment") in ("dev", "stg", "prod"), "origin_admission_unconfirmed")
        if config["environment"] == "prod":
            try:
                state = origin_state.read(clients, config, target["certificate_sha256"])
            except Exception as error:
                raise chain.ChainError("origin_admission_unconfirmed") from error
            origin_target(state, target)
        elif "origin_control" in config:
            origin_target(config["origin_control"], target)
    if "parameter" in seen["differences"]:
        chain.need(seen["parameter"] == target["certificate_arn"], "live_state_differs")
        version = seen["parameter_version"]  # an earlier run already wrote it
    else:
        version = clients["ssm"].put_parameter(Name=name, Value=target["certificate_arn"], Type="String", Overwrite=True)["Version"]
    write(clients, config, chain.successor(rows, "ROLLED_BACK" if rollback else "ACTIVE", parameter={"name": name, "version": version}, **common))
    return expected({"parameter": target["certificate_arn"], "parameter_version": version}, [last["new"], last["old"]], [])


def unused(detail):
    """ACM must say that no resource uses the certificate. An answer without this list is no such statement."""
    return detail is not None and detail.get("InUseBy") == []


def retire(clients, config, operation, moment):
    section, given = operation["target"], operation["parameters"]
    region, abandon = config["sections"][section]["region"], given["step"] == "abandon"
    if given["step"] == "orphan":
        claim.claimed(clients, config, operation, moment)
        found = [row for row in strangers(clients, config, section, read_chain(clients, config, section)) if row["certificate_arn"].endswith("/" + given["certificate"])]
        chain.need(len(found) == 1 and unused(describe(clients, region, found[0]["certificate_arn"])), "not_an_unused_orphan")
        reference = clients["ssm"].get_parameter(Name=config["sections"][section]["parameter_name"])["Parameter"]["Value"]
        chain.need(reference != found[0]["certificate_arn"], "certificate_in_use")  # somebody wrote it without a receipt
        clients["acm:" + region].delete_certificate(CertificateArn=found[0]["certificate_arn"])
        store(clients, config, f"certificates/orphans/{operation['operation']}.json", {**found[0], "section": section, "deleted_at": claim.iso(moment)})
        return expected(observe(clients, config, section, moment), [], found)
    rows, seen, common = ready(clients, config, operation, moment, {"PREPARED", "DUAL", "ROLLED_BACK"} if abandon else {"ACTIVE"}, {"new_certificate" if abandon else "old_certificate"})
    target = rows[-1]["new"] if abandon else rows[-1]["old"]
    chain.need(target is not None and seen["parameter"] != target["certificate_arn"], "certificate_in_use")
    detail = describe(clients, region, target["certificate_arn"])
    if detail is not None:
        chain.need(unused(detail), "certificate_in_use")
        clients["acm:" + region].delete_certificate(CertificateArn=target["certificate_arn"])
    write(clients, config, chain.successor(rows, "ABANDONED" if abandon else "RETIRED", **common))
    return expected(seen, [], [target])


# --- handlers ---------------------------------------------------------------------------------------------------------
class Differences(Exception):
    """The daily comparison found something. The error raises the alarm of the function."""


def now():
    return datetime.now(timezone.utc)


def issue_all(clients, config, crypto, event, moment):
    """Weekly schedule, or an approved early renewal of one section."""
    if "operation" in event:
        operation = event["operation"]
        claim.claimed(clients, config, operation, moment)
        row = issue(clients, config, crypto, operation["target"], moment, operation["operation"], early=True)
        chain.need(row is not None, "rotation_in_progress")
        return expected(observe(clients, config, operation["target"], moment), [row["new"], row["old"]], [])
    states = {section: (issue(clients, config, crypto, section, moment, f"{section}-{moment:%Y%m%d}") or {}).get("state") for section in sorted(config["sections"])}
    print(json.dumps(states))
    return states


def observe_all(clients, config, event, moment):
    if "operation" in event:
        return dual(clients, config, event["operation"], moment)
    seen = [observe(clients, config, section, moment) for section in sorted(config["sections"])]
    found = {row["section"]: row["differences"] for row in seen if row["differences"]}
    print(json.dumps({"states": {row["section"]: row["state"] for row in seen}, "differences": found}))
    if found:
        raise Differences(json.dumps(found))
    return seen


def issue_handler(event, context):
    import x509  # noqa: PLC0415 - needs the pinned cryptography package of the artifact
    return issue_all(claim.CLIENTS, load(), x509, event, now())


def observe_handler(event, context):
    return observe_all(claim.CLIENTS, load(), event, now())


def switch_handler(event, context):
    return switch(claim.CLIENTS, load(), event["operation"], now())


def retire_handler(event, context):
    return retire(claim.CLIENTS, load(), event["operation"], now())
