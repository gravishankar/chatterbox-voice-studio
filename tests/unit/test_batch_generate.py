"""
Unit tests for batch_generate module.
Tests run without loading the real Chatterbox TTS model.
"""
import json
import os
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, Mock, patch

# Mock modules before import
sys.modules['chatterbox'] = MagicMock()
sys.modules['chatterbox.tts'] = MagicMock()
sys.modules['perth'] = MagicMock()

from packages.inference.batch_generate import (
    BatchConfig,
    BatchLine,
    load_batch_config,
    run_batch,
    summary_report
)
from packages.shared.types import GenerationResult


class TestBatchGenerate(unittest.TestCase):
    """Test batch generation functionality."""

    def test_load_valid_config(self):
        """Test loading a valid batch config from scripts/batch_config_example.json."""
        config = load_batch_config("scripts/batch_config_example.json")

        self.assertIsInstance(config, BatchConfig)
        self.assertEqual(config.voice_profile_path, "voices/examples/guide.yaml")
        self.assertEqual(config.output_dir, "output/batch_example/")
        self.assertGreater(len(config.lines), 0)

        # Verify first line structure
        first_line = config.lines[0]
        self.assertIsInstance(first_line, BatchLine)
        self.assertEqual(first_line.line_id, "intro_01")
        self.assertIsInstance(first_line.text, str)
        self.assertGreater(len(first_line.text), 0)

    def test_load_missing_profile_raises(self):
        """Test that missing voice_profile_path field raises ValueError."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump({
                "output_dir": "output/test/",
                "lines": [{"line_id": "test", "text": "Test"}]
            }, f)
            json_path = f.name

        try:
            with self.assertRaises(ValueError) as ctx:
                load_batch_config(json_path)

            self.assertIn("voice_profile_path", str(ctx.exception))
        finally:
            os.unlink(json_path)

    def test_load_empty_lines_raises(self):
        """Test that empty lines array raises ValueError."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump({
                "voice_profile_path": "voices/examples/pip.yaml",
                "output_dir": "output/test/",
                "lines": []
            }, f)
            json_path = f.name

        try:
            with self.assertRaises(ValueError) as ctx:
                load_batch_config(json_path)

            self.assertIn("empty", str(ctx.exception).lower())
        finally:
            os.unlink(json_path)

    @patch('packages.inference.batch_generate.generate')
    @patch('packages.inference.batch_generate.load_profile')
    def test_run_batch_all_succeed(self, mock_load_profile, mock_generate):
        """Test that run_batch processes all lines and returns correct number of results."""
        # Mock profile
        mock_profile = Mock()
        mock_profile.profile_id = "test_profile"
        mock_profile.description = "Test"
        mock_profile.reference_audio = None
        mock_profile.emotion_exaggeration = 0.5
        mock_profile.cfg_weight = 0.5
        mock_profile.sample_rate = 24000
        mock_profile.character_id = None
        mock_load_profile.return_value = mock_profile

        # Mock generate to return successful results
        def mock_gen(text, voice_profile, output_path, device=None):
            return GenerationResult(
                line_id="",
                audio_path=output_path,
                duration_sec=2.5,
                device_used="mps"
            )
        mock_generate.side_effect = mock_gen

        # Create config
        with tempfile.TemporaryDirectory() as tmpdir:
            config = BatchConfig(
                voice_profile_path="voices/examples/pip.yaml",
                output_dir=tmpdir,
                lines=[
                    BatchLine(line_id="line1", text="First line"),
                    BatchLine(line_id="line2", text="Second line"),
                    BatchLine(line_id="line3", text="Third line")
                ]
            )

            results = run_batch(config, device="mps")

            # Verify correct number of results
            self.assertEqual(len(results), 3)
            # Verify all succeeded
            self.assertTrue(all(r.audio_path != "" for r in results))
            # Verify generate was called 3 times
            self.assertEqual(mock_generate.call_count, 3)

    @patch('packages.inference.batch_generate.generate')
    @patch('packages.inference.batch_generate.load_profile')
    def test_run_batch_one_fails_continues(self, mock_load_profile, mock_generate):
        """Test that when one line fails, remaining lines are still processed."""
        # Mock profile
        mock_profile = Mock()
        mock_profile.profile_id = "test_profile"
        mock_profile.description = "Test"
        mock_profile.reference_audio = None
        mock_profile.emotion_exaggeration = 0.5
        mock_profile.cfg_weight = 0.5
        mock_profile.sample_rate = 24000
        mock_profile.character_id = None
        mock_load_profile.return_value = mock_profile

        # Mock generate to fail on second call
        call_count = [0]

        def mock_gen(text, voice_profile, output_path, device=None):
            call_count[0] += 1
            if call_count[0] == 2:
                raise RuntimeError("Simulated failure")
            return GenerationResult(
                line_id="",
                audio_path=output_path,
                duration_sec=2.5,
                device_used="mps"
            )
        mock_generate.side_effect = mock_gen

        # Create config
        with tempfile.TemporaryDirectory() as tmpdir:
            config = BatchConfig(
                voice_profile_path="voices/examples/pip.yaml",
                output_dir=tmpdir,
                lines=[
                    BatchLine(line_id="line1", text="First line"),
                    BatchLine(line_id="line2", text="Second line"),
                    BatchLine(line_id="line3", text="Third line")
                ]
            )

            results = run_batch(config, device="mps")

            # All 3 results should be returned
            self.assertEqual(len(results), 3)
            # One should be a failure (empty audio_path)
            failed = [r for r in results if r.audio_path == ""]
            self.assertEqual(len(failed), 1)
            # Two should be successful
            successful = [r for r in results if r.audio_path != ""]
            self.assertEqual(len(successful), 2)

    @patch('packages.inference.batch_generate.generate')
    @patch('packages.inference.batch_generate.load_profile')
    def test_per_line_emotion_override(self, mock_load_profile, mock_generate):
        """Test that per-line emotion_exaggeration overrides are applied correctly."""
        # Mock profile with base emotion
        mock_profile = Mock()
        mock_profile.profile_id = "test_profile"
        mock_profile.description = "Test"
        mock_profile.reference_audio = None
        mock_profile.emotion_exaggeration = 0.5  # Base value
        mock_profile.cfg_weight = 0.5
        mock_profile.sample_rate = 24000
        mock_profile.character_id = None
        mock_load_profile.return_value = mock_profile

        # Capture the profiles passed to generate
        captured_profiles = []

        def mock_gen(text, voice_profile, output_path, device=None):
            captured_profiles.append(voice_profile)
            return GenerationResult(
                line_id="",
                audio_path=output_path,
                duration_sec=2.5,
                device_used="mps"
            )
        mock_generate.side_effect = mock_gen

        # Create config with override on second line
        with tempfile.TemporaryDirectory() as tmpdir:
            config = BatchConfig(
                voice_profile_path="voices/examples/pip.yaml",
                output_dir=tmpdir,
                lines=[
                    BatchLine(line_id="line1", text="First line"),  # No override
                    BatchLine(line_id="line2", text="Second line", emotion_exaggeration=0.7),  # Override
                ]
            )

            run_batch(config, device="mps")

            # Verify first line uses base emotion
            self.assertEqual(captured_profiles[0].emotion_exaggeration, 0.5)
            # Verify second line uses override
            self.assertEqual(captured_profiles[1].emotion_exaggeration, 0.7)
            # Verify base profile is unchanged
            self.assertEqual(mock_profile.emotion_exaggeration, 0.5)

    def test_summary_report_all_pass(self):
        """Test summary_report with all successful generations."""
        results = [
            GenerationResult(line_id="l1", audio_path="out1.wav", duration_sec=2.5, device_used="mps"),
            GenerationResult(line_id="l2", audio_path="out2.wav", duration_sec=3.0, device_used="mps"),
            GenerationResult(line_id="l3", audio_path="out3.wav", duration_sec=2.2, device_used="mps"),
        ]

        report = summary_report(results)

        self.assertIn("✓", report)
        self.assertIn("3/3", report)
        self.assertIn("7.7s audio", report)
        self.assertNotIn("failed", report)

    def test_summary_report_with_failures(self):
        """Test summary_report with some failures."""
        results = [
            GenerationResult(line_id="l1", audio_path="out1.wav", duration_sec=2.5, device_used="mps"),
            GenerationResult(line_id="l2", audio_path="", duration_sec=0.0, device_used="mps"),  # Failed
            GenerationResult(line_id="l3", audio_path="out3.wav", duration_sec=3.0, device_used="mps"),
        ]

        report = summary_report(results)

        self.assertIn("⚠", report)
        self.assertIn("2/3", report)
        self.assertIn("1 failed", report)
        self.assertIn("5.5s audio", report)

    @patch('packages.inference.batch_generate.generate')
    @patch('packages.inference.batch_generate.load_profile')
    def test_output_dir_created(self, mock_load_profile, mock_generate):
        """Test that output directory is created if it doesn't exist."""
        # Mock profile
        mock_profile = Mock()
        mock_profile.profile_id = "test_profile"
        mock_profile.description = "Test"
        mock_profile.reference_audio = None
        mock_profile.emotion_exaggeration = 0.5
        mock_profile.cfg_weight = 0.5
        mock_profile.sample_rate = 24000
        mock_profile.character_id = None
        mock_load_profile.return_value = mock_profile

        # Mock generate
        def mock_gen(text, voice_profile, output_path, device=None):
            return GenerationResult(
                line_id="",
                audio_path=output_path,
                duration_sec=2.5,
                device_used="mps"
            )
        mock_generate.side_effect = mock_gen

        # Create config with non-existent output dir
        with tempfile.TemporaryDirectory() as tmpdir:
            output_dir = os.path.join(tmpdir, "nested", "output", "path")

            # Verify it doesn't exist yet
            self.assertFalse(os.path.exists(output_dir))

            config = BatchConfig(
                voice_profile_path="voices/examples/pip.yaml",
                output_dir=output_dir,
                lines=[
                    BatchLine(line_id="line1", text="First line")
                ]
            )

            run_batch(config, device="mps")

            # Verify directory was created
            self.assertTrue(os.path.exists(output_dir))
            self.assertTrue(os.path.isdir(output_dir))


if __name__ == '__main__':
    unittest.main()
