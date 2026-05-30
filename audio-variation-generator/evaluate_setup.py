import numpy as np
import os
import soundfile as sf
from audio_variation_baker.variation_engine.pipeline import generate_pack

def create_dummy_wav(path, duration=0.5, sr=44100):
    t = np.linspace(0, duration, int(sr * duration), False)
    # A simple "click" or short pulse
    note = np.sin(440 * t * 2 * np.pi) * np.exp(-10 * t)
    sf.write(path, note, sr)

if __name__ == "__main__":
    # Setup test environment
    test_input_dir = "test_input"
    if not os.path.exists(test_input_dir):
        os.makedirs(test_input_dir)

    test_wav = os.path.join(test_input_dir, "test_click.wav")
    create_dummy_wav(test_wav)

    output_dir = "audio-variation-generator/audio_variation_baker/exports/test_pack"

    print(f"Generating variation pack from {test_wav}...")
    metadata = generate_pack(
        input_paths=[test_wav],
        output_dir=output_dir,
        pack_name="test_click",
        num_outputs=5
    )

    print("Generation complete!")
    print(f"Files generated in: {output_dir}")
    print(f"Metadata: {metadata['pack_name']} with {len(metadata['files'])} files.")

    # Verify files exist
    generated_files = os.listdir(output_dir)
    print(f"Directory content: {generated_files}")

    if "variation_pack.json" in generated_files and len(generated_files) >= 6:
        print("SUCCESS: Variation pack generated correctly.")
    else:
        print("FAILURE: Variation pack generation failed or incomplete.")
