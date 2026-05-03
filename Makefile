.PHONY: help install lint test clean studio generate-audio validate-manifest

help:
	@echo "chatterbox-voice-studio · MindSpark LLC"
	@echo ""
	@echo "Setup:"
	@echo "  make install          Install dependencies in .venv"
	@echo "  make bootstrap        Run full Mac setup script"
	@echo ""
	@echo "Development:"
	@echo "  make lint             Run ruff linter"
	@echo "  make test             Run all tests"
	@echo "  make test-unit        Run unit tests only"
	@echo ""
	@echo "Pipeline:"
	@echo "  make studio           Launch Gradio studio"
	@echo "  make validate-manifest MANIFEST=path/to/manifest.jsonl"
	@echo "  make generate-audio WEEK=1"
	@echo "  make import-audio INPUT=data/raw/target_voice/pip_v1"
	@echo ""

install:
	python -m venv .venv
	.venv/bin/pip install -e ".[dev]"
	@echo "✓ Install complete. Activate with: source .venv/bin/activate"

bootstrap:
	bash scripts/bootstrap_mac.sh

lint:
	.venv/bin/ruff check packages/ apps/ tests/

test:
	.venv/bin/pytest tests/ -v

test-unit:
	.venv/bin/pytest tests/unit/ -v

studio:
	PYTORCH_ENABLE_MPS_FALLBACK=1 .venv/bin/python apps/studio/app.py

validate-manifest:
	.venv/bin/python scripts/validate_manifest.py --path $(MANIFEST)

generate-audio:
	bash pipeline/generate_week_audio.sh --week $(WEEK)

import-audio:
	PYTORCH_ENABLE_MPS_FALLBACK=1 .venv/bin/python -m packages.cli.import_audio \
		--input $(INPUT) \
		--config configs/datasets/target-voice.default.yaml

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -name "*.pyc" -delete 2>/dev/null || true
	@echo "✓ Clean complete"
