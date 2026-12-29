"""Local synthetic SQLite backup/restore drill. No replication, encryption,
production migration or automatic backup. Source and workspace must be trusted.
The report is a point-in-time check, not proof of disaster recovery.
"""
from contextlib import closing
import hashlib
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile
import time

MAX_BYTES = 64 * 1024 * 1024
DEADLINE_SECONDS = 10


def check(ok):
    if not ok:
        raise ValueError("invalid snapshot evidence")


def regular(path):
    p=Path(path)
    check(p.is_absolute() and p.resolve() == p and p.is_file())
    check(0 < p.stat().st_size <= MAX_BYTES)
    return p


def digest(path):
    path=regular(path)
    h=hashlib.sha256()
    count=0
    with path.open("rb") as stream:
        while True:
            data=stream.read(65536)
            if not data: break
            count+=len(data)
            check(count <= MAX_BYTES)
            h.update(data)
    check(count == path.stat().st_size)
    return h.hexdigest()


def read_only(path):
    return sqlite3.connect(regular(path).as_uri()+"?mode=ro",uri=True,timeout=0.2)


def validate(path, deadline):
    # Standalone snapshots must not depend on an external WAL or sidecar.
    path=regular(path)
    check(not any(Path(str(path)+s).exists() or Path(str(path)+s).is_symlink()
                  for s in ("-wal","-shm","-journal")))
    with closing(read_only(path)) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("PRAGMA trusted_schema=OFF")
        db.set_progress_handler(lambda: int(time.monotonic() > deadline),1000)
        check(db.execute("PRAGMA integrity_check").fetchall()==[("ok",)])
        check(db.execute("PRAGMA foreign_key_check").fetchone() is None)
        return {"page_count":db.execute("PRAGMA page_count").fetchone()[0],
                "page_size":db.execute("PRAGMA page_size").fetchone()[0],
                "user_version":db.execute("PRAGMA user_version").fetchone()[0],
                "application_id":db.execute("PRAGMA application_id").fetchone()[0]}


def verify_snapshot(path, expected_sha256):
    try:
        check(isinstance(expected_sha256,str) and len(expected_sha256)==64)
        before=digest(path)
        check(before==expected_sha256)
        metadata=validate(path,time.monotonic()+DEADLINE_SECONDS)
        check(digest(path)==before)
        return {"status":"SNAPSHOT MATCH","sha256":before,"metadata":metadata,
                "release_authorized":False,"manifest_authentication":"NOT CHECKED"}
    except (ValueError,OSError,sqlite3.Error,TypeError,RuntimeError):
        return {"status":"BLOCK","release_authorized":False}


def restore_drill(source):
    """Backup only in a private temp directory; restore to a separate temp file;
    remove both afterwards. No overwrite of source or external replication.
    """
    try:
        source=regular(source)
        deadline=time.monotonic()+DEADLINE_SECONDS
        with tempfile.TemporaryDirectory(prefix="factory-restore-") as temp:
            root=Path(temp).resolve()
            snap, restored=root/"snapshot.sqlite",root/"restored.sqlite"
            with closing(read_only(source)) as src, closing(sqlite3.connect(snap,timeout=0.2)) as dst:
                src.execute("PRAGMA trusted_schema=OFF")
                pages=src.execute("PRAGMA page_count").fetchone()[0]
                size=src.execute("PRAGMA page_size").fetchone()[0]
                check(0 < pages*size <= MAX_BYTES)
                def progress(status, remaining, total):
                    check(time.monotonic() <= deadline and total*size <= MAX_BYTES)
                src.backup(dst,pages=64,progress=progress,sleep=0.01)
                check(dst.execute("PRAGMA journal_mode=DELETE").fetchone()==("delete",))
            os.chmod(snap,0o600)
            fingerprint=digest(snap)
            meta=validate(snap,deadline)
            with snap.open("rb") as a, restored.open("xb") as b:
                shutil.copyfileobj(a,b,65536)
            os.chmod(restored,0o600)
            check(digest(restored)==fingerprint and validate(restored,deadline)==meta)
            return {"status":"RESTORE DRILL PASS","sha256":fingerprint,
                    "metadata":meta,"release_authorized":False,
                    "application_recovery":"NOT CHECKED","encryption":"NOT CHECKED"}
    except (ValueError,OSError,sqlite3.Error,TypeError,RuntimeError):
        return {"status":"BLOCK","release_authorized":False}
