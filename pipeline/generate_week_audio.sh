#!/usr/bin/env bash
# Sparkitos · Week Audio Generation Pipeline
# Usage: ./pipeline/generate_week_audio.sh --week 1
# Requires: .venv active, PYTORCH_ENABLE_MPS_FALLBACK=1

set -euo pipefail

WEEK=""
DRY_RUN=false

while [[ $# -gt 0 ]]; do
  case $1 in
    --week)    WEEK="$2"; shift 2;;
    --dry-run) DRY_RUN=true; shift;;
    *) echo "Unknown arg: $1"; exit 1;;
  esac
done

[[ -z "$WEEK" ]] && { echo "Error: --week required"; exit 1; }

WEEK_PAD=$(printf '%02d' "$WEEK")
MANIFEST_PATH="data/registry/pipeline_manifest.json"
SCRIPT_PKG="data/audio_scripts/week_${WEEK_PAD}_scripts.json"
AUDIO_OUT="output/week_${WEEK_PAD}/"
BUNDLE_OUT="exports/week_${WEEK_PAD}_audio_bundle.json"

echo "▶ Week ${WEEK} Audio Pipeline"
echo "  Manifest : ${MANIFEST_PATH}"
echo "  Scripts  : ${SCRIPT_PKG}"
echo "  Output   : ${AUDIO_OUT}"

# ── STEP 1: Check content approval in manifest ─────────────────────────────
echo "[1/4] Checking pipeline manifest for week ${WEEK} approval..."
python -c "
import json, sys
with open('${MANIFEST_PATH}') as f:
    m = json.load(f)
week = m.get('weeks', {}).get('${WEEK}', {})
status = week.get('generation', {}).get('status', 'unknown')
if status != 'approved':
    print(f'⏸  BLOCKED: Week ${WEEK} content status={status}. Requires human approval.')
    sys.exit(1)
print(f'✓ Week ${WEEK} content approved')
"

# ── STEP 2: Extract audio scripts ─────────────────────────────────────────
echo "[2/4] Extracting audio scripts..."
[[ "$DRY_RUN" == "true" ]] && echo "[DRY RUN] Would run: python -m packages.cli.export_voice --week ${WEEK}" && exit 0
python -m packages.cli.export_voice --week "$WEEK" --output "$SCRIPT_PKG"

# ── STEP 3: Generate audio via Chatterbox ─────────────────────────────────
echo "[3/4] Generating Pip audio (MPS)..."
PYTORCH_ENABLE_MPS_FALLBACK=1 python -m packages.inference.batch_generate \
  --input "$SCRIPT_PKG" \
  --profile configs/app/local.m4max.yaml \
  --output "$AUDIO_OUT"

# ── STEP 4: ⏸ HUMAN GATE — Audio QA ──────────────────────────────────────
echo ""
echo "⏸  HUMAN GATE: Audio QA for week ${WEEK}"
echo "   Files: ${AUDIO_OUT}"
open "$AUDIO_OUT" 2>/dev/null || echo "   Open ${AUDIO_OUT} to review"
read -p "   Audio approved? [y/n]: " APPROVAL
[[ "$APPROVAL" != "y" ]] && { echo "Re-run after adjusting voice params."; exit 1; }

# ── STEP 5: Export bundle ──────────────────────────────────────────────────
echo "[4/4] Packaging audio bundle..."
python -m packages.inference.export_bundle \
  --week "$WEEK" \
  --audio-dir "$AUDIO_OUT" \
  --output "$BUNDLE_OUT"

echo "✓ Week ${WEEK} audio complete → ${BUNDLE_OUT}"
