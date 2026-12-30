import unittest
from conversation import Session


class SessionTests(unittest.TestCase):
    def test_replay_keeps_mistakes_visible(self):
        session = Session()
        self.assertFalse(session.describe()["live"])
        hits = 0
        for key in session.samples:
            self.assertIn(b"ftyp", session.video(key)[:16])
            result = session.sample(key)
            self.assertEqual(result["source"], "Saved test result")
            hits += result["candidate"] == result["expected"]
        self.assertEqual((hits, len(session.samples)), (9, 12))
        self.assertNotEqual(session.sample("02")["candidate"], session.sample("02")["expected"])

    def test_only_test_samples_may_be_requested(self):
        session = Session()
        for key in ("03", "01", "../README.md", "2"):
            with self.assertRaises(KeyError):
                session.video(key)
        with self.assertRaises(ValueError):
            session.recognize(b"")
