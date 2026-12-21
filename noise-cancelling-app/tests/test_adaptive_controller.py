import numpy as np
import pytest

from src.adaptive_controller import AdaptiveConfig, AdaptiveNLMSController

SAMPLE_RATE = 48_000


def _tone() -> np.ndarray:
    t = np.arange(SAMPLE_RATE // 2) / SAMPLE_RATE
    return (0.2 * np.sin(2.0 * np.pi * 180.0 * t)).astype(np.float32)


def _reduction_db(tone: np.ndarray, residual: np.ndarray) -> float:
    tail = SAMPLE_RATE // 10
    rms = lambda x: np.sqrt(np.mean(np.square(x[-tail:])))
    return float(20.0 * np.log10(rms(tone) / (rms(residual) + 1e-12)))


def test_process_makes_a_tone_quieter() -> None:
    tone = _tone()

    _, residual = AdaptiveNLMSController(AdaptiveConfig()).process(tone)

    assert _reduction_db(tone, residual) > 20.0


def test_step_makes_a_tone_quieter_with_a_measured_error() -> None:
    # The realtime mode's loop: each error comes from outside the controller.
    tone = _tone()
    controller = AdaptiveNLMSController(AdaptiveConfig())
    residual = np.zeros_like(tone)
    error = 0.0
    for i, sample in enumerate(tone):
        output, _ = controller.step(float(sample), error)
        error = float(sample) + output
        residual[i] = error

    assert _reduction_db(tone, residual) > 20.0


def test_predict_then_adapt_makes_a_tone_quieter() -> None:
    tone = _tone()
    controller = AdaptiveNLMSController(AdaptiveConfig())
    residual = np.zeros_like(tone)
    for i, sample in enumerate(tone):
        output, reference_vector = controller.predict(float(sample))
        residual[i] = sample + output
        controller.adapt(reference_vector, float(residual[i]))

    assert _reduction_db(tone, residual) > 20.0
