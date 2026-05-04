#!/usr/bin/env bash
# Bootstrap chatterbox-voice-studio on Apple Silicon Mac
# Tested on M4 Max · macOS 14+ · May 2026
set -euo pipefail

echo "▶ chatterbox-voice-studio · Mac Bootstrap"

# ── Prerequisites ────────────────────────────────────────────────────
echo "[1/5] Checking prerequisites..."

python3 --version | grep -qE "3\.(11|12|13)" || {
  echo "✗ Python 3.11+ required."
  echo "  Install: brew install python@3.11"
  exit 1
}

command -v ffmpeg >/dev/null || {
  echo "Installing ffmpeg..."
  brew install ffmpeg
}

# ── Virtual environment ──────────────────────────────────────────────
echo "[2/5] Creating virtual environment..."
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip --quiet

# ── PyTorch with MPS ─────────────────────────────────────────────────
echo "[3/5] Installing PyTorch (MPS support)..."
pip install torch torchaudio --quiet

# ── Chatterbox TTS ───────────────────────────────────────────────────
echo "[4/5] Installing Chatterbox TTS..."
pip install chatterbox-tts --quiet

# ── Project dependencies ─────────────────────────────────────────────
echo "[5/5] Installing project dependencies..."
pip install -e ".[dev]" --quiet

# ── Verify ───────────────────────────────────────────────────────────
echo ""
echo "▶ Verifying setup..."

python - << 'PYCHECK'
import sys

# MPS check
import torch
mps_ok = torch.backends.mps.is_available()
print(f"  MPS available:     {'✓' if mps_ok else '✗ (will use CPU)'}")
print(f"  PyTorch:           {torch.__version__}")

# Chatterbox import check — correct path
try:
    from chatterbox.tts import ChatterboxTTS
    print(f"  Chatterbox TTS:    ✓ (from chatterbox.tts)")
except ImportError:
    print(f"  Chatterbox TTS:    ✗ import failed")
    sys.exit(1)

# Watermarker patch check
try:
    import chatterbox.tts as _ctts
    has_watermarker = getattr(_ctts, 'PerthImplicitWatermarker', None) is not None
    print(f"  Watermarker:       {'present' if has_watermarker else 'absent (patch will apply)'}")
except Exception as e:
    print(f"  Watermarker check: warning — {e}")

print("")
print("  ✓ All checks passed")
PYCHECK

# ── Create output directory ──────────────────────────────────────────
mkdir -p output

echo ""
echo "✓ Bootstrap complete"
echo ""
echo "  Next steps:"
echo "  1. source .venv/bin/activate"
echo "  2. cvs-generate --voice voices/examples/pip.yaml \\"
echo "       --text 'Hello, testing local TTS' \\"
echo "       --output output/first_test.wav"
echo "  3. open output/first_test.wav"
echo ""
echo "  Full guide: docs/apple-silicon-setup.md"
