"""One common form for every security event: what was seen, by which evidence, about which subject.

Pure functions without any AWS call. Text of a finding is never copied, because it can hold customer data.

group     the log or sensor behind a detection. Two findings from the same group are one piece of evidence.
strength  weak, medium, high or confirmed (AWS itself reports the exposure of the key)
covers    groups that this signal already combines (attack sequence), so that they are not counted again
"""
import hashlib
import json
import re

WEAK, MEDIUM, HIGH, CONFIRMED = "weak", "medium", "high", "confirmed"
GUARDDUTY_GROUPS = {"IAMUser": "cloudtrail", "EC2": "network", "Kubernetes": "eks-audit", "Runtime": "runtime",
                    "S3": "s3-data", "RDS": "rds-login", "Lambda": "lambda-network"}
INSTANCE = re.compile(r"i-(?:[0-9a-f]{8}|[0-9a-f]{17})")
LONG_TERM_KEY = re.compile(r"AKIA[A-Z0-9]{12,28}")
SESSION = re.compile(r"(AROA[A-Z0-9]{12,28}):([\w+=,.@-]{2,64})")
UNKNOWN = {"kind": "unknown", "id": "unknown"}


class Refused(ValueError):
    """The event is not one of the known forms."""


def digest(value):
    text = value if isinstance(value, str) else json.dumps(value, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def subject_of(principal_id, access_key_id=None):
    """The narrowest identity that can be named: long-term key, instance session, role session."""
    if access_key_id and LONG_TERM_KEY.fullmatch(access_key_id):
        return {"kind": "access_key", "id": access_key_id}
    session = SESSION.fullmatch(principal_id or "")
    if session:
        kind = "instance_session" if INSTANCE.fullmatch(session[2]) else "role_session"
        return {"kind": kind, "id": principal_id}
    return UNKNOWN


def signal(source, group, category, strength, subject, *, uid, version, when, account, region, event_id, covers=()):
    return {"schema": "signal-v1", "id": digest([source, uid, subject["kind"], subject["id"]])[:32], "version": str(version or ""),
            "source": source, "group": group, "category": category, "strength": strength, "subject": subject,
            "time": when, "account": account, "region": region, "event_id": event_id, "covers": sorted(covers)}


def severity(score):
    return HIGH if score >= 7 else MEDIUM if score >= 4 else WEAK


def guardduty(event, detail):
    kind, resource = detail["type"], detail.get("resource", {})
    covers = ()
    if kind.startswith("AttackSequence:"):
        group, covers = "sequence", sorted(set(GUARDDUTY_GROUPS.values()))
    elif "MaliciousFile" in kind:
        group = "malware-scan"
    else:
        group = GUARDDUTY_GROUPS.get(re.split(r"[:/]", kind)[1], "guardduty-other")
        if "DNS" in kind:
            group = "dns"
    key = resource.get("accessKeyDetails") or {}
    subject = subject_of(key.get("principalId"), key.get("accessKeyId"))
    instance = (resource.get("instanceDetails") or {}).get("instanceId", "")
    if subject == UNKNOWN and INSTANCE.fullmatch(instance):
        subject = {"kind": "instance", "id": instance}
    pod = ((resource.get("kubernetesDetails") or {}).get("kubernetesWorkloadDetails") or {})
    if subject == UNKNOWN and pod.get("name"):
        cluster = (resource.get("eksClusterDetails") or {}).get("name", "unknown")
        subject = {"kind": "pod", "id": "/".join((cluster, pod.get("namespace", "unknown"), pod["name"]))}
    function = (resource.get("lambdaDetails") or {}).get("functionName")
    if subject == UNKNOWN and function:
        subject = {"kind": "function", "id": function}
    sample = (detail.get("service", {}).get("additionalInfo") or {}).get("sample") is True
    category = "sample" if sample else "credential-theft" if "CredentialExfiltration" in kind else kind.split(":")[0].lower()
    rows = [signal("guardduty", group, category, severity(float(detail["severity"])), subject, uid=detail["id"], covers=covers,
                   version=detail.get("updatedAt"), when=detail.get("updatedAt") or event["time"], account=detail["accountId"],
                   region=detail["region"], event_id=event["id"])]
    rows[0]["role"] = key.get("userName") if subject["kind"].endswith("_session") else None
    return rows


def posture(event, detail):
    """Security Hub CSPM (ASFF). One event holds one finding."""
    row = detail["findings"][0]
    name = "exposure" if any("Exposure" in t for t in row.get("Types", [])) else "configuration"
    strength = MEDIUM if row["Severity"]["Label"] in ("HIGH", "CRITICAL") else WEAK
    return [signal("securityhub-cspm", "posture", name, strength, UNKNOWN, uid=row["Id"], version=row.get("UpdatedAt"),
                   when=row.get("UpdatedAt") or event["time"], account=row["AwsAccountId"], region=row.get("Region", event["region"]),
                   event_id=event["id"])]


def unified(event, detail):
    """Unified Security Hub (OCSF). An exposure finding describes a weakness, never an ongoing attack."""
    row = detail["findings"][0]
    info, cloud = row["finding_info"], row.get("cloud", {})
    strength = MEDIUM if str(row.get("severity")) in ("High", "Critical") else WEAK
    return [signal("securityhub", "posture", "exposure", strength, UNKNOWN, uid=info["uid"], version=info.get("modified_time"),
                   when=event["time"], account=cloud.get("account", {}).get("uid", event["account"]),
                   region=cloud.get("region", event["region"]), event_id=event["id"])]


def vulnerability(event, detail):
    return [signal("inspector", "vulnerability", "vulnerability", WEAK, UNKNOWN, uid=detail["findingArn"], version=detail.get("updatedAt"),
                   when=event["time"], account=detail["awsAccountId"], region=event["region"], event_id=event["id"])]


def analyzer(event, detail):
    public = detail.get("isPublic") is True
    return [signal("access-analyzer", "resource-policy", "external-access", MEDIUM if public else WEAK, UNKNOWN, uid=detail["id"],
                   version=detail.get("updatedAt"), when=event["time"], account=detail["accountId"], region=detail["region"], event_id=event["id"])]


def macie(event, detail):
    return [signal("macie", "data-classification", "sensitive-data", MEDIUM, UNKNOWN, uid=detail["id"], version=detail.get("updatedAt"),
                   when=event["time"], account=detail["accountId"], region=detail["region"], event_id=event["id"])]


def config(event, detail):
    uid = ":".join((detail["configRuleName"], detail["resourceType"], detail["resourceId"]))
    recorded = detail["newEvaluationResult"].get("resultRecordedTime")
    return [signal("config", "posture", "configuration", WEAK, UNKNOWN, uid=uid, version=recorded, when=event["time"],
                   account=detail["awsAccountId"], region=detail["awsRegion"], event_id=event["id"])]


SENSITIVE = {"audit-tampering": HIGH, "root-use": HIGH, "identity-change": MEDIUM, "exposure-change": MEDIUM, "secret-read": MEDIUM}
STOPS = {"StopLogging", "DeleteTrail", "UpdateTrail", "PutEventSelectors", "DeleteDetector", "UpdateDetector", "StopConfigurationRecorder",
         "DeleteFlowLogs", "DeleteLogGroup", "DeleteLoggingConfiguration", "DisableSecurityHub", "DisableSecurityHubV2", "DisableRule",
         "DisassociateFirewallRuleGroup", "DisassociateResolverQueryLogConfig", "ScheduleKeyDeletion", "DisableKey", "UpdateLoggingConfiguration"}


def framework_name(names, own_names, detail):
    """True when a documented tool name stands at the start of a created name, a session name or inside the user agent."""
    words = "|".join(re.escape(word) for word in names)
    own = {name.lower() for name in own_names}
    parameters = detail.get("requestParameters") or {}
    session = (SESSION.fullmatch(detail.get("userIdentity", {}).get("principalId") or "") or [None, None, ""])[2]
    values = [str(value) for value in parameters.values() if isinstance(value, str)] + [session]
    starts = re.compile(r"/?(?:" + words + ")", re.I)
    if any(starts.match(value) and value.lstrip("/").lower() not in own for value in values):
        return True
    agent = detail.get("userAgent") or ""
    return re.search(r"(?:^|[ /(])(?:" + words + ")", agent, re.I) is not None and agent.lower() not in own


def api_call(event, detail, names=(), own_names=()):
    identity = detail.get("userIdentity", {})
    name = detail["eventName"]
    if identity.get("type") == "Root":
        category, subject = "root-use", {"kind": "root", "id": identity.get("accountId", event["account"])}
    else:
        category = ("audit-tampering" if name in STOPS else "secret-read" if name in ("GetSecretValue", "BatchGetSecretValue") else
                    "identity-change" if detail.get("eventSource") == "iam.amazonaws.com" else "exposure-change")
        subject = subject_of(identity.get("principalId"), identity.get("accessKeyId"))
    facts = {"uid": detail["eventID"], "version": None, "when": detail.get("eventTime", event["time"]), "account": event["account"],
             "region": detail.get("awsRegion", event["region"]), "event_id": event["id"]}
    strength = WEAK if detail.get("errorCode") else SENSITIVE[category]
    rows = [signal("cloudtrail", "cloudtrail", category, strength, subject, **facts)]
    if names and framework_name(names, own_names, detail):
        rows.append(signal("cloudtrail-name", "cloudtrail", "framework-name", MEDIUM, subject, **facts))
    issuer = identity.get("sessionContext", {}).get("sessionIssuer") or {}
    rows[0].update(action=name, principal=issuer.get("arn") or identity.get("arn", ""),
                   role=issuer.get("userName") if subject["kind"].endswith("_session") else None)
    return rows


def health(event, detail):
    exposed = detail.get("eventTypeCode") == "AWS_RISK_CREDENTIALS_EXPOSED"
    keys = [e["entityValue"] for e in detail.get("affectedEntities", []) if LONG_TERM_KEY.fullmatch(e.get("entityValue", ""))]
    subjects = [{"kind": "access_key", "id": key} for key in keys] if exposed else []
    return [signal("health", "aws-report", "credentials-exposed" if exposed else "abuse-report", CONFIRMED if subject is not UNKNOWN else HIGH,
                   subject, uid=detail["eventArn"], version=detail.get("lastUpdatedTime"), when=event["time"], account=event["account"],
                   region=event["region"], event_id=event["id"]) for subject in subjects or [UNKNOWN]]


def insight(event, detail):
    row = detail["insightDetails"]
    return [signal("cloudtrail-insight", "cloudtrail", "call-rate", MEDIUM, UNKNOWN, uid=detail["sharedEventID"], version=row["state"],
                   when=event["time"], account=event["account"], region=event["region"], event_id=event["id"])]


ALARM_LOGS = {"framework-name": "cloudtrail", "denied-calls": "cloudtrail", "dns-blocked": "dns", "dns-suspicious": "dns",
              "firewall-alert": "network", "web-api": "waf", "web-login": "waf", "web-viewer": "waf"}


def alarm(event, detail):
    """A metric filter reads a log that other detections read too, so it counts as evidence of that log."""
    name = detail["alarmName"].split("-alarm-sec-")[-1]
    category = "framework-name" if name == "framework-name" else "log-" + name
    return [signal("alarm", ALARM_LOGS.get(name, "log-alarm"), category, MEDIUM, UNKNOWN, uid=detail["alarmName"], version=detail["state"].get("timestamp"),
                   when=event["time"], account=event["account"], region=event["region"], event_id=event["id"])]


FORMS = {("aws.guardduty", "GuardDuty Finding"): guardduty, ("aws.securityhub", "Security Hub Findings - Imported"): posture,
         ("aws.securityhub", "Findings Imported V2"): unified, ("aws.inspector2", "Inspector2 Finding"): vulnerability,
         ("aws.access-analyzer", "Access Analyzer Finding"): analyzer, ("aws.macie", "Macie Finding"): macie,
         ("aws.config", "Config Rules Compliance Change"): config, ("aws.health", "AWS Health Event"): health,
         ("aws.health", "AWS Health Abuse Event"): health, ("aws.cloudtrail", "AWS Insight via CloudTrail"): insight,
         ("aws.cloudwatch", "CloudWatch Alarm State Change"): alarm}


def normalize(event, *, names=(), own_names=()):
    """Signals of one EventBridge event. A form that is not known is refused and reaches a person through the dead letter queue."""
    try:
        source, kind, detail = event["source"], event["detail-type"], event["detail"]
        if kind in ("AWS API Call via CloudTrail", "AWS Console Sign In via CloudTrail") and source.startswith("aws."):
            rows = api_call(event, detail, names, own_names)
        elif (source, kind) in FORMS:
            rows = FORMS[source, kind](event, detail)
        else:
            raise Refused("unknown_form")
    except (KeyError, TypeError, IndexError, AttributeError) as error:
        raise Refused("incomplete_event") from error
    except Refused:
        raise
    except ValueError as error:
        raise Refused("invalid_value") from error
    return rows
