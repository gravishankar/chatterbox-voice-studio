#!/usr/bin/env bash
# Bootstrap chatterbox-voice-studio on Apple Silicon Mac
# Tested on M4 Max · macOS 14+
set -euo pipefail

echo "▶ chatterbox-voice-studio · Mac Bootstrap"
echo "  Checking prerequisites..."

# Python 3.11+
python3 --version | grep -E "3\.(11|12|13)" || {
  echo "Error: Python 3.11+ required. Install via: brew install python@3.11"
  exit 1
}

# ffmpeg
command -v ffmpeg >/dev/null || {
  echo "Installing ffmpeg..."
  brew install ffmpeg
}

echo "[1/4] Creating virtual environment..."
python3 -m venv .venv
source .venv/bin/activate

echo "[2/4] Installing PyTorch with MPS support..."
pip install --upgrade pip
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu

echo "[3/4] Installing project dependencies..."
pip install -e ".[dev]"

echo "[4/4] Verifying MPS availability..."
python -c "
import torch
mps_ok = torch.backends.mps.is_available()
print(f'  MPS available: {mps_ok}')
if not mps_ok:
    print('  Warning: MPS not available — training will run on CPU')
print(f'  PyTorch: {torch.__version__}')
"

echo ""
echo "✓ Bootstrap complete"
echo "  Activate: source .venv/bin/activate"
echo "  Studio:   make studio"
echo "  Tests:    make test"
