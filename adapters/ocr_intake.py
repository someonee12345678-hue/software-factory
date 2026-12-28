"""Local OCR intake: documents and screenshots never reach an AI raw.

Pipeline per dropped file: hash -> OCR (tesseract, offline) -> trim to the
relevant plain text -> classify -> file it as a normal Factory job.  On OCR
failure the original file is kept and sent onward WITH a note - never
silently dropped.
"""

import hashlib
import json
import os
import re
import shutil
import subprocess

TESSERACT = os.environ.get(
    "TESSERACT_BIN",
    "/data/data/com.termux/files/usr/bin/tesseract",
)

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".tif", ".webp", ".pbm"}
DOC_EXTS = {".pdf", ".txt", ".md", ".csv", ".log"}

_KEYWORDS = (
    ("receipt", ("total", "amount due", "subtotal", "receipt")),
    ("invoice", ("invoice", "due date", "bill to")),
    ("screenshot", ("http", "settings", "menu", "error")),
    ("document", ("dear", "sincerely", "page ", "subject:")),
)


def run_tesseract(path: str, binary: str = TESSERACT) -> str:
    """Run tesseract offline; raise on failure so the caller can fall back."""
    if not os.path.exists(binary):
        binary = "tesseract"
    result = subprocess.run(
        [binary, path, "stdout"],
        capture_output=True,
        text=True,
        timeout=120,
    )
    if result.returncode != 0:
        raise RuntimeError("tesseract failed: %s" % result.stderr.strip()[:200])
    return result.stdout


def trim_text(text: str, max_chars: int = 2000) -> str:
    """Strip OCR noise and keep the relevant plain text."""
    cleaned = re.sub(r"[^\x20-\x7e\n\t]", " ", text)
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in cleaned.splitlines()]
    lines = [line for line in lines if line]
    out, used = [], 0
    for line in lines:
        if used + len(line) + 1 > max_chars:
            out.append("... [trimmed]")
            break
        out.append(line)
        used += len(line) + 1
    return "\n".join(out)


def classify(filename: str, text: str) -> str:
    """Classify an intake file from its name and (OCR'd) content."""
    ext = os.path.splitext(filename)[1].lower()
    haystack = (filename + " " + text[:2000]).lower()
    if "receipt" in haystack or "invoice" in haystack:
        return "receipt" if "receipt" in haystack else "invoice"
    for label, words in _KEYWORDS:
        if any(word in haystack for word in words):
            return label
    if ext in IMAGE_EXTS:
        return "screenshot"
    if ext == ".pdf":
        return "document"
    if ext in DOC_EXTS:
        return "note"
    return "unknown"


class OcrIntake:
    """Pre-processes everything dropped into the inbox before any bot sees it."""

    def __init__(self, inbox: str, processed: str, runner=None,
                 enabled: bool = True, max_chars: int = 2000):
        self._inbox = inbox
        self._attachments = os.path.join(processed, "attachments")
        self._runner = runner or run_tesseract
        self._enabled = enabled
        self._max_chars = max_chars
        self._seen_path = os.path.join(processed, "seen_hashes.txt")
        self._seen = set()
        try:
            with open(self._seen_path, encoding="utf-8") as handle:
                self._seen = {line.strip() for line in handle if line.strip()}
        except OSError:
            pass
        os.makedirs(self._attachments, exist_ok=True)

    def preprocess_inbox(self) -> list:
        """Turn non-job files in the inbox into job JSONs; return the new jobs."""
        if not self._enabled:
            return []
        jobs = []
        for name in sorted(os.listdir(self._inbox)):
            path = os.path.join(self._inbox, name)
            if not os.path.isfile(path):
                continue
            if self._is_job_json(path):
                continue
            job = self._process(name, path)
            if job is not None:
                jobs.append(job)
                out = os.path.join(self._inbox, job["id"] + ".json")
                with open(out, "w", encoding="utf-8") as handle:
                    json.dump(job, handle, sort_keys=True)
        return jobs

    def _is_job_json(self, path: str) -> bool:
        try:
            with open(path, "rb") as handle:
                data = json.loads(handle.read().decode("utf-8"))
        except (ValueError, UnicodeDecodeError, OSError):
            return False
        return isinstance(data, dict) and "id" in data and "text" in data

    def _process(self, name: str, path: str):
        with open(path, "rb") as handle:
            raw = handle.read()
        digest = hashlib.sha256(raw).hexdigest()
        if digest in self._seen:
            self._archive(name, path)
            return None
        self._seen.add(digest)
        self._remember(digest)
        try:
            text = trim_text(self._runner(path), self._max_chars)
            if not text.strip():
                raise RuntimeError("no readable text")
            note = ""
        except (RuntimeError, OSError, ValueError, subprocess.SubprocessError):
            text = ""
            note = ("OCR failed for %s (sha256 %s); original file kept at %s"
                    % (name, digest[:12], self._attachments))
        category = classify(name, text)
        self._archive(name, path)
        job_id = "ocr-%s" % digest[:12]
        body = text if not note else (
            "[OCR NOTE] %s\n\nOriginal text was unreadable; see the file."
            % note
        )
        return {
            "id": job_id,
            "text": body or "[OCR NOTE] empty document",
            "target": "generic",
            "_hash": digest,
            "_source_file": name,
            "_class": category,
            "_ocr": not note,
        }

    def _archive(self, name: str, path: str) -> None:
        dest = os.path.join(self._attachments, name)
        if os.path.exists(dest):
            base, ext = os.path.splitext(name)
            dest = os.path.join(
                self._attachments,
                "%s-%s%s" % (base, hashlib.sha256(name.encode()).hexdigest()[:8], ext),
            )
        shutil.move(path, dest)

    def _remember(self, digest: str) -> None:
        """Persist the seen hash so dedup survives restarts."""
        try:
            with open(self._seen_path, "a", encoding="utf-8") as handle:
                handle.write(digest + "\n")
        except OSError:
            pass
