"""Check structured model output against a caller-selected, trusted text packet.
No model or document reader invoked. Exact text/value binding does not establish
legal meaning, source authenticity, current law, or completeness.
"""
import datetime
import hashlib
import json
import re

MAX_PACKET = 8 * 1024 * 1024
MAX_CLAIMS = 512
MAX_SOURCE_CHARS = 256 * 1024
MAX_OUTPUT = 1024 * 1024
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}\Z")
SHA = re.compile(r"[a-f0-9]{64}\Z")
CAD = re.compile(r"CAD (-?)(0|[1-9][0-9]{0,12})\.([0-9]{2})\Z",re.ASCII)
DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}\Z",re.ASCII)
UTC = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z\Z",re.ASCII)
RECORD = {"scope","source_id","original_sha256","page","text","text_sha256"}
CLAIM = {"id","source_id","original_sha256","page","text_sha256","start","end","quote","kind","value"}


def require(ok):
    if not ok:
        raise ValueError("invalid claim evidence")


def matches(pattern, value):
    return isinstance(value,str) and pattern.fullmatch(value) is not None


def encoded(text, limit):
    require(isinstance(text,str) and len(text)<=limit and "\x00" not in text)
    raw=text.encode("utf-8","strict")
    require(len(raw)<=limit)
    return raw


def unique_pairs(pairs):
    result={}
    for k,v in pairs:
        require(k not in result)
        result[k]=v
    return result


def parse(raw):
    require(isinstance(raw,bytes) and 0<len(raw)<=MAX_OUTPUT)
    return json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique_pairs,
                      parse_constant=lambda x: require(False))


def typed_literal(kind, quote):
    if kind=="verbatim":
        return quote
    if kind=="cad_cents":
        match=CAD.fullmatch(quote)
        require(match is not None)
        sign,whole,fraction=match.groups()
        cents=int(whole)*100+int(fraction)
        require(not (sign and cents==0))  # negative zero is ambiguous input
        return -cents if sign else cents
    if kind=="iso_date":
        require(matches(DATE,quote))
        return datetime.date.fromisoformat(quote).isoformat()
    if kind=="utc_instant":
        require(matches(UTC,quote))
        # UTC only; no guess about local DST fold, missing offset, or named zone.
        stamp=datetime.datetime.fromisoformat(quote[:-1]+"+00:00")
        return stamp.isoformat(timespec="seconds").replace("+00:00","Z")
    raise ValueError("unknown claim type")


def evaluate(scope, records, response_bytes):
    blocked={"status":"BLOCK","release_authorized":False,"meaning":"NOT CHECKED",
             "authority_and_date_in_force":"NOT CHECKED","source_authenticity":"NOT CHECKED"}
    try:
        require(matches(ID,scope) and isinstance(records,list) and 0<len(records)<=MAX_CLAIMS)
        index={}
        total=0
        # Pin identity and version per source, not merely a similar title.
        versions={}
        for record in records:
            require(isinstance(record,dict) and set(record)==RECORD and record["scope"]==scope)
            require(matches(ID,record["source_id"]) and matches(SHA,record["original_sha256"]) and
                    matches(SHA,record["text_sha256"]) and type(record["page"]) is int and 0<record["page"]<=100000)
            raw=encoded(record["text"],MAX_SOURCE_CHARS);total+=len(raw)
            require(total<=MAX_PACKET and hashlib.sha256(raw).hexdigest()==record["text_sha256"])
            require(versions.setdefault(record["source_id"],record["original_sha256"])==record["original_sha256"])
            key=(record["source_id"],record["page"])
            require(key not in index)
            index[key]=record
        data=parse(response_bytes)
        require(isinstance(data,dict) and set(data)=={"version","scope","claims"} and
                type(data["version"]) is int and data["version"]==1 and data["scope"]==scope)
        claims=data["claims"]
        require(isinstance(claims,list) and 0<len(claims)<=MAX_CLAIMS)
        seen=set()
        for claim in claims:
            require(isinstance(claim,dict) and set(claim)==CLAIM and matches(ID,claim["id"]) and claim["id"] not in seen)
            seen.add(claim["id"])
            require(matches(ID,claim["source_id"]) and type(claim["page"]) is int)
            record=index.get((claim["source_id"],claim["page"]))
            require(record is not None and claim["original_sha256"]==record["original_sha256"] and
                    claim["text_sha256"]==record["text_sha256"])
            first,last=claim["start"],claim["end"]
            require(type(first) is int and type(last) is int and 0<=first<last<=len(record["text"]))
            quote=claim["quote"]
            encoded(quote,MAX_SOURCE_CHARS)
            require(record["text"][first:last]==quote and bool(quote.strip()))
            if claim["kind"] != "verbatim":
                # Do not accept a valid-looking prefix of a longer number,
                # identifier or timestamp. Conservative separators only.
                allowed_left=" \t\r\n,;:([{"
                allowed_right=" \t\r\n,;)]}!?"
                require(first==0 or record["text"][first-1] in allowed_left)
                require(last==len(record["text"]) or record["text"][last] in allowed_right)
            expected=typed_literal(claim["kind"],quote)
            require(type(claim["value"]) is type(expected) and claim["value"]==expected)
        return {**blocked,"status":"EXACT LITERALS MATCH","claim_count":len(claims)}
    except (ValueError,TypeError,KeyError,UnicodeError,OverflowError,RecursionError):
        return {**blocked,"reason":"invalid, ambiguous or unbound structured evidence"}
