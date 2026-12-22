import numpy as np
import pytest
import sys
from pathlib import Path

# Add src to path
sys.path.append(str(Path(__file__).parent.parent / "src"))

from padasip_controller import PadasipConfig, PadasipController

def test_padasip_controller_init():
    cfg = PadasipConfig(algorithm="nlms", filter_len=64)
    controller = PadasipController(cfg)
    assert controller.cfg.algorithm == "nlms"
    assert len(controller.filter.w) == 64
    assert len(controller.history) == 64

def test_padasip_controller_step_no_adapt():
    cfg = PadasipConfig(algorithm="nlms", filter_len=10)
    controller = PadasipController(cfg)

    # Initially weights are zero, so anti-noise should be zero
    y, e = controller.step(1.0, None)
    assert y == 0.0
    assert e == 0.0
    assert controller.history[0] == 1.0

def test_padasip_controller_adaptation():
    cfg = PadasipConfig(algorithm="nlms", filter_len=10, step_size=0.1)
    controller = PadasipController(cfg)

    # Feed some signal and error
    ref = 1.0
    err = 0.5
    y1, e1 = controller.step(ref, err)

    # Weights should no longer be all zero
    assert controller.weight_rms() > 0.0

    # Next step with same input should produce some anti-noise
    y2, e2 = controller.step(ref, err)
    assert abs(y2) > 0.0

@pytest.mark.parametrize("alg", ["nlms", "rls", "ap"])
def test_supported_algorithms(alg):
    cfg = PadasipConfig(algorithm=alg, filter_len=10)
    controller = PadasipController(cfg)
    assert controller.cfg.algorithm == alg

def test_unsupported_algorithm():
    cfg = PadasipConfig(algorithm="invalid", filter_len=10)
    with pytest.raises(ValueError, match="Unsupported padasip algorithm"):
        PadasipController(cfg)

def test_padasip_controller_filtered_x_adaptation():
    cfg = PadasipConfig(algorithm="nlms", filter_len=10, step_size=0.1)
    controller = PadasipController(cfg)

    ref = 1.0
    err = 0.5
    # Use a dummy filtered_x_vec
    fx_vec = np.ones(10, dtype=np.float32) * 0.8

    # Run step with filtered_x_vec
    y, e = controller.step(ref, err, filtered_x_vec=fx_vec)

    # The weights should be updated based on fx_vec
    # d = e + y_hat = 0.5 + 0.0 = 0.5
    # w_new = w_old + mu * e * fx_vec / norm(fx_vec)
    # Since w_old is 0, w_new should be proportional to fx_vec
    for weight in controller.filter.w:
        assert weight > 0.0
