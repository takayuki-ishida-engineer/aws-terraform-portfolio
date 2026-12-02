import concurrent.futures,hashlib,json,subprocess,sys
from pathlib import Path
p=json.loads(Path("records/design-and-pins.json").read_bytes())
selection=p["transfer_order"][:-1]
def fetch(i):
 l=p["layers"][i]
 r=subprocess.run(["curl","-fsSL","--proto","=https","--proto-redir","=https","--max-time","45",
                   "--max-filesize",str(l["size"]),l["url"]],capture_output=True)
 h=hashlib.sha256(r.stdout).hexdigest()
 ok=r.returncode==0 and len(r.stdout)==l["size"] and "sha256:"+h==l["digest"]
 if ok:(Path("small")/h).write_bytes(r.stdout)
 return {"index":i,"digest":l["digest"],"size":len(r.stdout),"status":"PASS" if ok else "FAIL","curl_exit":r.returncode}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 out=list(pool.map(fetch,selection))
Path("records/small-transfer.json").write_text(json.dumps(out,indent=2)+"\n")
sys.exit(any(x["status"]!="PASS" for x in out))
