"""
Canonical dataset schema for chatterbox-voice-studio.
ALL modules that read or write audio clip metadata MUST use ManifestRecord.
No module may invent its own clip metadata shape. [HARD]
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

# ── Allowed enum values ────────────────────────────────────────────────────────

SpeakerType  = Literal["target_voice", "supporting_speaker", "multi_speaker"]
SourceType   = Literal["recorded", "opensource", "synthetic"]
LicenseType  = Literal["consented_private", "cc_by_4", "cc0", "restricted", "unknown"]
ReviewStatus = Literal["pending", "accepted", "needs_review", "rejected"]
SplitType    = Literal["train", "val", "eval"]
RejectReason = Literal[
    "too_short", "too_long", "noise", "echo", "clipping",
    "silence_excess", "transcript_mismatch", "persona_drift",
    "duplicate", "consent_missing", "synthetic_identity_only", "other",
]

# Synthetic reason tags — at least one required on every synthetic row
SYNTHETIC_REASON_TAGS = frozenset({
    "rare_word", "math_term", "phoneme_gap",
    "number_pattern", "encouragement_variant",
})


class ManifestRecord(BaseModel):
    """Canonical clip record. One row per processed audio clip."""

    # Identity
    id:                    str
    audio_path:            str
    transcript:            str
    normalized_transcript: str

    # Provenance
    speaker_id:   str
    speaker_type: SpeakerType
    source_type:  SourceType
    source_name:  str
    license_type: LicenseType
    consent_verified: bool = False

    # Audio properties
    sample_rate:  int   = 24000
    channels:     int   = 1
    duration_sec: float

    # Quality signals
    snr_db:            float = 0.0
    loudness_lufs:     float = 0.0
    leading_silence_ms:  float = 0.0
    trailing_silence_ms: float = 0.0
    asr_confidence:    float = 0.0
    text_match_score:  float = 0.0
    quality_score:     float = Field(ge=0.0, le=1.0, default=0.0)

    # Review state
    review_status: ReviewStatus = "pending"
    reject_reason: Optional[RejectReason] = None

    # Dataset split
    split: SplitType = "train"
    tags:  List[str] = Field(default_factory=list)

    # Metadata
    created_at:  str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    hash_sha1: Optional[str] = None

    # ── Validators ──────────────────────────────────────────────────────────

    @model_validator(mode="after")
    def check_target_voice_consent(self) -> "ManifestRecord":
        """[HARD] target_voice rows must be recorded + consent_verified."""
        if self.speaker_type == "target_voice":
            if self.source_type != "recorded":
                raise ValueError(
                    f"target_voice rows must have source_type='recorded', "
                    f"got '{self.source_type}' for id='{self.id}'"
                )
            if not self.consent_verified:
                raise ValueError(
                    f"target_voice rows must have consent_verified=True "
                    f"for id='{self.id}'"
                )
        return self

    @model_validator(mode="after")
    def check_synthetic_reason_tag(self) -> "ManifestRecord":
        """[HARD] synthetic rows require at least one reason tag."""
        if self.source_type == "synthetic":
            tag_set = set(self.tags)
            if not tag_set.intersection(SYNTHETIC_REASON_TAGS):
                raise ValueError(
                    f"synthetic rows require at least one reason tag "
                    f"from {SYNTHETIC_REASON_TAGS}. Got tags={self.tags} "
                    f"for id='{self.id}'"
                )
        return self

    @field_validator("license_type")
    @classmethod
    def warn_unknown_license(cls, v: str) -> str:
        if v in ("unknown", "restricted"):
            # Will be blocked at training time by datasource_policy
            pass
        return v
