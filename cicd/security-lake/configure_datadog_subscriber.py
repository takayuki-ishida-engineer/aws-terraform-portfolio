"""Offline Security Lake preview and blocked, separate Datadog creation stages."""

import argparse
import json
import logging
import os
from pathlib import Path
import re
import sys

ACTIVATION_ALLOWED = False
EXAMPLE = Path(__file__).with_name("datadog-subscriber-config.example.json")
LIMIT = 64 * 1024
STAGES = ("create-subscriber", "create-notification")
HOSTS = {
    "US1": "api.datadoghq.com",
    "US3": "api.us3.datadoghq.com",
    "US5": "api.us5.datadoghq.com",
    "EU": "api.datadoghq.eu",
    "AP1": "api.ap1.datadoghq.com",
    "AP2": "api.ap2.datadoghq.com",
    "UK1": "api.uk1.datadoghq.com",
}
SOURCES = {"CLOUD_TRAIL_MGMT", "VPC_FLOW", "ROUTE53", "SH_FINDINGS"}
UUID = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
ACCOUNT = r"[0-9]{12}"
FIXTURE_ACCOUNT = "000000000000"
EXTERNAL = ("site", "bucket_arn", "subscriber_principal", "external_id",
            "notification_role_arn", "api_key_secret_arn")


class Refused(Exception):
    pass


class UnknownResult(Exception):
    pass


def require(condition):
    if not condition:
        raise Refused()


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result)
        result[key] = value
    return result


def invalid_number(_):
    raise Refused()


def decode(raw):
    require(len(raw) <= LIMIT)
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                           parse_constant=invalid_number)
    except (ValueError, RecursionError):
        raise Refused() from None
    require(type(value) is dict)
    return value


def matches(pattern, value):
    return type(value) is str and re.fullmatch(pattern, value) is not None


def role_in_account(value, account):
    return matches(rf"arn:aws:iam::{account}:role/(?:[A-Za-z0-9+=,.@_-]+/)*[A-Za-z0-9+=,.@_-]{{1,64}}", value)


def lake_bucket(value):
    if not matches(r"arn:aws:s3:::aws-security-data-lake-[a-z0-9.-]*[a-z0-9]", value):
        return False
    return (len(value.split(":")[-1]) <= 63 and ".." not in value
            and not value.endswith((".mrap", "--x-s3", "--table-s3", "-s3alias", "--ol-s3")))


def validate(cfg):
    require(type(cfg) is dict and set(cfg) == {"schema", "scope", "source_names", "owned_subscriber_id", *EXTERNAL})
    require(cfg["schema"] == "security-lake-datadog-subscriber/v1")
    scope = cfg["scope"]
    require(type(scope) is dict and set(scope) == {"project", "environment", "partition", "account_id", "region"})
    project, account, region = scope["project"], scope["account_id"], scope["region"]
    require(matches(r"[a-z]([a-z0-9-]{0,8}[a-z0-9])?", project))
    require(not any(word in project for word in ("aws", "amazon", "cognito")))
    require(scope["environment"] in ("dev", "stg", "prod") and scope["partition"] == "aws")
    require(matches(ACCOUNT, account) and region == "ca-central-1")
    names = cfg["source_names"]
    require(type(names) is list and names and all(type(n) is str and n in SOURCES for n in names))
    require(len(names) == len(set(names)))
    require("CLOUD_TRAIL_MGMT" in names)
    validators = {
        "site": lambda s: type(s) is str and s in HOSTS,
        "bucket_arn": lake_bucket,
        "subscriber_principal": lambda s: matches(ACCOUNT, s) and s != FIXTURE_ACCOUNT,
        "external_id": lambda s: matches(r"[A-Za-z0-9_+=,.@:/-]{2,1224}", s),
        "notification_role_arn": lambda s: role_in_account(s, account),
        "api_key_secret_arn": lambda s: matches(
            rf"arn:aws:secretsmanager:{region}:{account}:secret:[A-Za-z0-9/_+=.@-]{{1,512}}-[A-Za-z0-9]{{6}}", s),
        "owned_subscriber_id": lambda s: matches(UUID, s),
    }
    for key, check in validators.items():
        require(cfg[key] is None or check(cfg[key]))
    missing = [key for key in EXTERNAL if cfg[key] is None]
    require(not any(isinstance(v, str) and "://" in v for v in cfg.values()))
    if not missing:
        require(account != FIXTURE_ACCOUNT)
    return missing


def preview(cfg):
    missing = validate(cfg)
    return {"status": "EXTERNAL_INPUT_REQUIRED" if missing else "OFFLINE_PREVIEW",
            "missing": missing, "stages": list(STAGES), "site": cfg["site"],
            "source_names": sorted(cfg["source_names"])}


def subscriber_request(cfg):
    require(not validate(cfg))
    scope = cfg["scope"]
    project, environment = scope["project"], scope["environment"]
    return {
        "accessTypes": ["S3"],
        "sources": [{"awsLogSource": {"sourceName": n, "sourceVersion": "2.0"}}
                    for n in sorted(cfg["source_names"])],
        "subscriberIdentity": {"principal": cfg["subscriber_principal"], "externalId": cfg["external_id"]},
        "subscriberName": f"{project}-{environment}-datadog",
        "subscriberDescription": "Dedicated Datadog Cloud SIEM subscriber",
        "tags": [{"key": "project", "value": project}, {"key": "env", "value": environment},
                 {"key": "managed", "value": "external-security-lake-writer"}],
    }


def source_pairs(records):
    require(type(records) is list and records)
    result = set()
    for record in records:
        require(type(record) is dict and set(record) == {"awsLogSource"})
        source = record["awsLogSource"]
        require(type(source) is dict and set(source) == {"sourceName", "sourceVersion"})
        name, version = source["sourceName"], source["sourceVersion"]
        require(matches(r"[A-Z0-9_]+", name) and matches(r"[0-9]+[.][0-9]+", version))
        require((name, version) not in result)
        result.add((name, version))
    return result


def check_identity(item, scope):
    require(type(item) is dict)
    uid = item.get("subscriberId")
    require(matches(UUID, uid) and matches(r"[A-Za-z0-9_-]{1,64}", item.get("subscriberName")))
    require(item.get("subscriberArn") ==
            f"arn:aws:securitylake:{scope['region']}:{scope['account_id']}:subscriber/{uid}")
    return uid


def compare_subscriber(item, cfg):
    expected = subscriber_request(cfg)
    uid = check_identity(item, cfg["scope"])
    require(cfg["owned_subscriber_id"] in (None, uid))
    for key in ("subscriberName", "subscriberIdentity", "accessTypes"):
        require(item.get(key) == expected[key])
    require(source_pairs(item.get("sources")) == source_pairs(expected["sources"]))
    require(item.get("s3BucketArn") == cfg["bucket_arn"])
    require(role_in_account(item.get("roleArn"), cfg["scope"]["account_id"]))
    return uid


def accepted(response):
    require(type(response) is dict and type(response.get("ResponseMetadata")) is dict)
    require(response["ResponseMetadata"].get("HTTPStatusCode") == 200)
    return response


def gate():
    if not ACTIVATION_ALLOWED:
        raise Refused()


def _operator(host):
    module = sys.modules.get("handoff")
    path = Path(__file__).resolve().parents[2] / "scripts/local-workflow/handoff.py"
    require(module is not None and path.resolve(strict=True) == path and Path(module.__file__) == path
            and type(host) is module.TrustedVendorOperationHost)
    return host


class _Stage:
    def __init__(self, host, stage, cfg):
        gate()
        self.host = _operator(host)
        self.stage = stage
        self.cfg = json.dumps(cfg, sort_keys=True)
        self.bound = None
        self.require_exclusive_operation(stage,cfg)
        self.origin = f"https://securitylake.{cfg['scope']['region']}.amazonaws.com"
        self.scope = dict(cfg["scope"])
        self.authority = self.host.credentials(self, "dd", self.origin, self.scope)

    def before_read(self):
        self.host.before_read(self, self.origin, self.scope)

    def require_exclusive_operation(self, stage, cfg):
        require(self.stage == stage and self.cfg == json.dumps(cfg, sort_keys=True)
                and self.host.purpose == dict(zip(STAGES,("dd.lake.subscriber.create","dd.lake.notification.create")))[stage])
        self.host._fresh()

    def require_bound_clients(self, lake, secrets):
        require(self.bound is not None and self.bound[0] is lake and self.bound[1] is secrets)
        self.host._fresh()
        caller = accepted(self.sts.get_caller_identity())
        require((caller["Account"],caller["Arn"],caller["UserId"]) == self.identity)
        self.authority.require_approved_subject(caller["Arn"],caller["UserId"])

    def dispatch(self, operation, parameters):
        self.require_bound_clients(*self.bound)
        self.host.before_send(self,self.bound[0].meta.endpoint_url,"POST",operation,parameters)


def trusted_context(stage, cfg, *, host=None):
    gate()
    require(stage in STAGES and not validate(cfg))
    return _Stage(host,stage,cfg)


def clients(stage, cfg, *, context):
    gate()
    require(type(context) is _Stage and context.bound is None and stage in STAGES and not validate(cfg))
    context.require_exclusive_operation(stage, cfg)
    context.authority.require_lake_and_vendor_binding(cfg)
    require(not any(k.upper().startswith("AWS_ENDPOINT_URL") or
                    k.upper() in {"HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "AWS_CA_BUNDLE"}
                    for k in os.environ))
    logging.disable(logging.CRITICAL)
    import boto3
    from botocore.config import Config

    region = cfg["scope"]["region"]
    context.before_read()
    session = context.authority.scoped_session(stage, region)
    require(type(session) is boto3.Session and session.region_name == region)
    profile = session._session.get_scoped_config()
    require(not {"services", "endpoint_url", "ca_bundle"}.intersection(profile))
    credentials = session.get_credentials()
    require(credentials is not None and credentials.get_frozen_credentials().token)
    options = Config(retries={"mode": "standard", "total_max_attempts": 1},
                     connect_timeout=10, read_timeout=30, proxies={},
                     ignore_configured_endpoint_urls=True)

    def client(service):
        api = session.client(service, region_name=region, verify=True, config=options)
        require(api.meta.region_name == region)
        require(api.meta.endpoint_url == f"https://{service}.{region}.amazonaws.com")
        return api

    context.sts = client("sts")
    context.before_read()
    caller = accepted(context.sts.get_caller_identity())
    account = cfg["scope"]["account_id"]
    require(caller.get("Account") == account)
    require(matches(rf"arn:aws:sts::{account}:assumed-role/[A-Za-z0-9+=,.@_-]+/[A-Za-z0-9+=,.@_-]+",
                    caller.get("Arn")))
    context.authority.require_approved_subject(caller["Arn"], caller["UserId"])
    context.identity = (account,caller["Arn"],caller["UserId"])
    context.bound = (client("securitylake"), client("secretsmanager") if stage == STAGES[1] else None)
    return context.bound


def inspect_subscribers(securitylake, cfg, *, context):
    gate()
    require(type(context) is _Stage)
    context.require_exclusive_operation(context.stage,cfg)
    context.require_bound_clients(securitylake,context.bound[1])
    request = subscriber_request(cfg)
    owned = cfg["owned_subscriber_id"]
    wanted = source_pairs(request["sources"])
    names, ids, tokens = set(), set(), set()
    params = {}
    for _ in range(100):
        context.before_read()
        page = accepted(securitylake.list_subscribers(**params))
        require(set(page) <= {"subscribers", "nextToken", "ResponseMetadata"})
        require(type(page.get("subscribers")) is list)
        for item in page["subscribers"]:
            uid = check_identity(item, cfg["scope"])
            name = item["subscriberName"]
            require(name not in names and uid not in ids)
            names.add(name)
            ids.add(uid)
            sources = source_pairs(item.get("sources"))
            if uid == owned:
                require(name == request["subscriberName"] and sources == wanted)
            else:
                require(name != request["subscriberName"] and sources.isdisjoint(wanted))
                context.authority.require_approved_other_subscriber(uid, name, sources)
        if "nextToken" not in page:
            break
        token = page["nextToken"]
        require(type(token) is str and token.strip() and token not in tokens)
        tokens.add(token)
        params = {"nextToken": token}
    else:
        raise Refused()

    if owned is None:
        return None
    require(owned in ids)
    context.before_read()
    item = accepted(securitylake.get_subscriber(subscriberId=owned))["subscriber"]
    compare_subscriber(item, cfg)
    context.before_read()
    tags = accepted(securitylake.list_tags_for_resource(resourceArn=item["subscriberArn"]))["tags"]
    require(type(tags) is list and sorted(tags, key=lambda t: t["key"]) == sorted(request["tags"], key=lambda t: t["key"]))
    context.authority.require_owned_subscriber(owned, item["subscriberArn"], item["roleArn"])
    return item


def create_subscriber(securitylake, cfg, *, context):
    gate()
    require(type(context) is _Stage)
    context.require_exclusive_operation("create-subscriber",cfg)
    context.require_bound_clients(securitylake, None)
    context.require_exclusive_operation("create-subscriber", cfg)
    context.authority.require_lake_and_vendor_binding(cfg)
    if inspect_subscribers(securitylake, cfg, context=context) is not None:
        return {"status": "OWNED_SUBSCRIBER_MATCH"}
    request = subscriber_request(cfg)
    require(cfg["owned_subscriber_id"] is None)
    try:
        require(inspect_subscribers(securitylake,cfg,context=context) is None)
        context.dispatch("CreateSubscriber",request)
        result = accepted(securitylake.create_subscriber(**request))
        uid = compare_subscriber(result["subscriber"], cfg)
        context.before_read()
        item = accepted(securitylake.get_subscriber(subscriberId=uid))["subscriber"]
        require(compare_subscriber(item, cfg) == uid)
        context.before_read()
        tags = accepted(securitylake.list_tags_for_resource(resourceArn=item["subscriberArn"]))["tags"]
        require(sorted(tags, key=lambda t: t["key"]) == sorted(request["tags"], key=lambda t: t["key"]))
        context.host.after_readback(context, dict(subscriber=item, tags=tags))
    except Exception:
        raise UnknownResult() from None
    return {"status": "SUBSCRIBER_CREATED", "subscriber_id": uid}


def read_key(secrets, cfg, *, context):
    gate()
    require(type(context) is _Stage)
    context.require_exclusive_operation("create-notification",cfg)
    context.require_bound_clients(context.bound[0],secrets)
    context.authority.require_secret_access(secrets, cfg)
    secret_arn = cfg["api_key_secret_arn"]
    context.before_read()
    response = accepted(secrets.get_secret_value(SecretId=secret_arn, VersionStage="AWSCURRENT"))
    require(response.get("ARN") == secret_arn and "SecretBinary" not in response)
    require(response.get("VersionId") and response["VersionId"] == context.authority.secret_version
            and type(response.get("VersionStages")) is list and "AWSCURRENT" in response["VersionStages"])
    require(type(response.get("SecretString")) is str)
    payload = decode(response["SecretString"].encode("utf-8"))
    require(set(payload) == {"api_key"} and matches(r"[!-~]{1,1024}", payload["api_key"]))
    return payload["api_key"]


def _compare_notification_route(cfg, *, rule, rule_arn, pattern, target_pages, destination,
                                connection, secret_metadata):
    """Compare nonsecret readbacks. Neither subscriber association nor key use follows from this join."""
    require(not validate(cfg) and cfg["owned_subscriber_id"] and rule["Arn"] == rule_arn
            and rule["State"] == "ENABLED" and rule["ManagedBy"]
            and decode(rule["EventPattern"].encode("utf-8")) == pattern and pattern)
    scope = cfg["scope"]
    prefix = f"arn:aws:events:{scope['region']}:{scope['account_id']}:"
    require(rule_arn.startswith(prefix + "rule/") and destination["ApiDestinationArn"].startswith(prefix + "api-destination/")
            and connection["ConnectionArn"].startswith(prefix + "connection/"))
    targets, seen = [], set()
    require(type(target_pages) is list and 0 < len(target_pages) <= 128)
    for index, page in enumerate(target_pages):
        require(type(page["Targets"]) is list)
        targets.extend(page["Targets"])
        token = page.get("NextToken")
        if index == len(target_pages) - 1:
            require(token is None)
        else:
            require(type(token) is str and token and token not in seen)
            seen.add(token)
    require(len(targets) == 1 and targets[0]["Arn"] == destination["ApiDestinationArn"]
            and targets[0]["RoleArn"] == cfg["notification_role_arn"]
            and destination["InvocationEndpoint"] == f"https://{HOSTS[cfg['site']]}/api/intake/aws/securitylake"
            and destination["HttpMethod"] == "POST" and destination["ApiDestinationState"] == "ACTIVE"
            and destination["ConnectionArn"] == connection["ConnectionArn"]
            and connection["ConnectionState"] == "AUTHORIZED" and connection["AuthorizationType"] == "API_KEY"
            and connection["AuthParameters"]["ApiKeyAuthParameters"]["ApiKeyName"] == "DD-API-KEY"
            and connection["SecretArn"] != cfg["api_key_secret_arn"]
            and secret_metadata["ARN"] == connection["SecretArn"]
            and sum("AWSCURRENT" in stages for stages in secret_metadata["VersionIdsToStages"].values()) == 1)
    return {"status": "NOTIFICATION_CREATED_UNVERIFIED"}


def create_notification(securitylake, secrets, cfg, *, context):
    gate()
    require(type(context) is _Stage)
    context.require_exclusive_operation("create-notification",cfg)
    context.require_bound_clients(securitylake, secrets)
    context.require_exclusive_operation("create-notification", cfg)
    context.authority.require_lake_and_vendor_binding(cfg)
    owned = cfg["owned_subscriber_id"]
    require(owned is not None)
    item = inspect_subscribers(securitylake, cfg, context=context)
    require(role_in_account(item.get("roleArn"), cfg["scope"]["account_id"])
            and item["roleArn"] != cfg["notification_role_arn"])
    if item.get("subscriberEndpoint") not in (None, "") or item.get("subscriberStatus") != "READY":
        return {"status": "EXISTING_NOTIFICATION_REVIEW_REQUIRED"}
    context.authority.require_fresh_notification_absence(owned)
    context.authority.require_target_role_and_passrole(cfg["notification_role_arn"])
    endpoint = f"https://{HOSTS[cfg['site']]}/api/intake/aws/securitylake"
    key = read_key(secrets, cfg, context=context)
    try:
        require(inspect_subscribers(securitylake,cfg,context=context) == item)
        context.authority.require_fresh_notification_absence(owned)
        context.authority.require_target_role_and_passrole(cfg["notification_role_arn"])
        context.dispatch("CreateSubscriberNotification",dict(subscriber_id=owned,endpoint=endpoint,
            target_role=cfg["notification_role_arn"],secret_arn=cfg["api_key_secret_arn"],version_stage="AWSCURRENT",
            version_id=context.authority.secret_version,header_name="DD-API-KEY",http_method="POST"))
        response = accepted(securitylake.create_subscriber_notification(
            subscriberId=owned,
            configuration={"httpsNotificationConfiguration": {
                "endpoint": endpoint,
                "targetRoleArn": cfg["notification_role_arn"],
                "httpMethod": "POST",
                "authorizationApiKeyName": "DD-API-KEY",
                "authorizationApiKeyValue": key,
            }},
        ))
        require(response.get("subscriberEndpoint") == endpoint)
    except Exception:
        raise UnknownResult() from None
    finally:
        del key
    return {"status": "NOTIFICATION_CREATED_UNVERIFIED"}


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Refused()


def main(argv=None):
    diagnostic = "INVALID_CONFIGURATION"
    try:
        parser = Parser(description=__doc__, allow_abbrev=False)
        parser.add_argument("stage", nargs="?", choices=("plan", *STAGES), default="plan")
        parser.add_argument("--config", type=Path, default=EXAMPLE)
        args = parser.parse_args(argv)
        if args.stage != "plan":
            diagnostic = "BLOCKED"
            gate()
        with args.config.open("rb") as handle:
            cfg = decode(handle.read(LIMIT + 1))
        if args.stage == "plan":
            result = preview(cfg)
        else:
            require(not validate(cfg))
            if args.stage == "create-notification":
                require(cfg["owned_subscriber_id"] is not None)
            context = trusted_context(args.stage,cfg)
            securitylake, secrets = clients(args.stage, cfg, context=context)
            if args.stage == "create-subscriber":
                result = create_subscriber(securitylake, cfg, context=context)
            else:
                result = create_notification(securitylake, secrets, cfg, context=context)
        print(json.dumps(result, sort_keys=True))
        return 2 if result["status"] == "EXISTING_NOTIFICATION_REVIEW_REQUIRED" else 0
    except UnknownResult:
        print("UNKNOWN_RESULT", file=sys.stderr)
        return 3
    except Exception:
        print(diagnostic, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
