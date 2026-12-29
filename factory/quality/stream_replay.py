"""Local transport journal; not an LLM cache or a provider adapter."""
import hashlib
import json
import re
import sqlite3
from contextlib import closing

MAX_EVENT = 65536
MAX_TOTAL = 1048576
MAX_EVENTS = 1024
IDENT = re.compile(r"[A-Za-z0-9_.:-]{1,128}", re.ASCII)
DIGEST = re.compile(r"[a-f0-9]{64}", re.ASCII)
FIELDS = {"version", "project", "thread", "run", "seq", "kind", "payload", "prev_sha256"}


def _require(ok, reason):
    if not ok:
        raise ValueError(reason)


def _identifier(value):
    return isinstance(value, str) and IDENT.fullmatch(value) is not None


def _hash(value):
    return isinstance(value, str) and DIGEST.fullmatch(value) is not None


def _unique(pairs):
    result = {}
    for key, value in pairs:
        _require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def _constant(value):
    raise ValueError("nonfinite JSON")


def decode(raw):
    _require(isinstance(raw, bytes) and 0 < len(raw) <= MAX_EVENT, "event size/type")
    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=_unique, parse_constant=_constant)
    except (UnicodeError, RecursionError) as exc:
        raise ValueError("invalid event JSON") from exc


def canonical(event):
    try:
        return json.dumps(event, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")
    except (TypeError, UnicodeError, RecursionError) as exc:
        raise ValueError("invalid event") from exc


def _validate(event, scope):
    _require(isinstance(event, dict) and event.keys() == FIELDS, "event fields")
    _require(type(event["version"]) is int and event["version"] == 1, "version")
    _require(tuple(event[k] for k in ("project", "thread", "run")) == scope, "scope")
    _require(type(event["seq"]) is int and 0 <= event["seq"] < MAX_EVENTS, "sequence")
    _require(event["prev_sha256"] is None or _hash(event["prev_sha256"]), "previous hash")
    kind, payload = event["kind"], event["payload"]
    _require(isinstance(kind, str) and isinstance(payload, dict), "kind/payload")
    if kind in ("RUN_STARTED", "RUN_FINISHED"):
        _require(not payload, "unexpected payload")
    elif kind in ("TEXT_MESSAGE_START", "TEXT_MESSAGE_END"):
        _require(payload.keys() == {"id"} and _identifier(payload["id"]), "message id")
    elif kind == "TEXT_MESSAGE_CONTENT":
        _require(payload.keys() == {"id", "delta"} and _identifier(payload["id"])
                 and isinstance(payload["delta"], str) and 0 < len(payload["delta"].encode("utf-8")) <= 32768, "delta")
    elif kind == "RUN_ERROR":
        _require(payload.keys() == {"code"} and _identifier(payload["code"]), "error code")
    elif kind == "TOOL_STATUS":
        _require(payload.keys() == {"tool", "phase"} and _identifier(payload["tool"])
                 and payload["phase"] in ("started", "finished", "failed"), "tool status")
    else:
        raise ValueError("unsupported event kind")


def _step(state, event):
    kind, payload = event["kind"], event["payload"]
    if state["status"] == "EMPTY":
        _require(kind == "RUN_STARTED", "missing run start")
        state["status"] = "RUNNING"
    else:
        _require(state["status"] == "RUNNING" and kind != "RUN_STARTED", "run not active")
        if kind == "TEXT_MESSAGE_START":
            _require(state["active"] is None and payload["id"] not in state["seen"], "message already active/used")
            state["active"] = payload["id"]
            state["seen"].add(payload["id"])
        elif kind in ("TEXT_MESSAGE_CONTENT", "TEXT_MESSAGE_END"):
            _require(state["active"] == payload["id"], "message not active")
            if kind == "TEXT_MESSAGE_END":
                state["active"] = None
        elif kind == "RUN_FINISHED":
            _require(state["active"] is None, "incomplete message")
            state["status"] = "FINISHED"
        elif kind == "RUN_ERROR":
            state["status"] = "FAILED"


class Journal:
    """Atomic appends, strict scope and idempotent exact repeats.

    Caller supplies an already-authorized scope and private DB path.
    No transport, authorization, encryption or model/provider cache claims.
    """
    def __init__(self, path, project, thread, run):
        self.path = str(path)
        self.scope = (project, thread, run)
        _require(all(_identifier(x) for x in self.scope), "invalid scope")
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS stream_events (
                project TEXT NOT NULL, thread TEXT NOT NULL, run TEXT NOT NULL,
                seq INTEGER NOT NULL, event BLOB NOT NULL, hash TEXT NOT NULL,
                PRIMARY KEY(project,thread,run,seq))""")

    def _read(self, db):
        rows = db.execute("SELECT seq,event,hash FROM stream_events WHERE project=? AND thread=? AND run=? ORDER BY seq LIMIT ?",
                          (*self.scope, MAX_EVENTS + 1)).fetchall()
        _require(len(rows) <= MAX_EVENTS, "journal limit")
        state = {"status": "EMPTY", "active": None, "seen": set()}
        events, previous, total = [], None, 0
        for seq, raw, digest in rows:
            event = decode(raw)
            _require(raw == canonical(event), "noncanonical journal")
            _validate(event, self.scope)
            total += len(raw)
            _require(total <= MAX_TOTAL and seq == len(events) == event["seq"] and event["prev_sha256"] == previous,
                     "journal chain")
            _require(raw == canonical(event) and hashlib.sha256(raw).hexdigest() == digest, "journal integrity")
            _step(state, event)
            events.append((event, digest, raw))
            previous = digest
        return events, state, total

    def append(self, raw):
        event = decode(raw)
        raw = canonical(event)
        _validate(event, self.scope)
        _require(len(raw) <= MAX_EVENT, "canonical size")
        digest = hashlib.sha256(raw).hexdigest()
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            events, state, total = self._read(db)
            seq = event["seq"]
            if seq < len(events):
                _require(events[seq][2] == raw, "divergent duplicate")
                return {"result": "duplicate", "seq": seq, "sha256": digest, "status": state["status"]}
            _require(seq == len(events) and event["prev_sha256"] == (events[-1][1] if events else None), "gap or previous hash")
            _require(total + len(raw) <= MAX_TOTAL, "journal bytes")
            _step(state, event)
            db.execute("INSERT INTO stream_events VALUES (?,?,?,?,?,?)", (*self.scope, seq, raw, digest))
            return {"result": "accepted", "seq": seq, "sha256": digest, "status": state["status"]}

    def resume(self, after_seq=-1, expected_hash=None):
        """A disconnect does not close a run. Verify the client cursor, then replay."""
        _require(type(after_seq) is int and after_seq >= -1, "cursor")
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN")
            events, state, _ = self._read(db)
            _require(after_seq < len(events) and expected_hash == (events[after_seq][1] if after_seq >= 0 else None),
                     "cursor mismatch or missing history")
            return {"status": state["status"], "events": [dict(event=e, sha256=h) for e, h, _ in events[after_seq+1:]],
                    "head_seq": len(events)-1, "head_sha256": events[-1][1] if events else None,
                    "incomplete_message": state["active"]}
