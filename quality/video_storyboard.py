"""Bounded silent storyboard renderer for Photo Factory; no music, cloud or user files.

Input assets are exact-size raw RGB24 bytes, not compressed files or paths.
The existing authorized factory runner must enforce sandbox, project scope,
CPU/memory/time permissions and independent release. No service or queue here.
"""
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from fractions import Fraction
from pathlib import Path

MAX_FRAMES=120
MAX_INPUT=32*1024*1024
MAX_OUTPUT=16*1024*1024
MAX_SHOTS=32
SCOPE=re.compile(r"[A-Za-z0-9_.:-]{1,100}\Z")
SHA=re.compile(r"[a-f0-9]{64}\Z")
FPS={12,15,24,25,30}


def require(condition,reason):
    if not condition:
        raise ValueError(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def plan(job,assets,expected_project):
    require(isinstance(job,dict) and set(job)=={"version","project","width","height","fps","shots"},"job fields")
    require(type(job["version"]) is int and job["version"]==1,"version")
    require(isinstance(expected_project,str) and SCOPE.fullmatch(expected_project) and job["project"]==expected_project,"scope")
    w,h,fps=job["width"],job["height"],job["fps"]
    require(type(w) is int and type(h) is int and 16<=w<=1280 and 16<=h<=720 and not(w%2 or h%2),"dimensions")
    require(type(fps) is int and fps in FPS,"fps")
    shots=job["shots"]
    require(isinstance(shots,list) and 0<len(shots)<=MAX_SHOTS and isinstance(assets,dict),"shots/assets")
    total=0
    expected=set()
    for shot in shots:
        require(isinstance(shot,dict) and set(shot)=={"asset_sha256","frames"},"shot fields")
        digest,frames=shot["asset_sha256"],shot["frames"]
        require(isinstance(digest,str) and SHA.fullmatch(digest) and type(frames) is int and frames>0,"shot data")
        expected.add(digest)
        total+=frames
        require(total<=MAX_FRAMES and total<=fps*8 and total*w*h*3<=MAX_INPUT,"timeline budget")
    require(set(assets)==expected,"missing or extra assets")
    for digest in expected:
        raw=assets[digest]
        require(isinstance(raw,bytes) and len(raw)==w*h*3 and sha(raw)==digest,"asset length/digest")
    recipe=json.dumps(job,sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii")
    return {"width":w,"height":h,"fps":fps,"frames":total,"recipe_sha256":sha(recipe),
            "input_bytes":total*w*h*3}


def verify_probe(meta,expected):
    """Exact stream/codec/dimension/frame/rate conditions. No quality guarantee."""
    require(isinstance(meta,dict) and isinstance(meta.get("streams"),list) and len(meta["streams"])==1,"unexpected streams")
    s=meta["streams"][0]
    require(isinstance(s,dict) and s.get("codec_type")=="video" and s.get("codec_name")=="h264"
            and s.get("pix_fmt")=="yuv420p","codec or pixel format")
    require(type(s.get("width")) is int and type(s.get("height")) is int and
            (s["width"],s["height"])==(expected["width"],expected["height"]),"dimensions")
    require(s.get("nb_read_frames")==str(expected["frames"]),"frame count")
    require(isinstance(s.get("avg_frame_rate"),str) and Fraction(s["avg_frame_rate"])==expected["fps"],"frame rate")
    require(isinstance(s.get("time_base"),str) and type(s.get("duration_ts")) is int and
            Fraction(s["time_base"])*s["duration_ts"]==Fraction(expected["frames"],expected["fps"]),"stream duration")
    require(isinstance(meta.get("format"),dict) and isinstance(meta["format"].get("format_name"),str)
            and "mp4" in meta["format"]["format_name"].split(","),"container")
    return True


def render(job,assets,expected_project):
    """Render fixed recipe to private temporary file; output bytes only on pass."""
    try:
        info=plan(job,assets,expected_project)
        stable=json.loads(json.dumps(job,sort_keys=True,separators=(",",":")))
        require(plan(stable,assets,expected_project)==info,"recipe changed")
        ffmpeg,ffprobe=shutil.which("ffmpeg"),shutil.which("ffprobe")
        require(ffmpeg and ffprobe,"native backend unavailable")
        frames=b"".join(assets[s["asset_sha256"]]*s["frames"] for s in stable["shots"])
        require(len(frames)==info["input_bytes"],"unexpected input length")
        # Revalidate aggregate and asset identity, no model or arbitrary arguments.
        require(plan(stable,assets,expected_project)==info,"source changed")
        with tempfile.TemporaryDirectory(prefix="factory-silent-video-") as work:
            dest=Path(work)/"clip.mp4"
            cmd=[ffmpeg,"-nostdin","-v","error","-protocol_whitelist","file,pipe",
                 "-f","rawvideo","-pixel_format","rgb24","-video_size",f"{info['width']}x{info['height']}",
                 "-framerate",str(info["fps"]),"-i","pipe:0","-map","0:v:0","-an","-sn","-dn",
                 "-map_metadata","-1","-map_chapters","-1","-c:v","libx264","-pix_fmt","yuv420p",
                 "-threads","1","-filter_threads","1","-preset","fast","-crf","18","-fflags","+bitexact",
                 "-flags:v","+bitexact","-frames:v",str(info["frames"]),"-fs",str(MAX_OUTPUT),
                 "-movflags","+faststart","-f","mp4",str(dest)]
            subprocess.run(cmd,input=frames,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,check=True,timeout=25)
            require(0<dest.stat().st_size<=MAX_OUTPUT,"output size")
            probe=subprocess.run([ffprobe,"-v","error","-protocol_whitelist","file,pipe","-count_frames",
                                  "-show_entries","stream=codec_type,codec_name,pix_fmt,width,height,nb_read_frames,avg_frame_rate,time_base,duration_ts:format=format_name",
                                  "-of","json",str(dest)],capture_output=True,check=True,timeout=20)
            require(len(probe.stdout)<=65536,"probe size")
            verify_probe(json.loads(probe.stdout),info)
            # Decode again through a separate native invocation; verify exact frame-byte count.
            dec=subprocess.run([ffmpeg,"-nostdin","-v","error","-protocol_whitelist","file,pipe","-i",str(dest),
                                "-map","0:v:0","-an","-f","rawvideo","-pix_fmt","rgb24","-threads","1","pipe:1"],
                               capture_output=True,check=True,timeout=20)
            require(len(dec.stdout)==info["input_bytes"],"decoded frame count mismatch")
            # Measure absolute pixel error for each shot (lossy H.264, no exactness claim).
            frame_size=info["width"]*info["height"]*3
            offset,metrics=0,[]
            for shot in stable["shots"]:
                length=frame_size*shot["frames"]
                src=frames[offset:offset+length]
                out=dec.stdout[offset:offset+length]
                # Report integer milli-level MAE and worst frame to catch single-shot substitution.
                errors=[]
                for start in range(0,length,frame_size):
                    a,b=src[start:start+frame_size],out[start:start+frame_size]
                    errors.append(1000*sum(abs(x-y) for x,y in zip(a,b))//frame_size)
                maxerr=max(errors)
                # Conservative local candidate policy, calibrated on synthetic frames only.
                require(maxerr<=20000,"shot pixel error exceeds candidate threshold")
                metrics.append({"asset_sha256":shot["asset_sha256"],"frames":shot["frames"],"worst_frame_mae_milli":maxerr})
                offset+=length
            output=dest.read_bytes()
            require(0<len(output)<=MAX_OUTPUT,"output bytes")
        return {"status":"EVIDENCE MATCH","output":output,"release_authorized":False,
                "receipt":{"project":expected_project,**info,"asset_sha256":sorted(assets),
                           "output_sha256":sha(output),"decoded_sha256":sha(dec.stdout),
                           "output_bytes":len(output),"audio_stream_count":0,"shot_metrics":metrics,
                           "scope":"silent local storyboard, lossy visual approximation"}}
    except (ValueError,TypeError,KeyError,OSError,subprocess.SubprocessError,MemoryError,OverflowError,ZeroDivisionError,RecursionError):
        return {"status":"BLOCK","release_authorized":False,"reason":"invalid timeline, unavailable encoder or output verification failed"}
