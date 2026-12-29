"""OCR intake: hash, OCR, trim, classify, file - before any AI sees it."""

import json
import os
import shutil
import tempfile
import unittest

from factory.adapters.ocr_intake import (
    TESSERACT,
    OcrIntake,
    classify,
    trim_text,
)


class _FakeRunner:
    def __init__(self, text="INVOICE TOTAL 42.00"):
        self.text = text
        self.called = []

    def __call__(self, path):
        self.called.append(path)
        return self.text


def _make(tmp, name, content):
    path = os.path.join(tmp, name)
    with open(path, "wb") as handle:
        handle.write(content)
    return path


class OcrIntakeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.inbox = os.path.join(self.tmp, "inbox")
        self.processed = os.path.join(self.tmp, "processed")
        os.makedirs(self.inbox)
        os.makedirs(self.processed)

    def _intake(self, runner=None):
        return OcrIntake(
            self.inbox,
            self.processed,
            runner=runner or _FakeRunner(),
        )

    def test_image_becomes_ocr_job_with_trimmed_text(self):
        _make(self.inbox, "scan.png", b"\x89PNG-fake")
        jobs = self._intake().preprocess_inbox()
        self.assertEqual(len(jobs), 1)
        job = jobs[0]
        self.assertTrue(job["_ocr"])
        self.assertIn("INVOICE", job["text"])
        self.assertLessEqual(len(job["text"]), 2000)

    def test_seen_hash_is_archived_without_a_new_job(self):
        _make(self.inbox, "a.png", b"same-bytes")
        self._intake().preprocess_inbox()
        _make(self.inbox, "b.png", b"same-bytes")
        jobs = self._intake().preprocess_inbox()
        self.assertEqual(jobs, [])

    def test_ocr_failure_sends_original_with_a_note(self):
        class _Broken:
            def __call__(self, path):
                raise OSError("tesseract missing")

        _make(self.inbox, "scan.png", b"\x89PNG-fake")
        jobs = self._intake(runner=_Broken()).preprocess_inbox()
        self.assertEqual(len(jobs), 1)
        self.assertIn("[OCR NOTE]", jobs[0]["text"])
        self.assertFalse(jobs[0]["_ocr"])
        # the original was kept, never silently dropped
        archived = os.listdir(os.path.join(self.processed, "attachments"))
        self.assertEqual(len(archived), 1)

    def test_job_json_files_pass_through_untouched(self):
        _make(self.inbox, "task.json", json.dumps(
            {"id": "t1", "text": "hello", "target": "generic"}).encode())
        jobs = self._intake().preprocess_inbox()
        self.assertEqual(jobs, [])

    def test_classify_by_name_and_text(self):
        self.assertEqual(classify("receipt.png", "TOTAL 5.00"), "receipt")
        self.assertEqual(classify("shot.png", "hello"), "screenshot")
        self.assertEqual(classify("note.txt", "hello"), "note")
        self.assertEqual(classify("mystery.xyz", "hello"), "unknown")

    def test_trim_strips_noise_and_caps(self):
        noisy = "\n\n\x0cnoise\r\n" + "x" * 3000
        out = trim_text(noisy)
        self.assertNotIn("\x0c", out)
        self.assertLessEqual(len(out), 2000)

    def test_real_tesseract_binary_exists(self):
        # The same lookup run_tesseract uses: the set path first, then the system's own.
        found = TESSERACT if os.path.exists(TESSERACT) else shutil.which("tesseract")
        self.assertTrue(found and os.access(found, os.X_OK), "tesseract is not installed")


if __name__ == "__main__":
    unittest.main()
