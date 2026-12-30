import hashlib
import pathlib
import tempfile
import unittest
import zipfile
from factory.quality import game_engine_admission as g

class GameAdmissionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = pathlib.Path(self.tmp.name)
        self.target = self.root / "engine"
        self.archive = self.root / "engine.zip"
        self.data = b"test bytes"
        self.digest = hashlib.sha256(self.data).hexdigest()
        self.meta = {"tag_name":g.TAG,"draft":False,"prerelease":False,"assets":[
            {"name":g.ASSET,"browser_download_url":g.URL,"digest":"sha256:"+self.digest,"size":30}]}

    def test_release_identity(self):
        self.assertEqual(g.select_asset(self.meta),(self.digest,30))
    def test_wrong_tag(self):
        self.meta["tag_name"]="wrong"
        with self.assertRaises(ValueError): g.select_asset(self.meta)
    def test_bad_url(self):
        self.meta["assets"][0]["browser_download_url"]="https://example.com"
        with self.assertRaises(ValueError): g.select_asset(self.meta)
    def test_missing_digest(self):
        del self.meta["assets"][0]["digest"]
        with self.assertRaises(ValueError): g.select_asset(self.meta)
    def test_size(self):
        self.meta["assets"][0]["size"]=g.MAX_ZIP+1
        with self.assertRaises(ValueError): g.select_asset(self.meta)
    def test_extract_only_named_member(self):
        with zipfile.ZipFile(self.archive,"w") as z:
            z.writestr(g.NAME,self.data)
            z.writestr("../unwanted",b"unwanted")
        g.extract(self.archive,self.target,self.digest)
        self.assertEqual(self.target.read_bytes(),self.data)
        self.assertFalse((self.root.parent/"unwanted").exists())
    def test_wrong_binary(self):
        with zipfile.ZipFile(self.archive,"w") as z: z.writestr(g.NAME,b"wrong")
        with self.assertRaises(ValueError): g.extract(self.archive,self.target,self.digest)
        self.assertFalse(self.target.exists())
    def test_no_overwrite(self):
        self.target.write_bytes(b"existing")
        with zipfile.ZipFile(self.archive,"w") as z: z.writestr(g.NAME,self.data)
        with self.assertRaises(FileExistsError): g.extract(self.archive,self.target,self.digest)
        self.assertEqual(self.target.read_bytes(),b"existing")
    def test_missing_binary(self):
        with zipfile.ZipFile(self.archive,"w") as z: z.writestr("other",self.data)
        with self.assertRaises(ValueError): g.extract(self.archive,self.target,self.digest)
    def test_existing_stage(self):
        self.target.mkdir()
        with self.assertRaises(ValueError): g.fetch(self.target)
        self.assertTrue(self.target.exists())
