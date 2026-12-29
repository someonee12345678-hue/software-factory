import hashlib
import shutil
import unittest
from factory.quality.video_storyboard import plan,render,verify_probe

class VideoTests(unittest.TestCase):
    def setUp(self):
        self.a=bytes((200,20,10))*32*24
        self.b=bytes((5,40,220))*32*24
        self.ha=hashlib.sha256(self.a).hexdigest(); self.hb=hashlib.sha256(self.b).hexdigest()
        self.assets={self.ha:self.a,self.hb:self.b}
        self.job={"version":1,"project":"synthetic","width":32,"height":24,"fps":12,
                  "shots":[{"asset_sha256":self.ha,"frames":3},{"asset_sha256":self.hb,"frames":5}]}
    def check(self,job=None,assets=None,scope="synthetic"):
        return plan(self.job if job is None else job,self.assets if assets is None else assets,scope)
    def test_plan(self):
        self.assertEqual(self.check()["frames"],8)
    def test_scope_digest(self):
        for kwargs in [{"scope":"other"},{"assets":self.assets|{self.ha:self.b}},{"assets":{self.ha:self.a}}]:
            with self.assertRaises(ValueError): self.check(**kwargs)
    def test_no_paths_audio_shell(self):
        for bad in [{"path":"/tmp/x"},{"audio":"music.mp3"},{"command":"x"},{"fps":True}]:
            with self.assertRaises(ValueError):self.check(self.job|bad)
    def test_limits(self):
        for bad in [{"width":33},{"height":0},{"fps":100},{"shots":[{"asset_sha256":self.ha,"frames":121}]},{"shots":[]}]:
            with self.assertRaises(ValueError):self.check(self.job|bad)
    def test_extra_asset(self):
        with self.assertRaises(ValueError):self.check(assets=self.assets|{"0"*64:b"x"})
    def test_probe(self):
        stream={"codec_type":"video","codec_name":"h264","pix_fmt":"yuv420p","width":32,"height":24,"nb_read_frames":"8",
                "avg_frame_rate":"12/1","time_base":"1/12000","duration_ts":8000}
        probe={"streams":[stream],"format":{"format_name":"mov,mp4"}}
        self.assertTrue(verify_probe(probe,self.check()))
        for s in [stream|{"width":64},stream|{"nb_read_frames":"7"},stream|{"avg_frame_rate":"24/1"},stream|{"duration_ts":7999}]:
            with self.assertRaises(ValueError):verify_probe(probe|{"streams":[s]},self.check())
        with self.assertRaises(ValueError):verify_probe(probe|{"streams":[stream,{"codec_type":"audio"}]},self.check())
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"native tools unavailable")
    def test_native_silent_video(self):
        r=render(self.job,self.assets,"synthetic")
        self.assertEqual(r["status"],"EVIDENCE MATCH")
        self.assertFalse(r["release_authorized"])
        self.assertEqual(r["receipt"]["audio_stream_count"],0)
        self.assertEqual(r["receipt"]["frames"],8)
        self.assertEqual([m["asset_sha256"] for m in r["receipt"]["shot_metrics"]],[self.ha,self.hb])
        self.assertLess(max(m["worst_frame_mae_milli"] for m in r["receipt"]["shot_metrics"]),10000)
        self.assertEqual(hashlib.sha256(r["output"]).hexdigest(),r["receipt"]["output_sha256"])
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"native tools unavailable")
    def test_repeat_same_host(self):
        a=render(self.job,self.assets,"synthetic")
        b=render(self.job,self.assets,"synthetic")
        self.assertEqual(a["status"],"EVIDENCE MATCH")
        self.assertEqual(a["receipt"]["output_sha256"],b["receipt"]["output_sha256"])
    def test_fail_closed(self):
        r=render(self.job|{"audio":True},self.assets,"synthetic")
        self.assertEqual(r["status"],"BLOCK")
        self.assertNotIn("output",r)
