"""
Unit tests for inference modules: voice_profile and chatterbox_runner.
Tests run without loading the real Chatterbox TTS model.
"""
import os
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, Mock, patch

import torch
import yaml

# Create fake chatterbox modules for testing
sys.modules['chatterbox'] = MagicMock()
sys.modules['chatterbox.tts'] = MagicMock()
sys.modules['perth'] = MagicMock()

from packages.inference.chatterbox_runner import generate
from packages.inference.voice_profile import VoiceProfile, load_profile, validate_profile


class TestVoiceProfile(unittest.TestCase):
    """Test voice profile loading and validation."""

    def test_load_valid_profile(self):
        """Test loading a valid profile from voices/examples/pip.yaml."""
        # Use pip.yaml which has reference_audio: null
        profile = load_profile("voices/examples/pip.yaml")

        self.assertIsInstance(profile, VoiceProfile)
        self.assertEqual(profile.profile_id, "pip_v1")
        self.assertIn("Pip", profile.description)
        self.assertEqual(profile.emotion_exaggeration, 0.5)
        self.assertEqual(profile.cfg_weight, 0.5)
        self.assertEqual(profile.sample_rate, 24000)
        self.assertIsNone(profile.reference_audio)

    def test_profile_emotion_hard_limit(self):
        """Test that emotion_exaggeration > 0.75 raises ValueError with specific message."""
        profile = VoiceProfile(
            profile_id="test",
            description="Test",
            emotion_exaggeration=0.8
        )

        with self.assertRaises(ValueError) as ctx:
            validate_profile(profile)

        self.assertIn("exceeds safe limit 0.75", str(ctx.exception))
        self.assertIn("human approval required", str(ctx.exception))

    def test_profile_missing_reference(self):
        """Test that missing reference_audio path raises FileNotFoundError."""
        # Create a temporary YAML file with a non-existent reference audio path
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml_content = {
                'profile_id': 'test_missing',
                'description': 'Test profile',
                'chatterbox': {
                    'emotion_exaggeration': 0.5,
                    'cfg_weight': 0.5,
                    'sample_rate': 24000
                },
                'reference_audio': '/nonexistent/path/to/audio.wav'
            }
            yaml.dump(yaml_content, f)
            yaml_path = f.name

        try:
            with self.assertRaises(FileNotFoundError) as ctx:
                load_profile(yaml_path)

            self.assertIn("Reference audio file not found", str(ctx.exception))
        finally:
            os.unlink(yaml_path)


class TestChatterboxRunner(unittest.TestCase):
    """Test chatterbox_runner.generate() with mocked model."""

    def setUp(self):
        """Set up common test fixtures."""
        self.test_profile = VoiceProfile(
            profile_id="test_voice",
            description="Test voice",
            emotion_exaggeration=0.5,
            cfg_weight=0.5,
            sample_rate=24000
        )

    @patch('chatterbox.tts.ChatterboxTTS')
    @patch('packages.inference.chatterbox_runner.torchaudio.save')
    def test_generate_returns_result(self, mock_save, mock_tts_class):
        """Test that generate() returns a valid GenerationResult."""
        # Mock the model
        mock_model = Mock()
        mock_model.sr = 24000
        # Create a mock tensor with shape [1, 48000] (2 seconds of audio)
        mock_wav = torch.randn(1, 48000)
        mock_model.generate.return_value = mock_wav
        mock_tts_class.from_pretrained.return_value = mock_model

        # Generate audio
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, "output.wav")
            result = generate(
                text="Hello world",
                voice_profile=self.test_profile,
                output_path=output_path,
                device="mps"
            )

            # Verify GenerationResult fields
            self.assertEqual(result.audio_path, output_path)
            self.assertEqual(result.device_used, "mps")
            self.assertIsInstance(result.duration_sec, float)
            self.assertGreater(result.duration_sec, 0)
            self.assertEqual(result.line_id, "")

    @patch('chatterbox.tts.ChatterboxTTS')
    @patch('packages.inference.chatterbox_runner.torchaudio.save')
    @patch('packages.inference.chatterbox_runner.resolve_device')
    def test_generate_uses_device_resolver(self, mock_resolve, mock_save, mock_tts_class):
        """Test that resolve_device() is called when no device arg is passed."""
        # Mock resolve_device to return 'mps'
        mock_resolve.return_value = 'mps'

        # Mock the model
        mock_model = Mock()
        mock_model.sr = 24000
        mock_model.generate.return_value = torch.randn(1, 24000)
        mock_tts_class.from_pretrained.return_value = mock_model

        # Generate without specifying device
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, "output.wav")
            result = generate(
                text="Test",
                voice_profile=self.test_profile,
                output_path=output_path
                # device=None (default)
            )

            # Verify resolve_device was called
            mock_resolve.assert_called_once()
            self.assertEqual(result.device_used, "mps")

    @patch('chatterbox.tts.ChatterboxTTS')
    @patch('packages.inference.chatterbox_runner.torchaudio.save')
    def test_generate_no_reference(self, mock_save, mock_tts_class):
        """Test that generate() works when reference_audio is None."""
        # Mock the model
        mock_model = Mock()
        mock_model.sr = 24000
        mock_model.generate.return_value = torch.randn(1, 24000)
        mock_tts_class.from_pretrained.return_value = mock_model

        # Profile with no reference audio
        profile_no_ref = VoiceProfile(
            profile_id="no_ref",
            description="No reference",
            reference_audio=None,
            emotion_exaggeration=0.5,
            cfg_weight=0.5
        )

        # Generate audio
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, "output.wav")
            result = generate(
                text="Test without reference",
                voice_profile=profile_no_ref,
                output_path=output_path,
                device="mps"
            )

            # Verify generate was called without audio_prompt_path
            mock_model.generate.assert_called_once()
            call_kwargs = mock_model.generate.call_args.kwargs
            self.assertNotIn('audio_prompt_path', call_kwargs)
            self.assertEqual(call_kwargs['exaggeration'], 0.5)
            self.assertEqual(call_kwargs['cfg_weight'], 0.5)

    @patch('chatterbox.tts.ChatterboxTTS')
    @patch('packages.inference.chatterbox_runner.torchaudio.save')
    def test_generate_creates_output_dir(self, mock_save, mock_tts_class):
        """Test that output directory is created if it doesn't exist."""
        # Mock the model
        mock_model = Mock()
        mock_model.sr = 24000
        mock_model.generate.return_value = torch.randn(1, 24000)
        mock_tts_class.from_pretrained.return_value = mock_model

        # Use a nested path that doesn't exist
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, "nested", "dir", "output.wav")

            # Verify the nested directory doesn't exist yet
            self.assertFalse(os.path.exists(os.path.dirname(output_path)))

            # Generate audio
            result = generate(
                text="Test directory creation",
                voice_profile=self.test_profile,
                output_path=output_path,
                device="cpu"
            )

            # Verify the directory was created
            self.assertTrue(os.path.exists(os.path.dirname(output_path)))
            self.assertEqual(result.audio_path, output_path)


if __name__ == '__main__':
    unittest.main()
