import json,subprocess,sys,re
from pathlib import Path
plan=json.loads(Path("records/oci-layer-plan.json").read_text())["layers"]
curl=["curl","--silent","--show-error","--fail","--max-time","35","--proto","=https","--proto-redir","=https"]
token=json.loads(subprocess.check_output([*curl,"https://public.ecr.aws/token/?service=public.ecr.aws&scope=aws"]))["token"]
if not re.fullmatch(r"[A-Za-z0-9+/=._-]+",token):
    sys.exit("invalid public registry session")
for r in plan:
    result=subprocess.run([*curl,"--location","--max-filesize",str(r["size"]),"--config","-",r["url"]],
                          input=f'header = "Authorization: Bearer {token}"\n'.encode(),stdout=sys.stdout.buffer)
    if result.returncode:
        sys.exit(result.returncode)
