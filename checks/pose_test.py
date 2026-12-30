"""Run with numpy installed."""
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ISL_Phrase_Model/ISL_Phrase_Model"))
import pose


class CacheTests(unittest.TestCase):
    def test_tracking_contract(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "cache.npz"
            def write(mask):
                np.savez(path, xy=np.zeros((4, 27, 2), dtype=np.float32),
                         tracked=mask, version=pose.POSE_VERSION, video_sha256="abc")
            for mask in ([1, 0, 0, 1], [True], [[True]] * 4, True):
                write(mask)
                with self.assertRaises(ValueError):
                    pose.read_pose(path, "abc")
            write([True] * 4)
            with self.assertRaises(ValueError):
                pose.read_pose(path, "other")
            xy, tracked = pose.read_pose(path, "abc")
            self.assertTrue(pose.usable(tracked))
            self.assertEqual(pose.normalize(xy).shape, (2, 4, 27))


if __name__ == "__main__":
    unittest.main()
