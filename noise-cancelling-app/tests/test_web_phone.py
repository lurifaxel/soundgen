import json
import shutil
import ssl
import urllib.error
import urllib.request

import pytest

from noise_cancelling.phone.web.serve import serve

pytestmark = pytest.mark.skipif(not shutil.which("openssl"), reason="needs openssl")


@pytest.fixture
def servers(tmp_path):
    plain, page, _ = serve(tmp_path, "127.0.0.1", port=0, page_port=0, key="secret")
    yield f"http://127.0.0.1:{plain.server_address[1]}", f"https://127.0.0.1:{page.server_address[1]}"
    for server in (page, plain):
        server.shutdown()
        server.server_close()


def call(url, body=None, cookie=""):
    context = ssl._create_unverified_context()  # its own certificate, as the phone sees it
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(url, data=data, headers={"Cookie": cookie})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=context))
    with opener.open(request, timeout=5) as response:
        return response.headers, response.read()


def refused(url, body=None, cookie=""):
    with pytest.raises(urllib.error.HTTPError) as problem:
        call(url, body, cookie)
    return problem.value.code == 403


def test_only_the_address_with_the_key_opens_the_page(servers):
    _, secure = servers
    assert refused(f"{secure}/")
    assert refused(f"{secure}/?k=wrong")
    headers, page = call(f"{secure}/?k=secret")
    assert b"app.js" in page
    cookie = headers["Set-Cookie"].split(";")[0]
    assert b"toneBank" in call(f"{secure}/bank.js", cookie=cookie)[1]


def test_what_the_phone_reports_reaches_the_plain_server(servers):
    plain, secure = servers
    call(f"{secure}/api/tone-bank", {"tones": [1]}, cookie="phone_key=secret")
    assert json.loads(call(f"{plain}/api/tone-bank")[1])["telemetry"] == {"tones": [1]}


def test_the_network_cannot_send_commands_or_read_the_log(servers):
    _, secure = servers
    assert refused(f"{secure}/api/command", {"kind": "stop"}, cookie="phone_key=secret")
    assert refused(f"{secure}/api/command-log", cookie="phone_key=secret")
    assert refused(f"{secure}/api/tone-bank", {"tones": []})
