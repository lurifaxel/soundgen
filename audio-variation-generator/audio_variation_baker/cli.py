from __future__ import annotations

import argparse
import json

from variation_engine.pipeline import generate_pack


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("inputs", nargs="+")
    parser.add_argument("--pack-name", required=True)
    parser.add_argument("--category", default="auto")
    parser.add_argument("--num", type=int, default=20)
    parser.add_argument("--amount", type=float, default=0.35)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", required=True)
    parser.add_argument("--sample-rate", type=int, default=44100)
    args = parser.parse_args()

    result = generate_pack(
        input_paths=args.inputs,
        output_dir=args.out,
        pack_name=args.pack_name,
        category=args.category,
        num_outputs=args.num,
        variation_amount=args.amount,
        seed=args.seed,
        sample_rate=args.sample_rate,
    )
    print(json.dumps(result, indent=2))
