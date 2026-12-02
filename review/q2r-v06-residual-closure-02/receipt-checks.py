"""Append-only case controls over fixed evidence."""
from datetime import datetime,timedelta
import hashlib

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def require(value, code):
    if not value:
        raise ValueError(code)

def os_subject(raw, capture_sha, package_version):
    import json
    require(digest(raw)==capture_sha,"OS_FIXED_CAPTURE")
    sbom=json.loads(raw)
    d=sbom["distro"]
    require((d["id"],d["versionID"],d["versionCodename"])==("ubuntu","24.04","noble"),"OS_DISTRO")
    packages=sbom["artifacts"]
    require(len(packages)==1,"OS_PACKAGE_UNIQUE")
    p=packages[0]; m=p["metadata"]
    require((p["name"],p["version"],p["type"],p["foundBy"],m["source"],m["sourceVersion"],m["architecture"])==
            ("openssh-server",package_version,"deb","dpkg-db-cataloger","openssh",package_version,"amd64"),"OS_IDENTITY")
    return {"capture_sha256":capture_sha,"version":package_version,"source_version":m["sourceVersion"],
            "source_package":m["source"],"identity":"ubuntu:noble:amd64:openssh-server:openssh",
            "cataloger":p["foundBy"]}

def nested_location(subject, digest_expected, location, witness):
    require(digest(subject)==digest_expected,"JAR_CAPTURE")
    require(witness["member_path"].startswith("kafka-connect-aws-s3-11.7.3/") and
            witness["member_path"].endswith(".jar") and witness["member_sha256"]==witness["opened_member_sha256"],"JAR_NESTING")
    require(location["path"]=="/lenses.jar" and location["accessPath"]=="/lenses.jar","JAR_LOCATION")
    return witness["member_path"]+":"+location["accessPath"]

def affected_symbol_rules(advisory,package,symbols):
    imports=[i for a in advisory.get("affected",[]) if a["package"]["name"]==package
              for i in a.get("ecosystem_specific",{}).get("imports",[])]
    require(bool(imports),"MISSING_OFFICIAL_IMPORTS")
    return [{"import":rule["path"],"package_present":rule["path"] in symbols,
             "required_symbols":rule.get("symbols",[]),
             "matched_symbols":sorted(set(symbols.get(rule["path"],[]))&set(rule.get("symbols",[]))),
             "intersects":rule["path"] in symbols and (not rule.get("symbols") or
                     bool(set(symbols.get(rule["path"],[]))&set(rule["symbols"])))}
            for rule in imports]

def executed_db(event,pin):
    time=datetime.fromisoformat(event["observed_utc"])
    built=datetime.fromisoformat(pin["built"])
    age=time-built
    require(timedelta(0)<=age<timedelta(hours=24) and int(age.total_seconds())==event["elapsed_db_age_seconds"],"DB_EXECUTION_AGE")
    require(event["archive_sha256"]==pin["sha256"] and event["hydrated_sha256"]==pin["hydrated_sha256"],"DB_DIGEST")
    require(event["effective_offline"]=={"network":"none","app_auto_update":False,"db_auto_update":False,"validate_age":True,"max_age_hours":24},"DB_OFFLINE")
    require(event["scope"]=="fixed_sbom_only" and event["exit"]==0,"DB_EXECUTION_SCOPE")
    return True

def repeated_receipt(row, expected_repetitions):
    require(expected_repetitions>=2 and row["repetitions"]==expected_repetitions and row["repeat_equal"] is True,"REPRO_RECEIPT")
    return {"repetitions":expected_repetitions,"mode":"reused historical repeated-execution receipt",
            "new_executions":0,"full_per_repeat_tuple_stream_available":False}
