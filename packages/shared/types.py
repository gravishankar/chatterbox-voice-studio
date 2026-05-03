"""
Shared type aliases and dataclasses for chatterbox-voice-studio.
Import from here — do not redefine types in individual modules.
"""
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class ValidationResult:
    """Result of a training manifest validation check."""
    passed:   bool
    errors:   List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


@dataclass
class GenerationResult:
    """Result of a single TTS generation call."""
    line_id:     str
    audio_path:  str
    duration_sec: float
    device_used: str
    model_version: Optional[str] = None


@dataclass
class EvalReport:
    """Checkpoint evaluation report — always requires human review."""
    checkpoint_id:        str
    eval_date:            str
    prompt_count:         int
    samples_dir:          str
    mean_similarity_score: float
    intelligibility_notes: str
    recommendation:       str
    human_review_required: bool = True  # Always True — agents never accept checkpoints
