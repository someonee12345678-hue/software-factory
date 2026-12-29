"""Offline dependency candidate evidence check; never installs or authorizes.
Caller supplies independently authenticated inventory and policy. No live CVE lookup.
"""
import hashlib
import re

MAX_PACKAGES = 1024
MAX_BYTES = 32 * 1024 * 1024
NAME = re.compile(r"(?:@[a-z0-9][a-z0-9._-]*/)?[a-z0-9][a-z0-9._-]{0,100}\Z")
VERSION = re.compile(r"[0-9][0-9A-Za-z.+_-]{0,63}\Z")
DIGEST = re.compile(r"[a-f0-9]{64}\Z")
ECOSYSTEMS = {"npm","pypi","cargo"}
FIELDS = {"ecosystem","name","version","sha256","bytes","license","source","advisory","review"}
REGISTRIES = {"npm":"https://registry.npmjs.org/","pypi":"https://files.pythonhosted.org/","cargo":"https://static.crates.io/"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def identity(record):
    require(isinstance(record,dict) and set(record)==FIELDS,"invalid record")
    ecosystem, name, version = (record[k] for k in ("ecosystem","name","version"))
    require(isinstance(ecosystem,str) and ecosystem in ECOSYSTEMS and isinstance(name,str)
            and NAME.fullmatch(name) and (ecosystem=="npm" or "/" not in name)
            and isinstance(version,str) and VERSION.fullmatch(version),"invalid exact package identity")
    # Refuse alternate spellings of the same PyPI package.
    if ecosystem=="pypi":
        require(re.sub(r"[-_.]+","-",name)==name,"noncanonical PyPI name")
    return ecosystem,name,version


def assess(records, artifacts, trusted_reviews, allowed_licenses, max_bytes):
    """Compare package bytes to exact reviewed identity, no package extraction.
    Full transitive resolution, signature, malware, license and CVE truth must
    be supplied independently. A review is not authenticated by this function.
    """
    try:
        require(isinstance(records,list) and len(records)<=MAX_PACKAGES
                and isinstance(artifacts,dict) and isinstance(trusted_reviews,dict)
                and isinstance(allowed_licenses,(set,frozenset))
                and type(max_bytes) is int and 0<=max_bytes<=MAX_BYTES,"invalid inputs")
        seen, total = set(), 0
        for record in records:
            key=identity(record)
            require(key not in seen,"duplicate dependency")
            seen.add(key)
            source=record["source"]
            require(isinstance(source,str) and source.startswith(REGISTRIES[key[0]])
                    and not any(c.isspace() or c in "?#\\%" for c in source)
                    and all(part not in (".","..") for part in source.split("/")), "unexpected registry source")
            require(isinstance(record["sha256"],str) and DIGEST.fullmatch(record["sha256"])
                    and type(record["bytes"]) is int and 0<record["bytes"]<=max_bytes,"invalid package digest/size")
            require(isinstance(record["license"],str) and record["license"] in allowed_licenses
                    and record["advisory"]=="PASS" and isinstance(record["review"],str)
                    and bool(record["review"].strip()),"license/advisory/review not cleared")
            require(trusted_reviews.get(key)==record,"missing or changed trusted review")
            data=artifacts.get(key)
            require(isinstance(data,bytes) and len(data)==record["bytes"],"missing or wrong package bytes")
            total+=len(data)
            require(total<=max_bytes,"package byte budget exceeded")
            require(hashlib.sha256(data).hexdigest()==record["sha256"],"package digest mismatch")
        require(set(artifacts)==seen and set(trusted_reviews)==seen,"inventory mismatch")
        return {"status":"EVIDENCE MATCH","packages":len(seen),"bytes":total,"release_authorized":False,
                "advisory_authentication":"NOT CHECKED","dependency_closure":"NOT CHECKED"}
    except (ValueError,TypeError,KeyError,RecursionError):
        return {"status":"BLOCK","release_authorized":False,"reason":"dependency evidence invalid or incomplete"}
