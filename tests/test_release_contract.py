import copy
import json
import unittest

from adaption.release_contract import mapping, render, resolve, validate
from adaption.selection import catalogue, validate as validate_v1


class ReleaseContractTests(unittest.TestCase):
    def test_aliases_preserve_existing_visual_ids(self):
        self.assertEqual(
            {s["visual_phrase_id"] for s in mapping()["signs"]},
            {c["id"] for c in catalogue()["cards"]},
        )

    def test_exact_json_contract_rejects_bad_routes(self):
        good = '{"action":"PLAY_SIGN","sign_id":"REQUEST_REPEAT","clarification":null}'
        self.assertIsNone(validate(good)[1])
        self.assertIsNotNone(validate(good + " extra")[1])
        self.assertIsNotNone(validate('{"action":"PLAY_SIGN","sign_id":"UNKNOWN","clarification":null}')[1])
        self.assertIsNotNone(validate('{"action":"SHOW_CAPTION","sign_id":null,"clarification":"x"}')[1])
        self.assertIsNotNone(validate('{"action":"SHOW_CAPTION","action":"PLAY_SIGN","sign_id":null,"clarification":null}')[1])

    def test_original_caption_survives_invalid_and_unapproved_playback(self):
        message = "Could you repeat my address?"
        self.assertEqual(resolve("bad", message)["original_caption"], message)
        raw = json.dumps({"action": "PLAY_SIGN", "sign_id": "REQUEST_REPEAT", "clarification": None})
        result = resolve(raw, message, {"REQUEST_REPEAT": "repeat.mp4"})
        self.assertEqual(result["action"], "SHOW_CAPTION")
        self.assertEqual(result["fallback_reason"], "unapproved_or_missing_video")
        self.assertEqual(result["original_caption"], message)

    def test_playback_requires_approved_meaning_and_asset(self):
        data = copy.deepcopy(mapping())
        sign = next(s for s in data["signs"] if s["sign_id"] == "REQUEST_REPEAT")
        sign["meaning_review_status"] = "approved"
        sign["playback_review_status"] = "approved"
        raw = json.dumps({"action": "PLAY_SIGN", "sign_id": "REQUEST_REPEAT", "clarification": None})
        result = resolve(raw, "Say that again", {"REQUEST_REPEAT": "repeat.mp4"}, data)
        self.assertEqual(result["action"], "PLAY_SIGN")
        self.assertEqual(result["visual_phrase_id"], "can_you_repeat_that_please")

    def test_malformed_actions_fail_closed_without_raising(self):
        for action in ([], {}, None, 1, True):
            v1 = json.dumps({"action": action, "phrase_id": None})
            v2 = json.dumps({"action": action, "sign_id": None, "clarification": None})
            self.assertIsNotNone(validate_v1(v1)[1])
            self.assertIsNotNone(validate(v2)[1])
            self.assertEqual(resolve(v2, "Original")["original_caption"], "Original")

    def test_oversized_clarification_is_rejected(self):
        raw = json.dumps({"action": "ASK_CLARIFICATION", "sign_id": None, "clarification": "x" * 301})
        self.assertIsNotNone(validate(raw)[1])
        self.assertEqual(resolve(raw, "Original")["action"], "SHOW_CAPTION")

    def test_romanized_and_mixed_prompts_preserve_message(self):
        for language in ("kn-Latn", "hi-Latn", "mixed"):
            prompt = render("Aap phir se bol sakte hain?", language)
            self.assertIn("Aap phir se bol sakte hain?", prompt)


if __name__ == "__main__":
    unittest.main()
