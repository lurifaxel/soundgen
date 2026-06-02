import os
import tempfile
import shutil
import sys
from pathlib import Path

# Allow direct execution via `python audio_variation_baker/app.py`.
if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

_reload_requested = "--reload" in sys.argv or os.getenv("AUDIO_VARIATION_RELOAD", "").lower() in {
    "1",
    "true",
    "yes",
}
if _reload_requested:
    repo_root = Path(__file__).resolve().parents[1]
    os.environ.setdefault("GRADIO_WATCH_DIRS", str(repo_root))
    os.environ.setdefault("GRADIO_WATCH_MODULE_NAME", "audio_variation_baker.app")
    os.environ.setdefault("GRADIO_WATCH_DEMO_PATH", str(Path(__file__).resolve()))
    os.environ.setdefault("GRADIO_WATCH_DEMO_NAME", "demo")
    os.environ.setdefault("GRADIO_HOT_RELOAD", "true")
    sys.argv = [arg for arg in sys.argv if arg != "--reload"]

import gradio as gr

from audio_variation_baker.editor_assets import EDITOR_HEAD, EDITOR_HTML
from audio_variation_baker.variation_engine.editing import (
    apply_editor_state,
    path_to_gradio_url,
)
from audio_variation_baker.variation_engine.pipeline import generate_pack
from audio_variation_baker.variation_engine.remote_gen import (
    generate_remote_sfx,
    remote_sfx_extension,
)

SUPPORTED_UPLOAD_TYPES = [".wav", ".mp3", ".ogg", ".flac"]


def _build_variation_preview(output_dir: str, metadata: dict) -> tuple[object, str | None]:
    variation_paths = [str(Path(output_dir) / item["path"]) for item in metadata.get("files", [])]
    choices = [(Path(path).name, path) for path in variation_paths]
    first_path = variation_paths[0] if variation_paths else None
    return gr.update(choices=choices, value=first_path), first_path

def _write_remote_source(result, pack_name: str, output_dir: str) -> str:
    source_path = os.path.join(
        output_dir,
        f"{pack_name}_remote_source{remote_sfx_extension(result.output_format)}",
    )
    Path(source_path).write_bytes(result.audio_bytes)
    return source_path


def _extract_file_path(file) -> str | None:
    if not file:
        return None
    if isinstance(file, list):
        file = file[0] if file else None
    if not file:
        return None
    if isinstance(file, str):
        return file
    return getattr(file, "name", None) or getattr(file, "path", None)


def select_uploaded_source(file, source_name):
    source_path = _extract_file_path(file)
    if not source_path:
        return "Please upload an audio file.", None, None, gr.update(interactive=False), gr.update(interactive=False)

    return (
        f'Selected source: {Path(source_path).name} as "{source_name or "untitled"}"',
        path_to_gradio_url(source_path),
        source_path,
        gr.update(interactive=True),
        gr.update(interactive=True),
    )


def generate_remote_source(prompt, duration, influence, loop, model_id, output_format, api_key, source_name):
    if not prompt:
        return "Please enter a prompt.", None, None, gr.update(interactive=False), gr.update(interactive=False)

    output_dir = tempfile.mkdtemp(prefix="audio_var_")

    try:
        result = generate_remote_sfx(
            prompt=prompt,
            api_key=api_key or None,
            duration_seconds=duration if duration > 0 else None,
            prompt_influence=influence,
            loop=loop,
            model_id=model_id,
            output_format=output_format or None,
        )
        source_label = (source_name or "untitled").strip() or "untitled"
        source_path = _write_remote_source(result, source_label, output_dir)
        summary = f'Generated source audio for "{source_label}".'
        return summary, path_to_gradio_url(source_path), source_path, gr.update(interactive=True), gr.update(interactive=True)
    except Exception as e:
        return f"Error: {e}", None, None, gr.update(interactive=False), gr.update(interactive=False)


def apply_source_edit(source_path, source_name, editor_state_json):
    if not source_path:
        return "Please select or generate a source sound first.", None, None, gr.update(interactive=False), gr.update(interactive=False)

    try:
        edited_path, state = apply_editor_state(
            source_path=source_path,
            source_name=source_name,
            editor_state_json=editor_state_json,
        )
        summary = (
            f"Applied edit: trim {state['trim_start']:.2f}s - {state['trim_end']:.2f}s, "
            f"volume {state['volume']:.2f}x."
        )
        return summary, path_to_gradio_url(edited_path), edited_path, gr.update(interactive=True), gr.update(interactive=True)
    except Exception as e:
        return f"Error: {e}", None, None, gr.update(interactive=False), gr.update(interactive=False)


def generate_variations(source_path, pack_name, category, num_outputs, amount, seed):
    if not source_path:
        return "Please select or generate a source sound first.", None, gr.update(choices=[], value=None), None

    output_dir = tempfile.mkdtemp(prefix="audio_var_pack_")

    try:
        metadata = generate_pack(
            input_paths=[source_path],
            output_dir=output_dir,
            pack_name=pack_name,
            category=category,
            num_outputs=num_outputs,
            variation_amount=amount,
            seed=seed
        )

        zip_path = shutil.make_archive(
            os.path.join(tempfile.gettempdir(), pack_name),
            "zip",
            output_dir,
        )

        variation_dropdown, first_variation = _build_variation_preview(output_dir, metadata)
        summary = f"Generated {len(metadata['files'])} variations for pack '{pack_name}'."
        return summary, zip_path, variation_dropdown, first_variation
    except Exception as e:
        return f"Error: {e}", None, gr.update(choices=[], value=None), None

with gr.Blocks(title="Audio Variation Generator") as demo:
    gr.Markdown("# Audio Variation Generator")
    gr.Markdown("Step 1: choose or generate a source sound. Step 2: generate variations from that sound.")

    selected_source = gr.State(value=None)

    with gr.Tabs():
        with gr.Tab("1. Source"):
            source_name = gr.Textbox(value="source_sound", label="Source Name")
            with gr.Row():
                with gr.Column(scale=4):
                    with gr.Tabs():
                        with gr.Tab("Upload"):
                            input_file = gr.File(
                                file_count="single",
                                file_types=SUPPORTED_UPLOAD_TYPES,
                                label="Upload Source Audio",
                            )
                            upload_select_btn = gr.Button("Use Uploaded Sound")

                        with gr.Tab("Generate"):
                            remote_prompt = gr.Textbox(
                                placeholder="e.g., footsteps on gravel",
                                label="Prompt",
                            )
                            remote_generate_source_btn = gr.Button("Generate Source Sound")

                            with gr.Accordion("Advanced Source Settings", open=False):
                                remote_duration = gr.Slider(minimum=0.0, maximum=30.0, value=0.0, step=0.1, label="Duration (0.0 = auto)")
                                remote_influence = gr.Slider(minimum=0.0, maximum=1.0, value=0.3, step=0.05, label="Prompt Influence")
                                remote_loop = gr.Checkbox(value=False, label="Loop")
                                remote_model_id = gr.Textbox(value="eleven_text_to_sound_v2", label="Model ID")
                                remote_output_format = gr.Textbox(value="mp3_44100_128", label="Output Format")
                                remote_api_key = gr.Textbox(
                                    value="",
                                    label="ElevenLabs API Key",
                                    placeholder="Optional. Falls back to ELEVENLABS_API_KEY.",
                                    type="password",
                                )

                with gr.Column(scale=6):
                    gr.HTML(EDITOR_HTML)
                    source_status = gr.Textbox(label="Status")
                    source_url_box = gr.Textbox(visible=False, elem_id="source-url-box")
                    editor_state_box = gr.Textbox(visible=False)
                    source_current_label = gr.Textbox(label="Current Source", interactive=False)
                    source_apply_btn = gr.Button("Apply Edit to Source", interactive=False)

        with gr.Tab("2. Variations"):
            with gr.Row():
                with gr.Column():
                    pack_name = gr.Textbox(value="variation_pack", label="Pack Name")
                    category = gr.Dropdown(choices=["footstep", "impact", "cloth", "ui", "auto"], value="auto", label="Category")
                    num_outputs = gr.Slider(minimum=1, maximum=100, value=20, step=1, label="Number of Variations")
                    amount = gr.Slider(minimum=0.0, maximum=1.0, value=0.35, label="Variation Amount")
                    seed = gr.Number(value=42, label="Seed")
                    generate_btn = gr.Button("Generate Variations", interactive=False)

                with gr.Column():
                    variation_status = gr.Textbox(label="Status")
                    variation_zip = gr.File(label="Download Pack (.zip)")
                    variation_select = gr.Dropdown(choices=[], label="Preview Variation")
                    variation_audio = gr.Audio(label="Selected Variation", type="filepath")

    upload_select_btn.click(
        fn=select_uploaded_source,
        inputs=[input_file, source_name],
        outputs=[source_status, source_url_box, selected_source, source_apply_btn, generate_btn],
    )

    remote_generate_source_btn.click(
        fn=generate_remote_source,
        inputs=[
            remote_prompt,
            remote_duration,
            remote_influence,
            remote_loop,
            remote_model_id,
            remote_output_format,
            remote_api_key,
            source_name,
        ],
        outputs=[source_status, source_url_box, selected_source, source_apply_btn, generate_btn],
    )

    def _sync_source_ui(source_path):
        if not source_path:
            return "No source selected yet."
        return f"Current source: {Path(source_path).name}"

    selected_source.change(
        fn=_sync_source_ui,
        inputs=[selected_source],
        outputs=[source_current_label],
    )

    source_apply_btn.click(
        fn=apply_source_edit,
        inputs=[selected_source, source_name, editor_state_box],
        outputs=[source_status, source_url_box, selected_source, source_apply_btn, generate_btn],
        js="""
        (source_path, source_name, editor_state_json) => {
            const editor = window.__soundEditor;
            const editorState = editor && editor.ready && editor.getState ? editor.getState() : { trim_start: 0, trim_end: 0, volume: 1 };
            return [source_path, source_name, JSON.stringify(editorState || editor_state_json || {})];
        }
        """,
    )

    generate_btn.click(
        fn=generate_variations,
        inputs=[selected_source, pack_name, category, num_outputs, amount, seed],
        outputs=[variation_status, variation_zip, variation_select, variation_audio],
    )

    variation_select.change(
        fn=lambda path: path,
        inputs=[variation_select],
        outputs=[variation_audio],
    )

if __name__ == "__main__":
    demo.launch(head=EDITOR_HEAD, debug=_reload_requested, show_error=_reload_requested)
