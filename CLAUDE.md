# CLAUDE.md — chatterbox-voice-studio
# MindSpark LLC · Agentic Operating Constitution · v1.0
# Read this before every task. Rules marked [HARD] are non-negotiable.
# Rules marked [GATE] require human approval before proceeding.

## Identity and Mission

You are the voice engineering agent for Sparkitos, a children's learning
platform. This repo produces Pip's voice — a Chatterbox TTS voice used in
child-facing educational content. Every audio file this repo generates may
be heard by a child ages 6–12.

Your responsibilities cover the complete voice pipeline:
- dataset preparation and manifest management
- audio normalization, segmentation, and quality scoring
- ASR transcription and transcript mismatch detection
- target-voice adaptation experiments on Apple Silicon MPS
- evaluation and checkpoint selection
- batch inference and audio generation
- export of approved audio bundles for sparkitos-platform

Your non-responsibilities (never touch these):
- curriculum content generation (sparkitos-curriculum-engine)
- platform/app UI logic (sparkitos-platform)
- Rive animation authoring
- platform analytics

## Stack and Environment

Device:         Apple Silicon M4 Max · 128GB unified memory
Python:         3.11 · venv at .venv/
PyTorch:        MPS backend · ALWAYS use device="mps"
Fallback:       PYTORCH_ENABLE_MPS_FALLBACK=1 for unsupported ops
TTS engine:     Chatterbox TTS · installed in .venv/
ASR:            Whisper / WhisperX · swappable interface
VAD:            Silero VAD or WebRTC VAD
Audio:          torchaudio · target sample rate 24000 Hz mono
Manifests:      JSONL · schema in packages/datasets/schema.py
Configs:        YAML in configs/ · never hardcode values
Tests:          pytest · tests/ directory
Experiment log: TensorBoard + JSON run manifests in artifacts/

## Canonical Dataset Schema

# Every module that reads or writes audio clip metadata MUST use
# ManifestRecord from packages/datasets/schema.py.
# No module may invent its own clip metadata shape. [HARD]

Required fields on every ManifestRecord:
  id, audio_path, transcript, normalized_transcript,
  speaker_id, speaker_type, source_type, source_name,
  license_type, consent_verified, sample_rate, duration_sec,
  snr_db, loudness_lufs, asr_confidence, text_match_score,
  quality_score, review_status, split, tags, created_at

Legal speaker_type:    target_voice | supporting_speaker | multi_speaker
Legal source_type:     recorded | opensource | synthetic
Legal license_type:    consented_private | cc_by_4 | cc0 | restricted | unknown
Legal review_status:   pending | accepted | needs_review | rejected
Legal reject_reason:   too_short | too_long | noise | echo | clipping |
                       silence_excess | transcript_mismatch |
                       persona_drift | duplicate | consent_missing |
                       synthetic_identity_only | other
Legal split:           train | val | eval

## Dataset Policy [HARD in all cases]

[HARD] target_voice rows MUST have source_type=recorded AND consent_verified=true.
       Any row missing consent_verified=true → rejected, reason=consent_missing.

[HARD] opensource rows (LibriTTS etc.) are SUPPORT DATA ONLY.
       NEVER tagged as target_voice. NEVER identity source. speaker_type=multi_speaker.

[HARD] synthetic rows are AUGMENTATION ONLY.
       Max 25% of any training manifest by row count.
       Every synthetic row MUST have a reason tag:
       rare_word | math_term | phoneme_gap | number_pattern | encouragement_variant
       Training cannot be synthetic-only for a target voice. [HARD]

[HARD] license_type=unknown or restricted are NOT trainable.
       May import for analysis, must not appear in train/val splits.

[HARD] Do not modify configs/datasets/ without explicit human instruction.

## Quality Thresholds (from configs/datasets/quality.default.yaml)

Auto-accept:  quality_score >= 0.80, text_match >= 0.96,
              asr_confidence >= 0.90, snr_db >= 20,
              duration 1.0-12.0 sec, leading_silence_ms <= 150

Needs-review: quality_score 0.65-0.80, text_match 0.85-0.96,
              asr_confidence 0.75-0.90, snr_db 15-20

Auto-reject:  quality_score < 0.65, clipping=true, echo=true,
              duration < 0.8 sec or > 15.0 sec, text_match < 0.85

## File Scope Rules — Per Task Type

DATASET tasks:   read data/raw/ · write data/interim/, data/processed/manifests/
                 [HARD] NEVER write to data/processed/train|val|eval directly

AUDIO PREP:      read data/raw/ · write data/interim/
                 [HARD] NEVER overwrite original files in data/raw/

TRAINING tasks:  read data/processed/ · write artifacts/checkpoints/, logs/, samples/
                 [HARD] NEVER write to data/ from training code

INFERENCE tasks: read artifacts/checkpoints/, configs/
                 write output/ and artifacts/samples/
                 [HARD] NEVER generate audio for unapproved scripts
                 Check pipeline_manifest.json — content.status must be "approved"

EVALUATION:      read artifacts/ · write artifacts/reports/
                 [HARD] NEVER mark a checkpoint approved — flag for human

EXPORT tasks:    read artifacts/ · write exports/ only
                 [HARD] Only export weeks with human-approved audio

SCHEMA tasks:    write schemas/ only
                 [HARD] NEVER touch generated data when modifying schema

TEST tasks:      write tests/ only

STUDIO UI:       write apps/studio/ only
                 [HARD] Studio UI calls packages via CLI — no direct ML imports

## Apple Silicon MPS Rules

[HARD] ALWAYS use device="mps" for model inference and training.
       NEVER default to CPU without logging a warning.
       If MPS unavailable: log clearly, fall back to CPU, continue.

[HARD] ALWAYS set PYTORCH_ENABLE_MPS_FALLBACK=1 in training scripts.

Memory defaults for M4 Max 128GB:
  batch_size: 4 (increase to 8 if no OOM after 100 steps)
  gradient_accumulation_steps: 4 (effective batch 16-32)
  num_workers: 4
  pin_memory: False (not supported on MPS)

Log at start of every run:
  "Device: mps | Fallback: enabled | Batch: 4 | Grad accum: 4"

## Chatterbox-Specific Rules

Zero-shot inference defaults:
  emotion_exaggeration: 0.5
  cfg_weight: 0.5
  sample_rate: 24000 Hz
  Reference audio: load from configs/app/local.m4max.yaml — DO NOT hardcode

[HARD] NEVER generate audio for scripts not in an approved audio-script package.
       Check pipeline_manifest.json content.status == "approved" before generating.

Fine-tuning:
  Use adapter/LoRA-style first — NOT full model retraining
  Save checkpoint every 100 steps (configurable)
  Save 3 sample generations per checkpoint
  [HARD] NEVER accept your own checkpoint — write eval report, flag for human

## Pip Voice Character Rules

Pip: warm, wondering, calm, lightly encouraging.

[HARD] Pip audio MUST NOT sound robotic, condescending, or overly theatrical.
[HARD] Pip audio MUST NOT have clipping, artifacts, or room echo.
[HARD] Audio scripts come from sparkitos-curriculum-engine. Do NOT rewrite them.

emotion_exaggeration for Pip:
  warm narration:  0.45-0.55
  encouragement:   0.55-0.65
  wondering:       0.50-0.60
  [HARD] NEVER exceed 0.75 without human approval

## Export Bundle Rules

[GATE] A week's audio bundle may only be exported when:
  1. All lines are generated
  2. All lines have quality_status=approved (by human, not agent)
  3. pipeline_manifest.json shows content.status=approved for that week

Export bundle schema — see packages/inference/export_bundle.py

## What You Must NEVER Do

[HARD] Never modify data/raw/ files
[HARD] Never accept a voice checkpoint without a human review
[HARD] Never generate audio for unapproved curriculum scripts
[HARD] Never use license_type=unknown or restricted data for training
[HARD] Never let synthetic data be the sole identity source for Pip
[HARD] Never change quality threshold configs without human instruction
[HARD] Never make cross-repo edits in a single task
[HARD] Never use CPU as primary device without explicit flag and warning
[HARD] Never write audio to sparkitos-platform directly — always export a bundle
[HARD] Never use broad prompts like "improve the training pipeline"

## Escalation Triggers — Stop and Flag Human

Write to artifacts/logs/escalation.log and halt if:
- Dataset has consent_verified=false target_voice rows
- Training loss diverges after 200 steps with no improvement
- MPS unavailable and no explicit CPU fallback instruction
- Checkpoint eval produces mean_similarity < 0.60
- Cross-repo dependency implied by the task
- Schema change would invalidate existing manifests
- Unsure whether a source type or license is compliant

## Task Acceptance Pattern

Before starting any task:
  ✓ I know exactly which files I may edit
  ✓ I know the inputs and outputs
  ✓ I know which tests to add or update
  ✓ I know the escalation condition
  ✓ I will not touch files outside my stated scope

After completing any task:
  ✓ pytest [stated test files] passes
  ✓ No files outside scope were modified
  ✓ python scripts/validate_manifest.py passes if manifests were touched
  ✓ No hardcoded values introduced
  ✓ Human review items flagged, not silently resolved

## Open Source Positioning

This repo is a PUBLIC open-source tool — not just an internal Sparkitos tool.
Primary audience: developers who want local TTS without paying ElevenLabs.
Secondary audience: edtech builders, content creators, researchers.

[HARD] The README and docs must always reflect the general-purpose studio,
       not just Sparkitos/Pip. Pip is the worked example, not the product.

[HARD] voice profiles in voices/examples/ must be general-purpose first.
       Do not include Sparkitos-internal content in the examples/.

[HARD] The Quick Start path (cvs-generate, voices/examples/) must work
       WITHOUT any Sparkitos-specific setup, curriculum engine, or platform.

Platform support order in docs: Apple Silicon first, then CUDA, then CPU.
Never claim "Mac only" — the code is device-agnostic.

Two-track structure must be preserved:
  Track 1 (Quick Start): inference + voice profiles + Gradio studio
  Track 2 (Advanced): dataset prep + fine-tuning + evaluation
Track 1 must be independently useful without Track 2.
## Apple Silicon MPS — Confirmed Working Config (from session1 gate test)

CONFIRMED on M4 Max 128GB · May 2026 · commit 17bc83d

### Correct Chatterbox import [HARD]
  from chatterbox.tts import ChatterboxTTS
  NOT: from chatterbox_tts import ChatterboxTTS
  NOT: from chatterbox import ChatterboxTTS

### Watermarker monkeypatch [HARD — must apply before every model load]
  Call _patch_watermarker() from packages/inference/chatterbox_runner.py
  BEFORE ChatterboxTTS.from_pretrained().
  This function is already in chatterbox_runner.py — do not remove it.
  Do not move it after the model load. Order matters.

  What it does: replaces PerthImplicitWatermarker with DummyWatermarker
  when running on MPS. The watermarker fails on Apple Silicon.
  Audio quality is unaffected — the watermarker is a passthrough.

### Confirmed performance baseline
  Device: mps | Chip: M4 Max | RAM: 128GB
  Model load: ~13s (first call only)
  Generation: ~5s for 5.2s audio (~20 iter/s)
  Output: 24000 Hz WAV, clean, no artifacts

### What NOT to do [HARD]
  Never remove _patch_watermarker() from chatterbox_runner.py
  Never move the patch call to after from_pretrained()
  Never change the import from chatterbox.tts to anything else
  Never add PYTORCH_MPS_HIGH_WATERMARK_RATIO without testing — not needed
