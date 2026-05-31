import os
import json
import numpy as np
import soundfile as sf
from audio_variation_baker.variation_engine.pipeline import generate_pack

def test_generate_pack_full_flow(tmp_path):
    # 1. Setup source file
    sr = 44100
    duration = 0.1
    t = np.linspace(0, duration, int(sr * duration))
    data = 0.5 * np.sin(2 * np.pi * 440 * t).astype(np.float32)

    input_dir = tmp_path / "inputs"
    input_dir.mkdir()
    input_path = str(input_dir / "source.wav")
    sf.write(input_path, data, sr)

    output_dir = str(tmp_path / "exports")
    pack_name = "test_pack"

    # 2. Run generation
    metadata = generate_pack(
        input_paths=[input_path],
        output_dir=output_dir,
        pack_name=pack_name,
        num_outputs=3,
        variation_amount=0.5,
        seed=123
    )

    # 3. Verify outputs
    assert os.path.exists(output_dir)
    assert len(metadata["files"]) == 3

    # Check JSON
    json_path = os.path.join(output_dir, "variation_pack.json")
    assert os.path.exists(json_path)
    with open(json_path, 'r') as f:
        content = json.load(f)
        assert content["pack_name"] == pack_name
        assert len(content["files"]) == 3

    # Check variation files
    for file_info in content["files"]:
        var_path = os.path.join(output_dir, file_info["path"])
        assert os.path.exists(var_path)
        var_data, var_sr = sf.read(var_path)
        assert var_sr == sr
