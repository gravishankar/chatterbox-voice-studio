"""
Voice profiles viewer and tester tab for Gradio studio.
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


def load_voices_readme() -> str:
    """
    Load voices/README.md content.

    Returns:
        README content as markdown string
    """
    try:
        with open("voices/README.md", 'r') as f:
            return f.read()
    except FileNotFoundError:
        return "# Voice Profiles\n\nNo README.md found in voices/ directory."
    except Exception as e:
        return f"Error loading README: {str(e)}"


def load_profile_yaml(profile_path: str) -> str:
    """
    Load YAML content from a voice profile.

    Args:
        profile_path: Path to voice profile YAML

    Returns:
        YAML content as string
    """
    if not profile_path:
        return "# Select a profile to view"

    try:
        with open(profile_path, 'r') as f:
            return f.read()
    except Exception as e:
        return f"# Error loading profile\n\n{str(e)}"


def test_voice_profile(
    profile_path: str,
    test_text: str
) -> tuple[str, str]:
    """
    Test a voice profile with sample text.

    Args:
        profile_path: Path to voice profile YAML
        test_text: Text to synthesize for testing

    Returns:
        Tuple of (audio_path, info_string)
    """
    if not profile_path:
        return (None, "Error: Please select a voice profile")

    if not test_text.strip():
        return (None, "Error: Please enter test text")

    try:
        output_path, info = generate_single_for_ui(
            text=test_text,
            voice_path=profile_path,
            reference_audio=None,
            emotion=0.5  # Use default emotion for testing
        )
        return (output_path, info)
    except Exception as e:
        return (None, f"Error: {str(e)}")


def build_tab() -> gr.Blocks:
    """
    Build the voice profiles tab.

    Returns:
        Gradio Blocks interface for voice profiles
    """
    with gr.Blocks() as tab:
        gr.Markdown("# Voice Profiles")
        gr.Markdown("Browse available voice profiles and test them with sample text.")

        with gr.Row():
            with gr.Column(scale=1):
                profile_list = gr.Dropdown(
                    label="Voice profiles",
                    choices=list_voice_profiles(),
                    value=list_voice_profiles()[0] if list_voice_profiles() else None
                )

                profile_yaml = gr.Code(
                    label="Profile YAML",
                    language="yaml",
                    interactive=False,
                    value=load_profile_yaml(list_voice_profiles()[0]) if list_voice_profiles() else ""
                )

            with gr.Column(scale=1):
                test_text = gr.Textbox(
                    label="Test text",
                    value="Hello. This is a test of this voice profile.",
                    lines=3
                )

                test_btn = gr.Button("Test this voice", variant="primary")

                test_audio = gr.Audio(
                    label="Preview",
                    type="filepath"
                )

                test_info = gr.Textbox(
                    label="Test info",
                    interactive=False
                )

        # Help section
        gr.Markdown("---")
        help_md = gr.Markdown(load_voices_readme())

        # Connect profile selection to YAML display
        profile_list.change(
            fn=load_profile_yaml,
            inputs=[profile_list],
            outputs=[profile_yaml]
        )

        # Connect test button
        test_btn.click(
            fn=test_voice_profile,
            inputs=[profile_list, test_text],
            outputs=[test_audio, test_info]
        )

    return tab
