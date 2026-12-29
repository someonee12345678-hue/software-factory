"""Local baseline for installed Poppler; original synthetic PDF only.
No input file option, no OCR, no exact quote certification or provider calls."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

TEXT=["CASE A-123  CAD 42.01  DO NOT PAY",
      "CASE A-128  CAD 42.10  PAY UNLESS EXEMPT",
      "REVISION 2  2026-12-29  NOT REVISION 1"]


def fixture():
    objects=[b"<< /Type /Catalog /Pages 2 0 R >>",
             b"<< /Type /Pages /Count 3 /Kids [4 0 R 6 0 R 8 0 R] >>",
             b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    for i,text in enumerate(TEXT):
        page=f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> >> /Contents {5+2*i} 0 R >>".encode()
        stream=f"BT /F1 12 Tf 60 720 Td ({text}) Tj ET".encode()
        objects.extend([page,b"<< /Length "+str(len(stream)).encode()+b" >>\nstream\n"+stream+b"\nendstream"])
    data=bytearray(b"%PDF-1.4\n");offsets=[]
    for i,obj in enumerate(objects,1):
        offsets.append(len(data));data.extend(f"{i} 0 obj\n".encode()+obj+b"\nendobj\n")
    x=len(data);data.extend(f"xref\n0 {len(objects)+1}\n0000000000 65535 f \n".encode())
    for off in offsets:data.extend(f"{off:010d} 00000 n \n".encode())
    data.extend(f"trailer\n<< /Size {len(objects)+1} /Root 1 0 R >>\nstartxref\n{x}\n%%EOF\n".encode())
    return bytes(data)


def run():
    extract,info=shutil.which("pdftotext"),shutil.which("pdfinfo")
    if not extract or not info:return {"status":"NOT CHECKED","release_authorized":False}
    try:
        env={"PATH":os.defpath,"LC_ALL":"C"}
        with tempfile.TemporaryDirectory() as tmp:
            original=Path(tmp)/"fixture.pdf";original.write_bytes(fixture())
            args={"timeout":10,"capture_output":True,"text":True,"check":True,"env":env}
            details=subprocess.run([info,str(original)],**args).stdout
            count=re.search(r"^Pages:\s+([0-9]+)\s*$",details,re.MULTILINE)
            output=subprocess.run([extract,"-layout","-enc","UTF-8",str(original),"-"],**args).stdout
            pages=output.split("\f")
            if pages[-1]=="": pages.pop()
            # Only whitespace-normalized diagnostic: do not use this for
            # byte-exact quote verification.
            matches=sum(" ".join(a.split())==" ".join(b.split()) for a,b in zip(pages,TEXT))
            version=subprocess.run([extract,"-v"],**args).stderr.splitlines()[0]
            ok=count is not None and int(count[1])==len(TEXT)==len(pages)==matches
            return {"status":"PASS" if ok else "FAIL","matches":matches,"expected":len(TEXT),
                    "pages":len(pages),"tool":version,"scope":"synthetic text PDF, whitespace-normalized",
                    "release_authorized":False}
    except (OSError,ValueError,IndexError,subprocess.SubprocessError):
        return {"status":"FAIL","release_authorized":False}


if __name__=="__main__":
    r=run();print(json.dumps(r,indent=2));raise SystemExit(0 if r["status"]=="PASS" else 1)
