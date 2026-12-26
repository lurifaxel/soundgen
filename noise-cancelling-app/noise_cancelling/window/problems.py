"""One plain sentence, with what to do, for a run that failed. Start at `plain_problem`."""

from __future__ import annotations

import re
from pathlib import Path

from noise_cancelling.paths import APP_ROOT

LOG = APP_ROOT / "runs" / "window_error.log"  # everything the failed run printed
ERROR_LINE = re.compile(r"^[\w.]*(?:Error|Exception|Exit)\w*: (.+)$")  # the last line of a traceback
# A pattern in what was printed, and the sentence for it. {0} is what the pattern captured.
KNOWN = (
    (r"could not resolve source output device '([^']+)'",
     "The speaker for the test noise, {0}, is not connected: pair it over Bluetooth, or run without --source-wav."),
    (r"source and anti output are the same device",
     "The test noise needs a speaker of its own, not the one that cancels."),
    (r"could not resolve anti output device '([^']+)'",
     "The Mac's sound output {0} was not found: unplug headphones and pick it in Sound settings."),
    (r"no input device", "The Mac's microphone was not found: pick it in Sound settings, under Input."),
    (r"MacBook microphone delivers no audio",
     "The Mac's microphone gives no sound: allow Terminal to use it in Privacy & Security."),
    (r"PortAudio", "The Mac's sound could not be opened: close other apps that use sound, then start again."),
    (r"Connection refused|Remote end closed",
     "The phone server has stopped: start web_phone.py again, or reconnect the phone by cable."),
    (r"raw capture .* was not uploaded|phone did not report|timed out",
     "The phone stopped answering: unlock it, keep the Noise page on the screen and start again."),
    (r"phone microphone restarted", "The phone's microphone restarted: keep its screen on and start again."),
    (r"no steady tone", "No steady tone was found: turn the hum on or move closer to it."),
)


def plain_problem(printed: list[str], why: str = "", log: Path = LOG) -> str:
    """What went wrong, from what the run printed and the reason it gave."""
    text = "\n".join([*printed, why])
    for pattern, sentence in KNOWN:
        found = re.search(pattern, text)
        if found:
            return sentence.format(*found.groups())
    errors = [match[1] for line in printed if (match := ERROR_LINE.match(line))]
    last = errors[-1] if errors else next((line for line in reversed(printed) if line.strip()), why)
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(text, encoding="utf-8")
    return f"It failed: {last[:160].rstrip('.')}. Start again, and if it happens again send {log.name} from runs."
