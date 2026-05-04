"""
Chatterbox Voice Studio - Gradio UI
Main entry point for the web-based voice generation studio.
"""
import argparse
import importlib
import os

import gradio as gr


# Import page builders using importlib (numeric prefixes require this)
generate_page = importlib.import_module("apps.studio.pages.01_generate")
batch_page = importlib.import_module("apps.studio.pages.02_batch")
voices_page = importlib.import_module("apps.studio.pages.03_voices")


# Build tabbed interface
demo = gr.TabbedInterface(
    interface_list=[
        generate_page.build_tab(),
        batch_page.build_tab(),
        voices_page.build_tab(),
    ],
    tab_names=["Generate", "Batch", "Voices"],
    title="Chatterbox Voice Studio",
)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Chatterbox Voice Studio")
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.getenv("STUDIO_PORT", 7860)),
        help="Port to run studio on (default: 7860)"
    )
    parser.add_argument(
        "--share",
        action="store_true",
        default=False,
        help="Create public share link"
    )
    args = parser.parse_args()

    demo.launch(server_port=args.port, share=args.share)
