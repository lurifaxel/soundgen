"""What the window lets you choose, as the same options the command line takes."""

from __future__ import annotations

from dataclasses import dataclass

from noise_cancelling.options import parse_args


@dataclass
class Settings:
    anti_speaker: str = "MacBook Pro Speakers"
    mode: str = "probe"
    test_tones: str = ""  # "frequency:amplitude,...", empty to cancel what is in the room
    test_speaker: str = "Huset JBL Flip 6"

    def session_args(self):
        argv = ["--mode", self.mode, "--anti-output-device", self.anti_speaker, "--watch-sec", "inf"]
        if self.test_tones.strip():
            argv += ["--source-tones", self.test_tones.strip(), "--source-output-device", self.test_speaker]
        return parse_args(argv)
