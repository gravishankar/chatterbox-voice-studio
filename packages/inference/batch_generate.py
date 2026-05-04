"""
Batch TTS generation from JSON script files.
Processes multiple lines with per-line parameter overrides.
"""
import json
import logging
import os
import time
from dataclasses import dataclass
from typing import List, Optional

from packages.inference.chatterbox_runner import generate
from packages.inference.voice_profile import VoiceProfile, load_profile
from packages.shared.types import GenerationResult

logger = logging.getLogger(__name__)


@dataclass
class BatchLine:
    """Single line in a batch generation script."""
    line_id: str
    text: str
    emotion_exaggeration: Optional[float] = None
    cfg_weight: Optional[float] = None


@dataclass
class BatchConfig:
    """Batch generation configuration loaded from JSON."""
    voice_profile_path: str
    output_dir: str
    lines: List[BatchLine]


def load_batch_config(json_path: str) -> BatchConfig:
    """
    Load batch configuration from JSON file.

    Args:
        json_path: Path to JSON configuration file

    Returns:
        BatchConfig instance

    Raises:
        FileNotFoundError: If JSON file does not exist
        ValueError: If required fields are missing or invalid
    """
    if not os.path.exists(json_path):
        raise FileNotFoundError(f"Batch config not found: {json_path}")

    with open(json_path, 'r') as f:
        data = json.load(f)

    # Validate required fields
    if 'voice_profile_path' not in data:
        raise ValueError("Missing required field: voice_profile_path")

    if 'output_dir' not in data:
        raise ValueError("Missing required field: output_dir")

    if 'lines' not in data:
        raise ValueError("Missing required field: lines")

    lines_data = data['lines']
    if not isinstance(lines_data, list):
        raise ValueError("Field 'lines' must be a list")

    if len(lines_data) == 0:
        raise ValueError("Field 'lines' cannot be empty")

    # Validate voice_profile_path exists
    voice_profile_path = data['voice_profile_path']
    if not os.path.exists(voice_profile_path):
        raise ValueError(f"Voice profile not found: {voice_profile_path}")

    # Parse lines
    lines = []
    for i, line_data in enumerate(lines_data):
        if 'line_id' not in line_data:
            raise ValueError(f"Line {i}: missing required field 'line_id'")
        if 'text' not in line_data:
            raise ValueError(f"Line {i}: missing required field 'text'")

        lines.append(BatchLine(
            line_id=line_data['line_id'],
            text=line_data['text'],
            emotion_exaggeration=line_data.get('emotion_exaggeration'),
            cfg_weight=line_data.get('cfg_weight')
        ))

    return BatchConfig(
        voice_profile_path=voice_profile_path,
        output_dir=data['output_dir'],
        lines=lines
    )


def run_batch(
    config: BatchConfig,
    device: Optional[str] = None
) -> List[GenerationResult]:
    """
    Run batch generation for all lines in config.

    Args:
        config: BatchConfig with voice profile and lines
        device: Device to use (default: auto-detect)

    Returns:
        List of GenerationResult for all lines (including failures)
    """
    # Create output directory
    os.makedirs(config.output_dir, exist_ok=True)

    # Load base voice profile
    base_profile = load_profile(config.voice_profile_path)

    results = []
    total = len(config.lines)

    logger.info(f"Starting batch generation: {total} lines")

    for i, line in enumerate(config.lines, 1):
        try:
            # Apply per-line overrides to profile
            profile = VoiceProfile(
                profile_id=base_profile.profile_id,
                description=base_profile.description,
                reference_audio=base_profile.reference_audio,
                emotion_exaggeration=line.emotion_exaggeration if line.emotion_exaggeration is not None else base_profile.emotion_exaggeration,
                cfg_weight=line.cfg_weight if line.cfg_weight is not None else base_profile.cfg_weight,
                sample_rate=base_profile.sample_rate,
                character_id=base_profile.character_id
            )

            # Generate output path
            output_path = os.path.join(config.output_dir, f"{line.line_id}.wav")

            # Log progress
            logger.info(f"[{i}/{total}] {line.line_id} ...")

            # Generate audio
            result = generate(
                text=line.text,
                voice_profile=profile,
                output_path=output_path,
                device=device
            )

            # Update line_id in result
            result.line_id = line.line_id
            results.append(result)

        except Exception as e:
            logger.error(f"[{i}/{total}] {line.line_id} FAILED: {e}")
            # Create a failure result
            error_result = GenerationResult(
                line_id=line.line_id,
                audio_path="",
                duration_sec=0.0,
                device_used=device or "unknown"
            )
            results.append(error_result)

    return results


def summary_report(results: List[GenerationResult]) -> str:
    """
    Generate summary report for batch generation results.

    Args:
        results: List of GenerationResult

    Returns:
        Formatted summary string
    """
    total = len(results)
    successful = sum(1 for r in results if r.audio_path != "")
    failed = total - successful

    total_audio_duration = sum(r.duration_sec for r in results if r.audio_path != "")

    if failed == 0:
        return f"✓ {successful}/{total} generated | {total_audio_duration:.1f}s audio"
    else:
        return f"⚠ {successful}/{total} generated ({failed} failed) | {total_audio_duration:.1f}s audio"
