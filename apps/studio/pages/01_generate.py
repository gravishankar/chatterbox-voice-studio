"""
Single-line TTS generation tab for Gradio studio.
"""
import glob
import os
from typing import List

import gradio as gr

from packages.cli.generate import generate_single_for_ui


def list_voice_profiles() -> List[str]:
    """
    Scan voices/ directory for all YAML profile files.

    Returns:
        Sorted list of relative paths to voice profile YAMLs
    """
    profiles = glob.glob("voices/**/*.yaml", recursive=True)
    return sorted(profiles)


def generate_single(
    text: str,
    voice_path: str,
    reference_audio: str | None,
    emotion: float
) -> tuple[str, str]:
    """
    Generate audio from single text input.

    Args:
        text: Text to synthesize
        voice_path: Path to voice profile YAML
        reference_audio: Optional reference audio path
        emotion: Emotion exaggeration value

    Returns:
        Tuple of (audio_path, info_string) for Gradio outputs
    """
    if not text.strip():
        return (None, "Error: Please enter some text to synthesize")

    try:
        output_path, info = generate_single_for_ui(
            text=text,
            voice_path=voice_path,
            reference_audio=reference_audio,
            emotion=emotion
        )
        return (output_path, info)
    except Exception as e:
        return (None, f"Error: {str(e)}")


def build_tab() -> gr.Blocks:
    """
    Build the single generation tab.

    Returns:
        Gradio Blocks interface for single generation
    """
    with gr.Blocks() as tab:
        gr.Markdown("# Single Line Generation")
        gr.Markdown("Generate audio from text using a voice profile or reference audio.")

        with gr.Row():
            with gr.Column(scale=1):
                text_input = gr.Textbox(
                    lines=4,
                    label="Text to speak",
                    placeholder="Enter text here..."
                )

                voice_dropdown = gr.Dropdown(
                    label="Voice profile",
                    choices=list_voice_profiles(),
                    value="voices/examples/narrator.yaml" if "voices/examples/narrator.yaml" in list_voice_profiles() else None
                )

                ref_audio = gr.Audio(
                    label="Reference audio (optional)",
                    type="filepath",
                    sources=["upload"]
                )

                emotion_slider = gr.Slider(
                    minimum=0.3,
                    maximum=0.75,
                    value=0.5,
                    step=0.05,
                    label="Expression (0.3=calm, 0.75=expressive)"
                )

                generate_btn = gr.Button("Generate", variant="primary")

            with gr.Column(scale=1):
                audio_out = gr.Audio(
                    label="Generated audio",
                    type="filepath"
                )

                info_box = gr.Textbox(
                    label="Generation info",
                    interactive=False
                )

                dl_btn = gr.DownloadButton(
                    label="Download WAV",
                    visible=False
                )

        # Connect button to generation function
        generate_btn.click(
            fn=generate_single,
            inputs=[text_input, voice_dropdown, ref_audio, emotion_slider],
            outputs=[audio_out, info_box]
        )

        # Update download button when audio is generated
        audio_out.change(
            fn=lambda x: gr.DownloadButton(visible=True, value=x) if x else gr.DownloadButton(visible=False),
            inputs=[audio_out],
            outputs=[dl_btn]
        )

    return tab
