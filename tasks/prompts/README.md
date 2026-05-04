# Claude Code Session Prompts

These are the implementation prompts for Track 1.
Run them IN ORDER. Each session builds on the previous.

## How to run

```bash
# From repo root, with .venv active:
source .venv/bin/activate

# Run a session:
claude < tasks/prompts/session1_inference_core.txt
```

## Sessions

| File | Goal | Prerequisite | Estimated time |
|---|---|---|---|
| `session1_inference_core.txt` | text → WAV on MPS | Chatterbox installed | 30–45 min |
| `session2_batch_cli.txt` | cvs-generate CLI + batch | Session 1 green | 30–45 min |
| `session3_gradio_studio.txt` | Gradio UI at localhost:7860 | Session 2 green | 45–60 min |

## Before each session

1. In Cursor chat: `@Claude Plan: [describe the session goal]. Read CLAUDE.md. Do not write code yet.`
2. Review the plan
3. In terminal: `claude < tasks/prompts/session[N]_*.txt`
4. After completion: `make test-unit` — must be green
5. Run your human gate (listen to the audio / open the UI)
6. `git commit -m "Session N complete: [what was built]"`

## After all three sessions

Track 1 is complete. Someone can:
1. Clone the repo
2. Run `bash scripts/bootstrap.sh`
3. Run `cvs-generate --text "Hello" --voice voices/examples/narrator.yaml --output out.wav`
4. Open `make studio` and use the UI

That is the open-source launch milestone.
