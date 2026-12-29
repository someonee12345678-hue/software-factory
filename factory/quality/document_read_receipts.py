"""Offline page-level extraction comparison. No OCR engine invocation or release.
Caller supplies original and ordered page renders from a trusted renderer, and
two independent extraction runs. This validates bindings, not renderer completeness,
engine identity/authenticity, legal meaning, or model attention.
"""
import hashlib
import re

MAX_PAGES = 1000
MAX_SOURCE = 64 * 1024 * 1024
MAX_TEXT = 256 * 1024
MAX_TOTAL_TEXT = 16 * 1024 * 1024
LABEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}\Z")
RECEIPT = {"version", "run", "engine", "engine_version", "original_sha256", "pages"}
PAGE = {"number", "page_sha256", "text", "text_sha256", "status"}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def insist(ok):
    if not ok:
        raise ValueError("invalid extraction evidence")


def label(value):
    return isinstance(value, str) and LABEL.fullmatch(value) is not None


def text_bytes(value):
    insist(isinstance(value, str) and len(value) <= MAX_TEXT)
    result = value.encode("utf-8", errors="strict")
    insist(len(result) <= MAX_TEXT and "\x00" not in value)
    return result


def validate(original, renders, receipt):
    insist(isinstance(receipt, dict) and set(receipt) == RECEIPT)
    insist(type(receipt["version"]) is int and receipt["version"] == 1)
    insist(all(label(receipt[k]) for k in ("run","engine","engine_version")))
    insist(receipt["original_sha256"] == sha(original))
    pages = receipt["pages"]
    insist(isinstance(pages, list) and len(pages) == len(renders))
    result = []
    total = 0
    for number, (render, page) in enumerate(zip(renders, pages), 1):
        insist(isinstance(page, dict) and set(page) == PAGE)
        insist(type(page["number"]) is int and page["number"] == number)
        insist(page["page_sha256"] == sha(render))
        raw = text_bytes(page["text"])
        total += len(raw)
        insist(total <= MAX_TOTAL_TEXT and page["text_sha256"] == sha(raw))
        # An empty extracted page is never evidence that the physical page is
        # blank. A reviewer must separately adjudicate the blank page.
        insist(page["status"] == "EXTRACTED" and bool(raw.strip()))
        result.append(raw)
    return result


def assess(original, renders, left, right, reference=None):
    """Reference, if supplied, is a caller-provided independent ordered text oracle.
    Even exact agreement with it is not a legal release or proof of authenticity.
    No raw document text appears in the result.
    """
    denied = {"status":"BLOCK", "release_authorized":False,
              "meaning":"NOT CHECKED", "renderer_completeness":"NOT CHECKED",
              "reader_identity":"NOT CHECKED", "reference_authenticity":"NOT CHECKED"}
    try:
        insist(isinstance(original, bytes) and 0 < len(original) <= MAX_SOURCE)
        insist(isinstance(renders, (tuple,list)) and 0 < len(renders) <= MAX_PAGES)
        insist(all(isinstance(r, bytes) and 0 < len(r) <= MAX_SOURCE for r in renders))
        insist(sum(map(len,renders)) <= MAX_SOURCE)
        a = validate(original, renders, left)
        b = validate(original, renders, right)
        insist(left["run"] != right["run"] and left["engine"] != right["engine"])
        expected = None
        if reference is not None:
            insist(isinstance(reference, (tuple,list)) and len(reference) == len(renders))
            expected = [text_bytes(value) for value in reference]
            insist(sum(map(len,expected)) <= MAX_TOTAL_TEXT and all(x.strip() for x in expected))
        records = []
        for i, (first, second) in enumerate(zip(a,b)):
            match = first == second
            ref = "NOT CHECKED" if expected is None else (
                "MATCH" if first == second == expected[i] else "MISMATCH")
            records.append({"page":i+1,"agreement":"MATCH" if match else "MISMATCH",
                            "reference":ref})
        bad = [r["page"] for r in records if r["agreement"] == "MISMATCH" or r["reference"] == "MISMATCH"]
        return {**denied, "status":("BLOCK" if bad else
                "AGREEMENT ONLY" if expected is None else "MATCHES SUPPLIED REFERENCE"),
                "pages":records, "held_pages":bad}
    except (ValueError, TypeError, KeyError, UnicodeError, OverflowError):
        return {**denied, "reason":"missing, malformed or mismatched page evidence"}


def exact_quote(text, start, end, quote):
    """Check a literal slice of caller-supplied extracted text, using codepoint
    offsets (not byte offsets); does NOT assert that the text is faithful to paper.
    No whitespace folding, fuzzy matching, or Unicode normalization.
    """
    try:
        text_bytes(text)
        text_bytes(quote)
        return (type(start) is int and type(end) is int and
                0 <= start < end <= len(text) and text[start:end] == quote)
    except (ValueError, UnicodeError, TypeError):
        return False
