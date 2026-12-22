"""Check the phone app's sample-clock maths with Node, against the Python version."""

import cmath
import json
import math
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from noise_cancelling.listen.readings import demodulate

MODULE = Path(__file__).resolve().parents[1] / "mobile" / "phone-noise-source" / "src" / "mic" / "tone_clock.js"
NODE = shutil.which("node")

pytestmark = pytest.mark.skipif(NODE is None, reason="Node is not installed")


def _node(expression: str):
    script = f"import {{ decimate, referencePhaseDeg }} from {json.dumps(MODULE.as_uri())};\n"
    script += f"console.log(JSON.stringify({expression}));"
    done = subprocess.run(
        [NODE, "--input-type=module", "-e", script], capture_output=True, text=True, check=True, timeout=30
    )
    return json.loads(done.stdout)


def test_reference_phase_matches_python_demodulation() -> None:
    sample_rate, start = 8_000, 12_345
    signal = np.cos(2 * math.pi * 180.0 * np.arange(start + 8_000) / sample_rate + 0.7)
    window = signal[start:]
    window_phase_deg = math.degrees(cmath.phase(demodulate(window, sample_rate, 180.0)))

    referenced = _node(f"referencePhaseDeg({window_phase_deg}, 180, {start}, {sample_rate})")

    assert referenced == pytest.approx(math.degrees(0.7), abs=0.1)


def test_decimation_keeps_its_spacing_across_uneven_buffers() -> None:
    result = _node(
        "(() => { const f = Array.from({length: 40}, (_, i) => i); let offset = 0; const out = [];"
        " for (const [a, b] of [[0, 7], [7, 9], [9, 25], [25, 40]]) {"
        " const r = decimate(f.slice(a, b), 6, offset); out.push(...r.samples); offset = r.nextOffset; }"
        " return out; })()"
    )

    assert result == [0, 6, 12, 18, 24, 30, 36]
