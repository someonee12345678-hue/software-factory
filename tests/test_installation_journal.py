import pathlib
import sqlite3
import tempfile
import unittest
from factory.quality.installation_journal import Journal

A,B,C,D = (x*64 for x in "abcd")


class JournalTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=pathlib.Path(self.tmp.name)/"journal.db"
        self.j=Journal(self.path)
        self.addCleanup(self.j.close)
        self.j.register("factory","v1",A)
        self.j.register("factory","v2",B)
        self.j.initialize("factory","v1",A,C)

    def move(self):
        return self.j.activate_record("factory","v2",B,0,D)

    def test_activate_and_rollback(self):
        self.assertEqual(self.move(),("v2",1))
        self.assertEqual(self.j.rollback_record("factory",1,C),("v1",2))

    def test_rollback_survives_reopen(self):
        self.move()
        other=Journal(self.path)
        try: self.assertEqual(other.rollback_record("factory",1,C),("v1",2))
        finally: other.close()

    def test_stale_concurrent_writer(self):
        other=Journal(self.path)
        try:
            self.move()
            with self.assertRaises(ValueError): other.activate_record("factory","v2",B,0,D)
            self.assertEqual(other.pointer("factory"),("v2",1))
        finally: other.close()

    def test_no_rollback_of_rollback(self):
        self.move()
        self.j.rollback_record("factory",1,C)
        with self.assertRaises(ValueError): self.j.rollback_record("factory",2,C)

    def test_no_baseline_rollback(self):
        with self.assertRaises(ValueError): self.j.rollback_record("factory",0,C)

    def test_refuse_wrong_hash(self):
        with self.assertRaises(ValueError): self.j.activate_record("factory","v2",A,0,D)

    def test_refuse_rebound_identity(self):
        with self.assertRaises(ValueError): self.j.register("factory","v2",A)

    def test_idempotent_register(self):
        self.j.register("factory","v2",B)
        self.assertEqual(self.move(),("v2",1))

    def test_refuse_unknown(self):
        with self.assertRaises(ValueError): self.j.activate_record("factory","v3",B,0,D)

    def test_reject_bad_receipt(self):
        with self.assertRaises(ValueError): self.j.activate_record("factory","v2",B,0,"wrong")

    def test_reject_boolean_revision(self):
        with self.assertRaises(ValueError): self.j.activate_record("factory","v2",B,False,D)

    def test_cannot_initialize_twice(self):
        with self.assertRaises(ValueError): self.j.initialize("factory","v2",B,C)

    def test_program_isolation(self):
        self.j.register("hermes","stable",C)
        self.j.initialize("hermes","stable",C,D)
        self.move()
        self.j.rollback_record("factory",1,C)
        self.assertEqual(self.j.pointer("hermes"),("stable",0))

    def test_sql_transaction_failure_keeps_pointer(self):
        self.j.db.execute("CREATE TRIGGER block_event BEFORE INSERT ON events BEGIN SELECT RAISE(ABORT,'test failure'); END")
        with self.assertRaises(sqlite3.IntegrityError): self.move()
        self.assertEqual(self.j.pointer("factory"),("v1",0))
        self.assertEqual(self.j.db.execute("SELECT count(*) FROM events").fetchone()[0],1)

    def test_stale_rollback_cannot_revert_later_move(self):
        self.move()
        self.j.register("factory","v3",C)
        self.j.activate_record("factory","v3",C,1,D)
        with self.assertRaises(ValueError): self.j.rollback_record("factory",1,A)
        self.assertEqual(self.j.pointer("factory"),("v3",2))
