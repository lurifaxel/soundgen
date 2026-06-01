import argparse
import sys
import glob
import os
from pathlib import Path

# Allow direct execution via `python audio_variation_baker/cli.py`.
if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from audio_variation_baker.variation_engine.pipeline import generate_pack
from audio_variation_baker.variation_engine.remote_gen import (
    generate_remote_sfx,
    remote_sfx_extension,
)

def main():
    parser = argparse.ArgumentParser(description="Audio Variation Generator CLI")
    parser.add_argument("inputs", nargs="*", help="Input audio files (WAV, MP3, OGG, FLAC) - supports glob")
    parser.add_argument("--pack-name", required=True, help="Name of the variation pack")
    parser.add_argument("--category", default="auto", help="Category of sounds")
    parser.add_argument("--num", type=int, default=20, help="Number of variations to generate")
    parser.add_argument("--amount", type=float, default=0.35, help="Variation amount (0.0 to 1.0)")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    parser.add_argument("--out", required=True, help="Output directory")
    parser.add_argument("--api-key", help="ElevenLabs API key (falls back to ELEVENLABS_API_KEY)")

    # Remote generation arguments
    parser.add_argument("--remote-prompt", help="Text prompt to generate source sound remotely")
    parser.add_argument("--remote-duration", type=float, help="Duration of remote sound in seconds")
    parser.add_argument("--remote-influence", type=float, default=0.3, help="Prompt influence for remote sound (0.0 to 1.0)")
    parser.add_argument("--remote-loop", action="store_true", help="Request a looping sound")
    parser.add_argument("--remote-model-id", default="eleven_text_to_sound_v2", help="ElevenLabs model id")
    parser.add_argument("--remote-output-format", default="mp3_44100_128", help="ElevenLabs output format")

    args = parser.parse_args()

    input_files = []

    # Handle remote generation if prompt is provided
    if args.remote_prompt:
        print(f"Generating remote sound for prompt: '{args.remote_prompt}'...")
        try:
            result = generate_remote_sfx(
                prompt=args.remote_prompt,
                api_key=args.api_key,
                duration_seconds=args.remote_duration,
                prompt_influence=args.remote_influence,
                loop=args.remote_loop,
                model_id=args.remote_model_id,
                output_format=args.remote_output_format,
            )
            # Save the remote sound as a temporary source file
            os.makedirs(args.out, exist_ok=True)
            source_path = os.path.join(
                args.out,
                f"{args.pack_name}_remote_source{remote_sfx_extension(result.output_format)}",
            )
            Path(source_path).write_bytes(result.audio_bytes)
            input_files.append(source_path)
            print(f"Remote source generated and saved to {source_path}")
            if result.character_cost is not None:
                print(f"ElevenLabs character cost: {result.character_cost}")
        except Exception as e:
            print(f"Error during remote generation: {e}")
            sys.exit(1)

    # Add local files
    for pattern in args.inputs:
        input_files.extend(glob.glob(pattern))

    if not input_files:
        print("Error: No input files found and no remote prompt provided.")
        sys.exit(1)

    print(f"Generating pack '{args.pack_name}' with {args.num} variations...")
    try:
        metadata = generate_pack(
            input_paths=input_files,
            output_dir=args.out,
            pack_name=args.pack_name,
            category=args.category,
            num_outputs=args.num,
            variation_amount=args.amount,
            seed=args.seed
        )
        print(f"Success! Exported to {args.out}")
    except Exception as e:
        print(f"Error during generation: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
