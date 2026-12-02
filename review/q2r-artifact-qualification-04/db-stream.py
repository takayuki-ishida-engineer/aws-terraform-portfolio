import hashlib, json, subprocess, sys, tarfile, threading
from pathlib import PurePosixPath
from datetime import datetime, timezone
expected = json.load(open("records/db-expected.json"))
built = datetime.fromisoformat(expected["metadata"]["built"])
age = (datetime.now(timezone.utc)-built).total_seconds()
if not 0 <= age < 86400:
    sys.exit("DB eligibility")
h = hashlib.sha256()
n = 0
failures = []
z = subprocess.Popen(["zstd","-d","-q","-c"],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
def feed():
    global n
    try:
        assert z.stdin
        with z.stdin:
            while block := sys.stdin.buffer.read(1024*1024):
                h.update(block)
                n += len(block)
                if n > 2_000_000_000:
                    raise ValueError("compressed DB exceeds bound")
                z.stdin.write(block)
    except Exception as error:
        failures.append(type(error).__name__)
thread = threading.Thread(target=feed)
thread.start()
found = {}
try:
    with tarfile.open(fileobj=z.stdout,mode="r|") as archive:
        for member in archive:
            path = PurePosixPath(member.name)
            if not member.isreg() or path.is_absolute() or ".." in path.parts or member.name in found or member.size>4_000_000_000 or len(found)>=20:
                raise ValueError("unsupported DB archive entry")
            stream = archive.extractfile(member)
            digest = hashlib.file_digest(stream,"sha256").hexdigest()
            found[member.name]={"bytes":member.size,"sha256":digest}
    while z.stdout.read(1024*1024):
        pass
except Exception:
    z.kill()
    raise
finally:
    thread.join()
if z.wait() or failures or "sha256:"+h.hexdigest() != expected["metadata"]["checksum"] or not found:
    sys.exit("DB integrity check failed")
print(json.dumps({"archive_sha256":h.hexdigest(),"archive_bytes":n,"expanded_members":found,"age_seconds_at_start":int(age),"bytes_persisted":0}))
