import concurrent.futures, hashlib, json, re, subprocess
from pathlib import Path
from urllib.parse import urlsplit, urlencode
from datetime import datetime, timezone

fixed = json.load(open("fixed/chart-oci-acquisition-manifest.json"))
old = Path("/workspace/scratch/b02-b03-wp01.1874mu/originals")
output = Path("oci")
accept = "application/vnd.oci.image.index.v1+json, application/vnd.oci.image.manifest.v1+json, application/vnd.docker.distribution.manifest.list.v2+json, application/vnd.docker.distribution.manifest.v2+json"
headers = ["-H", "Accept: "+accept]
common = ["curl","-sSL","--proto","=https","--proto-redir","=https","--max-time","12"]
retained = {"fe0155bd92b9c491afce246e7ec600d56e03fe8c04a2bd92becaf4c960b72c90":"karpenter.pinned.json",
"51c0f66de3a1af2da916f3c6aba9cfac9badde9a0efc348c615bb2412c1f3287":"karpenter-crd.pinned.json",
"4a7dc37f85ad8987ece1cf5df55e607aa17a879a6faa76f5258c5bf182fbdfff":"controller.pinned.json",
"e724af79c6630a5633219425f4d51edb60e6f71d548e973606e786e2e604db30":"controller.amd64.json",
"ba0b5e555e79abb2254e89ecea9aad318b7f2061644413003f2af045ae29dbd0":"karpenter.published.tgz",
"2ff16945fb0a951439b53f394488d783bfe8c8642453f3796b428a2c5372e069":"karpenter-crd.published.tgz",
"fafd648cf878b8280e96db21a4d9c5417b571709f1f852d8483f5217e2101568":"karpenter.config.json",
"acedb6dca6417261b4dbec08f081507017022826bf334c4699c7bb27740b87eb":"karpenter-crd.config.json",
"62b89a39b75b6704ddc4fef2a658a7c953659fd9e202b7ae61f78ad9eb9f6bc4":"controller.config.json"}

def transfer(url, digest, expected_size=None):
    if not re.fullmatch("[0-9a-f]{64}",digest):
        raise ValueError("not a pinned digest")
    rec = {"url":url,"expected_sha256":digest,"expected_size":expected_size}
    if digest in retained:
        raw=(old/retained[digest]).read_bytes()
        rec["origin"]="retained"
    else:
        args = headers.copy()
        probe=subprocess.run([*common,"-I",*args,url],capture_output=True)
        raw_headers=probe.stdout.decode("latin1").strip().split("\r\n\r\n")[-1]
        status=re.search(r"HTTP/\S+ (\d+)", raw_headers)
        if status and status.group(1)=="401":
            challenge=re.search(r'^www-authenticate:\s*Bearer (.*)$',raw_headers,re.I|re.M)
            fields=dict(re.findall(r'(\w+)="([^"]+)"',challenge.group(1))) if challenge else {}
            realm = fields.pop("realm","")
            allowed = {"auth.docker.io","public.ecr.aws","ghcr.io","quay.io","registry.datadoghq.com"}
            endpoint = urlsplit(realm)
            if endpoint.scheme=="https" and endpoint.hostname in allowed:
                token_req=subprocess.run([*common, "-f", realm+"?"+urlencode(fields)],capture_output=True)
                if token_req.returncode==0:
                    token=json.loads(token_req.stdout)
                    bearer=token.get("token") or token.get("access_token")
                    if bearer:
                        args += ["-H","Authorization: Bearer "+bearer]
                        probe=subprocess.run([*common,"-I",*args,url],capture_output=True)
                        raw_headers=probe.stdout.decode("latin1").strip().split("\r\n\r\n")[-1]
                        status=re.search(r"HTTP/\S+ (\d+)", raw_headers)
        rec["preflight_http"]=int(status.group(1)) if status else None
        lengths=re.findall(r'^content-length:\s*(\d+)\r?$',raw_headers,re.I|re.M)
        if expected_size is None and lengths:
            expected_size=int(lengths[-1])
            rec["expected_size"]=expected_size
        if rec["preflight_http"]!=200 or not expected_size or expected_size>4_000_000:
            return {**rec,"status":"HOLD","reason":"HTTP, missing fixed length, or 4 MB per-object storage ceiling"}, None
        plan=output/(digest+".preflight.json")
        plan.write_text(json.dumps({**rec,"utc":datetime.now(timezone.utc).isoformat()})+"\n")
        fetched=subprocess.run([*common,"-f","--max-filesize",str(expected_size),*args,url],capture_output=True)
        if fetched.returncode!=0:
            return {**rec,"status":"HOLD","reason":"GET failed","curl_exit":fetched.returncode}, None
        raw=fetched.stdout
        rec["origin"]="new_fixed_url"
    actual=hashlib.sha256(raw).hexdigest()
    rec.update(actual_sha256=actual,actual_size=len(raw))
    if actual!=digest or (expected_size is not None and expected_size!=len(raw)):
        return {**rec,"status":"HOLD","reason":"byte identity mismatch"}, None
    if rec["origin"]!="retained":
        (output/digest).write_bytes(raw)
    return {**rec,"status":"BYTE_IDENTITY_MATCH"}, raw

def check(row):
    identity=row.get("identity",row.get("image"))
    urls=row["acquisition_urls"]
    root=row.get("digest",row.get("index_digest"))
    child=row.get("amd64_manifest_digest")
    issue=[]
    artifacts=[]
    if root is None and "karpenter-crd" in identity:
        root="51c0f66de3a1af2da916f3c6aba9cfac9badde9a0efc348c615bb2412c1f3287"
        urls=[urls[0].rsplit("/",1)[0]+"/sha256:"+root]
    if not root:
        return {"identity":identity,"artifacts":[],"qualification":"HOLD","reason":"missing fixed digest"}
    rec, raw=transfer(urls[0],root)
    artifacts.append(rec)
    if not raw and row.get("kind")=="HTTP_ARCHIVE_CHECKSUM" and len(urls)>1 and urls[1].endswith(".tgz"):
        rec, raw=transfer(urls[1],root)
        artifacts.append(rec)
    if raw is not None and row.get("kind")!="HTTP_ARCHIVE_CHECKSUM":
        obj=json.loads(raw)
        manifest_url=urls[0]
        if child:
            matches=[x for x in obj.get("manifests",[]) if x.get("digest")=="sha256:"+child
                     and x.get("platform",{}).get("os")=="linux" and x.get("platform",{}).get("architecture")=="amd64"]
            if len(matches)!=1:
                issue.append("index does not uniquely bind linux/amd64 descriptor")
                obj={}
            else:
                manifest_url=urls[1]
                rec, raw=transfer(manifest_url,child,matches[0]["size"])
                artifacts.append(rec)
                obj=json.loads(raw) if raw else {}
        for d in [obj["config"],*obj.get("layers",[])] if "config" in obj else []:
            digest=d["digest"].removeprefix("sha256:")
            blob_url=manifest_url.split("/manifests/")[0]+"/blobs/"+d["digest"]
            if d["size"] > 4_000_000 or (child and d!=obj["config"]):
                artifacts.append({"url":blob_url,"expected_sha256":digest,"expected_size":d["size"],
                                  "status":"DESCRIPTOR_BOUND_ONLY","reason":"image layer bytes reserved for qualified storage and scan path"})
            else:
                rec,_=transfer(blob_url,digest,d["size"])
                artifacts.append(rec)
    return {"identity":identity,"fixed_root_digest":root,"artifacts":artifacts,"issues":issue,
            "qualification":"HOLD","remaining":["publisher attestation","security and SBOM/scan coverage","license and age evidence","implementation/render acceptance"]}

def order(row):
    name=row.get("identity",row.get("image")).lower()
    for i, term in enumerate(("karpenter","cert-manager","privateca","policy-controller","datadog")):
        if term in name:
            return (0,1,2,3,5)[i] if "privateca" not in name else 2
    return 4

rows=fixed["charts"]+fixed["images"]
results=[]
for stage in range(6):
    group=[r for r in rows if order(r)==stage]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        jobs=[pool.submit(check,r) for r in group]
        for row, job in zip(group,jobs):
            try:
                results.append(job.result())
            except Exception as e:
                results.append({"identity":row.get("identity",row.get("image")),"qualification":"HOLD",
                                "reason":"qualification processing exception","error_type":type(e).__name__})
    Path("records/chart-oci-ledger.json").write_text(json.dumps(results,indent=2)+"\n")
print(len(results))
