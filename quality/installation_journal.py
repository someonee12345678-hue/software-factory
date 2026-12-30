"""Local, transactional pointer journal for immutable managed environments.

This is not a launcher, approval authority, filesystem sandbox, or live installer.
Only a controller with a verified health receipt and independent authorization
may propose an activation. Rollback selects the previous pointer, not packages.
"""
import re
import sqlite3
from contextlib import contextmanager
from .installation_manager import identity, require

SHA = re.compile(r"[a-f0-9]{64}\Z")
MAX_DEPTH = 10000


def hash_check(value):
    require(isinstance(value, str) and SHA.fullmatch(value), "invalid digest")
    return value


class Journal:
    def __init__(self, database):
        self.db = sqlite3.connect(database, timeout=5, isolation_level=None)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("PRAGMA busy_timeout=5000")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS staged(
          program TEXT NOT NULL, candidate TEXT NOT NULL, artifact TEXT NOT NULL,
          PRIMARY KEY(program,candidate));
        CREATE TABLE IF NOT EXISTS current(
          program TEXT PRIMARY KEY, candidate TEXT NOT NULL, revision INTEGER NOT NULL,
          FOREIGN KEY(program,candidate) REFERENCES staged(program,candidate));
        CREATE TABLE IF NOT EXISTS events(
          seq INTEGER PRIMARY KEY AUTOINCREMENT, program TEXT NOT NULL,
          old_candidate TEXT, new_candidate TEXT NOT NULL, revision INTEGER NOT NULL,
          kind TEXT NOT NULL CHECK(kind IN ('initialize','activate','rollback')),
          evidence TEXT NOT NULL, UNIQUE(program,revision),
          FOREIGN KEY(program,new_candidate) REFERENCES staged(program,candidate));
        """)

    def close(self):
        self.db.close()

    @contextmanager
    def transaction(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.execute("COMMIT")
        except BaseException:
            self.db.execute("ROLLBACK")
            raise

    def register(self, program, candidate, artifact):
        identity(program); identity(candidate); hash_check(artifact)
        with self.transaction():
            existing = self.db.execute("SELECT artifact FROM staged WHERE program=? AND candidate=?",
                                       (program,candidate)).fetchone()
            require(existing is None or existing[0] == artifact, "candidate identity already bound")
            if existing is None:
                self.db.execute("INSERT INTO staged VALUES(?,?,?)", (program,candidate,artifact))

    def pointer(self, program):
        identity(program)
        return self.db.execute("SELECT candidate,revision FROM current WHERE program=?", (program,)).fetchone()

    def _registered(self, program, candidate, artifact):
        row = self.db.execute("SELECT artifact FROM staged WHERE program=? AND candidate=?",
                              (program,candidate)).fetchone()
        require(row is not None and row[0] == artifact, "unknown candidate or digest mismatch")

    def initialize(self, program, candidate, artifact, baseline_receipt):
        identity(program); identity(candidate); hash_check(artifact); hash_check(baseline_receipt)
        with self.transaction():
            require(self.pointer(program) is None, "pointer already initialized")
            self._registered(program,candidate,artifact)
            self.db.execute("INSERT INTO current VALUES(?,?,0)", (program,candidate))
            self.db.execute("INSERT INTO events(program,old_candidate,new_candidate,revision,kind,evidence) VALUES(?,NULL,?,0,'initialize',?)",
                            (program,candidate,baseline_receipt))

    def _revision(self, program, expected_revision):
        require(type(expected_revision) is int and 0 <= expected_revision < MAX_DEPTH,
                "invalid expected revision")
        pointer = self.pointer(program)
        require(pointer is not None and pointer[1] == expected_revision, "stale or missing pointer")
        return pointer

    def _move(self, program, old, new, revision, kind, evidence):
        self.db.execute("UPDATE current SET candidate=?, revision=? WHERE program=?",
                        (new,revision+1,program))
        self.db.execute("INSERT INTO events(program,old_candidate,new_candidate,revision,kind,evidence) VALUES(?,?,?,?,?,?)",
                        (program,old,new,revision+1,kind,evidence))

    def activate_record(self, program, candidate, artifact, expected_revision, admission_receipt):
        """Record an externally authorized move; receipt identity is not authentication."""
        identity(program); identity(candidate); hash_check(artifact); hash_check(admission_receipt)
        with self.transaction():
            old,rev = self._revision(program,expected_revision)
            require(old != candidate, "candidate already selected")
            self._registered(program,candidate,artifact)
            self._move(program,old,candidate,rev,"activate",admission_receipt)
        return self.pointer(program)

    def rollback_record(self, program, expected_revision, failure_receipt):
        """Revert only the latest activation; never roll back a rollback or baseline."""
        identity(program); hash_check(failure_receipt)
        with self.transaction():
            old,rev = self._revision(program,expected_revision)
            row = self.db.execute("SELECT old_candidate,new_candidate,kind FROM events WHERE program=? AND revision=?",
                                  (program,rev)).fetchone()
            require(row is not None and row[2]=="activate" and row[1]==old and row[0] is not None,
                    "no latest activation to revert")
            self._move(program,old,row[0],rev,"rollback",failure_receipt)
        return self.pointer(program)
