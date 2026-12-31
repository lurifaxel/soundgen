"""The hosted page's Mac end. The whole path, with a browser, is `tests/hosted_browser.py`."""

import pytest

pytest.importorskip("aiortc")

from noise_cancelling.phone.web.hosted import HostedPhone, local_only, serve_hosted  # noqa: E402

LINE = "a=candidate:1 1 udp 2130706431 {} 5000 typ host"


def test_only_local_network_addresses_are_offered():
    hosts = ["192.168.1.20", "10.0.0.4", "fe80::1%en0", "3f9c-11.local", "8.8.8.8", "2a00:1450::1", "100.64.0.9"]
    kept = local_only("\n".join(["v=0", *(LINE.format(host) for host in hosts)]))
    assert [line.split()[4] for line in kept.splitlines()[1:]] == hosts[:4]


def test_the_address_stays_the_same_across_starts(tmp_path, monkeypatch):
    async def idle(self):
        pass

    monkeypatch.setattr(HostedPhone, "run", idle)
    _, first = serve_hosted(None, "https://page.example/", tmp_path / "secret.txt")
    _, again = serve_hosted(None, "https://page.example", tmp_path / "secret.txt")
    assert first == again and first.startswith("https://page.example/#k=")
