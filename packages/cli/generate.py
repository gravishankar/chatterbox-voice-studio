"""
cvs-generate CLI entry point.
Supports single generation, batch generation, and zero-shot with reference audio.
"""
import argparse
import logging
import os
import sys
import time

try:
    from tqdm import tqdm
except ImportError:
    tqdm = None

from packages.inference.batch_generate import load_batch_config, run_batch, summary_report
from packages.inference.chatterbox_runner import generate
from packages.inference.voice_profile import VoiceProfile, load_profile


def generate_single_for_ui(
    text: str,
    voice_path: str,
    reference_audio: str | None = None,
    emotion: float = 0.5
) -> tuple[str, str]:
    """
    Thin wrapper for Gradio UI single generation.

    Args:
        text: Text to synthesize
        voice_path: Path to voice profile YAML
        reference_audio: Optional reference audio path (overrides profile)
        emotion: Emotion exaggeration value

    Returns:
        Tuple of (output_path, info_string)
    """
    import time
    from datetime import datetime

    start_time = time.time()

    # Build or load profile
    if reference_audio:
        # Zero-shot mode with reference
        profile = VoiceProfile(
            profile_id="ui_zero_shot",
            description="UI zero-shot generation",
            reference_audio=reference_audio,
            emotion_exaggeration=emotion,
            cfg_weight=0.5,
            sample_rate=24000
        )
    else:
        # Load profile from YAML
        profile = load_profile(voice_path)
        # Override emotion if specified
        profile.emotion_exaggeration = emotion

    # Generate output path with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = f"output/studio_{timestamp}.wav"

    # Ensure output directory exists
    os.makedirs("output", exist_ok=True)

    # Generate audio
    result = generate(
        text=text,
        voice_profile=profile,
        output_path=output_path
    )

    elapsed = time.time() - start_time

    # Format info string
    info_string = f"✓ {result.duration_sec:.1f}s audio on {result.device_used} in {elapsed:.1f}s"

    return (output_path, info_string)


def main():
    """Main entry point for cvs-generate CLI."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s | %(message)s"
    )

    parser = argparse.ArgumentParser(
        description="Generate audio using Chatterbox TTS",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Single generation with voice profile
  cvs-generate --text "Hello world" --voice voices/examples/narrator.yaml --output out.wav

  # Batch generation from JSON script
  cvs-generate --batch scripts/batch_config_example.json --output output/batch/

  # Zero-shot with reference audio (no profile needed)
  cvs-generate --text "Hello" --reference path/to/sample.wav --output out.wav
        """
    )

    # Mode selection
    mode_group = parser.add_mutually_exclusive_group(required=True)
    mode_group.add_argument(
        '--text',
        type=str,
        help='Text to synthesize (single mode)'
    )
    mode_group.add_argument(
        '--batch',
        type=str,
        help='Path to batch JSON config file'
    )

    # Voice configuration
    parser.add_argument(
        '--voice',
        type=str,
        help='Path to voice profile YAML (required for --text unless --reference provided)'
    )
    parser.add_argument(
        '--reference',
        type=str,
        help='Path to reference audio WAV for zero-shot (alternative to --voice)'
    )

    # Output
    parser.add_argument(
        '--output',
        type=str,
        required=True,
        help='Output path (WAV file for single, directory for batch)'
    )

    # Optional parameters
    parser.add_argument(
        '--device',
        type=str,
        default=None,
        help='Device to use (default: auto-detect)'
    )
    parser.add_argument(
        '--emotion',
        type=float,
        default=None,
        help='Emotion exaggeration (0.1-0.75, default from profile)'
    )
    parser.add_argument(
        '--cfg',
        type=float,
        default=None,
        help='CFG weight (default from profile)'
    )

    args = parser.parse_args()

    # Execute based on mode
    if args.batch:
        # Mode B: Batch generation
        run_batch_mode(args)
    elif args.text:
        # Mode A or C: Single generation
        run_single_mode(args)
    else:
        parser.error("Either --text or --batch must be specified")


def run_single_mode(args):
    """Run single text generation (Mode A or C)."""
    start_time = time.time()

    # Validate inputs
    if not args.voice and not args.reference:
        print("Error: Either --voice or --reference must be provided for single generation")
        sys.exit(1)

    # Load or create voice profile
    if args.voice:
        # Mode A: Use voice profile
        profile = load_profile(args.voice)
    else:
        # Mode C: Zero-shot with reference audio
        if not os.path.exists(args.reference):
            print(f"Error: Reference audio not found: {args.reference}")
            sys.exit(1)

        profile = VoiceProfile(
            profile_id="zero_shot",
            description="Zero-shot generation with reference audio",
            reference_audio=args.reference,
            emotion_exaggeration=args.emotion if args.emotion is not None else 0.5,
            cfg_weight=args.cfg if args.cfg is not None else 0.5,
            sample_rate=24000
        )

    # Apply CLI overrides to profile if provided
    if args.emotion is not None:
        profile.emotion_exaggeration = args.emotion
    if args.cfg is not None:
        profile.cfg_weight = args.cfg

    # Create output directory if needed
    output_dir = os.path.dirname(args.output)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)

    # Generate audio
    result = generate(
        text=args.text,
        voice_profile=profile,
        output_path=args.output,
        device=args.device
    )

    elapsed = time.time() - start_time

    # Print success message
    print(f"✓ Generated: {result.audio_path} ({result.duration_sec:.2f}s audio, {elapsed:.1f}s elapsed)")


def run_batch_mode(args):
    """Run batch generation (Mode B)."""
    start_time = time.time()

    # Load batch config
    config = load_batch_config(args.batch)

    # Override output_dir if provided
    if args.output:
        config.output_dir = args.output

    # Create output directory
    os.makedirs(config.output_dir, exist_ok=True)

    total = len(config.lines)
    print(f"Starting batch generation: {total} lines → {config.output_dir}/")

    # Run batch with optional progress bar
    if tqdm is not None:
        # Use tqdm progress bar
        results = []
        base_profile = load_profile(config.voice_profile_path)

        with tqdm(total=total, desc="Generating", unit="line") as pbar:
            for i, line in enumerate(config.lines):
                # Apply per-line overrides
                profile = VoiceProfile(
                    profile_id=base_profile.profile_id,
                    description=base_profile.description,
                    reference_audio=base_profile.reference_audio,
                    emotion_exaggeration=line.emotion_exaggeration if line.emotion_exaggeration is not None else base_profile.emotion_exaggeration,
                    cfg_weight=line.cfg_weight if line.cfg_weight is not None else base_profile.cfg_weight,
                    sample_rate=base_profile.sample_rate,
                    character_id=base_profile.character_id
                )

                output_path = os.path.join(config.output_dir, f"{line.line_id}.wav")

                try:
                    result = generate(
                        text=line.text,
                        voice_profile=profile,
                        output_path=output_path,
                        device=args.device
                    )
                    result.line_id = line.line_id
                    results.append(result)
                    pbar.set_postfix_str(f"{line.line_id}")
                except Exception as e:
                    logging.error(f"{line.line_id} FAILED: {e}")
                    from packages.shared.types import GenerationResult
                    error_result = GenerationResult(
                        line_id=line.line_id,
                        audio_path="",
                        duration_sec=0.0,
                        device_used=args.device or "unknown"
                    )
                    results.append(error_result)

                pbar.update(1)
    else:
        # No tqdm, use basic batch runner
        results = run_batch(config, device=args.device)

    elapsed = time.time() - start_time

    # Print summary
    report = summary_report(results)
    print(f"\n{report} | {elapsed:.1f}s elapsed")


if __name__ == "__main__":
    main()
