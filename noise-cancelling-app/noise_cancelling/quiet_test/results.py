"""Say in words what a quiet test found.

    python -m noise_cancelling.quiet_test.results runs/sessions/<folder>

works them out again from a saved folder, for instance after a change in `analyse.py`.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from noise_cancelling.first_run.checks import PATH_CHANGE
from noise_cancelling.quiet_test.analyse import MOST_HARMONIC, analyse

GAIN_WORDS = {
    "steady": "Phone microphone: its gain held steady.",
    "phone": "Phone microphone: its gain CHANGED when the sound got louder. Do not cancel with it yet.",
    "mac": "Mac microphone: its gain CHANGED when the sound got louder. The phone's held steady.",
    "speakers": "Speakers: a loud tone turned a weak one down at both microphones, so the speakers hold back.",
    "several": "Gain: the weak tone changed by different amounts at the two microphones: more than one cause.",
    "unclear": "Phone microphone: not clear whether its gain holds. Try a quieter room or a louder Mac.",
}


def in_words(report: dict) -> list[str]:
    return [*_delay_words(report["delay"]), *_speaker_words(report["speakers"], report["gain"]),
            *_gain_words(report["gain"]),
            *(f"{side.capitalize()} ear: measured, {ear['misfit']:.0%} of the readings unexplained."
              for side, ear in report["ears"].items())]


def _delay_words(found: dict | None) -> list[str]:
    if not found:
        return ["Delay: not measured."]
    quick = "quick enough to follow a noise" if found["quick_enough"] else "TOO SLOW for the canceller as it is"
    steady = "steady" if found["steady"] else f"NOT steady: it changed by {found['change_samples']:.1f} samples"
    words = [f"Delay: {found['seconds'] * 1000:.0f} ms, {quick}, and {steady}."]
    if found["audio_problems"]:
        words.append(f"Audio was lost or late {found['audio_problems']} times.")
    return words


def _speaker_words(found: list[dict], gain_found: dict | None) -> list[str]:
    if not found:
        return ["Speakers: not measured."]
    calm = [s for s in found if not s["disturbed"]]
    heard = [s for s in calm if s["heard"]]
    clear = [s for s in heard if s["harmonics_clear"]]
    bad = [_over(heard, "change", PATH_CHANGE, "changes when played louder, by up to"),
           _over(clear, "harmonics", MOST_HARMONIC, "adds harmonics, up to")]
    words = [line for line in bad if line]
    if (words or len(calm) < len(found)) and gain_found and gain_found["verdict"] == "mac":
        words.append("  That may be the Mac microphone's gain and not the speakers.")
    if heard and not words:
        words.append("Speakers: clean and even up to the loudest level cancelling uses"
                     + (", where they could be judged." if len(clear) < len(found) else "."))
    return [*words, *_unjudged("the sound did not hold still", found, calm),
            *_unjudged("too weak to judge", calm, heard), *_unjudged("harmonics hidden by the room", heard, clear)]


def _over(found: list[dict], key: str, limit: float, told: str) -> str:
    worst = max(found, key=lambda s: s[key], default=None)
    if worst is None or worst[key] <= limit:
        return ""
    return (f"Speakers: the sound {told} {worst[key]:.0%} ({worst['speaker']}, {worst['frequency_hz']:.0f} Hz). "
            "Cancel at a lower level.")


def _unjudged(why: str, every: list[dict], judged: list[dict]) -> list[str]:
    left = [f"{s['speaker']} {s['frequency_hz']:.0f} Hz" for s in every if not any(s is j for j in judged)]
    return [f"Speakers: {why} at {', '.join(left)}."] if left else []


def _gain_words(found: dict | None) -> list[str]:
    if not found:
        return ["Phone microphone: gain not measured."]
    words = [GAIN_WORDS[found["verdict"]]]
    phone, mac = found["phone"], found["mac"]
    louder = "an unknown amount" if found["louder_db"] is None else f"{found['louder_db']:.0f} dB"
    words.append(f"  With the sound {louder} louder, the weak tone changed by {phone['held_db']:+.1f} dB at the "
                 f"phone and {mac['held_db']:+.1f} dB at the Mac; just after, {phone['just_after_db']:+.1f} and "
                 f"{mac['just_after_db']:+.1f} dB.")
    return words


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path)
    print("\n".join(in_words(analyse(parser.parse_args().folder))))


if __name__ == "__main__":
    main()
