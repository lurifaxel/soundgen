from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class AdaptiveConfig:
    filter_len: int = 128
    step_size: float = 0.05
    leak: float = 1e-5
    output_limit: float = 0.5


class AdaptiveNLMSController:
    """Shared adaptive controller for realtime and simulation paths."""

    def __init__(self, cfg: AdaptiveConfig):
        self.cfg = cfg
        self.weights = np.zeros(cfg.filter_len, dtype=np.float32)
        self.history = np.zeros(cfg.filter_len - 1, dtype=np.float32)
        self.eps = 1e-8

    def _x_vec_for_sample(self, sample: float) -> np.ndarray:
        x_full = np.concatenate([self.history, np.array([sample], dtype=np.float32)])
        x_vec = x_full[-self.cfg.filter_len :][::-1]
        self.history = x_full[-(self.cfg.filter_len - 1) :].copy()
        return x_vec.astype(np.float32)

    def predict(self, sample: float) -> tuple[float, np.ndarray]:
        x_vec = self._x_vec_for_sample(sample)
        y = -float(np.dot(self.weights, x_vec))
        y = float(np.clip(y, -self.cfg.output_limit, self.cfg.output_limit))
        return y, x_vec

    def adapt(self, x_vec: np.ndarray, error_value: float) -> None:
        norm = float(np.dot(x_vec, x_vec) + self.eps)
        self.weights = (1.0 - self.cfg.leak) * self.weights - (self.cfg.step_size / norm) * float(error_value) * x_vec

    def process(self, reference: np.ndarray, error_signal: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
        n = len(reference)
        out = np.zeros(n, dtype=np.float32)
        err = np.zeros(n, dtype=np.float32)
        x_full = np.concatenate([self.history, reference.astype(np.float32)])

        for k in range(n):
            x_vec = x_full[k : k + self.cfg.filter_len][::-1]
            y = -float(np.dot(self.weights, x_vec))
            y = float(np.clip(y, -self.cfg.output_limit, self.cfg.output_limit))
            e = float(reference[k] + y) if error_signal is None else float(error_signal[k])
            norm = float(np.dot(x_vec, x_vec) + self.eps)
            self.weights = (1.0 - self.cfg.leak) * self.weights - (self.cfg.step_size / norm) * e * x_vec
            out[k] = y
            err[k] = e

        self.history = x_full[-(self.cfg.filter_len - 1) :].copy()
        return out, err

    def step(self, reference_sample: float, error_value: float | None = None) -> tuple[float, float]:
        y, e = self.process(
            np.array([reference_sample], dtype=np.float32),
            None if error_value is None else np.array([error_value], dtype=np.float32),
        )
        return float(y[0]), float(e[0])

    def weight_rms(self) -> float:
        return float(np.sqrt(np.mean(np.square(self.weights)) + 1e-12))
