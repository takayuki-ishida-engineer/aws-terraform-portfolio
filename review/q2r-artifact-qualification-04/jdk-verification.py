import hashlib, json, os, shutil, subprocess, sys, tarfile
from pathlib import Path, PurePosixPath
from datetime import datetime, timezone

sys.path.insert(0,"/mnt/in")
from isolation import check
iso = check()
now=datetime.now(timezone.utc)
if now < datetime.fromisoformat("2026-12-02T20:39:00+00:00"):
    sys.exit("Age not reached")
archive=Path("/mnt/jdk-archive")
if not os.statvfs(archive).f_flag & os.ST_RDONLY:
    sys.exit("archive mount is mutable")
def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()
expected=json.loads(Path("/mnt/in/static.json").read_text())
if sha(archive)!=expected["archive_sha256"] or archive.stat().st_size!=expected["file_size"]:
    sys.exit("archive identity mismatch")
if expected["archive_sha256"]!="0b0ac5eab6db6abaec68c9913bcddb31321e5da411c45073d520d9c125e6f7b4":
    sys.exit("unexpected pin")
target=Path("/run/qualification")
jdk_root="jdk-17.0.21.1+2"
with tarfile.open(archive,"r:gz") as tar:
    members=tar.getmembers()
    if len(members)>5000 or sum(x.size for x in members)>500_000_000 or len({x.name for x in members})!=len(members):
        sys.exit("archive count or size")
    for member in members:
        p=PurePosixPath(member.name)
        if p.is_absolute() or not p.parts or p.parts[0]!=jdk_root or ".." in p.parts or not (member.isfile() or member.isdir() or member.issym()):
            sys.exit("archive entry out of scope")
    tar.extractall(target,members=members,filter="data")
for item in expected["inspected_sections"].values():
    p=target/item["archive_path"]
    if sha(p)!=item["sha256"] or p.stat().st_size!=item["bytes"]:
        sys.exit("JDK or license member identity mismatch")
jdk=target/jdk_root
result=subprocess.run([jdk/"bin/java","-XX:+UseSerialGC","-XX:-UsePerfData","-Xmx96m","--version"],
    capture_output=True,text=True,timeout=20,cwd="/tmp",env={})
if result.returncode or "17.0.21.1" not in result.stdout or "17.0.21.1+2" not in result.stdout or "Temurin" not in result.stdout or len(result.stdout)>2048:
    sys.exit("qualified java version command failed")
javac=subprocess.run([jdk/"bin/javac","-J-XX:+UseSerialGC","-J-XX:-UsePerfData","-J-Xmx96m","-version"],
    capture_output=True,text=True,timeout=20,cwd="/tmp",env={})
if javac.returncode or javac.stdout.strip()!="javac 17.0.21.1":
    sys.exit("qualified javac version command failed")
shutil.rmtree(jdk)
print(json.dumps({"age_observed_utc":now.isoformat(),"archive_sha256":expected["archive_sha256"],
    "iso":iso,"archive_read_only":True,"temporary_jdk_removed":not jdk.exists(),"members":len(members),
    "java":result.stdout.splitlines(),"javac":javac.stdout.strip(),"status":"PASS_JDK_ONLY"}))
