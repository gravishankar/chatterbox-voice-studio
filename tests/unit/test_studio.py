"""
Unit tests for Gradio studio pages.
Tests verify page building without launching the full UI.
"""
import importlib
import unittest

import gradio as gr


class TestStudioPages(unittest.TestCase):
    """Test Gradio studio page builders."""

    def test_generate_tab_builds(self):
        """Test that generate tab builds without error."""
        generate_page = importlib.import_module("apps.studio.pages.01_generate")
        tab = generate_page.build_tab()

        self.assertIsInstance(tab, gr.Blocks)

    def test_batch_tab_builds(self):
        """Test that batch tab builds without error."""
        batch_page = importlib.import_module("apps.studio.pages.02_batch")
        tab = batch_page.build_tab()

        self.assertIsInstance(tab, gr.Blocks)

    def test_voices_tab_builds(self):
        """Test that voices tab builds without error."""
        voices_page = importlib.import_module("apps.studio.pages.03_voices")
        tab = voices_page.build_tab()

        self.assertIsInstance(tab, gr.Blocks)

    def test_list_voice_profiles_finds_examples(self):
        """Test that list_voice_profiles finds the example YAML files."""
        generate_page = importlib.import_module("apps.studio.pages.01_generate")
        profiles = generate_page.list_voice_profiles()

        self.assertIsInstance(profiles, list)
        self.assertGreater(len(profiles), 0)

        # Check that example profiles are found
        profile_basenames = [p.split('/')[-1] for p in profiles]
        self.assertIn("narrator.yaml", profile_basenames)
        self.assertIn("guide.yaml", profile_basenames)

    def test_load_example_batch_json_valid(self):
        """Test that load_example_batch_json returns parseable JSON."""
        import json

        batch_page = importlib.import_module("apps.studio.pages.02_batch")
        json_content = batch_page.load_example_batch_json()

        self.assertIsInstance(json_content, str)
        self.assertGreater(len(json_content), 0)

        # Verify it's valid JSON
        try:
            config = json.loads(json_content)
            self.assertIn("voice_profile_path", config)
            self.assertIn("lines", config)
        except json.JSONDecodeError:
            self.fail("load_example_batch_json did not return valid JSON")

    def test_load_voices_readme_nonempty(self):
        """Test that load_voices_readme returns non-empty content."""
        voices_page = importlib.import_module("apps.studio.pages.03_voices")
        readme_content = voices_page.load_voices_readme()

        self.assertIsInstance(readme_content, str)
        self.assertGreater(len(readme_content), 0)


if __name__ == '__main__':
    unittest.main()
