"""
Dataset governance policy.
Pure functions — no side effects, no file I/O.
These functions are the enforcement layer for the rules in CLAUDE.md.
"""
from __future__ import annotations

from typing import List

from packages.datasets.schema import ManifestRecord
from packages.shared.types import ValidationResult

# Max fraction of synthetic rows allowed in any training manifest
MAX_SYNTHETIC_RATIO = 0.25

# License types that are NEVER trainable
BLOCKED_LICENSE_TYPES = frozenset({"unknown", "restricted"})


def allow_for_training(row: ManifestRecord) -> bool:
    """
    Return True if this row is eligible to appear in a training manifest.
    [HARD] unknown/restricted licenses are never trainable.
    [HARD] target_voice without consent is never trainable.
    """
    if not isinstance(row, ManifestRecord):
        raise TypeError(f"Expected ManifestRecord, got {type(row)}")

    if row.license_type in BLOCKED_LICENSE_TYPES:
        return False

    if row.speaker_type == "target_voice" and not row.consent_verified:
        return False

    if row.review_status == "rejected":
        return False

    return True


def is_identity_eligible(row: ManifestRecord) -> bool:
    """
    Return True if this row can anchor the identity of a named character voice.
    Must be: recorded + consent_verified + target_voice.
    """
    return (
        row.source_type == "recorded"
        and row.consent_verified
        and row.speaker_type == "target_voice"
        and row.review_status == "accepted"
    )


def validate_training_manifest(rows: List[ManifestRecord]) -> ValidationResult:
    """
    Validate a list of ManifestRecords intended for a training run.
    Checks:
      - At least one identity-eligible row exists
      - Synthetic ratio <= MAX_SYNTHETIC_RATIO
      - No blocked license types
      - Not empty
    """
    errors: List[str] = []
    warnings: List[str] = []

    if not rows:
        return ValidationResult(passed=False, errors=["Manifest is empty"])

    # Check for blocked licenses
    blocked = [r.id for r in rows if r.license_type in BLOCKED_LICENSE_TYPES]
    if blocked:
        errors.append(
            f"Blocked license types found in {len(blocked)} rows: {blocked[:5]}"
        )

    # Check identity eligibility
    identity_rows = [r for r in rows if is_identity_eligible(r)]
    if not identity_rows:
        errors.append(
            "No identity-eligible rows found. "
            "Training requires at least one: recorded + consent_verified + target_voice + accepted"
        )

    # Check synthetic ratio
    synthetic_count = sum(1 for r in rows if r.source_type == "synthetic")
    synthetic_ratio = synthetic_count / len(rows)
    if synthetic_ratio > MAX_SYNTHETIC_RATIO:
        errors.append(
            f"Synthetic ratio {synthetic_ratio:.1%} exceeds max {MAX_SYNTHETIC_RATIO:.0%}. "
            f"({synthetic_count}/{len(rows)} rows are synthetic)"
        )
    elif synthetic_ratio > 0.15:
        warnings.append(
            f"Synthetic ratio {synthetic_ratio:.1%} is high. "
            f"Consider reducing for better identity stability."
        )

    # Check for synthetic-only identity (no recorded rows at all)
    recorded_count = sum(1 for r in rows if r.source_type == "recorded")
    if recorded_count == 0:
        errors.append(
            "[HARD] Synthetic-only training manifest rejected. "
            "Identity must be anchored by consented recorded audio."
        )

    return ValidationResult(
        passed=len(errors) == 0,
        errors=errors,
        warnings=warnings,
    )
