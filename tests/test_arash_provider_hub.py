import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.ai_providers.arash_provider_hub import (
    PROVIDERS, append_experience, approve_experience, load_experiences,
    recommend_experiences, record_external_result, submit_json,
)


class ProviderHubTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "memory.jsonl"

    def tearDown(self):
        self.temp.cleanup()

    def test_all_expected_providers_registered(self):
        self.assertTrue({"meshy", "viggle", "wavespeed", "kinemiq"}.issubset(PROVIDERS))

    def test_kinemiq_disabled_until_verified(self):
        with self.assertRaises(RuntimeError):
            submit_json("kinemiq", "/api/run", {}, confirm_paid_request=True)

    def test_submission_requires_explicit_cost_confirmation(self):
        with patch.dict(os.environ, {"MESHY_API_KEY": "test-key"}):
            with self.assertRaises(PermissionError):
                submit_json("meshy", "/openapi/v1/text-to-3d", {})

    def test_wavespeed_requires_model_endpoint(self):
        with patch.dict(os.environ, {"WAVESPEED_API_KEY": "test-key"}):
            with self.assertRaises(PermissionError):
                submit_json("wavespeed", "", {})
            with self.assertRaises(ValueError):
                submit_json("wavespeed", "", {}, confirm_paid_request=True)

    def test_unapproved_examples_are_not_recommended(self):
        record_id = record_external_result("meshy", "image-to-3d", "woman character",
                                           {"quality": "draft"}, {"task_id": "abc"},
                                           "success", path=self.path)
        self.assertEqual([], recommend_experiences("woman", path=self.path))
        self.assertTrue(approve_experience(record_id, 5, "looks correct", path=self.path))
        matches = recommend_experiences("woman", path=self.path)
        self.assertEqual(1, len(matches))
        self.assertTrue(matches[0]["approved"])

    def test_credentials_are_redacted(self):
        record_external_result("viggle", "animation", "walk",
                               {"api_key": "do-not-store"}, {"token": "secret"},
                               path=self.path)
        raw = self.path.read_text(encoding="utf-8")
        self.assertNotIn("do-not-store", raw)
        self.assertNotIn('"secret"', raw)

    def test_secret_values_inside_text_are_redacted(self):
        record_external_result("viggle", "animation", "walk",
                               {"header_note": "Authorization: Bearer abc123"},
                               path=self.path)
        raw = self.path.read_text(encoding="utf-8")
        self.assertNotIn("abc123", raw)
        self.assertIn("[REDACTED]", raw)

    def test_corrupt_memory_line_is_ignored(self):
        self.path.write_text("not json\n" + json.dumps({"id": "ok"}) + "\n", encoding="utf-8")
        self.assertEqual([{"id": "ok"}], load_experiences(self.path))


if __name__ == "__main__":
    unittest.main()
