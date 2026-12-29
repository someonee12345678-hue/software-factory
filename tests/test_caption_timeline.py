import hashlib
import unittest
from factory.quality.caption_timeline import build,canonical

class CaptionTests(unittest.TestCase):
    def setUp(self):
        self.record={"version":1,"project":"test","media_sha256":"a"*64,"duration_ms":3000,"words":[
            {"id":0,"start_ms":0,"end_ms":300,"text":"Hello"},
            {"id":1,"start_ms":400,"end_ms":800,"text":"world."},
            {"id":2,"start_ms":1000,"end_ms":1500,"text":"Testing."}]}
    def check(self,groups=None,record=None,scope="test",media="a"*64,digest=None):
        r=self.record if record is None else record
        return build(r,[[0,1],[2]] if groups is None else groups,scope,media,
                     hashlib.sha256(canonical(r)).hexdigest() if digest is None else digest)
    def test_valid(self):
        r=self.check()
        self.assertEqual(r["status"],"EVIDENCE MATCH")
        self.assertIn(b"00:00:00.000 --> 00:00:00.800\nHello world.",r["webvtt"])
        self.assertFalse(r["release_authorized"])
        self.assertEqual(r["speech_accuracy"],"NOT CHECKED")
    def test_omit_repeat_reorder(self):
        for g in [[[0,1]],[[0,0,1,2]],[[1,0],[2]],[[0,2],[1]],[[0,1],[2,3]]]:
            self.assertEqual(self.check(g)["status"],"BLOCK")
    def test_wrong_scope_hash(self):
        for kw in [{"scope":"other"},{"media":"b"*64},{"digest":"c"*64}]:
            self.assertEqual(self.check(**kw)["status"],"BLOCK")
    def test_unsafe_text(self):
        for v in ["x\nNOTE","<script>","a&b","a\u202e","two words"]:
            r=self.record|{"words":[dict(self.record["words"][0],text=v),*self.record["words"][1:]]}
            self.assertEqual(self.check(record=r)["status"],"BLOCK")
    def test_timing(self):
        for change in [{"start_ms":200},{"end_ms":4000},{"start_ms":True},{"id":7}]:
            r=self.record|{"words":[self.record["words"][0],self.record["words"][1]|change,self.record["words"][2]]}
            self.assertEqual(self.check(record=r)["status"],"BLOCK")
    def test_no_rewrite(self):
        r=self.record|{"words":[self.record["words"][0]|{"text":"Goodbye"},*self.record["words"][1:]]}
        self.assertEqual(self.check(record=r,digest=hashlib.sha256(canonical(self.record)).hexdigest())["status"],"BLOCK")
    def test_long_cue(self):
        r=self.record|{"words":[dict(self.record["words"][0],text="x"*64),dict(self.record["words"][1],text="y"*64),self.record["words"][2]]}
        self.assertEqual(self.check(record=r)["status"],"BLOCK")
