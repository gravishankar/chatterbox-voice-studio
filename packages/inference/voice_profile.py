"""
Voice profile loader and validator for Chatterbox TTS.
Loads YAML profiles from voices/examples/ and validates parameters.
"""
import os
from dataclasses import dataclass
from typing import Optional

import yaml


@dataclass
class VoiceProfile:
    """Voice profile configuration for TTS generation."""
    profile_id: str
    description: str
    reference_audio: Optional[str] = None
    emotion_exaggeration: float = 0.5
    cfg_weight: float = 0.5
    sample_rate: int = 24000
    character_id: Optional[str] = None


def load_profile(yaml_path: str) -> VoiceProfile:
    """
    Load a voice profile from a YAML file.

    Args:
        yaml_path: Path to the YAML profile file

    Returns:
        VoiceProfile instance

    Raises:
        FileNotFoundError: If YAML file or reference_audio does not exist
    """
    if not os.path.exists(yaml_path):
        raise FileNotFoundError(f"Profile YAML not found: {yaml_path}")

    with open(yaml_path, 'r') as f:
        data = yaml.safe_load(f)

    # Extract chatterbox settings if present
    chatterbox_config = data.get('chatterbox', {})

    # Get reference_audio, handle null/None
    reference_audio = data.get('reference_audio')

    # Validate reference_audio path exists if it's not None
    if reference_audio is not None and reference_audio != '':
        if not os.path.exists(reference_audio):
            raise FileNotFoundError(
                f"Reference audio file not found: {reference_audio}"
            )
    else:
        reference_audio = None

    profile = VoiceProfile(
        profile_id=data.get('profile_id', 'unknown'),
        description=data.get('description', ''),
        reference_audio=reference_audio,
        emotion_exaggeration=chatterbox_config.get('emotion_exaggeration', 0.5),
        cfg_weight=chatterbox_config.get('cfg_weight', 0.5),
        sample_rate=chatterbox_config.get('sample_rate', 24000),
        character_id=data.get('character')
    )

    # Validate the loaded profile
    validate_profile(profile)

    return profile


def validate_profile(profile: VoiceProfile) -> None:
    """
    Validate voice profile parameters.

    Args:
        profile: VoiceProfile to validate

    Raises:
        ValueError: If emotion_exaggeration is out of valid range
    """
    # [HARD] Check emotion_exaggeration in [0.1, 0.80]
    # [HARD] Raise ValueError if emotion_exaggeration > 0.75 with specific message
    if profile.emotion_exaggeration > 0.75:
        raise ValueError(
            f"emotion_exaggeration {profile.emotion_exaggeration} exceeds safe limit 0.75 — "
            f"human approval required"
        )

    if profile.emotion_exaggeration < 0.1:
        raise ValueError(
            f"emotion_exaggeration {profile.emotion_exaggeration} below minimum 0.1"
        )

    if profile.emotion_exaggeration > 0.80:
        raise ValueError(
            f"emotion_exaggeration {profile.emotion_exaggeration} exceeds maximum 0.80"
        )
