"""Where things are."""

from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1]
PHONE_APP_DIR = APP_ROOT / "mobile" / "phone-noise-source"
SERVER_SCRIPT = APP_ROOT / "scripts" / "phone_noise_lab_server.py"
