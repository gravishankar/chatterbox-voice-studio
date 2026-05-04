"""
Batch TTS generation tab for Gradio studio.
"""
import glob
import json
import os
from typing import List

import gradio as gr

from packages.inference.batch_generate import (
    load_batch_config,
    run_batch,
    summary_report
)


def list_voice_profiles() -> List[str]:
    """
    Scan voices/ directory for all YAML profile files.

    Returns:
        Sorted list of relative paths to voice profile YAMLs
    """
    profiles = glob.glob("voices/**/*.yaml", recursive=True)
    return sorted(profiles)


def load_example_batch_json() -> str:
    """
    Load the example batch config JSON as a string.

    Returns:
        JSON content from scripts/batch_config_example.json
    """
    try:
        with open("scripts/batch_config_example.json", 'r') as f:
            return f.read()
    except Exception as e:
        return f'{{"error": "Could not load example: {str(e)}"}}'


def run_batch_for_ui(
    json_content: str,
    voice_override: str | None,
    output_folder: str
) -> tuple[str, list]:
    """
    Run batch generation from UI inputs.

    Args:
        json_content: JSON config as string
        voice_override: Optional voice profile path to override config
        output_folder: Output directory path

    Returns:
        Tuple of (progress_info, results_table_data)
    """
    try:
        # Parse JSON
        config_data = json.loads(json_content)

        # Save to temp file for load_batch_config
        import tempfile
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(config_data, f)
            temp_path = f.name

        # Load config
        config = load_batch_config(temp_path)

        # Apply overrides
        if voice_override:
            config.voice_profile_path = voice_override
        if output_folder:
            config.output_dir = output_folder

        # Run batch
        results = run_batch(config)

        # Clean up temp file
        os.unlink(temp_path)

        # Generate summary
        summary = summary_report(results)

        # Build results table data
        table_data = []
        for result in results:
            status = "✓ Success" if result.audio_path else "✗ Failed"
            table_data.append([
                result.line_id,
                f"{result.duration_sec:.2f}" if result.audio_path else "0.00",
                status
            ])

        return (summary, table_data)

    except json.JSONDecodeError as e:
        return (f"JSON Parse Error: {str(e)}", [])
    except Exception as e:
        return (f"Error: {str(e)}", [])


def build_tab() -> gr.Blocks:
    """
    Build the batch generation tab.

    Returns:
        Gradio Blocks interface for batch generation
    """
    with gr.Blocks() as tab:
        gr.Markdown("# Batch Generation")
        gr.Markdown("Generate multiple audio files from a JSON script.")

        json_input = gr.Textbox(
            lines=10,
            label="Batch config JSON",
            value=load_example_batch_json()
        )

        with gr.Row():
            voice_dropdown = gr.Dropdown(
                label="Voice profile override (optional)",
                choices=list_voice_profiles(),
                value=None
            )

            output_name = gr.Textbox(
                label="Output folder",
                value="output/studio_batch/"
            )

        run_btn = gr.Button("Run Batch", variant="primary")

        progress_info = gr.Textbox(
            label="Progress",
            interactive=False
        )

        results_table = gr.Dataframe(
            headers=["line_id", "duration_s", "status"],
            label="Results"
        )

        dl_btn = gr.DownloadButton(
            label="Download All (zip)",
            visible=False
        )

        # Connect button to batch function
        run_btn.click(
            fn=run_batch_for_ui,
            inputs=[json_input, voice_dropdown, output_name],
            outputs=[progress_info, results_table]
        )

    return tab
