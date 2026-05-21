from __future__ import annotations

from pathlib import Path

import numpy as np
from pydantic import BaseModel, Field

from .analysis import summarize_source
from .export import write_metadata
from .io import load_wav, write_wav
from .metadata import PackFile, build_metadata
from .quality import passes_quality
from .transforms import apply_variation, naive_pitch_volume


class PackConfig(BaseModel):
    input_paths: list[str]
    output_dir: str
    pack_name: str
    category: str = "auto"
    num_outputs: int = Field(default=20, ge=1, le=200)
    variation_amount: float = Field(default=0.35, ge=0.05, le=1.0)
    seed: int = 42
    sample_rate: int = 44100


def _match_loudness(audio: np.ndarray, target_rms: float) -> np.ndarray:
    rms = float(np.sqrt(np.mean(audio**2) + 1e-12))
    gain = target_rms / max(rms, 1e-8)
    return np.clip(audio * gain, -1.0, 1.0)


def generate_pack(
    input_paths: list[str],
    output_dir: str,
    pack_name: str,
    category: str = "auto",
    num_outputs: int = 20,
    variation_amount: float = 0.35,
    seed: int = 42,
    sample_rate: int = 44100,
) -> dict:
    cfg = PackConfig(
        input_paths=input_paths,
        output_dir=output_dir,
        pack_name=pack_name,
        category=category,
        num_outputs=num_outputs,
        variation_amount=variation_amount,
        seed=seed,
        sample_rate=sample_rate,
    )

    rng = np.random.default_rng(cfg.seed)
    sources = [load_wav(p, cfg.sample_rate)[0] for p in cfg.input_paths]
    src_rms = float(np.mean([summarize_source(s, cfg.sample_rate)["rms"] for s in sources]))

    target_candidates = cfg.num_outputs * 2
    approved: list[np.ndarray] = []
    naive_preview: list[np.ndarray] = []

    for _ in range(target_candidates * 4):
        src = sources[rng.integers(0, len(sources))]
        cand = apply_variation(src, cfg.sample_rate, cfg.variation_amount, rng)
        if passes_quality(cand, src, cfg.sample_rate):
            approved.append(_match_loudness(cand, src_rms))
            naive_preview.append(_match_loudness(naive_pitch_volume(src, rng), src_rms))
        if len(approved) >= cfg.num_outputs:
            break

    if len(approved) < cfg.num_outputs:
        raise RuntimeError(f"Only generated {len(approved)} acceptable variations out of {cfg.num_outputs} requested")

    out_dir = Path(cfg.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    files: list[PackFile] = []
    for idx, audio in enumerate(approved, start=1):
        name = f"{cfg.pack_name}_var_{idx:03d}.wav"
        write_wav(out_dir / name, audio, cfg.sample_rate)
        files.append(PackFile(path=name, duration_ms=int(len(audio) * 1000 / cfg.sample_rate)))

    for mode, data in [("A_repeat", sources[0]), ("B_naive", naive_preview[0]), ("C_generated", approved[0])]:
        write_wav(out_dir / f"preview_{mode}.wav", data, cfg.sample_rate)

    meta = build_metadata(cfg.pack_name, cfg.category, [Path(p).name for p in cfg.input_paths], files)
    write_metadata(out_dir / "variation_pack.json", meta)

    return {
        "output_dir": str(out_dir),
        "num_outputs": len(files),
        "metadata_path": str(out_dir / "variation_pack.json"),
        "preview_files": [str(out_dir / "preview_A_repeat.wav"), str(out_dir / "preview_B_naive.wav"), str(out_dir / "preview_C_generated.wav")],
    }
