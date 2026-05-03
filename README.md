# Chatterbox Voice Studio

**Generate high-quality TTS audio locally. No API keys. No ElevenLabs bill. No data leaving your machine.**

Optimized for Apple Silicon (M1–M4). Works anywhere PyTorch runs.

Built on [Chatterbox TTS](https://github.com/resemble-ai/chatterbox) by Resemble AI.
Created by [MindSpark LLC](https://mindspark.ai) for [Sparkitos](https://sparkitos.ai) — a children's learning platform.

---

## Why this exists

ElevenLabs Creator plan: **$22/month** for 100k characters.  
A single children's educational platform generating 52 weeks × daily audio = millions of characters/year.  
This studio: **$0/month**, runs on your laptop, sounds just as good.

---

## Quickstart — 5 minutes

```bash
git clone https://github.com/mindspark-llc/chatterbox-voice-studio
cd chatterbox-voice-studio
bash scripts/bootstrap.sh        # installs deps, verifies device
```

**Generate audio from text immediately:**
```bash
# Use a built-in example voice
cvs-generate \
  --text "Welcome! Let's learn something new today." \
  --voice voices/examples/narrator.yaml \
  --output output/hello.wav

# Use your own reference audio (zero-shot cloning)
cvs-generate \
  --text "Your custom text here." \
  --reference path/to/your/voice_sample.wav \
  --output output/custom.wav
```

That's it. No account. No API key. Audio is on your machine.

---

## What's inside

```
Track 1 — Quick Start (everyone)
  voices/examples/     3 ready-to-use voice profiles
  cvs-generate         CLI: text → WAV in one command
  cvs-batch            CLI: JSON script → folder of WAVs
  apps/studio/         Gradio UI (optional, Apple Silicon optimized)

Track 2 — Advanced (custom voice fine-tuning)
  packages/datasets/   Dataset prep and manifest pipeline
  packages/training/   Adapter fine-tuning on MPS/CUDA/CPU
  packages/evaluation/ Checkpoint evaluation and A/B review
  docs/fine-tuning-guide.md
```

---

## Platform support

| Platform | Performance | Notes |
|---|---|---|
| Apple Silicon M1–M4 | ⚡ Fastest | MPS acceleration, primary target |
| Linux + NVIDIA GPU | ⚡ Fast | CUDA auto-detected |
| Apple Intel / CPU-only | 🐢 Slower | Works, ~10× slower than MPS/CUDA |
| Windows + NVIDIA (WSL) | ⚡ Fast | Tested on WSL2 |

Device is auto-detected. No configuration needed.

---

## Example voices included

| Voice | Style | Best for |
|---|---|---|
| `narrator` | Neutral, clear, measured | Audiobooks, explainers, docs |
| `guide` | Warm, encouraging, child-friendly | EdTech, tutorials, onboarding |
| `pip` | Wondering, curious, Socratic | Sparkitos — children's learning |

---

## Batch generation (for content pipelines)

```bash
# Input: JSON with lines
cat scripts/batch_config_example.json

# Run batch
cvs-batch \
  --input scripts/batch_config_example.json \
  --voice voices/examples/guide.yaml \
  --output output/batch/

# Output: one WAV per line_id
```

---

## Advanced: Fine-tune your own voice

See [docs/fine-tuning-guide.md](docs/fine-tuning-guide.md).

You need:
- 5–60 minutes of clean reference audio (your voice or a consented speaker)
- Apple Silicon M1+ or NVIDIA GPU recommended
- ~2–4 hours for a first adapter training run

The Pip voice in Sparkitos was built with this pipeline.

---

## Architecture

```
chatterbox-voice-studio/
├─ voices/               Pre-built voice profiles (zero-shot, no training)
├─ packages/
│  ├─ inference/         Core generation — text → WAV
│  ├─ audio/             Normalization, VAD, quality scoring
│  ├─ datasets/          Manifest schema and dataset management
│  ├─ training/          Adapter fine-tuning (MPS/CUDA/CPU)
│  └─ evaluation/        Checkpoint evaluation and reporting
├─ apps/studio/          Gradio UI
├─ scripts/              Bootstrap, batch examples
├─ docs/                 Guides for each subsystem
└─ CLAUDE.md             Agentic development constitution (Claude Code)
```

---

## Requirements

- Python 3.11+
- PyTorch 2.3+ (MPS, CUDA, or CPU)
- ffmpeg (`brew install ffmpeg` on Mac)
- 8GB RAM minimum, 16GB+ recommended

---

## License

MIT — use it, fork it, build on it.

---

## Built with this

**Sparkitos** — a habit-based Socratic learning platform for children ages 6–12.  
Pip's voice (the guide character) is generated entirely with this studio on an M4 Max MacBook Pro.  
Zero ElevenLabs. Zero API costs. Full creative control.

[sparkitos.ai](https://sparkitos.ai) · [MindSpark LLC](https://mindspark.ai)
