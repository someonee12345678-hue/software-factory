from contextlib import closing
import hashlib
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from factory.quality import sqlite_restore_drill as drill
from factory.quality.sqlite_restore_drill import restore_drill,verify_snapshot


class RestoreDrill(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name).resolve()
        self.db=self.root/"source.sqlite"
        self.conn=sqlite3.connect(self.db)
        self.addCleanup(self.conn.close)
        self.conn.execute("CREATE TABLE receipts(id INTEGER PRIMARY KEY, value TEXT)")
        self.conn.execute("PRAGMA user_version=9")
        self.conn.commit()

    def test_live_wal_backup_and_unchanged_source(self):
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA wal_autocheckpoint=0")
        self.conn.execute("INSERT INTO receipts VALUES(1,'committed')")
        self.conn.commit()
        self.assertGreater(Path(str(self.db)+"-wal").stat().st_size,0)
        restored_rows=[]
        original_validate=drill.validate
        def inspect_restored(path, deadline):
            meta=original_validate(path,deadline)
            if path.name=="restored.sqlite":
                with closing(drill.read_only(path)) as db:
                    restored_rows.extend(db.execute("SELECT * FROM receipts").fetchall())
            return meta
        with patch.object(drill,"validate",side_effect=inspect_restored):
            result=restore_drill(self.db)
        self.assertEqual(restored_rows,[(1,"committed")])
        self.assertEqual(result["status"],"RESTORE DRILL PASS")
        self.assertEqual(result["metadata"]["user_version"],9)
        self.assertFalse(result["release_authorized"])
        self.assertEqual(self.conn.execute("SELECT * FROM receipts").fetchall(),[(1,"committed")])
        # An additional committed WAL write must change the backed-up bytes.
        self.conn.execute("INSERT INTO receipts VALUES(2,'second')")
        self.conn.commit()
        second=restore_drill(self.db)
        self.assertEqual(second["status"],"RESTORE DRILL PASS")
        self.assertNotEqual(result["sha256"],second["sha256"])

    def test_active_uncommitted_write_not_in_backup(self):
        self.conn.execute("PRAGMA journal_mode=WAL")
        first=restore_drill(self.db)
        self.conn.execute("INSERT INTO receipts VALUES(1,'uncommitted')")
        # A read-only source connection sees the committed database, not this write.
        during=restore_drill(self.db)
        self.conn.rollback()
        self.assertEqual(first["status"],"RESTORE DRILL PASS")
        self.assertEqual(during["status"],"RESTORE DRILL PASS")
        self.assertEqual(first["sha256"],during["sha256"])

    def test_wrong_hash_and_tamper(self):
        self.conn.close()
        expected=hashlib.sha256(self.db.read_bytes()).hexdigest()
        self.assertEqual(verify_snapshot(self.db,expected)["status"],"SNAPSHOT MATCH")
        self.assertEqual(verify_snapshot(self.db,"0"*64)["status"],"BLOCK")
        with self.db.open("r+b") as f: f.write(b"invalid!")
        self.assertEqual(verify_snapshot(self.db,expected)["status"],"BLOCK")
        self.assertEqual(restore_drill(self.db)["status"],"BLOCK")

    def test_foreign_key_violation(self):
        self.conn.execute("CREATE TABLE child(id INTEGER REFERENCES receipts(id))")
        self.conn.execute("INSERT INTO child VALUES(123)")
        self.conn.commit()
        self.assertEqual(restore_drill(self.db)["status"],"BLOCK")

    def test_missing_symlink_sidecar_and_non_database(self):
        link=self.root/"link";link.symlink_to(self.db)
        self.assertEqual(restore_drill(link)["status"],"BLOCK")
        self.assertEqual(restore_drill(self.root/"missing")["status"],"BLOCK")
        invalid=self.root/"invalid";invalid.write_bytes(b"not sqlite")
        self.assertEqual(restore_drill(invalid)["status"],"BLOCK")
        self.conn.close()
        expected=hashlib.sha256(self.db.read_bytes()).hexdigest()
        Path(str(self.db)+"-wal").touch()
        self.assertEqual(verify_snapshot(self.db,expected)["status"],"BLOCK")


if __name__=="__main__": unittest.main()
