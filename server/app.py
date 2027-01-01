"""HTTP API + webhook + worker loop. Shares ONE chatbot service layer."""

import hmac
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

from ..adapters.chatbot import chatbot_from_config
from ..adapters.storage import Fingerprints, Ledger
from ..adapters.telephony import telephony_from_config
from .watchdog import Watchdog
from ..lanes.folder_watch_lane import FolderWatchLane
from ..lanes.phone_bridge import PhoneBridgeLane
from ..lanes.github_lane import GitHubLane
from ..core.pipeline import Pipeline
from ..core.publish import PublishRefused, Publisher
from ..core.queue import JobQueue
from ..core.self_audit import SelfAudit


def queue_path(config):
    return config.get("storage", {}).get(
        "queue_state", os.path.join("data", "queue_state.json")
    )


class FactoryApp:
    def __init__(self, config):
        self._config = config
        base = "data"
        storage = config.get("storage", {})
        publish = config.get("publish", {})
        self.ledger = Ledger(
            storage.get("ledger", os.path.join(base, "ledger.jsonl"))
        )
        self.fingerprints = Fingerprints(
            storage.get(
                "fingerprints",
                os.path.join(base, "fingerprints.json"),
            )
        )
        self.chatbot = chatbot_from_config(config)
        self.telephony = telephony_from_config(config)
        self.queue = JobQueue(state_path=queue_path(config))
        self.pipeline = Pipeline(
            config,
            self.chatbot,
            self.ledger,
            self.fingerprints,
        )
        self.publisher = Publisher(
            publish.get(
                "artifacts",
                os.path.join(base, "artifacts"),
            )
        )
        self.watcher = FolderWatchLane(
            config,
            self.queue,
            self.ledger,
        )
        github = config.get("github_lane", config.get("github", {}))
        repo = github.get("repo", "")
        if repo:
            self.github_lane = GitHubLane(
                repo,
                self.ledger,
                github.get("label", "factory-job"),
                allowed_authors=github.get("allowed_authors"),
            )
        else:
            self.github_lane = None
        self._github_enabled = bool(github.get("enabled", False))
        self._github_interval = float(
            github.get("poll_seconds", 30)
        )
        self._last_github_poll = 0.0
        self.self_audit = SelfAudit(
            self.fingerprints,
            self.ledger,
            None,
        )
        phone = config.get("phone_bridge", {})
        if phone:
            self.phone_bridge = PhoneBridgeLane(
                os.path.expanduser(
                    phone.get("inbox", "~/bridge-requests")
                ),
                os.path.expanduser(
                    phone.get("outbox", "~/bridge-replies")
                ),
                os.path.expanduser(
                    phone.get("running", "~/bridge-running")
                ),
            )
        else:
            self.phone_bridge = None
        self._events = set()
        self._lock = threading.Lock()
        self.watchdog = Watchdog(base)
        self.watchdog.recover(
            stale_lock_dirs=(os.path.join(base, "locks"),)
        )
        self.watchdog.beat("factory started")

    @staticmethod
    def _header(headers, name):
        if hasattr(headers, "get"):
            value = headers.get(name)
            if value is not None:
                return value
            for key, item in headers.items():
                if key.lower() == name.lower():
                    return item
        return ""

    def webhook(self, headers, body):
        secret = (
            self._config
            .get("telephony", {})
            .get("webhook_secret", "")
        )
        signature = self._header(
            headers,
            "X-Factory-Signature",
        )
        if not hmac.compare_digest(signature, secret):
            return 401, {"error": "bad signature"}

        event_id = self._header(headers, "X-Event-Id")
        if not event_id:
            return 400, {"error": "missing event id"}
        try:
            payload = json.loads(body.decode("utf-8"))
            if not isinstance(payload, dict):
                raise ValueError("payload is not an object")
            job = {
                "id": event_id,
                "text": payload["text"],
                "target": "generic",
            }
        except (ValueError, KeyError, UnicodeDecodeError):
            return 400, {"error": "malformed payload"}
        with self._lock:
            if event_id in self._events:
                return 409, {"error": "duplicate event"}
            self._events.add(event_id)
        ticket = self.queue.enqueue(job)
        return 202, ticket

    def queue_status(self):
        return 200, {"depth": self.queue.depth()}

    def drain_once(self):
        """Worker loop body: pop one job, run it, publish only if rules pass."""
        self.watchdog.beat()
        job = self.queue.pop()
        if job is None:
            return None
        result = self.pipeline.run(job)
        try:
            self.publisher.publish(job, result)
        except PublishRefused as exc:
            self.ledger.record(
                job["id"],
                "publish-refused",
                str(exc),
            )
        target = str(job.get("target", "generic"))
        if target in ("deepseek", "qwen", "qwen4"):
            text = str(
                result.get("artifact", {}).get("code.py", "")
            )[:4000]
            ticket = (
                self.phone_bridge.submit(
                    {"id": job["id"], "target": target, "text": text}
                )
                if self.phone_bridge
                else {"queued": False, "reason": "no bridge"}
            )
            if ticket.get("queued"):
                self.ledger.record(
                    job["id"],
                    "phone-submitted",
                    "bot=%s" % ticket.get("bot"),
                )
            else:
                self.ledger.record(
                    job["id"],
                    "phone-retry",
                    ticket.get("reason", "busy"),
                )
                self.queue.enqueue(job)
        proposal = self.self_audit.run()
        if proposal is not None:
            existing = {
                item["id"]
                for item in getattr(self.queue, "_items", ())
            }
            if proposal["id"] not in existing:
                self.queue.enqueue(proposal)
        return result

    def start_worker(self, interval=0.5):
        def loop():
            while True:
                try:
                    self.poll_watcher_once()
                    now = time.time()
                    if (
                        self._github_enabled
                        and now - self._last_github_poll
                        >= self._github_interval
                    ):
                        self.poll_github_once()
                        self._last_github_poll = now
                    self.drain_once()
                except Exception as exc:
                    self.ledger.record(
                        "worker",
                        "error",
                        str(exc)[:120],
                    )
                time.sleep(interval)

        thread = threading.Thread(
            target=loop,
            daemon=True,
        )
        thread.start()
        return thread

    def poll_watcher_once(self):
        return self.watcher.poll_once()

    def poll_github_once(self, limit=5):
        if self.github_lane is None:
            return 0
        taken = 0
        for job in self.github_lane.fetch_jobs(limit=limit):
            ticket = self.queue.enqueue(job)
            self.ledger.record(
                job["id"],
                "queued",
                "github gate, position %d, eta %.1fs"
                % (
                    ticket["position"],
                    ticket["eta_seconds"],
                ),
            )
            taken += 1
        return taken


def make_handler(app):
    class Handler(BaseHTTPRequestHandler):
        def _reply(self, code, payload):
            data = json.dumps(payload).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_POST(self):
            if self.path != "/webhook":
                self._reply(404, {"error": "not found"})
                return
            try:
                length = int(self.headers.get("Content-Length", 0))
            except (TypeError, ValueError):
                length = 0
            code, payload = app.webhook(
                self.headers,
                self.rfile.read(length),
            )
            self._reply(code, payload)

        def do_GET(self):
            if self.path == "/queue":
                code, payload = app.queue_status()
                self._reply(code, payload)
            elif self.path == "/health":
                self._reply(200, {"ok": True})
            else:
                self._reply(404, {"error": "not found"})

        def log_message(self, *args):
            pass

    return Handler


def main():
    with open("config.json") as handle:
        config = json.load(handle)
    app = FactoryApp(config)
    app.start_worker()
    server_conf = config.get("server", {})
    server = HTTPServer(
        (
            server_conf.get("host", "127.0.0.1"),
            server_conf.get("port", 8085),
        ),
        make_handler(app),
    )
    print(
        "factory listening on %s:%s "
        "(mock mode: no credentials needed)"
        % (server.server_address[0], server.server_address[1])
    )
    server.serve_forever()


if __name__ == "__main__":
    main()

# Append-only hardened import/launcher path. Use python -m factory.server.
from ..core.durable_queue import ID
MAX_WEBHOOK_BODY = 65536

class RecoverableFactoryApp(FactoryApp):
    def webhook(self, headers, body):
        secret = self._config.get("telephony", {}).get("webhook_secret", "")
        sig = self._header(headers, "X-Factory-Signature")
        if not isinstance(secret,str) or not secret or not isinstance(sig,str) or not hmac.compare_digest(sig.encode(),secret.encode()):
            return 401, {"error":"bad signature"}
        event_id=self._header(headers,"X-Event-Id")
        if not isinstance(event_id,str) or not ID.fullmatch(event_id):
            return 400, {"error":"invalid event id"}
        try:
            if not isinstance(body,bytes) or not 0<len(body)<=MAX_WEBHOOK_BODY:
                raise ValueError("body limit")
            payload=json.loads(body.decode("utf-8"))
            if not isinstance(payload,dict) or not isinstance(payload.get("text"),str) or not payload["text"].strip():
                raise ValueError("invalid text")
        except (ValueError,UnicodeError):
            return 400, {"error":"malformed payload"}
        try:
            ticket=self.queue.enqueue({"id":event_id,"text":payload["text"],"target":"generic"})
        except (OSError,ValueError):
            return 503, {"error":"queue unavailable; do not assume accepted"}
        if ticket.get("duplicate"):
            return 409, {"error":"duplicate event"}
        return 202,ticket

    def drain_once(self):
        self.watchdog.beat()
        job=self.queue.claim()
        if job is None: return None
        jid=job["id"]
        try:
            result=job.get("_factory_result")
            if result is None: result=self.pipeline.run(job)
            if result.get("status")!="packaged":
                self.ledger.record(jid,"candidate-stopped",str(result.get("status")))
                self.queue.ack(jid,"candidate-stopped")
                return result
            try:
                self.publisher.publish(job,result)
            except PublishRefused as exc:
                self.ledger.record(jid,"publish-refused",str(exc))
                self.queue.ack(jid,"publish-refused")
                return {**result,"status":"publish-refused"}
            target=job.get("target","generic")
            if target in ("deepseek","qwen","qwen4"):
                text=result.get("artifact",{}).get("code.py","")
                if not isinstance(text,str) or not text.strip() or not self.phone_bridge or (target=="deepseek" and "legal" in job.get("text","").lower()):
                    self.ledger.record(jid,"phone-refused","missing bridge/input or restricted target")
                    self.queue.ack(jid,"phone-refused")
                    return {**result,"status":"phone-refused"}
                t=self.phone_bridge.submit({"id":jid,"target":target,"text":text[:4000]})
                if t.get("queued") is True:
                    self.ledger.record(jid,"phone-submitted","bot=%s"%t.get("bot"))
                    self.queue.ack(jid,"phone-submitted")
                elif t.get("queued") is False and "busy" in str(t.get("reason","")).lower():
                    self.ledger.record(jid,"phone-retry",str(t.get("reason")))
                    self.queue.retry(jid,result)
                    return result
                else:
                    # Ambiguous external side effects require reconciliation, not replay.
                    raise RuntimeError("phone submission not confirmed")
            else:
                self.ledger.record(jid,"local-candidate-packaged","not production release")
                self.queue.ack(jid,"local-candidate-packaged")
            proposal=self.self_audit.run()
            if proposal is not None: self.queue.enqueue(proposal)
            return result
        except Exception:
            # Preserve the durable active claim even when logging itself fails.
            try: self.ledger.record(jid,"uncertain","reconcile active claim before replay")
            except Exception: pass
            raise

FactoryApp = RecoverableFactoryApp
_legacy_handler=make_handler

def make_handler(app):
    class SafeHandler(_legacy_handler(app)):
        def setup(self):
            self.request.settimeout(5)
            super().setup()
        def do_POST(self):
            if self.path!="/webhook":
                self._reply(404,{"error":"not found"}); return
            lengths=self.headers.get_all("Content-Length",[])
            if self.headers.get("Transfer-Encoding") is not None or len(lengths)!=1 or not lengths[0].isascii() or not lengths[0].isdigit() or len(lengths[0])>8:
                self._reply(400,{"error":"invalid framing"}); return
            length=int(lengths[0])
            if not 0<length<=MAX_WEBHOOK_BODY:
                self._reply(413,{"error":"body limit"}); return
            try: body=self.rfile.read(length)
            except (OSError,TimeoutError): return
            if len(body)!=length:
                self._reply(400,{"error":"incomplete body"}); return
            code,payload=app.webhook(self.headers,body)
            self._reply(code,payload)
        def do_GET(self):
            if self.path=="/recovery":
                try: self._reply(200,app.queue.recovery())
                except (OSError,ValueError): self._reply(503,{"error":"queue unavailable"})
            else: super().do_GET()
    return SafeHandler
