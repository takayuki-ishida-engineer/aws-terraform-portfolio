"""Fail-closed adjudication over separately pinned fixed evidence."""
from collections import Counter
from hashlib import sha256
import json
import re

class EvidenceError(ValueError):
    pass

def read_fixed(file, expected):
    data=file.read_bytes()
    if not re.fullmatch("[0-9a-f]{64}",expected) or sha256(data).hexdigest()!=expected:
        raise EvidenceError("EVIDENCE_DIGEST")
    return data

def group(records, ids):
    found=Counter(row.get("case") for row in records)
    if found!=Counter(ids):
        raise EvidenceError("CASE_SET")
    return {row["case"]:row for row in records}

def catalog_scope(document, expected):
    if not expected or set(expected)&{"deb-archive-cataloger","archive-cataloger"}:
        raise EvidenceError("UNSAFE_ALLOWLIST")
    cfg=document["descriptor"]["configuration"]
    selectors=cfg["catalogers"]
    if (sorted(selectors["used"])!=sorted(expected) or sorted(selectors["requested"]["default"])!=sorted(expected) or
        not {"deb-archive-cataloger","file"}<=set(selectors["requested"]["removal"]) or
        cfg["archive"]["max-depth"]!=0):
        raise EvidenceError("EFFECTIVE_CATALOGERS")
    if not document["artifacts"] or {x["foundBy"] for x in document["artifacts"]}!=set(expected):
        raise EvidenceError("PACKAGE_PROVENANCE")
    return {"used":selectors["used"],"requested":selectors["requested"],"archive_depth":cfg["archive"]["max-depth"]}

def norm(version):
    if version.startswith(("v","go")) and version.removeprefix("go").removeprefix("v")[:1].isdigit():
        return version.removeprefix("go").removeprefix("v")
    return version

def match_case(row, subject, rules):
    if row.get("exit")!=0 or row.get("scope")!="fixed_sbom_only" or row.get("subject_sha256")!=subject:
        raise EvidenceError("EXECUTION_BINDING")
    if not rules:
        raise EvidenceError("EMPTY_EXPECTATIONS")
    for r in rules:
        if not r["advisory"] or not all(r.get(k) for k in ("name","version","identity")) or r.get("expect") not in (True,False):
            raise EvidenceError("INCOMPLETE_RULE")
        found=any(m["name"].lower()==r["name"].lower() and norm(m["version"])==norm(r["version"]) and
             (m.get("purl") or m.get("identity"))==r["identity"] and
             bool(set([m["id"],*m.get("aliases",[])])&set(r["advisory"])) for m in row["matches"])
        if found!=r["expect"]:
            return False
    return True

def zero_control(row, captured_package_count):
    return (captured_package_count==29 and row["case"]=="python" and row["repetitions"]==2
            and row["repeat_equal"] is True and row["triples"]==[])

def join_retained(row, document):
    packages={}
    for p in document["artifacts"]:
        packages.setdefault((p["name"],norm(p["version"])),set()).add(p.get("purl"))
    out=[]
    for name,ver,advisory in row["triples"]:
        ps=packages.get((name,norm(ver)),set())
        if len(ps)!=1 or None in ps or "" in ps:
            raise EvidenceError("MISSING_OR_AMBIGUOUS_PURL")
        out.append({"name":name,"version":ver,"id":advisory,"purl":next(iter(ps)),"aliases":[]})
    return out

def outcome(case_rows, ids):
    rows=group(case_rows,ids)
    return 0 if all(rows[n]["status"]=="PASS" for n in ids) else 1
