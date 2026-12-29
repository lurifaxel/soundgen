import shutil
import subprocess

import pytest

from noise_cancelling.paths import APP_ROOT

SCRIPT = """
import assert from "node:assert";
const { lostSound, ZERO_RUN, playedAtAnotherSpeed } = await import(process.argv[1]);
const find = lostSound();
const heard = Float32Array.from({ length: 512 }, (_, i) => Math.sin(i / 7) + 1e-4);
assert(!find(heard));
assert(!find(new Float32Array(ZERO_RUN - 1)));  // a short stretch, or half of a long one
assert(find(new Float32Array(100)));  // the rest of it, in the next block
assert(!find(heard));
// 120 Hz as it is, then as Safari plays it while catching up, 5% up or down
const tone = (speed) => Float32Array.from({ length: 4000 }, (_, i) => Math.sin((2 * Math.PI * 120 * speed * i) / 8000));
assert(!playedAtAnotherSpeed(tone(1), 8000, 120));
assert(!playedAtAnotherSpeed(tone(1.002), 8000, 120));  // the pitch of a second speaker's clock
assert(playedAtAnotherSpeed(tone(1 / 0.95), 8000, 120));
assert(playedAtAnotherSpeed(tone(1 / 1.05), 8000, 120));
assert(!playedAtAnotherSpeed(new Float32Array(4000), 8000, 120));
"""


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
def test_lost_silence_and_safaris_catching_up_are_told_apart_from_a_tone(tmp_path) -> None:
    module = tmp_path / "bank.mjs"  # node reads it as a module by this name
    module.write_text((APP_ROOT / "noise_cancelling" / "phone" / "web" / "bank.js").read_text())
    subprocess.run(["node", "--input-type=module", "-e", SCRIPT, str(module)], check=True)
