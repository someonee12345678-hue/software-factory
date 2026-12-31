import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

import catalogue_receipts as c


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.folder = Path(self.temp.name)
        self.wheel = b"synthetic-not-executable"
        self.pin = c.digest(self.wheel)
        self.manifest = json.dumps({"package":"example", "version":"1.0", "probe":"import-only",
                                    "locks":[{"name":"example","version":"1.0","sha256":self.pin}]})
        self.matrix = {"include":[{"id":"example--1.0","copy":k,"manifest":self.manifest} for k in ("first","repeat")]}
        self.meta = {"artifacts":[self.create(1,"first"), self.create(2,"repeat")]}

    def tearDown(self):
        self.temp.cleanup()

    def create(self, i, copy, mutate=None):
        b = lambda x: json.dumps(x).encode()
        files = {"admission.json":self.manifest.encode(), "admission-sha256.txt":c.digest(self.manifest.encode()).encode(),
                 "runtime.lock":f"example==1.0 --hash=sha256:{self.pin}\n".encode(),
                 "wheels/example-1.0-py3-none-any.whl":self.wheel,
                 "audit.json":b({"dependencies":[{"name":"example","version":"1.0","vulns":[]}]}),
                 "packages.json":b([{"name":"example","version":"1.0"}]), "probe.json":b({"import_and_ownership":"PASS"}),
                 "pip-check.txt":b"No broken requirements found.", "host-before.json":b([]), "host-after.json":b([]),
                 "receipt.json":b({"status":"STAGED_SMOKE_PASS_NOT_LIVE","admission":"example--1.0","copy":copy,
                                   "run":"99","attempt":"1","commit":"a"*40})}
        if mutate: mutate(files)
        files["SHA256SUMS"] = "".join(f"{c.digest(v)}  {k}\n" for k,v in files.items()).encode()
        path = self.folder/f"{i}.zip"
        with zipfile.ZipFile(path,"w") as z:
            for k,v in files.items(): z.writestr(k,v)
        return {"id":i,"name":f"auto-catalogue-example--1.0-{copy}-1",
                "digest":"sha256:"+c.file_digest(path),"expired":False}

    def verify(self):
        return c.verify(self.matrix,self.meta,self.folder,"99","1","a"*40)

    def test_reviewed_64_wheel_receipt(self):
        locks = [{"name": "example", "version": "1.0", "sha256": self.pin}]
        extra = {}
        for i in range(63):
            name = f"dep-{i}"
            data = name.encode()
            locks.append({"name": name, "version": "1.0", "sha256": c.digest(data)})
            extra[f"wheels/dep_{i}-1.0-py3-none-any.whl"] = data
        self.manifest = json.dumps({"package":"example","version":"1.0","probe":"import-only","locks":locks})
        for row in self.matrix["include"]: row["manifest"] = self.manifest
        def mutate(files):
            files.update(extra)
            files["runtime.lock"] = "".join(f'{x["name"]}=={x["version"]} --hash=sha256:{x["sha256"]}\n' for x in sorted(locks,key=lambda x:x["name"])).encode()
            versions = [{"name":x["name"],"version":x["version"]} for x in locks]
            files["packages.json"] = json.dumps(versions).encode()
            files["audit.json"] = json.dumps({"dependencies":[dict(x,vulns=[]) for x in versions]}).encode()
        self.meta = {"artifacts":[self.create(1,"first",mutate),self.create(2,"repeat",mutate)]}
        self.assertEqual(len(self.verify()["pairs"]["example--1.0"]["first"]),64)
        def excess(files):
            mutate(files)
            files["wheels/extra-1.0-py3-none-any.whl"] = b"unexpected"
        self.meta["artifacts"][1] = self.create(2,"repeat",excess)
        with self.assertRaises(ValueError): self.verify()

    def test_pair(self):
        self.assertEqual(self.verify()["artifacts"],2)

    def test_missing(self):
        self.meta["artifacts"].pop()
        with self.assertRaises(ValueError): self.verify()

    def test_outer_hash(self):
        self.meta["artifacts"][0]["digest"]="sha256:"+"0"*64
        with self.assertRaises(ValueError): self.verify()

    def test_wrong_wheel_even_rehashed(self):
        self.meta["artifacts"][1]=self.create(2,"repeat",lambda x:x.__setitem__("wheels/example-1.0-py3-none-any.whl",b"bad"))
        with self.assertRaises(ValueError): self.verify()

    def test_host_change_even_rehashed(self):
        self.meta["artifacts"][1]=self.create(2,"repeat",lambda x:x.__setitem__("host-after.json",b"[1]"))
        with self.assertRaises(ValueError): self.verify()

    def test_failed_probe_even_rehashed(self):
        self.meta["artifacts"][1]=self.create(2,"repeat",lambda x:x.__setitem__("probe.json",b'{"import_and_ownership":"FAIL"}'))
        with self.assertRaises(ValueError): self.verify()

    def test_bad_path(self):
        self.meta["artifacts"][1]=self.create(2,"repeat",lambda x:x.__setitem__("../oops",b"bad"))
        with self.assertRaises(ValueError): self.verify()

    def test_vulnerability_even_rehashed(self):
        self.meta["artifacts"][1]=self.create(2,"repeat",lambda x:x.__setitem__("audit.json",b'{"dependencies":[{"name":"example","version":"1.0","vulns":[{}]}]}'))
        with self.assertRaises(ValueError): self.verify()


if __name__ == "__main__": unittest.main()
