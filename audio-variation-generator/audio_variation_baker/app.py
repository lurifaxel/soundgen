import os
import shutil
import sys
import re
from pathlib import Path

# Allow direct execution via `python audio_variation_baker/app.py`.
if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

_reload_requested = "--reload" in sys.argv or os.getenv("AUDIO_VARIATION_RELOAD", "").lower() in {
    "1",
    "true",
    "yes",
}

# Gradio enables its in-process source reloader when these variables are set.
# Keep this enabled for normal `python audio_variation_baker/app.py` startup.
repo_root = Path(__file__).resolve().parents[1]
watch_dirs = [repo_root / "audio_variation_baker", repo_root / "tests"]
os.environ.setdefault("GRADIO_WATCH_DIRS", ",".join(str(path) for path in watch_dirs))
os.environ.setdefault("GRADIO_WATCH_MODULE_NAME", "audio_variation_baker.app")
os.environ.setdefault("GRADIO_WATCH_DEMO_PATH", str(Path(__file__).resolve()))
os.environ.setdefault("GRADIO_WATCH_DEMO_NAME", "demo")
os.environ.setdefault("GRADIO_HOT_RELOAD", "true")
sys.argv = [arg for arg in sys.argv if arg != "--reload"]

import gradio as gr

from audio_variation_baker.editor_assets import EDITOR_HEAD, EDITOR_HTML, EDITOR_JS
from audio_variation_baker.variation_engine.editing import (
    apply_editor_state,
    path_to_gradio_url,
)
from audio_variation_baker.variation_engine.pipeline import generate_pack
from audio_variation_baker.variation_engine.remote_gen import (
    FAL_AUDIO_TO_AUDIO_SFX_MODEL,
    FAL_TEXT_TO_SFX_MODEL,
    LOCAL_STABLE_AUDIO_MODELS,
    LOCAL_STABLE_AUDIO_MODEL,
    edit_fal_sfx,
    edit_local_sfx,
    generate_fal_sfx,
    generate_local_sfx,
    generate_remote_sfx,
    local_editing_weights_ready,
    remote_sfx_extension,
)

SUPPORTED_UPLOAD_TYPES = [".wav", ".mp3", ".ogg", ".flac"]
DOWNLOADS_DIR = Path.home() / "Downloads" / "Audio Variation Generator"
PROVIDERS = ["ElevenLabs", "fal.ai", "Local Stable Audio"]
PROVIDER_MODELS = {
    "ElevenLabs": ["eleven_text_to_sound_v2"],
    "fal.ai": [FAL_TEXT_TO_SFX_MODEL],
    "Local Stable Audio": LOCAL_STABLE_AUDIO_MODELS,
}
EDIT_PROVIDERS = ["fal.ai", "Local Stable Audio"]
EDIT_PROVIDER_MODELS = {
    "fal.ai": [FAL_AUDIO_TO_AUDIO_SFX_MODEL],
    "Local Stable Audio": LOCAL_STABLE_AUDIO_MODELS,
}


def _generation_provider_updates(selected_provider):
    is_eleven = selected_provider == "ElevenLabs"
    is_local = selected_provider == "Local Stable Audio"
    choices = PROVIDER_MODELS[selected_provider]
    local_visibility = gr.update(visible=is_local)
    return (
        gr.update(choices=choices, value=choices[0]),
        gr.update(visible=is_eleven),
        gr.update(visible=is_eleven),
        gr.update(visible=is_eleven),
        gr.update(visible=is_eleven),
        local_visibility,
        local_visibility,
        local_visibility,
        local_visibility,
        local_visibility,
        local_visibility,
        local_visibility,
        local_visibility,
        local_visibility,
    )


def _edit_provider_updates(selected_provider):
    choices = EDIT_PROVIDER_MODELS[selected_provider]
    return gr.update(choices=choices, value=choices[0]), gr.update(visible=selected_provider == "Local Stable Audio")


def _local_model_updates(model):
    is_medium = model == "medium"
    decoder = "same-l" if is_medium else "same-s"
    note = (
        "Medium uses the larger model and decoder. It needs more memory and runs slower."
        if is_medium
        else "Small SFX is the recommended model for game sound effects."
    )
    return decoder, note


GENERATION_PREFERENCE_DEFAULTS = {
    "source_name": "source_sound",
    "provider": "Local Stable Audio",
    "prompt": "SNES-game spaceship thruster",
    "duration": 0.0,
    "influence": 0.3,
    "loop": False,
    "model_id": LOCAL_STABLE_AUDIO_MODEL,
    "output_format": "mp3_44100_128",
    "local_steps": 8,
    "local_cfg": 1.0,
    "local_apg": 1.0,
    "local_seed": None,
    "local_negative_prompt": "",
    "local_dtype": "fp16",
    "local_model_path": os.getenv("STABLE_AUDIO_LOCAL_PATH", ""),
    "edit_provider": "Local Stable Audio",
    "edit_prompt": "",
    "edit_model": LOCAL_STABLE_AUDIO_MODEL,
    "edit_noise": 0.65,
    "pack_name": "variation_pack",
    "category": "auto",
    "num_outputs": 20,
    "amount": 0.35,
    "variation_seed": 42,
}


def _capture_generation_preferences(provider, prompt, duration, influence, loop, model_id, output_format, api_key, local_steps, local_cfg, local_apg, local_seed, local_negative_prompt, local_dtype, local_model_path):
    """Return generation controls for browser persistence."""
    return {
        "provider": provider,
        "prompt": prompt,
        "duration": duration,
        "influence": influence,
        "loop": loop,
        "model_id": model_id,
        "output_format": output_format,
        "local_steps": local_steps,
        "local_cfg": local_cfg,
        "local_apg": local_apg,
        "local_seed": local_seed,
        "local_negative_prompt": local_negative_prompt,
        "local_dtype": local_dtype,
        "local_model_path": local_model_path,
    }


def _restore_generation_preferences(preferences):
    """Restore persisted generation controls and provider-specific model choices."""
    values = {**GENERATION_PREFERENCE_DEFAULTS, **(preferences or {})}
    provider = values["provider"] if values["provider"] in PROVIDERS else GENERATION_PREFERENCE_DEFAULTS["provider"]
    choices = PROVIDER_MODELS[provider]
    model_id = values["model_id"] if values["model_id"] in choices else choices[0]
    is_eleven = provider == "ElevenLabs"
    is_local = provider == "Local Stable Audio"
    local_update = gr.update(visible=is_local)
    return (
        gr.update(value=provider),
        gr.update(value=values["prompt"]),
        gr.update(value=values["duration"]),
        gr.update(value=values["influence"], visible=is_eleven),
        gr.update(value=values["loop"], visible=is_eleven),
        gr.update(choices=choices, value=model_id),
        gr.update(value=values["output_format"], visible=is_eleven),
        gr.update(value="", visible=is_eleven),
        gr.update(value=values["local_steps"], **local_update),
        gr.update(value=values["local_cfg"], **local_update),
        gr.update(value=values["local_apg"], **local_update),
        gr.update(value=values["local_seed"], **local_update),
        gr.update(value=values["local_negative_prompt"], **local_update),
        gr.update(value=values["local_dtype"], **local_update),
        gr.update(value=values["local_model_path"], **local_update),
    )


def _capture_all_preferences(
    source_name,
    provider,
    prompt,
    duration,
    influence,
    loop,
    model_id,
    output_format,
    api_key,
    local_steps,
    local_cfg,
    local_apg,
    local_seed,
    local_negative_prompt,
    local_dtype,
    local_model_path,
    edit_provider,
    edit_prompt,
    edit_model,
    edit_noise,
    pack_name,
    category,
    num_outputs,
    amount,
    variation_seed,
):
    """Capture all user-editable settings, excluding secrets."""
    return {
        "source_name": source_name,
        "provider": provider,
        "prompt": prompt,
        "duration": duration,
        "influence": influence,
        "loop": loop,
        "model_id": model_id,
        "output_format": output_format,
        "local_steps": local_steps,
        "local_cfg": local_cfg,
        "local_apg": local_apg,
        "local_seed": local_seed,
        "local_negative_prompt": local_negative_prompt,
        "local_dtype": local_dtype,
        "local_model_path": local_model_path,
        "edit_provider": edit_provider,
        "edit_prompt": edit_prompt,
        "edit_model": edit_model,
        "edit_noise": edit_noise,
        "pack_name": pack_name,
        "category": category,
        "num_outputs": num_outputs,
        "amount": amount,
        "variation_seed": variation_seed,
    }


def _restore_all_preferences(preferences):
    """Restore persisted source, generation, editing, and variation settings."""
    values = {**GENERATION_PREFERENCE_DEFAULTS, **(preferences or {})}
    provider = values["provider"] if values["provider"] in PROVIDERS else GENERATION_PREFERENCE_DEFAULTS["provider"]
    provider_choices = PROVIDER_MODELS[provider]
    model_id = values["model_id"] if values["model_id"] in provider_choices else provider_choices[0]
    edit_provider = values["edit_provider"] if values["edit_provider"] in EDIT_PROVIDERS else GENERATION_PREFERENCE_DEFAULTS["edit_provider"]
    edit_choices = EDIT_PROVIDER_MODELS[edit_provider]
    edit_model = values["edit_model"] if values["edit_model"] in edit_choices else edit_choices[0]
    category_choices = ["footstep", "impact", "cloth", "ui", "auto"]
    category = values["category"] if values["category"] in category_choices else "auto"
    is_eleven = provider == "ElevenLabs"
    is_local = provider == "Local Stable Audio"
    local_update = gr.update(visible=is_local)
    return (
        gr.update(value=values["source_name"]),
        gr.update(value=provider),
        gr.update(value=values["prompt"]),
        gr.update(value=values["duration"]),
        gr.update(value=values["influence"], visible=is_eleven),
        gr.update(value=values["loop"], visible=is_eleven),
        gr.update(choices=provider_choices, value=model_id),
        gr.update(value=values["output_format"], visible=is_eleven),
        gr.update(value="", visible=is_eleven),
        gr.update(value=values["local_steps"], **local_update),
        gr.update(value=values["local_cfg"], **local_update),
        gr.update(value=values["local_apg"], **local_update),
        gr.update(value=values["local_seed"], **local_update),
        gr.update(value=values["local_negative_prompt"], **local_update),
        gr.update(value=values["local_dtype"], **local_update),
        gr.update(value=values["local_model_path"], **local_update),
        gr.update(value=edit_provider),
        gr.update(value=values["edit_prompt"]),
        gr.update(choices=edit_choices, value=edit_model),
        gr.update(value=values["edit_noise"]),
        gr.update(value=values["pack_name"]),
        gr.update(choices=category_choices, value=category),
        gr.update(value=values["num_outputs"]),
        gr.update(value=values["amount"]),
        gr.update(value=values["variation_seed"]),
        gr.update(visible=edit_provider == "Local Stable Audio"),
    )


def _safe_name(value: str | None, fallback: str) -> str:
    name = (value or fallback).strip() or fallback
    return re.sub(r"[^A-Za-z0-9._-]+", "_", name)


def _download_path(name: str, suffix: str) -> Path:
    DOWNLOADS_DIR.mkdir(parents=True, exist_ok=True)
    return DOWNLOADS_DIR / f"{_safe_name(name, 'audio')}{suffix}"


def _build_variation_preview(output_dir: str, metadata: dict) -> tuple[object, str | None]:
    variation_paths = [str(Path(output_dir) / item["path"]) for item in metadata.get("files", [])]
    choices = [(Path(path).name, path) for path in variation_paths]
    first_path = variation_paths[0] if variation_paths else None
    return gr.update(choices=choices, value=first_path), first_path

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
        return "Please upload an audio file.", None, None, None, gr.update(interactive=False), gr.update(interactive=False), gr.update(interactive=False)

    return (
        f'Selected source: {Path(source_path).name} as "{source_name or "untitled"}"',
        path_to_gradio_url(source_path),
        source_path,
        source_path,
        gr.update(interactive=True),
        gr.update(interactive=True),
        gr.update(interactive=True),
    )


def generate_remote_source(provider, prompt, duration, influence, loop, model_id, output_format, api_key, local_path, local_steps, local_cfg, local_apg, local_seed, local_negative_prompt, local_dtype, source_name):
    if not prompt:
        return "Please enter a prompt.", None, None, None, gr.update(interactive=False), gr.update(interactive=False), gr.update(interactive=False)

    source_label = _safe_name(source_name, "untitled")

    try:
        if provider == "fal.ai":
            result = generate_fal_sfx(
                prompt=prompt,
                model_id=model_id or FAL_TEXT_TO_SFX_MODEL,
                duration_seconds=duration if duration > 0 else None,
                api_key=None,
            )
        elif provider == "Local Stable Audio":
            result = generate_local_sfx(
                prompt=prompt,
                model_id=model_id or LOCAL_STABLE_AUDIO_MODEL,
                duration_seconds=duration if duration > 0 else None,
                cli_path=local_path or None,
                steps=local_steps,
                cfg=local_cfg,
                apg=local_apg,
                seed=local_seed,
                negative_prompt=local_negative_prompt,
                dit_dtype=local_dtype,
            )
        else:
            result = generate_remote_sfx(
                prompt=prompt,
                api_key=api_key or None,
                duration_seconds=duration if duration > 0 else None,
                prompt_influence=influence,
                loop=loop,
                model_id=model_id or "eleven_text_to_sound_v2",
                output_format=output_format or None,
            )
        source_path = _download_path(source_label, remote_sfx_extension(result.output_format))
        source_path.write_bytes(result.audio_bytes)
        summary = f'Generated source audio for "{source_label}". Press play below to listen.'
        return summary, path_to_gradio_url(str(source_path), cache_bust=True), str(source_path), str(source_path), gr.update(interactive=True), gr.update(interactive=True), gr.update(interactive=True)
    except Exception as e:
        return f"Error: {e}", None, None, None, gr.update(interactive=False), gr.update(interactive=False), gr.update(interactive=False)


def edit_source_with_provider(provider, source_path, prompt, model_id, noise_level, local_path, local_steps, local_cfg, local_apg, local_seed, local_negative_prompt, local_dtype, source_name):
    source_path = _extract_file_path(source_path)
    if not source_path:
        return "Generate or select a source sound first.", None, None, None, gr.update(interactive=False), gr.update(interactive=False), gr.update(interactive=False)
    if not prompt or not prompt.strip():
        return "Describe the edit you want to make.", None, None, None, gr.update(interactive=True), gr.update(interactive=True), gr.update(interactive=True)

    try:
        if provider == "Local Stable Audio":
            result = edit_local_sfx(
                source_path=source_path,
                prompt=prompt.strip(),
                model_id=model_id or LOCAL_STABLE_AUDIO_MODEL,
                noise_level=noise_level,
                cli_path=local_path or None,
                steps=local_steps,
                cfg=local_cfg,
                apg=local_apg,
                seed=local_seed,
                negative_prompt=local_negative_prompt,
                dit_dtype=local_dtype,
            )
        else:
            result = edit_fal_sfx(
                source_path=source_path,
                prompt=prompt.strip(),
                model_id=model_id or FAL_AUDIO_TO_AUDIO_SFX_MODEL,
                noise_level=noise_level,
            )
        source_label = _safe_name(source_name, "source_sound")
        provider_label = "local_edit" if provider == "Local Stable Audio" else "fal_edit"
        edited_path = _download_path(f"{source_label}_{provider_label}", remote_sfx_extension(result.output_format))
        edited_path.write_bytes(result.audio_bytes)
        return (
            f"Created a {provider} edit for {source_label}.",
            path_to_gradio_url(str(edited_path), cache_bust=True),
            str(edited_path),
            str(edited_path),
            gr.update(interactive=True),
            gr.update(interactive=True),
            gr.update(interactive=True),
        )
    except Exception as e:
        return f"{provider} edit failed: {e}", None, None, None, gr.update(interactive=True), gr.update(interactive=True), gr.update(interactive=True)


def edit_source_with_progress(provider, source_path, prompt, model_id, noise_level, local_path, local_steps, local_cfg, local_apg, local_seed, local_negative_prompt, local_dtype, source_name):
    """Show local setup progress before running the blocking edit operation."""
    resolved_source = _extract_file_path(source_path)
    if resolved_source and provider == "Local Stable Audio":
        ready = local_editing_weights_ready(model_id or LOCAL_STABLE_AUDIO_MODEL, local_path or None)
        size = "1.7 GB" if model_id == "medium" else "215 MB"
        message = (
            "Preparing local edit."
            if ready
            else f"Downloading the one-time {size} local editing encoder, then editing the source."
        )
        yield (
            message,
            path_to_gradio_url(resolved_source),
            resolved_source,
            resolved_source,
            gr.update(interactive=False),
            gr.update(interactive=False),
            gr.update(interactive=False),
        )
    yield edit_source_with_provider(
        provider,
        source_path,
        prompt,
        model_id,
        noise_level,
        local_path,
        local_steps,
        local_cfg,
        local_apg,
        local_seed,
        local_negative_prompt,
        local_dtype,
        source_name,
    )


def apply_source_edit(source_path, source_name, editor_state_json):
    if not source_path:
        return "Please select or generate a source sound first.", None, None, None, gr.update(interactive=False), gr.update(interactive=False), gr.update(interactive=False)

    try:
        edited_path, state = apply_editor_state(
            source_path=source_path,
            source_name=source_name,
            editor_state_json=editor_state_json,
            output_dir=str(DOWNLOADS_DIR),
        )
        summary = (
            f"Applied edit: trim {state['trim_start']:.2f}s - {state['trim_end']:.2f}s, "
            f"volume {state['volume_start']:.2f}x to {state['volume_end']:.2f}x, "
            f"speed {state['speed']:.2f}x."
        )
        return summary, path_to_gradio_url(edited_path, cache_bust=True), edited_path, edited_path, gr.update(interactive=True), gr.update(interactive=True), gr.update(interactive=True)
    except Exception as e:
        return f"Error: {e}", None, None, None, gr.update(interactive=False), gr.update(interactive=False), gr.update(interactive=False)


def download_source_edit(source_path, source_name, editor_state_json):
    """Render the current editor state and return the resulting file to Gradio's download control."""
    if not source_path:
        return None
    edited_path, _ = apply_editor_state(
        source_path=source_path,
        source_name=source_name,
        editor_state_json=editor_state_json,
        output_dir=str(DOWNLOADS_DIR),
    )
    return edited_path


def generate_variations(source_path, pack_name, category, num_outputs, amount, seed):
    if not source_path:
        return "Please select or generate a source sound first.", None, gr.update(choices=[], value=None), None

    safe_pack_name = _safe_name(pack_name, "variation_pack")
    output_dir = DOWNLOADS_DIR / safe_pack_name
    if output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        metadata = generate_pack(
            input_paths=[source_path],
            output_dir=output_dir,
            pack_name=safe_pack_name,
            category=category,
            num_outputs=num_outputs,
            variation_amount=amount,
            seed=seed
        )

        zip_path = shutil.make_archive(
            str(_download_path(safe_pack_name, ".zip").with_suffix("")),
            "zip",
            output_dir,
        )

        variation_dropdown, first_variation = _build_variation_preview(output_dir, metadata)
        if not metadata.get("files"):
            raise RuntimeError("The generator produced no usable variations. Try a louder source or a lower variation amount.")
        summary = f"Generated {len(metadata['files'])} variations for pack '{safe_pack_name}'. Saved to {output_dir}."
        return summary, zip_path, variation_dropdown, first_variation
    except Exception as e:
        return f"Error: {e}", None, gr.update(choices=[], value=None), None

with gr.Blocks(title="Audio Variation Generator") as demo:
    gr.Markdown("# Audio Variation Generator")
    gr.Markdown("Step 1: choose or generate a source sound. Step 2: generate variations from that sound.")

    selected_source = gr.State(value=None)
    generation_preferences = gr.BrowserState(
        default_value=GENERATION_PREFERENCE_DEFAULTS,
        storage_key="audio-variation-generator-generation-preferences-v2",
        secret=os.getenv(
            "AUDIO_VARIATION_BROWSER_STATE_SECRET",
            "audio-variation-generator-preferences-v2",
        ),
    )

    with gr.Tabs():
        with gr.Tab("1. Source"):
            source_name = gr.Textbox(value="source_sound", label="Source Name")
            with gr.Row():
                with gr.Column(scale=4):
                    with gr.Tabs(selected="Generate"):
                        with gr.Tab("Upload", id="Upload"):
                            input_file = gr.File(
                                file_count="single",
                                file_types=SUPPORTED_UPLOAD_TYPES,
                                label="Upload Source Audio",
                            )
                            upload_select_btn = gr.Button("Use Uploaded Sound")

                        with gr.Tab("Generate", id="Generate"):
                            provider = gr.Dropdown(choices=PROVIDERS, value="Local Stable Audio", label="Generation Provider")
                            remote_prompt = gr.Textbox(
                                value="SNES-game spaceship thruster",
                                placeholder="e.g., footsteps on gravel",
                                label="Prompt",
                            )
                            remote_generate_source_btn = gr.Button("Generate Source Sound")

                            with gr.Accordion("Advanced Source Settings", open=True):
                                remote_duration = gr.Slider(minimum=0.0, maximum=30.0, value=0.0, step=0.1, label="Duration (0.0 = auto)")
                                remote_influence = gr.Slider(minimum=0.0, maximum=1.0, value=0.3, step=0.05, label="Prompt Influence")
                                remote_loop = gr.Checkbox(value=False, label="Loop")
                                remote_model_id = gr.Dropdown(
                                    choices=PROVIDER_MODELS["Local Stable Audio"],
                                    value=LOCAL_STABLE_AUDIO_MODEL,
                                    label="Model",
                                    filterable=True,
                                )
                                remote_output_format = gr.Textbox(value="mp3_44100_128", label="Output Format")
                                remote_api_key = gr.Textbox(
                                    value="",
                                    label="ElevenLabs API Key",
                                    placeholder="Optional. Falls back to ELEVENLABS_API_KEY.",
                                    type="password",
                                )
                                local_decoder = gr.Textbox(value="same-s", label="Decoder", interactive=False, visible=True)
                                local_model_note = gr.Markdown("Small SFX is the recommended model for game sound effects.", visible=True)
                                local_steps = gr.Slider(minimum=1, maximum=16, value=8, step=1, label="Sampling Steps", visible=True)
                                local_cfg = gr.Slider(minimum=0.0, maximum=10.0, value=1.0, step=0.1, label="Prompt Guidance (CFG)", visible=True)
                                local_apg = gr.Slider(minimum=0.0, maximum=10.0, value=1.0, step=0.1, label="Adaptive Guidance (APG)", visible=True)
                                local_seed = gr.Number(value=None, label="Seed (blank = random)", precision=0, visible=True)
                                local_negative_prompt = gr.Textbox(label="Negative Prompt", placeholder="e.g., music, speech, vocals", visible=True)
                                local_dtype = gr.Dropdown(choices=["fp16", "fp32"], value="fp16", label="Compute Precision", visible=True)
                                local_model_path = gr.Textbox(
                                    value=os.getenv("STABLE_AUDIO_LOCAL_PATH", ""),
                                    label="Local Stable Audio Path",
                                    placeholder="Optional. Defaults to automatic detection",
                                    visible=True,
                                )

                with gr.Column(scale=6):
                    source_audio = gr.Audio(label="Source Playback", type="filepath", interactive=False, elem_id="source-playback")
                    gr.HTML(EDITOR_HTML)
                    download_edit_btn = gr.DownloadButton(
                        "⇩",
                        elem_id="download-edited-source",
                        elem_classes=["download-bridge"],
                        interactive=True,
                    )
                    edit_provider = gr.Dropdown(
                        choices=EDIT_PROVIDERS,
                        value="Local Stable Audio",
                        label="Edit Provider",
                    )
                    edit_prompt = gr.Textbox(
                        label="Edit Source with a Prompt",
                        placeholder="e.g., make this thruster deeper and more mechanical",
                    )
                    edit_model = gr.Dropdown(
                        choices=EDIT_PROVIDER_MODELS["Local Stable Audio"],
                        value=LOCAL_STABLE_AUDIO_MODEL,
                        label="Edit Model",
                        filterable=True,
                    )
                    edit_noise = gr.Slider(minimum=0.1, maximum=1.0, value=0.65, step=0.05, label="Edit Strength")
                    edit_local_settings = gr.Markdown(
                        "Local editing uses the local Stable Audio settings on the left.",
                        visible=True,
                    )
                    edit_btn = gr.Button("Edit Source", interactive=False)
                    source_status = gr.Textbox(label="Status")
                    # Keep this bridge mounted so the custom editor can read generated file URLs.
                    # CSS hides it visually without removing it from the DOM.
                    source_url_box = gr.Textbox(visible=True, elem_id="source-url-box", elem_classes=["source-url-bridge"], label="")
                    editor_state_box = gr.Textbox(visible=True, elem_id="editor-state-box", elem_classes=["editor-state-bridge"], label="")
                    source_current_label = gr.Textbox(label="Current Source", interactive=False)
                    with gr.Row():
                        source_apply_btn = gr.Button("Apply Edit to Source", interactive=False)
                        generate_from_source_btn = gr.Button("Generate Variations →", interactive=False, variant="primary")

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
        outputs=[source_status, source_url_box, selected_source, source_audio, source_apply_btn, generate_btn, generate_from_source_btn],
    )

    remote_generate_source_btn.click(
        fn=generate_remote_source,
        inputs=[
            provider,
            remote_prompt,
            remote_duration,
            remote_influence,
            remote_loop,
            remote_model_id,
            remote_output_format,
            remote_api_key,
            local_model_path,
            local_steps,
            local_cfg,
            local_apg,
            local_seed,
            local_negative_prompt,
            local_dtype,
            source_name,
        ],
        outputs=[source_status, source_url_box, selected_source, source_audio, source_apply_btn, generate_btn, generate_from_source_btn],
    )

    provider.change(
        fn=_generation_provider_updates,
        inputs=[provider],
        outputs=[
            remote_model_id,
            remote_influence,
            remote_loop,
            remote_output_format,
            remote_api_key,
            local_decoder,
            local_model_note,
            local_steps,
            local_cfg,
            local_apg,
            local_seed,
            local_negative_prompt,
            local_dtype,
            local_model_path,
        ],
    )

    edit_provider.change(
        fn=_edit_provider_updates,
        inputs=[edit_provider],
        outputs=[edit_model, edit_local_settings],
    )

    remote_model_id.change(
        fn=_local_model_updates,
        inputs=[remote_model_id],
        outputs=[local_decoder, local_model_note],
    )

    edit_model.change(
        fn=_local_model_updates,
        inputs=[edit_model],
        outputs=[local_decoder, local_model_note],
    )

    edit_btn.click(
        fn=edit_source_with_progress,
        inputs=[edit_provider, source_audio, edit_prompt, edit_model, edit_noise, local_model_path, local_steps, local_cfg, local_apg, local_seed, local_negative_prompt, local_dtype, source_name],
        outputs=[source_status, source_url_box, selected_source, source_audio, source_apply_btn, generate_btn, generate_from_source_btn],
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

    selected_source.change(
        fn=lambda path: gr.update(interactive=bool(path)),
        inputs=[selected_source],
        outputs=[edit_btn],
    )

    source_apply_btn.click(
        fn=apply_source_edit,
        inputs=[selected_source, source_name, editor_state_box],
        outputs=[source_status, source_url_box, selected_source, source_audio, source_apply_btn, generate_btn, generate_from_source_btn],
        js="""
        (source_path, source_name, editor_state_json) => {
            const editor = window.__soundEditor;
            const editorState = (window.__soundEditorState || (editor && editor.ready && editor.getState ? editor.getState() : null)) || { trim_start: 0, trim_end: 0, volume_start: 1, volume_end: 1, speed: 1 };
            return [source_path, source_name, JSON.stringify(editorState || editor_state_json || {})];
        }
        """,
    )

    download_edit_btn.click(
        fn=download_source_edit,
        inputs=[selected_source, source_name, editor_state_box],
        outputs=[download_edit_btn],
        js="""
        (source_path, source_name, editor_state_json) => {
            const editorState = window.__soundEditorState || { trim_start: 0, trim_end: 0, volume_start: 1, volume_end: 1, volume_points: [], speed: 1 };
            return [source_path, source_name, JSON.stringify(editorState)];
        }
        """,
    )

    generate_btn.click(
        fn=generate_variations,
        inputs=[selected_source, pack_name, category, num_outputs, amount, seed],
        outputs=[variation_status, variation_zip, variation_select, variation_audio],
    )

    generate_from_source_btn.click(
        fn=generate_variations,
        inputs=[selected_source, pack_name, category, num_outputs, amount, seed],
        outputs=[variation_status, variation_zip, variation_select, variation_audio],
    )

    variation_select.change(
        fn=lambda path: path,
        inputs=[variation_select],
        outputs=[variation_audio],
    )

    persistent_controls = [
        source_name,
        provider,
        remote_prompt,
        remote_duration,
        remote_influence,
        remote_loop,
        remote_model_id,
        remote_output_format,
        remote_api_key,
        local_steps,
        local_cfg,
        local_apg,
        local_seed,
        local_negative_prompt,
        local_dtype,
        local_model_path,
        edit_provider,
        edit_prompt,
        edit_model,
        edit_noise,
        pack_name,
        category,
        num_outputs,
        amount,
        seed,
    ]
    for control in persistent_controls:
        control.change(
            fn=_capture_all_preferences,
            inputs=persistent_controls,
            outputs=[generation_preferences],
            queue=False,
        )
    for control in (source_name, remote_prompt, edit_prompt):
        control.input(
            fn=_capture_all_preferences,
            inputs=persistent_controls,
            outputs=[generation_preferences],
            queue=False,
        )

    demo.load(
        fn=_restore_all_preferences,
        inputs=[generation_preferences],
        outputs=[*persistent_controls, edit_local_settings],
        queue=False,
    )

if __name__ == "__main__":
    demo.launch(
        head=EDITOR_HEAD,
        js=EDITOR_JS,
        debug=_reload_requested,
        show_error=_reload_requested,
        allowed_paths=[str(DOWNLOADS_DIR)],
    )
