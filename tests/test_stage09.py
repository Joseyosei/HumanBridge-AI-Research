import unittest
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "huggingface" / "stage09"))
from audio_utils import validate_audio, prepare_audio, fit_output, RATE

class AudioTests(unittest.TestCase):
    def test_stereo_integer(self):
        sr, x = validate_audio((24000, np.full((24000,2), 16384,dtype=np.int16)))
        self.assertEqual(sr, RATE)
        self.assertEqual(x.shape,(24000,))
        np.testing.assert_allclose(x,.5)
    def test_unsigned(self):
        _, x = validate_audio((24000, np.full(24000,192,dtype=np.uint8)))
        np.testing.assert_allclose(x,.5)
    def test_tail(self):
        out=prepare_audio((RATE,np.ones(RATE,dtype=np.float32)),lambda *a,**k: self.fail("unexpected resample"))
        self.assertEqual(out.shape,(1,11*RATE))
        self.assertTrue(np.all(out[0,RATE:]==0))
    def test_resample(self):
        def resample(x,src_sample_rate,dst_sample_rate):
            self.assertEqual(src_sample_rate,12000)
            self.assertEqual(dst_sample_rate,RATE)
            return np.repeat(x,2,axis=1)
        self.assertEqual(prepare_audio((12000,np.ones(12000)),resample).shape,(1,11*RATE))
    def test_invalid(self):
        for data in (None,(0,np.ones(500)),(RATE,np.ones(5)),(RATE,np.ones(16*RATE)),(RATE,np.zeros(RATE)),(RATE,np.full(RATE,np.nan)),(RATE,np.ones((RATE,9)))):
            with self.subTest(data_type=type(data)), self.assertRaises(ValueError):
                validate_audio(data)
    def test_output(self):
        np.testing.assert_equal(fit_output([np.ones(2)],4),[1,1,0,0])
        np.testing.assert_equal(fit_output([np.ones(5)],2),[1,1])
        with self.assertRaises(ValueError): fit_output([],4)

if __name__ == "__main__":
    unittest.main()
