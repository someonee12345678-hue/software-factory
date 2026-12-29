"""The factory's single folder-watch gate."""

from ..adapters.ocr_intake import OcrIntake
from ..adapters.watcher import FolderWatcher


class FolderWatchLane:
    def __init__(self, config, queue, ledger, intake=None):
        watch = config.get("watcher", {})
        ocr_cfg = watch.get("ocr", {})
        self._watcher = FolderWatcher(
            watch.get("inbox", "data/inbox"),
            watch.get("processed", "data/processed"),
            watch.get("quarantine", "data/quarantine"),
            watch.get("debounce_seconds", 0.2),
        )
        self._intake = intake or OcrIntake(
            watch.get("inbox", "data/inbox"),
            watch.get("processed", "data/processed"),
            runner=ocr_cfg.get("runner"),
            enabled=ocr_cfg.get("enabled", True),
        )
        self._queue = queue
        self._ledger = ledger

    def poll_once(self):
        taken = 0
        # Local OCR intake first: dropped documents/screenshots become jobs
        # before any bot sees them (SPEC 0.9.10 item 13).
        for job in self._intake.preprocess_inbox():
            self._ledger.record(
                job["id"],
                "ocr-intake",
                "class=%s source=%s"
                % (job.get("_class", "unknown"), job.get("_source_file", "-")),
            )
        for job in self._watcher.scan():
            job.setdefault("target", "generic")
            ticket = self._queue.enqueue(job)
            self._ledger.record(
                job["id"],
                "queued",
                "folder gate, position %d, eta %.1fs"
                % (
                    ticket["position"],
                    ticket["eta_seconds"],
                ),
            )
            taken += 1
        return taken


# Durable single-gate implementation; legacy source retained for review.
from .durable_intake import DurableFolderLane as FolderWatchLane
