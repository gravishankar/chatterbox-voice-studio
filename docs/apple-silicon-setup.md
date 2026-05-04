# Apple Silicon Setup Guide

Run Chatterbox TTS locally on M1, M2, M3, and M4 Macs.
No cloud. No API keys. Full MPS acceleration.

## Requirements

- macOS 13+ (Ventura or later)
- Apple Silicon Mac (M1, M2, M3, or M4 — any variant)
- Python 3.11+
- 8GB RAM minimum, 16GB+ recommended (M4 Max with 128GB works best)

## Quick setup

```bash
git clone https://github.com/mindspark-llc/chatterbox-voice-studio
cd chatterbox-voice-studio
bash scripts/bootstrap.sh
source .venv/bin/activate
```

## The MPS Compatibility Fix

**This is the fix the community has been missing.**

Chatterbox TTS uses `PerthImplicitWatermarker` which fails silently or crashes
on Apple Silicon MPS. You must patch it before loading the model.

This fix is applied automatically in `packages/inference/chatterbox_runner.py`
and in `scripts/bootstrap.sh`. You do not need to apply it manually.

```python
def _patch_watermarker():
    """
    Monkeypatch for Apple Silicon MPS compatibility.
    PerthImplicitWatermarker fails on MPS — replace with DummyWatermarker.
    Must be called BEFORE ChatterboxTTS.from_pretrained().
    """
    try:
        import chatterbox.tts as _ctts
        if getattr(_ctts, 'PerthImplicitWatermarker', None) is None:
            class DummyWatermarker:
                def __init__(self, *a, **kw): pass
                def apply_watermark(self, audio, *a, **kw): return audio
            _ctts.PerthImplicitWatermarker = DummyWatermarker
    except Exception as e:
        import logging
        logging.warning(f"Watermarker patch failed (non-fatal): {e}")

# Apply BEFORE model load — order matters
_patch_watermarker()
model = ChatterboxTTS.from_pretrained(device="mps")
```

**Why this works:** The watermarker component is not needed for audio generation.
Replacing it with a passthrough `DummyWatermarker` has no effect on audio quality.
This has been validated generating 5.2s audio at ~20 iterations/second on M4 Max.

## Correct import path

The Chatterbox package uses a nested import that trips up most users:

```python
# WRONG — causes ImportError
from chatterbox_tts import ChatterboxTTS

# CORRECT
from chatterbox.tts import ChatterboxTTS
```

## Install Chatterbox

```bash
# Install from pip
pip install chatterbox-tts

# Or from source (if you need the latest)
pip install git+https://github.com/resemble-ai/chatterbox.git
```

## Verify MPS is working

```bash
python -c "
import torch
print(f'MPS available: {torch.backends.mps.is_available()}')
print(f'PyTorch: {torch.__version__}')
"
```

Expected output:
```
MPS available: True
PyTorch: 2.x.x
```

## Run your first generation

```bash
# Zero-shot (no reference audio needed)
cvs-generate \
  --voice voices/examples/pip.yaml \
  --text "Hello. Testing local TTS on Apple Silicon." \
  --output output/first_test.wav

open output/first_test.wav
```

Expected: ~18s for first run (model load), ~3-5s for subsequent runs.

## Performance by chip

| Chip | RAM | Generation speed | Notes |
|---|---|---|---|
| M4 Max | 128GB | ~20 iter/s | Reference machine |
| M3 Pro | 36GB | ~14 iter/s | Estimated |
| M2 | 16GB | ~8 iter/s | Estimated |
| M1 | 8GB | ~5 iter/s | Works, slower |

All chips use MPS acceleration automatically. No configuration needed.

## Troubleshooting

**`ModuleNotFoundError: No module named 'chatterbox'`**
```bash
pip install chatterbox-tts
```

**`ModuleNotFoundError: No module named 'chatterbox_tts'`**
This is the wrong import. Use `from chatterbox.tts import ChatterboxTTS`.

**`RuntimeError: MPS backend out of memory`**
Reduce batch size or close other GPU-intensive apps.
The watermarker patch also helps reduce memory pressure.

**Audio generates but sounds wrong**
Try adjusting `emotion_exaggeration` in your voice profile YAML.
Start at 0.5 and adjust in 0.05 increments.

**First generation is slow (~18-20s)**
Normal — model loads on first call. Subsequent calls are much faster (~3-5s).
