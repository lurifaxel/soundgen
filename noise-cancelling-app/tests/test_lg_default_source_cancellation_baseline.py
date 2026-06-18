from __future__ import annotations

import importlib.util
import json
from datetime import datetime as real_datetime, timezone
from pathlib import Path
import sys
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_lg_default_source_cancellation_baseline.py"

spec = importlib.util.spec_from_file_location("run_lg_default_source_cancellation_baseline", SCRIPT)
assert spec is not None and spec.loader is not None
baseline = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = baseline
spec.loader.exec_module(baseline)


class _FixedDatetime:
    @classmethod
    def now(cls, tz=None):  # noqa: D401 - test helper
        return real_datetime(2026, 6, 18, 10, 15, tzinfo=timezone.utc)


def test_main_writes_summary_from_authority_report(tmp_path: Path, monkeypatch) -> None:
    run_root = tmp_path / "runs"

    def fake_run_command(cmd: list[str], *, label: str) -> None:
        if label == "prepare":
            prep_dir = Path(cmd[cmd.index("--run-dir") + 1])
            prep_dir.mkdir(parents=True, exist_ok=True)
            (prep_dir / "setup_report.json").write_text(json.dumps({"ok": True}) + "\n", encoding="utf-8")
            return
        if label == "authority":
            output_dir = Path(cmd[cmd.index("--output-dir") + 1])
            output_dir.mkdir(parents=True, exist_ok=True)
            report_path = output_dir / "20260618-101500_phone_source_authority" / "report.json"
            report_path.parent.mkdir(parents=True, exist_ok=True)
            report = {
                "frequency_count": 2,
                "authority_count": 2,
                "all_have_authority": True,
                "config": {"mic_source": "default"},
                "frequencies": [
                    {"frequency_hz": 80.0, "source_vs_ambient_db": 12.0, "anti_vs_source_db": -4.0},
                    {"frequency_hz": 140.0, "source_vs_ambient_db": 14.0, "anti_vs_source_db": -3.0},
                ],
            }
            report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
            (output_dir / "latest_report.json").write_text(
                json.dumps({"report_path": str(report_path)}, indent=2) + "\n",
                encoding="utf-8",
            )
            return
        raise AssertionError(f"unexpected label: {label}")

    monkeypatch.setattr(baseline, "run_command", fake_run_command)
    monkeypatch.setattr(baseline, "datetime", _FixedDatetime)

    monkeypatch.setattr(
        baseline,
        "parse_args",
        lambda: SimpleNamespace(
            server_url="http://127.0.0.1:8765",
            public_base_url="http://127.0.0.1:8765",
            source_output_device="JBL Flip 5",
            anti_output_device="MacBook Pro Speakers",
            mac_output="MacBook Pro Speakers",
            mac_output_volume=100,
            output_dir=str(run_root),
        ),
    )

    exit_code = baseline.main()

    run_dir = run_root / "20260618-101500_lg_default_source_cancellation_baseline"
    summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    report = json.loads((run_dir / "report.json").read_text(encoding="utf-8"))

    assert exit_code == 0
    assert summary["authority_summary"]["mic_source"] == "default"
    assert summary["authority_summary"]["all_have_authority"] is True
    assert summary["authority_summary"]["anti_vs_source_db_median"] == -3.5
    assert summary["authority_summary"]["noise_reduction_db_median"] == 3.5
    assert summary["authority_summary"]["source_vs_ambient_db_median"] == 13.0
    assert report["artifacts"]["authority_report"].endswith("report.json")
