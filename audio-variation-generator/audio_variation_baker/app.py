import gradio as gr
import os
import tempfile
import shutil
import soundfile as sf
from pathlib import Path
from audio_variation_baker.variation_engine.pipeline import generate_pack
from audio_variation_baker.variation_engine.remote_gen import generate_remote_sfx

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

def run_remote_generation(prompt, duration, influence, pack_name, category, num_outputs, amount, seed):
    if not prompt:
        return "Please enter a prompt.", None

    output_dir = tempfile.mkdtemp(prefix="audio_var_remote_")

    try:
        # 1. Generate remote source
        data, sr = generate_remote_sfx(
            prompt=prompt,
            duration_seconds=duration if duration > 0 else None,
            prompt_influence=influence
        )

        source_path = os.path.join(output_dir, f"{pack_name}_remote_source.wav")
        sf.write(source_path, data, sr)

        # 2. Generate pack from that source
        metadata = generate_pack(
            input_paths=[source_path],
            output_dir=output_dir,
            pack_name=pack_name,
            category=category,
            num_outputs=num_outputs,
            variation_amount=amount,
            seed=seed
        )

        # Zip the output directory
        zip_path = shutil.make_archive(
            os.path.join(tempfile.gettempdir(), pack_name),
            'zip',
            output_dir
        )

        summary = f"Generated remote source and {len(metadata['files'])} variations for pack '{pack_name}'."
        return summary, zip_path
    except Exception as e:
        return f"Error: {e}", None

with gr.Blocks(title="Audio Variation Generator") as demo:
    gr.Markdown("# Audio Variation Generator")
    gr.Markdown("Turn short audio files or text prompts into a game-ready variation pack.")

    with gr.Tabs():
        with gr.Tab("Local Files"):
            with gr.Row():
                with gr.Column():
                    input_files = gr.File(file_count="multiple", file_types=[".wav", ".mp3", ".ogg", ".flac"], label="Source Audio Files")
                    local_pack_name = gr.Textbox(value="variation_pack", label="Pack Name")
                    local_category = gr.Dropdown(choices=["footstep", "impact", "cloth", "ui", "auto"], value="auto", label="Category")
                    local_num_outputs = gr.Slider(minimum=1, maximum=100, value=20, step=1, label="Number of Variations")
                    local_amount = gr.Slider(minimum=0.0, maximum=1.0, value=0.35, label="Variation Amount")
                    local_seed = gr.Number(value=42, label="Seed")
                    local_generate_btn = gr.Button("Generate Pack")

                with gr.Column():
                    local_output_text = gr.Textbox(label="Status")
                    local_output_file = gr.File(label="Download Pack (.zip)")

        with gr.Tab("Generate from Text"):
            with gr.Row():
                with gr.Column():
                    remote_prompt = gr.Textbox(placeholder="e.g., footsteps on gravel", label="Prompt")
                    with gr.Accordion("Advanced Remote Settings", open=False):
                        remote_duration = gr.Slider(minimum=0.0, maximum=30.0, value=0.0, step=0.1, label="Duration (0.0 = auto)")
                        remote_influence = gr.Slider(minimum=0.0, maximum=1.0, value=0.3, step=0.05, label="Prompt Influence")

                    remote_pack_name = gr.Textbox(value="remote_pack", label="Pack Name")
                    remote_category = gr.Dropdown(choices=["footstep", "impact", "cloth", "ui", "auto"], value="auto", label="Category")
                    remote_num_outputs = gr.Slider(minimum=1, maximum=100, value=20, step=1, label="Number of Variations")
                    remote_amount = gr.Slider(minimum=0.0, maximum=1.0, value=0.35, label="Variation Amount")
                    remote_seed = gr.Number(value=42, label="Seed")
                    remote_generate_btn = gr.Button("Generate Remote Pack")

                with gr.Column():
                    remote_output_text = gr.Textbox(label="Status")
                    remote_output_file = gr.File(label="Download Pack (.zip)")

    local_generate_btn.click(
        fn=run_generation,
        inputs=[input_files, local_pack_name, local_category, local_num_outputs, local_amount, local_seed],
        outputs=[local_output_text, local_output_file]
    )

    remote_generate_btn.click(
        fn=run_remote_generation,
        inputs=[remote_prompt, remote_duration, remote_influence, remote_pack_name, remote_category, remote_num_outputs, remote_amount, remote_seed],
        outputs=[remote_output_text, remote_output_file]
    )

if __name__ == "__main__":
    demo.launch()
