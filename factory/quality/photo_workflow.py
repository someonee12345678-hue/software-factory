"""Photo Factory local raster candidate. No network, shell, AI, custom nodes or writes.

Call only from the authorized existing factory sandbox, with private source bytes.
The caller owns project/asset authorization, timeout/memory enforcement and release.
Pillow is optional; missing or failed backend blocks, not silent fallback.
"""
import hashlib
import io
import json
import re
import struct
import zlib

MAX_BYTES = 8 * 1024 * 1024
MAX_PIXELS = 4_000_000
MAX_SIDE = 4096
MAX_STEPS = 8
DIGEST = re.compile(r"[a-f0-9]{64}\Z")
SCOPE = re.compile(r"[A-Za-z0-9_.:-]{1,100}\Z")
PNG = b"\x89PNG\r\n\x1a\n"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def hash_bytes(raw):
    return hashlib.sha256(raw).hexdigest()


def dims(w, h):
    require(type(w) is int and type(h) is int and 0 < w <= MAX_SIDE and
            0 < h <= MAX_SIDE and w*h <= MAX_PIXELS, "image budget")
    return w, h


def png_info(raw):
    """Conservative PNG subset: noninterlaced 8-bit RGB/RGBA, simple text only.
    Reject unfamiliar color profiles, animation, trailing data, broken CRC, and
    compressed metadata before passing bytes to a native decoder.
    """
    require(isinstance(raw, bytes) and 45 <= len(raw) <= MAX_BYTES and raw.startswith(PNG), "PNG bytes")
    offset, count, header, seen_data, ended_data = 8, 0, None, False, False
    while offset + 12 <= len(raw):
        count += 1
        require(count <= 4096, "chunk count")
        size, kind = struct.unpack(">I4s",raw[offset:offset+8])
        end = offset + 12 + size
        require(end <= len(raw), "truncated chunk")
        data = raw[offset+8:end-4]
        crc = struct.unpack(">I",raw[end-4:end])[0]
        require(zlib.crc32(kind+data) == crc, "PNG CRC")
        if header is None:
            require(kind == b"IHDR" and size == 13, "missing IHDR")
            w,h,depth,color,compression,filter_type,interlace = struct.unpack(">IIBBBBB",data)
            dims(w,h)
            require(depth == 8 and color in (2,6) and compression == filter_type == interlace == 0, "unsupported PNG format")
            header = (w,h,"RGB" if color==2 else "RGBA")
        elif kind == b"IDAT":
            require(not ended_data, "nonconsecutive IDAT")
            seen_data = True
        elif kind == b"tEXt":
            require(size <= 4096 and b"\0" in data, "text metadata")
            if seen_data:
                ended_data = True
        elif kind == b"IEND":
            require(size == 0 and seen_data and end == len(raw), "invalid end")
            return header
        else:
            raise ValueError("unsupported PNG chunk")
        offset = end
    raise ValueError("missing IEND")


def plan(job, source, expected_project):
    """Validate a fixed recipe without invoking an image decoder."""
    require(isinstance(job,dict) and set(job)=={"version","project","asset_sha256","operations"}, "job fields")
    require(type(job["version"]) is int and job["version"]==1, "version")
    require(isinstance(expected_project,str) and SCOPE.fullmatch(expected_project) and
            job["project"]==expected_project, "project scope")
    require(isinstance(job["asset_sha256"],str) and DIGEST.fullmatch(job["asset_sha256"]), "asset digest")
    w,h,mode=png_info(source)
    require(hash_bytes(source)==job["asset_sha256"], "asset changed")
    steps=job["operations"]
    require(isinstance(steps,list) and 1 <= len(steps) <= MAX_STEPS, "operation count")
    for step in steps:
        require(isinstance(step,dict) and isinstance(step.get("op"),str), "operation")
        op=step["op"]
        if op=="crop":
            require(set(step)=={"op","x","y","width","height"}, "crop fields")
            x,y,nw,nh=(step[k] for k in ("x","y","width","height"))
            dims(nw,nh)
            require(type(x) is int and type(y) is int and x>=0 and y>=0 and x+nw<=w and y+nh<=h, "crop bounds")
            w,h=nw,nh
        elif op=="resize":
            require(set(step)=={"op","width","height"}, "resize fields")
            w,h=dims(step["width"],step["height"])
        elif op=="rotate":
            require(set(step)=={"op","degrees"} and type(step["degrees"]) is int and
                    step["degrees"] in (90,180,270), "rotation")
            if step["degrees"] in (90,270):
                w,h=h,w
        elif op in ("brightness","contrast"):
            require(set(step)=={"op","percent"} and type(step["percent"]) is int and
                    0<=step["percent"]<=200, "adjustment")
        else:
            raise ValueError("unapproved operation")
    recipe=json.dumps(job,sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii")
    return {"width":w,"height":h,"mode":mode,"recipe_sha256":hash_bytes(recipe)}


def render(job, source, expected_project):
    """Returns output bytes and evidence only, never publish permission."""
    try:
        # Copy logical plan by JSON roundtrip only after strict type/size validation.
        info=plan(job,source,expected_project)
        stable=json.loads(json.dumps(job,sort_keys=True,separators=(",",":")))
        require(plan(stable,source,expected_project)==info,"recipe mutated")
        from PIL import Image, ImageEnhance, __version__
        with Image.open(io.BytesIO(source),formats=["PNG"]) as opened:
            require((opened.width,opened.height,opened.mode)==png_info(source), "decoder disagreement")
            opened.load()
            image=Image.frombytes(opened.mode,opened.size,opened.tobytes())
        for step in stable["operations"]:
            op=step["op"]
            if op=="crop":
                x,y=step["x"],step["y"]
                image=image.crop((x,y,x+step["width"],y+step["height"]))
            elif op=="resize":
                image=image.resize((step["width"],step["height"]),Image.Resampling.LANCZOS)
            elif op=="rotate":
                image=image.transpose({90:Image.Transpose.ROTATE_90,180:Image.Transpose.ROTATE_180,270:Image.Transpose.ROTATE_270}[step["degrees"]])
            else:
                alpha=image.getchannel("A") if image.mode=="RGBA" else None
                rgb=image.convert("RGB")
                enhance=ImageEnhance.Brightness if op=="brightness" else ImageEnhance.Contrast
                image=enhance(rgb).enhance(step["percent"]/100)
                if alpha is not None:
                    image.putalpha(alpha)
        require((image.width,image.height,image.mode)==(info["width"],info["height"],info["mode"]), "output dimensions/mode")
        # Build new pixel-only image; no source metadata copied to output.
        clean=Image.frombytes(image.mode,image.size,image.tobytes())
        buf=io.BytesIO()
        clean.save(buf,format="PNG",compress_level=6)
        raw=buf.getvalue()
        require(png_info(raw)==(image.width,image.height,image.mode),"output verification")
        with Image.open(io.BytesIO(raw),formats=["PNG"]) as checked:
            checked.load()
            require(checked.tobytes()==clean.tobytes() and not checked.info,"output pixel/metadata check")
        return {"status":"EVIDENCE MATCH","release_authorized":False,"output":raw,
                "receipt":{"project":expected_project,"source_sha256":hash_bytes(source),
                           "output_sha256":hash_bytes(raw),"pixel_sha256":hash_bytes(clean.tobytes()),
                           "output_bytes":len(raw),"backend":"Pillow "+__version__,**info,
                           "metadata":"source text stripped","network":"none invoked"}}
    except (ValueError,TypeError,KeyError,OverflowError,OSError,ImportError,RuntimeError,MemoryError,RecursionError):
        return {"status":"BLOCK","release_authorized":False,"reason":"invalid recipe/source, decoder unavailable or failed"}
