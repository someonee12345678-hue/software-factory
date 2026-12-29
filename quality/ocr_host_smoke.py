"""Real local OCR engine smoke, synthetic image only; no Android certification."""
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

# Original elementary 5x7 bitmap glyphs.
GLYPHS={
"T":("11111","00100","00100","00100","00100","00100","00100"),
"E":("11111","10000","10000","11110","10000","10000","11111"),
"S":("01111","10000","10000","01110","00001","00001","11110"),
"1":("00100","01100","00100","00100","00100","00100","01110"),
"2":("01110","10001","00001","00010","00100","01000","11111"),
"3":("11110","00001","00001","01110","00001","00001","11110"),
" ":("00000",)*7,
}
def image(text):
    scale=12; margin=30
    width=2*margin+len(text)*6*scale; height=2*margin+7*scale
    buf=bytearray([255])*(width*height)
    for n,ch in enumerate(text):
        for y,row in enumerate(GLYPHS[ch]):
            for x,bit in enumerate(row):
                if bit=="1":
                    for yy in range(scale):
                        start=(margin+y*scale+yy)*width+margin+(n*6+x)*scale
                        buf[start:start+scale]=bytes(scale)
    return ("P5\n%d %d\n255\n"%(width,height)).encode()+buf

def run():
    binary=shutil.which("tesseract")
    if not binary:
        return {"status":"NOT CHECKED","reason":"host tesseract missing","android":"NOT CHECKED"}
    rows=[]
    with tempfile.TemporaryDirectory() as d:
        for expected in ("TEST","TEST 123"):
            p=Path(d)/"synthetic.pgm"; p.write_bytes(image(expected))
            try:
                r=subprocess.run([binary,str(p),"stdout","--psm","7"],capture_output=True,text=True,timeout=15)
            except (OSError,subprocess.TimeoutExpired):
                return {"status":"FAIL","reason":"host invocation failed","android":"NOT CHECKED"}
            actual=" ".join(r.stdout.split())
            rows.append({"status":"PASS" if r.returncode==0 and actual==expected else "FAIL","exit":r.returncode,"actual":actual,"expected":expected})
    return {"status":"PASS" if all(r["status"]=="PASS" for r in rows) else "FAIL","rows":rows,"android":"NOT CHECKED"}

if __name__=="__main__":
    r=run()
    print(json.dumps(r,indent=2))
    raise SystemExit(0 if r["status"]=="PASS" else 1)
