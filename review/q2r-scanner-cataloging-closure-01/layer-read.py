import hashlib,json,re,subprocess
from pathlib import Path

plan=json.loads(Path("records/oci-layer-plan.json").read_text())["layers"]
curl=["curl","--silent","--max-time","22","--proto","=https","--proto-redir","=https"]
tr=subprocess.run([*curl,"--fail","https://public.ecr.aws/token/?service=public.ecr.aws&scope=aws"],capture_output=True)
token=json.loads(tr.stdout).get("token","") if tr.returncode==0 else ""
if not re.fullmatch(r"[A-Za-z0-9+/=._-]+",token):
    raise SystemExit("public session denied")
results=[]
for p in plan:
    n=0
    h=hashlib.sha256()
    # Supply the registry public bearer over curl config stdin and never record its body.
    f=subprocess.Popen([*curl,"--fail","--location","--max-filesize",str(p["size"]),"--config","-",p["url"]],
        stdout=subprocess.PIPE,stdin=subprocess.PIPE,stderr=subprocess.DEVNULL)
    f.stdin.write(f'header = "Authorization: Bearer {token}"\n'.encode()); f.stdin.close()
    while block:=f.stdout.read(1024*1024):
        n+=len(block); h.update(block)
        if n>p["size"]:
            f.kill()
            break
    code=f.wait()
    results.append({**p,"exit":code,"bytes":n,"sha256":h.hexdigest() if n else None,
                    "status":"PASS_STREAM_DIGEST" if code==0 and n==p["size"] and "sha256:"+h.hexdigest()==p["digest"] else "HOLD"})
Path("records/oci-layer-result.json").write_text(json.dumps(results,indent=2)+"\n")
print([(r["status"],r["bytes"]) for r in results])
