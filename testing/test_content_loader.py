"""Tests for reloadable, non-programmer-editable educational JSON."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import content_loader
from content_loader import load_ecosystem_story, load_event_templates, load_knowledge_check


class ContentLoaderTests(unittest.TestCase):
    def test_story_file_is_reloaded_after_an_edit(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            content_directory = Path(temporary_directory)
            story_file = content_directory / "ecosystem_story.json"
            story_file.write_text(json.dumps({"tutor_welcome": "First version"}), encoding="utf-8")
            with patch.object(content_loader, "CONTENT_DIR", content_directory):
                self.assertEqual(load_ecosystem_story()["tutor_welcome"], "First version")
                story_file.write_text(json.dumps({"tutor_welcome": "Edited without code changes"}), encoding="utf-8")
                self.assertEqual(load_ecosystem_story()["tutor_welcome"], "Edited without code changes")

    def test_all_three_content_files_load_as_json_objects(self):
        self.assertIn("event_explanations", load_ecosystem_story())
        self.assertIn("drought_start", load_event_templates())
        self.assertIn("questions", load_knowledge_check())

    def test_event_and_quiz_files_are_reloaded_after_edits(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            content_directory = Path(temporary_directory)
            events_file = content_directory / "event_templates.json"
            quiz_file = content_directory / "knowledge_check.json"
            events_file.write_text(json.dumps({"drought_start": "Old event"}), encoding="utf-8")
            quiz_file.write_text(json.dumps({"questions": {"Drought": {"question": "Old question"}}}), encoding="utf-8")
            with patch.object(content_loader, "CONTENT_DIR", content_directory):
                self.assertEqual(load_event_templates()["drought_start"], "Old event")
                self.assertEqual(load_knowledge_check()["questions"]["Drought"]["question"], "Old question")
                events_file.write_text(json.dumps({"drought_start": "New event"}), encoding="utf-8")
                quiz_file.write_text(json.dumps({"questions": {"Drought": {"question": "New question"}}}), encoding="utf-8")
                self.assertEqual(load_event_templates()["drought_start"], "New event")
                self.assertEqual(load_knowledge_check()["questions"]["Drought"]["question"], "New question")


if __name__ == "__main__":
    unittest.main(verbosity=2)
