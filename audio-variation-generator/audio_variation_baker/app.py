from __future__ import annotations

from pathlib import Path

import gradio as gr

from variation_engine.pipeline import generate_pack


def run(files, category, num_outputs, amount, seed, pack_name):
    paths = [f.name for f in files]
    out_dir = str(Path(__file__).resolve().parent / "exports" / pack_name)
    result = generate_pack(paths, out_dir, pack_name, category, int(num_outputs), float(amount), int(seed))
    return (
        f"Generated {result['num_outputs']} files in {result['output_dir']}",
        result["preview_files"][0],
        result["preview_files"][1],
        result["preview_files"][2],
        result["metadata_path"],
    )


with gr.Blocks() as demo:
    gr.Markdown("# Audio Variation Generator POC")
    with gr.Row():
        files = gr.File(file_count="multiple", file_types=[".wav"], label="Input WAVs (1-10)")
        pack_name = gr.Textbox(value="footstep_wood", label="Pack name")
    category = gr.Dropdown(["auto", "footstep", "impact", "cloth", "ui_click"], value="auto", label="Category")
    num_outputs = gr.Slider(1, 50, value=20, step=1, label="Number of outputs")
    amount = gr.Slider(0.05, 1.0, value=0.35, step=0.01, label="Variation amount")
    seed = gr.Number(value=42, precision=0, label="Seed")
    btn = gr.Button("Generate pack")
    status = gr.Textbox(label="Status")
    prev_a = gr.Audio(label="A: source repeated")
    prev_b = gr.Audio(label="B: naive pitch/volume")
    prev_c = gr.Audio(label="C: generated pack")
    metadata = gr.File(label="variation_pack.json")
    btn.click(run, [files, category, num_outputs, amount, seed, pack_name], [status, prev_a, prev_b, prev_c, metadata])

if __name__ == "__main__":
    demo.launch()
