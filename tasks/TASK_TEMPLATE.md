# Task: [Task Name]
# Agent: [dataset-governor | audio-prep | training-operator | eval-reporter | inference-builder | release]
# Automation Level: [L0 | L1 | L2 | L3]
# Phase: [0-7]
# Triggered by: [human | pipeline | github-action]

## Objective
One sentence. What does done look like?

## Editable Files
List exact paths. Agent touches ONLY these.
- packages/...
- tests/unit/test_...

## Required Inputs
- data/...
- configs/...
- schemas/...

## Required Outputs
- data/processed/manifests/...
- artifacts/reports/...

## Tests to Run
- pytest tests/unit/test_...py
- python scripts/validate_manifest.py --path ...

## Commands to Run (in order)
1. ...
2. ...

## Acceptance Criteria
- [ ] ...
- [ ] All tests pass
- [ ] No files outside scope were modified
- [ ] No hardcoded values introduced

## Non-Goals (explicitly stated)
- Do not modify ...
- Do not touch training/ or UI/ code

## Escalation Triggers
- If validation score < threshold after one revision attempt
- If safety check fails for any reason
- If cross-repo dependency is implied
