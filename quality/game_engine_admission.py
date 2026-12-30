"""First Game Factory admission: exact official Godot Linux binary, isolated staging.
No global install, game publishing, credential access, or activation.
"""
import hashlib
import json
import pathlib
import re
import shutil
import sys
import urllib.request
import zipfile

TAG = "4.8-stable"
NAME = "Godot_v4.8-stable_linux.x86_64"
ASSET = NAME + ".zip"
API = "https://api.github.com/repos/godotengine/godot-builds/releases/tags/" + TAG
URL = "https://github.com/godotengine/godot-builds/releases/download/" + TAG + "/" + ASSET
BINARY_SHA = "282e94c68452b889e85f8ce42bc08ddc3bab8fce0633c567ddd4856c02e1942a"
MAX_ZIP = 160 * 1024 * 1024
MAX_BINARY = 200 * 1024 * 1024


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def select_asset(data):
    require(data.get("tag_name") == TAG and data.get("draft") is False
            and data.get("prerelease") is False, "wrong release")
    assets = [x for x in data["assets"] if x.get("name") == ASSET]
    require(len(assets) == 1, "ambiguous asset")
    asset = assets[0]
    require(asset.get("browser_download_url") == URL, "wrong asset URL")
    digest = asset.get("digest", "")
    require(isinstance(digest, str) and re.fullmatch("sha256:[a-f0-9]{64}", digest), "missing release digest")
    size = asset.get("size")
    require(type(size) is int and 0 < size <= MAX_ZIP, "invalid asset size")
    return digest[7:], size


def extract(archive, target, expected=BINARY_SHA):
    """Extract exactly one known member; do not extract arbitrary archive paths."""
    with zipfile.ZipFile(archive) as z:
        members = [x for x in z.infolist() if x.filename == NAME]
        require(len(members) == 1, "missing or duplicate binary")
        info = members[0]
        require(0 < info.file_size <= MAX_BINARY, "invalid binary size")
        with z.open(info) as src, target.open("xb") as dst:
            shutil.copyfileobj(src, dst, length=1024*1024)
    if sha(target) != expected:
        target.unlink()
        raise ValueError("binary checksum mismatch")
    target.chmod(0o700)


def fetch(target):
    require(not target.exists(), "target exists")
    target.mkdir(mode=0o700)
    try:
        req = urllib.request.Request(API, headers={"Accept":"application/vnd.github+json","User-Agent":"Factory-admission"})
        with urllib.request.urlopen(req, timeout=20) as r:
            data = json.loads(r.read(4*1024*1024))
        digest, size = select_asset(data)
        archive = target / ASSET
        with urllib.request.urlopen(URL, timeout=40) as r, archive.open("xb") as f:
            remaining = size
            while remaining:
                chunk = r.read(min(1024*1024, remaining))
                require(bool(chunk), "truncated download")
                f.write(chunk)
                remaining -= len(chunk)
            require(not r.read(1), "overlong download")
        require(sha(archive) == digest, "archive checksum mismatch")
        extract(archive, target / NAME)
        return {"status":"STAGED_NOT_LIVE","engine":"Godot","tag":TAG,"archive_sha256":digest,
                "binary_sha256":BINARY_SHA,"source":URL,"activation_authorized":False}
    except BaseException:
        shutil.rmtree(target)
        raise


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: game_engine_admission.py fresh-target")
    print(json.dumps(fetch(pathlib.Path(sys.argv[1])),sort_keys=True))
