"""Deterministic caption assembler. Does not transcribe or verify speech.
A separately approved reader must authenticate the supplied word record.
No HTML/JS, remote resources or player control commands are accepted as captions.
"""
import hashlib
import json
import re
import unicodedata

SHA=re.compile(r"[a-f0-9]{64}\Z")
SCOPE=re.compile(r"[A-Za-z0-9_.:-]{1,100}\Z")
MAX_WORDS=2000
MAX_DURATION=600000


def require(ok):
    if not ok:
        raise ValueError("invalid caption input")


def stamp(ms):
    sec,ms=divmod(ms,1000)
    minute,sec=divmod(sec,60)
    hour,minute=divmod(minute,60)
    return f"{hour:02}:{minute:02}:{sec:02}.{ms:03}"


def canonical(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8")


def build(record,groups,expected_project,expected_media_sha256,expected_record_sha256):
    """Group consecutive word IDs; no rewriting, omissions, overlaps or insertion.
    A valid record is structural evidence, not recognition accuracy or consent.
    """
    try:
        require(isinstance(record,dict) and set(record)=={"version","project","media_sha256","duration_ms","words"})
        require(type(record["version"]) is int and record["version"]==1)
        require(isinstance(expected_project,str) and SCOPE.fullmatch(expected_project) and record["project"]==expected_project)
        require(isinstance(expected_media_sha256,str) and SHA.fullmatch(expected_media_sha256)
                and record["media_sha256"]==expected_media_sha256)
        require(isinstance(expected_record_sha256,str) and SHA.fullmatch(expected_record_sha256))
        duration=record["duration_ms"]
        words=record["words"]
        require(type(duration) is int and 0<duration<=MAX_DURATION and isinstance(words,list) and 0<len(words)<=MAX_WORDS)
        previous=0
        for index,word in enumerate(words):
            require(isinstance(word,dict) and set(word)=={"id","start_ms","end_ms","text"})
            start,end,value=word["start_ms"],word["end_ms"],word["text"]
            require(type(word["id"]) is int and word["id"]==index and type(start) is int and type(end) is int
                    and previous<=start<end<=duration)
            require(isinstance(value,str) and 0<len(value)<=64 and not any(c.isspace() or unicodedata.category(c).startswith("C")
                        or c in "<>&" for c in value))
            previous=end
        digest=hashlib.sha256(canonical(record)).hexdigest()
        require(digest==expected_record_sha256)
        require(isinstance(groups,list) and 0<len(groups)<=MAX_WORDS)
        cues=["WEBVTT",""]
        cursor=0
        for group in groups:
            require(isinstance(group,list) and 1<=len(group)<=12 and all(type(x) is int for x in group)
                    and group==list(range(cursor,cursor+len(group))) and group[-1]<len(words))
            span=[words[i] for i in group]
            start,end=span[0]["start_ms"],span[-1]["end_ms"]
            text=" ".join(w["text"] for w in span)
            require(len(text)<=84 and end-start<=8000)
            cues.extend([f"{stamp(start)} --> {stamp(end)}",text,""])
            cursor+=len(group)
        require(cursor==len(words))
        data=("\n".join(cues)+"\n").encode("utf-8")
        return {"status":"EVIDENCE MATCH","webvtt":data,"record_sha256":digest,"media_sha256":expected_media_sha256,
                "caption_sha256":hashlib.sha256(data).hexdigest(),"word_count":cursor,
                "speech_accuracy":"NOT CHECKED","release_authorized":False}
    except (ValueError,TypeError,KeyError,UnicodeError,RecursionError,OverflowError):
        return {"status":"BLOCK","release_authorized":False}
