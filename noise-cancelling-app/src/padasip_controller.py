from __future__ import annotations
import numpy as np
import padasip as pa
from dataclasses import dataclass

@dataclass
class PadasipConfig:
    algorithm: str = "nlms"
    filter_len: int = 128
    step_size: float = 0.01  # mu
    eps: float = 0.001
    order: int = 5  # for AP
    output_limit: float = 0.5

class PadasipController:
    """Wrapper for padasip filters to match the ANC POC controller interface.

    Supports standard adaptation and Filtered-x adaptation.
    """

    def __init__(self, cfg: PadasipConfig):
        self.cfg = cfg
        alg = cfg.algorithm.lower()

        # Padasip RLS uses mu as forgetting factor (usually 0.95 to 1.0).
        # NLMS uses mu as step size (usually 0.01 to 1.0).
        step_size = cfg.step_size
        if alg == "rls" and step_size < 0.5:
            # Heuristic: if a small NLMS-like step size is passed for RLS,
            # use a safe default forgetting factor.
            step_size = 0.99

        if alg == "nlms":
            self.filter = pa.filters.FilterNLMS(n=cfg.filter_len, mu=step_size, eps=cfg.eps, w="zeros")
        elif alg == "rls":
            self.filter = pa.filters.FilterRLS(n=cfg.filter_len, mu=step_size, eps=cfg.eps, w="zeros")
        elif alg == "ap":
            self.filter = pa.filters.FilterAP(n=cfg.filter_len, mu=step_size, order=cfg.order, ifc=cfg.eps, w="zeros")
        else:
            raise ValueError(f"Unsupported padasip algorithm: {alg}")

        self.history = np.zeros(cfg.filter_len, dtype=np.float32)

    def _x_vec_for_sample(self, sample: float) -> np.ndarray:
        self.history[1:] = self.history[:-1]
        self.history[0] = sample
        return self.history

    def step(self, reference_sample: float, error_value: float | None = None, filtered_x_vec: np.ndarray | None = None) -> tuple[float, float]:
        """
        Perform one step of the adaptive filter.

        Args:
            reference_sample: The current sample of the reference signal (noise source).
            error_value: The current sample from the error microphone.
                         If None, no adaptation is performed.
            filtered_x_vec: If provided, this vector is used for adaptation instead of
                            the history of reference_sample (standard Filtered-x logic).

        Returns:
            A tuple of (anti_noise_sample, error_sample).
        """
        x = self._x_vec_for_sample(reference_sample)
        x_64 = x.astype(np.float64)

        # Predict the signal to be cancelled
        y_hat = float(self.filter.predict(x_64))

        # Anti-noise is the negative of the prediction
        y = -y_hat
        y = float(np.clip(y, -self.cfg.output_limit, self.cfg.output_limit))

        if error_value is not None:
            # Our mic signal (error_value) IS the residual e = d - y_hat.
            # So d = error_value + y_hat.
            d = float(error_value) + y_hat

            if filtered_x_vec is not None:
                # Filtered-x adaptation: use the filtered reference vector
                self.filter.adapt(d, filtered_x_vec.astype(np.float64))
            else:
                # Standard adaptation
                self.filter.adapt(d, x_64)

            return y, float(error_value)
        else:
            return y, 0.0

    def weight_rms(self) -> float:
        return float(np.sqrt(np.mean(np.square(self.filter.w)) + 1e-12))
