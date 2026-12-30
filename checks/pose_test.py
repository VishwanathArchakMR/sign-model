"""Run with numpy installed."""
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ISL_Phrase_Model/ISL_Phrase_Model"))
import pose
import frames


class CacheTests(unittest.TestCase):
    def test_rgba_sequence(self):
        for size in (0, 2 * frames.FRAME_BYTES, 3 * frames.FRAME_BYTES + 1, 151 * frames.FRAME_BYTES):
            with self.assertRaises(ValueError):
                frames.count_frames(size)
        data = bytes([1, 2, 3, 255]) * (3 * frames.WIDTH * frames.HEIGHT)
        output = list(frames.rgb_frames(data))
        self.assertEqual(len(output), 3)
        self.assertEqual(output[0][0, 0].tolist(), [1, 2, 3])
        self.assertTrue(output[0].flags.c_contiguous)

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
