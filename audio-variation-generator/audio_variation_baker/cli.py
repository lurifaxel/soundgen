import argparse
import sys
import glob

from pathlib import Path

if __package__ is None or __package__ == "":
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from audio_variation_baker.variation_engine.pipeline import generate_pack

def main():
    parser = argparse.ArgumentParser(description="Audio Variation Generator CLI")
    parser.add_argument("inputs", nargs="+", help="Input WAV files (supports glob)")
    parser.add_argument("--pack-name", required=True, help="Name of the variation pack")
    parser.add_argument("--category", default="auto", help="Category of sounds")
    parser.add_argument("--num", type=int, default=20, help="Number of variations to generate")
    parser.add_argument("--amount", type=float, default=0.35, help="Variation amount (0.0 to 1.0)")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    parser.add_argument("--out", required=True, help="Output directory")

    args = parser.parse_args()

    # Expand globs if necessary
    input_files = []
    for pattern in args.inputs:
        input_files.extend(glob.glob(pattern))

    if not input_files:
        print("Error: No input files found.")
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
