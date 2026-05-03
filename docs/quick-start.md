# Quick Start

## Step 1 — Install

```bash
git clone https://github.com/mindspark-llc/chatterbox-voice-studio
cd chatterbox-voice-studio
bash scripts/bootstrap.sh
source .venv/bin/activate
```

## Step 2 — Generate your first audio

```bash
# Use a built-in voice profile
cvs-generate \
  --text "Welcome. Let's learn something new today." \
  --voice voices/examples/narrator.yaml \
  --output output/first_test.wav
```

Your audio is at `output/first_test.wav`. No account needed.

## Step 3 — Use your own voice

Record 30–60 seconds of clean speech. Save as `my_voice.wav`.

```bash
cvs-generate \
  --text "Hello, this is my custom voice." \
  --reference my_voice.wav \
  --output output/my_voice_test.wav
```

## Step 4 — Batch generation

For content pipelines — generate many lines at once:

```bash
cvs-batch \
  --input scripts/batch_config_example.json \
  --output output/batch/
```

## Step 5 (Optional) — Launch the studio UI

```bash
make studio
# Open http://localhost:7860
```

## Device notes

| What you have | What happens |
|---|---|
| Apple Silicon Mac | MPS acceleration — fast |
| NVIDIA GPU (Linux/Windows) | CUDA — fast |
| Any other machine | CPU — works, slower |

No configuration needed. Device is auto-detected.

## Next steps

- [Fine-tune your own voice](fine-tuning-guide.md)
- [Voice profile reference](voice-profiles.md)
- [Batch generation guide](batch-generation.md)
