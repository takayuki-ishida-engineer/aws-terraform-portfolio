import json,shutil,sqlite3,sys,tempfile
from pathlib import Path
sys.path.insert(0,"/mnt/in")
from isolation import check
iso=check()
with tempfile.TemporaryDirectory() as work:
    p=Path(work); source=p/"inventory.db"
    db=sqlite3.connect(source)
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA wal_autocheckpoint=0")
    db.execute("CREATE TABLE synthetic_packages (nevra TEXT)")
    db.execute("INSERT INTO synthetic_packages VALUES ('fixture-base')")
    db.commit()
    db.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchall()
    db.execute("INSERT INTO synthetic_packages VALUES ('fixture-committed-in-wal')")
    db.commit()
    base=p/"copy-base.db"; shutil.copyfile(source,base)
    full=p/"copy-full.db"; shutil.copyfile(source,full)
    for suffix in ("-wal","-shm"):
        shutil.copyfile(Path(str(source)+suffix),Path(str(full)+suffix))
    def packages(path, suffix):
        with sqlite3.connect("file:"+str(path)+"?mode=ro"+suffix,uri=True) as view:
            return sorted(r[0] for r in view.execute("SELECT nevra FROM synthetic_packages"))
    base_rows=packages(base,"&immutable=1")
    sidecar_rows=packages(full,"")
    if base_rows!=["fixture-base"] or sidecar_rows!=["fixture-base","fixture-committed-in-wal"]:
        sys.exit("synthetic WAL contract")
    print(json.dumps({"isolation":iso,"base_immutable_rows":base_rows,"sidecars_readonly_rows":sidecar_rows,
         "sqlite_version":sqlite3.sqlite_version,"scope":"synthetic calibration only; no real RPM inventory"}))
    db.close()
