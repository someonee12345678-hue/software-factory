"""Synthetic voice transport check; no microphone, speech inference or network."""
import io
import json
import shutil
import struct
import subprocess
import tempfile
import wave
from pathlib import Path

MAX_SECONDS = 30
RATE = 16000


def validate_pcm(raw):
    # Accept canonical little-endian PCM WAV only; reject unknown chunks/trailers.
    if not isinstance(raw, bytes) or not 44 <= len(raw) <= 44 + RATE * 2 * MAX_SECONDS:
        raise ValueError("WAV size")
    riff, size, fmt, chunk, fmt_size, encoding, channels, rate, byte_rate, align, bits, data, count = struct.unpack("<4sI4s4sIHHIIHH4sI",raw[:44])
    if (riff,fmt,chunk,fmt_size,encoding,channels,rate,byte_rate,align,bits,data) != (b"RIFF",b"WAVE",b"fmt ",16,1,1,RATE,RATE*2,2,16,b"data"):
        raise ValueError("WAV format")
    if size != len(raw)-8 or count != len(raw)-44 or count <= 0 or count % 2:
        raise ValueError("WAV byte count")
    return count // 2


def run():
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return {"status":"NOT CHECKED","reason":"ffmpeg unavailable"}
    with tempfile.TemporaryDirectory() as directory:
        source = Path(directory)/"synthetic.wav"
        with wave.open(str(source),"wb") as f:
            f.setparams((2,2,48000,0,"NONE","not compressed"))
            f.writeframes(b"\x00\x00\x00\x00"*48000)
        # Fixed local source, bounded synthetic duration, raw PCM output then canonical WAV.
        try:
            result = subprocess.run([ffmpeg,"-nostdin","-v","error","-i",str(source),"-ac","1","-ar","16000","-f","s16le","pipe:1"],capture_output=True,timeout=10,check=True)
        except (OSError,subprocess.SubprocessError):
            return {"status":"FAIL","reason":"conversion failure"}
        buf = io.BytesIO()
        with wave.open(buf,"wb") as f:
            f.setparams((1,2,RATE,0,"NONE","not compressed"))
            f.writeframes(result.stdout)
        raw = buf.getvalue()
        try:
            frames = validate_pcm(raw)
            truncated_rejected = False
            try: validate_pcm(raw[:-1])
            except ValueError: truncated_rejected = True
            passed = frames == RATE and truncated_rejected and not any(result.stdout)
            return {"status":"PASS" if passed else "FAIL","frames":frames,"rate":RATE,
                    "truncated_rejected":truncated_rejected,"transcription":"NOT CHECKED"}
        except ValueError:
            return {"status":"FAIL","reason":"invalid conversion"}


if __name__ == "__main__":
    print(json.dumps(run(),sort_keys=True))
