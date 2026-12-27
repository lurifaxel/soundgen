"""The way with no phone, as a user meets it: "Is it quieter?", and only if not, two sliders. See `QuietByEar`.

It is `by_ear.py` with its many yes/no questions turned into one and a slider (`solve/by_ear_slide.py`). The likely
setting plays at once. "y" keeps it, "n" puts up the sliders, the space bar ("t") plays it off and on. What a slider
says arrives as lines "v 0.42", and "y" confirms where it stands. After the slides it stays there, and offers two
more.

Both speakers get one setting, which serves both ears at low pitches. From about 200 Hz the two ears can need
opposite ones, so there it offers, in place of two more sliders, the sliders for one speaker at a time ("1"):
left, right, and both again.
"""

from __future__ import annotations

import math
from collections.abc import Callable

import numpy as np

from noise_cancelling.by_ear import ByEar, _Stop
from noise_cancelling.play.keys import TOGGLE
from noise_cancelling.solve.by_ear_slide import Slides
from noise_cancelling.solve.start_guess import mac_model, profile, start_guess
from noise_cancelling.user_mode.session import CONFIRM, MEASURE_AGAIN, OFF_BUTTON, SCREENS, SLID

ASK_MORE = ("Still hear it? Fine-tune", MEASURE_AGAIN[1])
WIDER = ("Not in here? Search wider", "w")
EACH = ("One speaker at a time", "1")
EARS_DIFFER_HZ = 175.0  # from here one setting often cannot serve both ears
EACH_TURNS = (0, 1, 0, 1)  # the speakers in the order their sliders come up: each changes what the other should be
NOTHING = ("Hardly any difference?", "w")  # on a timing slide that already goes all round
CHANGED = ("I hear a change", CONFIRM[1])  # on the level slide, where nothing is the quietest yet
# The MacBook is a poor guide where it hears the hum this faintly, or one speaker this much weaker than the other:
# it probably sits in a dip of the pitch. At 100 to 300 Hz, moving it an eighth of a wavelength leaves the dip's bottom.
FAINT_AT_MAC = 10.0 ** (-70.0 / 20.0)  # amplitude, of full scale
MOSTLY_ELSEWHERE = 0.5  # share of what ears hear that is in other tones, to say so from
SPEAKERS_APART = 10.0 ** (13.0 / 20.0)
SOUND_M_PER_SEC = 343.0
# Listened to in silence where the hum is heard badly, to know its pitch well enough to play against it unheard.
SILENT_READINGS, SILENT_APART_SEC, SILENT_WINDOW_SEC = 20, 0.5, 0.3
PITCH_DOUBT_HZ, LISTEN_MORE = 0.0005, 2  # a pitch less sure than this is listened to again, at most so often
SLEW = math.radians(8.0)  # per second, of a correction while the person listens
SAME_TONE_HZ = 1.0
CHECK_READINGS = 6  # between two sliders, to see that the hum is still where it is taken to be
FOLLOWED_SEC = 1.0  # how often the followed phase is logged
TOO_LOUD = "This hum may be too loud for the speakers to match. Turn the noise down if you can."
LOOK_SEC = 0.05  # how often the slider is read: the follower's own readings are 0.6 s apart, far too slow to drag
HOLD_SEC = 1.5  # after the slider last moved, the follower judges nothing it hears
MOST_LINES = 200  # taken between two readings: a moving slider says many


class _Attentive:
    """A rig whose waits are cut short to look at the slider."""

    def __init__(self, rig, look: Callable[[], None]) -> None:
        self.rig, self.look = rig, look

    def __getattr__(self, name: str):
        return getattr(self.rig, name)

    def sleep(self, seconds: float) -> None:
        while seconds > 1e-9:
            self.rig.sleep(min(LOOK_SEC, seconds))
            seconds -= LOOK_SEC
            self.look()


class QuietByEar(ByEar):
    def __init__(self, rig, args, *, show: Callable[[dict], object], **how) -> None:
        how.setdefault("say", lambda words: print(words, flush=True))  # for the log
        super().__init__(rig, args, tones=1, **how)
        self.show = show
        rig.weigh_tones = True
        self.why = ""  # why it turned itself off
        self.since = 0.0  # when the slider now up was put up
        self.moved_at = -HOLD_SEC
        self.asking = False  # "Is it quieter?" is up
        self.logged_at = -math.inf  # when the followed phase was last logged
        self.sides = None  # a setting for each speaker, once they are set apart
        self.side = 0  # whose sliders are up,
        self.turns: list[int] = []  # and whose come after
        self.faint = False  # the MacBook is a poor guide here, to the start and to following the noise
        self.opened = self.clock()  # when the app was opened, for the log

    def run(self) -> None:
        self._screen("testing", *SCREENS["testing"])
        super().run()
        if any(event["kind"] == "lost" for event in self.history):
            self.why = "Your Mac got too busy, or something near it moved. Try again."

    def _screen(self, name: str, title: str, text: str, buttons: list, **more: object) -> None:
        self.show({"screen": name, "title": title, "text": text, "buttons": list(buttons), **more})

    def _test_speakers(self) -> tuple[list, list]:
        """A speaker test just made serves only if it was at the tone that is loudest to ears."""
        if self.references:
            tested = list(self.rig.frequencies)
            try:
                chosen = self.rig.find_tones(self.args.listen_sec, self.max_tones)
            except SystemExit:  # nothing steady just now: go by the test
                chosen = tested
            if abs(chosen[0] - tested[0]) < SAME_TONE_HZ:
                self.rig.frequencies = tested
            else:
                self.references = None
        return super()._test_speakers()

    def _put_question(self) -> None:
        title, text, buttons = SCREENS["ask"]
        if self.off:
            title, text = "This is without", "Press the space bar to get it back."
        self._screen("ask", title, self._warned(text), buttons, space=True)

    def _warned(self, text: str) -> str:
        slides = self.searches[0]
        if getattr(self.rig, "share_left_heard", 0.0) > MOSTLY_ELSEWHERE:
            others = " and ".join(f"{one['frequency_hz']:.0f}" for one in self.rig.tones_heard[1:])
            text = (f"{text}\nMost of what you hear is probably in the tones I am not cancelling "
                    f"({others} Hz).")
        if self.faint:
            move = 10 * round(100 * SOUND_M_PER_SEC / self.rig.frequencies[0] / 8 / 10)
            return (f"{text}\nThe MacBook hears this hum badly here. If nothing helps, move it about {move} cm "
                    "and open me again.")
        return f"{text}\n{TOO_LOUD}" if slides.too_loud and slides.at_limit else text

    def _put_slide(self) -> None:
        slides = self.searches[0]
        self.since = self.clock()
        what = slides.slides[slides.done][0]
        title, hint = "Slide until it's quietest", "The middle is where it is likely quietest."
        if what == "level":
            title, hint = "Slide right until the hum changes", "Louder or quieter both count."
        elif what == "strength":
            hint = "The right end is as loud as the speakers may play."
        buttons = [CHANGED if what == "level" else CONFIRM]
        if not slides.wide:
            buttons.append(WIDER)
        elif what == "timing" and not slides.blind:
            buttons.append(NOTHING)
        step = f"Step {slides.done + 1} of {len(slides.slides)}."
        if self.sides is not None:
            step = f"{('Left', 'Right')[self.side]} speaker, {len(EACH_TURNS) - len(self.turns)} of {len(EACH_TURNS)}."
        self._screen("slide", title, self._warned(f"{step} {hint}"),
                     buttons, slider=slides.shown, at=slides.position, mark=what != "level" and not self.faint)

    def _put_rest(self) -> None:
        if self.off:
            self._screen("off", *SCREENS["off"])
        else:
            title = "It's quiet now" if self.searches[0].accepted else "That's the quietest you found"
            each = self.rig.frequencies[0] >= EARS_DIFFER_HZ
            text = "Still hear it? " + ("Try the speakers one at a time." if each else "You can fine-tune it.")
            self._screen("quiet", title, self._warned(text), [OFF_BUTTON, EACH if each else ASK_MORE])

    def _begin(self, tone: int) -> Slides | None:
        """The sliders, once the MacBook has heard how loud the tone is."""
        if (found := self._starting_point(tone)) is None:
            return None
        apart = sorted(abs(path) for path in self.followers[tone].reference.paths)
        self.faint = self.followers[tone].heard_level < FAINT_AT_MAC or apart[-1] > SPEAKERS_APART * apart[0]
        if self.faint:
            self.note("faint", noise_at_mac=self.followers[tone].heard_level, speakers=list(apart))
        self.followers[tone].slew = SLEW
        self._listen_in_silence(tone)  # the pitch has to be right before there is a setting to judge
        found = self._starting_point(tone)
        at_mac, largest, first = found
        pitch = self.rig.frequencies[tone]
        self.searches[tone] = Slides(at_mac, largest, first, start_guess(pitch))
        if tones := getattr(self.rig, "tones_heard", []):
            self.note("tones", tones=tones, share_left_heard=self.rig.share_left_heard)
        self.note("slides", at_mac=at_mac, noise_at_mac=self.followers[tone].heard_level,
                  start=self.searches[tone].best, kept_from_before=first is not None, model=mac_model(),
                  profile=profile(), after_opening_sec=self.clock() - self.opened,
                  largest=largest, too_loud=self.searches[tone].too_loud)
        self.since = self.clock()
        if self.faint:  # the likely setting is next to nothing: there is no question to ask about it
            self.searches[tone].start_blind()
            self._put_slide()
        else:
            self.asking = True
            self._put_question()
        return self.searches[tone]

    def _listen_in_silence(self, tone: int) -> None:
        self._screen("testing", "Listening", "Keep it quiet for ten seconds.", [])
        follower = self.followers[tone]
        follower.hold_from(*self._silent_readings(tone, SILENT_READINGS))
        for _ in range(LISTEN_MORE):
            if follower.pitch_doubt_hz() <= PITCH_DOUBT_HZ:
                break
            follower.hear_again(*self._silent_readings(tone, SILENT_READINGS))
        self.note("held", off_pitch_hz=follower.drift / (2.0 * math.pi), noise_at_mac=follower.heard_level,
                  doubt_hz=follower.pitch_doubt_hz())

    def _check_hum(self, tone: int) -> None:
        self._screen("testing", "Listening", "A few seconds of quiet.", [])
        follower = self.followers[tone]
        slipped = follower.hear_again(*self._silent_readings(tone, CHECK_READINGS))
        self.note("checked", slipped_deg=math.degrees(slipped), off_pitch_hz=follower.drift / (2.0 * math.pi))

    def _silent_readings(self, tone: int, count: int) -> tuple[np.ndarray, np.ndarray]:
        self.rig.play(np.zeros((len(self.followers), 2), dtype=complex))
        times, heard = [], []
        for _ in range(count + 2):
            self.rig.sleep(SILENT_APART_SEC)
            phasors, at = self.rig.mac_tones(SILENT_WINDOW_SEC)
            times.append(at)
            heard.append(phasors[tone])
        return np.array(times[2:]), np.array(heard[2:])  # not the sound still dying away

    def _steer(self, followers: list) -> None:
        if self.searches[0] is None and self._begin(0) is None:
            return
        self._look()

    def _unheard(self) -> bool:
        """Whether the noise is not followed as it plays, so that only silences show where it is."""
        return self.faint or self.followers[0].drowns()

    def _go_on(self, key: str, slides: Slides) -> None:
        """More sliders, after the first ones: two more for both speakers, or each speaker in turn."""
        if key == EACH[1]:
            if self.sides is None:
                self._keep()  # the setting for both is what a later start can use
                self.sides = np.repeat(slides.best, 2)
            self.turns = list(EACH_TURNS)
            self._next_speaker()
        elif self.sides is None:
            slides.ask_more()
            self._put_slide()

    def _next_speaker(self) -> None:
        """The sliders for the next speaker in turn, the other one staying as it is."""
        last = self.searches[0]
        self.side = self.turns.pop(0)
        self.searches[0] = Slides(self._at_mac(0), last.largest, complex(self.sides[self.side]))
        self.searches[0].shown = last.shown + 1  # a new slider, to the window
        if self._unheard():
            self._check_hum(0)
        self._put_slide()

    def _aim(self) -> None:
        if self.sides is None:
            super()._aim()
            return
        follower, slides = self.followers[0], self.searches[0]
        aim = self.sides.copy()
        if not slides.over:
            aim[self.side] = slides.candidate()[0]
        if self.off:
            aim = np.zeros(2, dtype=complex)
        if not np.array_equal(aim, follower.aim):
            follower.aim_to(aim)
            follower.turn()

    def _keep(self) -> None:
        if self.sides is None:  # one speaker's setting says nothing by itself
            super()._keep()

    def _followed_rig(self):
        return _Attentive(self.rig, self._look)

    def _look(self) -> None:
        """Take what the window has said, and have it heard at once."""
        if not (slides := self.searches and self.searches[0]):
            return
        for _ in range(MOST_LINES):
            if (line := self.read()) is None:
                break
            self._take(line, slides)
        # Where the MacBook hears the hum badly, what it reads while we play says little: play it as heard in silence.
        follower = self.followers[0]
        follower.holding = self.faint or follower.drowns() or self.clock() - self.moved_at < HOLD_SEC
        self._aim()
        if self.clock() - self.logged_at >= FOLLOWED_SEC:
            self.logged_at = self.clock()
            follower = self.followers[0]
            self.note("followed", phase_deg=math.degrees(follower.followed_phase(follower.previous[0])),
                      off_pitch_hz=follower.drift / (2.0 * math.pi), holding=follower.holding)

    def _answer(self, key: str, slides: Slides) -> None:
        if key == TOGGLE:
            self.off, self.moved_at = not self.off, self.clock()
            self.note("off" if self.off else "on")
            self._put_question()
            return
        if key not in (CONFIRM[1], "n"):
            return
        self.asking, self.off = False, False
        self.note("quieter", yes=key == CONFIRM[1], knob=slides.best, seconds=self.clock() - self.since)
        if key == CONFIRM[1]:
            slides.accept()
            self._put_rest()
        else:
            self._put_slide()

    def _take(self, key: str, slides: Slides) -> None:
        if key == "q":
            raise _Stop
        if self.asking:
            self._answer(key, slides)
        elif key.startswith(SLID) and not slides.over:
            slides.position = min(1.0, max(0.0, float(key[len(SLID):])))
            self.moved_at = self.clock()
            self.note("slid", step=slides.done + 1, position=slides.position)
        elif key == CONFIRM[1] and not slides.over:
            step, position = slides.done + 1, slides.position
            slides.confirm()
            follower = self.followers[0]
            self.note("answer", step=step, position=position, knob=slides.best, seconds=self.clock() - self.since,
                      follower=follower.state, silenced=follower.why, off_pitch_hz=follower.drift / (2.0 * math.pi))
            if self.sides is not None and slides.over:
                self.sides[self.side] = slides.best[0]
                self.note("speaker", side=self.side, knobs=self.sides)
                if self.turns:
                    self._next_speaker()
                    return
            if self._unheard() and not slides.over:
                self._check_hum(0)
            if slides.over:
                self._put_rest()
            else:
                self._put_slide()
        elif key == WIDER[1] and not slides.over:
            if not slides.wide:
                slides.widen()
                self.note("wider", step=slides.done + 1)
                self._put_slide()
            elif not slides.blind:
                slides.start_blind()
                self.note("blind")
                self._put_slide()
        elif key == TOGGLE and slides.over:
            self.off = not self.off
            self.note("off" if self.off else "on")
            self._put_rest()
        elif key in (EACH[1], ASK_MORE[1]) and slides.over and not self.off:
            self._go_on(key, slides)
