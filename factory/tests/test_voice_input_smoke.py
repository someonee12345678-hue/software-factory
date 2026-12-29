import io
import unittest
import wave
from factory.quality.voice_input_smoke import validate_pcm,run

def sample(rate=16000,channels=1):
    out=io.BytesIO()
    with wave.open(out,"wb") as f:
        f.setparams((channels,2,rate,0,"NONE","not compressed"))
        f.writeframes(b"\0"*(channels*2*10))
    return out.getvalue()

class VoiceTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(validate_pcm(sample()),10)
    def test_bad_format_count(self):
        raw=sample()
        for value in [sample(48000),sample(channels=2),raw[:-1],raw+b"\0\0",b"",b"A"*1000000]:
            with self.assertRaises(ValueError): validate_pcm(value)
    def test_native(self):
        result=run()
        if result["status"]=="NOT CHECKED": self.skipTest(result["reason"])
        self.assertEqual(result["status"],"PASS")
        self.assertEqual(result["transcription"],"NOT CHECKED")
