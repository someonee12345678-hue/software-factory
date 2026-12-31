import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import native_catalogue as n


class NativeTests(unittest.TestCase):
    def test_exact_manifest(self):
        p=Path(__file__).resolve().parents[2]/"catalogue/native-admissions/opa--1.23.3.json"
        n.validate_manifest(p.read_bytes())
        with self.assertRaises(ValueError):
            n.validate_manifest(p.read_bytes().replace(b"1.23.3",b"1.23.4"))
        with self.assertRaises(ValueError):
            n.validate_manifest(b'{"schema":1,"schema":1}')

    def test_synthetic_pair_and_failures(self):
        digest=lambda b:hashlib.sha256(b).hexdigest()
        binary=b"synthetic, not executable"
        checksum=(digest(binary)+"  opa_linux_amd64_static\n").encode()
        pins=dict(n.PINS, sha256=digest(binary), size=len(binary),
                  checksum_sha256=digest(checksum), checksum_size=len(checksum))
        with tempfile.TemporaryDirectory() as temp, patch.object(n,"PINS",pins):
            d=Path(temp)
            def make(i, copy, mutate=None):
                files={"opa":binary,"opa.sha256":checksum,"admission.json":json.dumps(pins).encode(),
                       "audit.log":b"synthetic clean scan","audit.json":json.dumps(n.AUDIT).encode(),
                       "probe.json":json.dumps(n.PROBE).encode(),
                       "receipt.json":json.dumps(n.receipt(copy,"99","1","a"*40)).encode()}
                if mutate: mutate(files)
                files["SHA256SUMS"]="".join(f"{digest(v)}  {k}\n" for k,v in files.items()).encode()
                p=d/f"{i}.zip"
                with zipfile.ZipFile(p,"w") as z:
                    for k,v in files.items(): z.writestr(k,v)
                return {"id":i,"name":f"native-opa-{copy}-1","expired":False,"digest":"sha256:"+n.hash_file(p)}
            first=make(1,"first")
            def verify(second): return n.verify({"artifacts":[first,second]},d,"99","1","a"*40)
            self.assertEqual(verify(make(2,"repeat"))["artifacts"],2)
            for filename, payload in [("opa",b"bad"),("audit.json",b"{}"),("audit.log",b""),("probe.json",b"{}"),("receipt.json",b"{}"),("../escape",b"x")]:
                with self.subTest(filename=filename), self.assertRaises(ValueError):
                    verify(make(2,"repeat",lambda f:f.__setitem__(filename,payload)))
            with self.assertRaises(ValueError): verify(first)

    def test_probe_cannot_run_in_host_namespace(self):
        with patch.object(n.os,"getuid",return_value=0):
            with self.assertRaises(ValueError): n.probe(Path("/not-executed"))


if __name__ == "__main__": unittest.main()
