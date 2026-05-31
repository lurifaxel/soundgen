import gradio as gr
import os
import shutil
import sys
import tempfile
from pathlib import Path

if __package__ is None or __package__ == "":
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from audio_variation_baker.variation_engine.pipeline import generate_pack

def run_generation(files, pack_name, category, num_outputs, amount, seed):
    if not files:
        return "Please upload at least one WAV file.", None

    input_paths = [f.name for f in files]
    output_dir = tempfile.mkdtemp(prefix="audio_var_")

    try:
        metadata = generate_pack(
            input_paths=input_paths,
            output_dir=output_dir,
            pack_name=pack_name,
            category=category,
            num_outputs=num_outputs,
            variation_amount=amount,
            seed=seed
        )

        # Zip the output directory for download
        zip_path = shutil.make_archive(
            os.path.join(tempfile.gettempdir(), pack_name),
            'zip',
            output_dir
        )

        summary = f"Successfully generated {len(metadata['files'])} variations for pack '{pack_name}'."
        return summary, zip_path
    except Exception as e:
        return f"Error: {e}", None

with gr.Blocks(title="Audio Variation Generator") as demo:
    gr.Markdown("# Audio Variation Generator")
    gr.Markdown("Turn 1–10 short WAV files into a game-ready variation pack.")

    with gr.Row():
        with gr.Column():
            input_files = gr.File(file_count="multiple", file_types=[".wav"], label="Source WAV Files")
            pack_name = gr.Textbox(value="variation_pack", label="Pack Name")
            category = gr.Dropdown(choices=["footstep", "impact", "cloth", "ui", "auto"], value="auto", label="Category")
            num_outputs = gr.Slider(minimum=1, maximum=100, value=20, step=1, label="Number of Variations")
            amount = gr.Slider(minimum=0.0, maximum=1.0, value=0.35, label="Variation Amount")
            seed = gr.Number(value=42, label="Seed")
            generate_btn = gr.Button("Generate Pack")

        with gr.Column():
            output_text = gr.Textbox(label="Status")
            output_file = gr.File(label="Download Pack (.zip)")

    generate_btn.click(
        fn=run_generation,
        inputs=[input_files, pack_name, category, num_outputs, amount, seed],
        outputs=[output_text, output_file]
    )

if __name__ == "__main__":
    demo.launch(server_port=int(os.getenv("GRADIO_SERVER_PORT", "7860")))
