"""
Chatterbox TTS inference runner for Apple Silicon MPS.
Generates WAV files from text + voice profile.
"""
import argparse
import logging
import os
import time
from typing import Optional

import torchaudio

from packages.inference.voice_profile import VoiceProfile, load_profile
from packages.shared.types import GenerationResult
from packages.training.device import resolve_device

logger = logging.getLogger(__name__)


def _patch_watermarker() -> None:
    """
    Monkeypatch: Replace None PerthImplicitWatermarker with DummyWatermarker.
    Known issue on Apple Silicon where perth.PerthImplicitWatermarker is None.
    """
    try:
        import perth
        if perth.PerthImplicitWatermarker is None:
            logger.info("Applying watermarker patch (PerthImplicitWatermarker → DummyWatermarker)")
            perth.PerthImplicitWatermarker = perth.DummyWatermarker
    except Exception as e:
        logger.warning(f"Could not patch watermarker: {e}")


def generate(
    text: str,
    voice_profile: VoiceProfile,
    output_path: str,
    device: Optional[str] = None
) -> GenerationResult:
    """
    Generate audio from text using Chatterbox TTS.

    Args:
        text: Text to synthesize
        voice_profile: Voice profile configuration
        output_path: Path to save output WAV file
        device: Device to use (default: auto-detect via resolve_device())

    Returns:
        GenerationResult with audio_path, duration_sec, device_used

    Raises:
        RuntimeError: If model fails to load or generate
    """
    start_time = time.time()

    # Step 1: Resolve device
    if device is None:
        device = resolve_device()

    # Step 2: Apply watermarker patch before loading model
    _patch_watermarker()

    # Step 3: Load ChatterboxTTS model
    logger.info(
        f"Device: {device} | Profile: {voice_profile.profile_id} | chars: {len(text)}"
    )

    # Import ChatterboxTTS here to allow mocking in tests
    from chatterbox.tts import ChatterboxTTS

    model = ChatterboxTTS.from_pretrained(device=device)

    # Step 4: Generate audio
    if voice_profile.reference_audio is not None:
        wav = model.generate(
            text,
            audio_prompt_path=voice_profile.reference_audio,
            exaggeration=voice_profile.emotion_exaggeration,
            cfg_weight=voice_profile.cfg_weight
        )
    else:
        wav = model.generate(
            text,
            exaggeration=voice_profile.emotion_exaggeration,
            cfg_weight=voice_profile.cfg_weight
        )

    # Step 5: Save audio file
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    torchaudio.save(output_path, wav, model.sr)

    # Calculate duration
    duration_sec = wav.shape[-1] / model.sr
    elapsed = time.time() - start_time

    # Step 6: Log results
    logger.info(
        f"Generated: {output_path} | duration: {duration_sec:.2f}s | time: {elapsed:.1f}s"
    )

    # Step 7: Return GenerationResult
    return GenerationResult(
        line_id="",
        audio_path=output_path,
        duration_sec=duration_sec,
        device_used=device
    )


if __name__ == "__main__":
    # Configure logging for CLI usage
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s | %(message)s"
    )

    parser = argparse.ArgumentParser(
        description="Generate audio from text using Chatterbox TTS"
    )
    parser.add_argument(
        "--voice",
        required=True,
        help="Path to voice profile YAML file"
    )
    parser.add_argument(
        "--text",
        required=True,
        help="Text to synthesize"
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to output WAV file"
    )
    parser.add_argument(
        "--device",
        default=None,
        help="Device to use (default: auto-detect)"
    )

    args = parser.parse_args()

    # Load voice profile
    profile = load_profile(args.voice)

    # Create output directory if it doesn't exist
    os.makedirs(os.path.dirname(args.output), exist_ok=True)

    # Generate audio
    result = generate(
        text=args.text,
        voice_profile=profile,
        output_path=args.output,
        device=args.device
    )

    # Print success message
    print(f"✓ Generated: {result.audio_path} ({result.duration_sec:.2f}s audio)")
