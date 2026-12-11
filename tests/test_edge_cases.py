"""Edge cases: wrong input, dropped or slow connections, empty data, no key.

Nothing here reaches the network. The model endpoint is either replaced with a
monkeypatched ``urllib.request.urlopen`` or served by a fake socket server on
``127.0.0.1`` with a random port.
"""
import http.client
import json
import socket
import threading
import time
import urllib.error
import urllib.request

import pytest

from grok_tw import cli, grok, rewriter, rules, web

PROXY_VARIABLES = ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY",
                   "http_proxy", "https_proxy", "all_proxy")


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch):
    """Never inherit a real key, a real endpoint or a proxy from the machine."""
    for name in PROXY_VARIABLES:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    monkeypatch.delenv("XAI_BASE_URL", raising=False)
    monkeypatch.delenv("XAI_MODEL", raising=False)


@pytest.fixture()
def base_url():
    httpd = web.create_server(port=0)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    host, port = httpd.server_address[0], httpd.server_address[1]
    yield "http://%s:%d" % (host, port)
    httpd.shutdown()
    httpd.server_close()
    thread.join(timeout=5)


@pytest.fixture()
def fake_server():
    """Start one shot TCP servers on 127.0.0.1 and hand back their base URL."""
    started = []

    def start(handler):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.bind(("127.0.0.1", 0))
        sock.listen(1)
        thread = threading.Thread(target=handler, args=(sock,), daemon=True)
        thread.start()
        started.append((sock, thread))
        return "http://127.0.0.1:%d" % sock.getsockname()[1]

    yield start
    for sock, thread in started:
        sock.close()
        thread.join(timeout=5)


def drop_the_connection(sock):
    conn, _ = sock.accept()
    conn.close()


def never_answer(sock):
    conn, _ = sock.accept()
    time.sleep(2)
    conn.close()


class FakeResponse:
    """The smallest object that satisfies ``urlopen`` used as a context manager."""

    def __init__(self, payload=b""):
        self._payload = payload

    def read(self):
        return self._payload

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return False


def post_raw(base_url, path, body):
    host, port = base_url.split("//")[1].split(":")
    conn = http.client.HTTPConnection(host, int(port), timeout=10)
    conn.request("POST", path, body=body,
                 headers={"Content-Type": "application/json"})
    response = conn.getresponse()
    raw = response.read().decode("utf-8")
    status = response.status
    conn.close()
    return status, raw


def get_raw(base_url, path):
    host, port = base_url.split("//")[1].split(":")
    conn = http.client.HTTPConnection(host, int(port), timeout=10)
    conn.request("GET", path)
    response = conn.getresponse()
    raw = response.read().decode("utf-8")
    status = response.status
    conn.close()
    return status, raw


# --- wrong input -----------------------------------------------------------

def test_the_command_line_without_text_or_file_is_rejected(capsys):
    with pytest.raises(SystemExit) as exit_info:
        cli.main([])
    assert exit_info.value.code == 2
    assert "give a text argument" in capsys.readouterr().err


def test_the_command_line_rejects_whitespace_only_text(capsys):
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["   \n\t "])
    assert exit_info.value.code == 2
    assert "give a text argument" in capsys.readouterr().err


def test_the_command_line_without_a_value_for_file_is_rejected():
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["--file"])
    assert exit_info.value.code == 2


def test_the_command_line_reports_a_file_that_does_not_exist(capsys, tmp_path):
    missing = tmp_path / "no-such-draft.md"
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["--file", str(missing)])
    assert exit_info.value.code == 2
    assert "cannot read the file" in capsys.readouterr().err


def test_the_web_page_rejects_a_body_that_is_not_json(base_url):
    status, body = post_raw(base_url, "/rewrite", b"{not json at all")
    assert status == 400
    assert "error" in json.loads(body)


def test_the_web_page_rejects_a_json_body_that_is_not_an_object(base_url):
    status, body = post_raw(base_url, "/rewrite", b"[1, 2, 3]")
    assert status == 400
    assert "error" in json.loads(body)


def test_an_unknown_get_endpoint_is_404(base_url):
    status, body = get_raw(base_url, "/nope")
    assert status == 404
    assert "unknown endpoint" in body


def test_an_unknown_post_endpoint_is_404(base_url):
    status, body = post_raw(base_url, "/nope", b'{"text": "hi"}')
    assert status == 404
    assert "unknown endpoint" in body


# --- timeout and dropped connections ---------------------------------------

def test_a_timeout_keeps_the_offline_text(monkeypatch):
    def slow(*args, **kwargs):
        raise TimeoutError("timed out")

    monkeypatch.setenv("XAI_API_KEY", "test-key")
    monkeypatch.setattr("urllib.request.urlopen", slow)
    result = rewriter.rewrite("這個視頻不錯")
    assert result["mode"] == "offline"
    assert result["text"] == "這個影片不錯"
    assert result["error"]
    assert any("model pass failed" in note for note in result["notes"])


def test_a_dropped_connection_keeps_the_offline_text(monkeypatch, fake_server):
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    monkeypatch.setenv("XAI_BASE_URL", fake_server(drop_the_connection))
    result = rewriter.rewrite("這個視頻不錯")
    assert result["mode"] == "offline"
    assert result["text"] == "這個影片不錯"
    assert result["error"]


def test_a_server_that_never_answers_times_out(monkeypatch, fake_server):
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    monkeypatch.setenv("XAI_BASE_URL", fake_server(never_answer))
    with pytest.raises(grok.ApiError):
        grok.chat([{"role": "user", "content": "hi"}], timeout=1)


def test_a_connection_error_is_reported_as_an_api_error(monkeypatch):
    def refused(*args, **kwargs):
        raise urllib.error.URLError("connection refused")

    monkeypatch.setenv("XAI_API_KEY", "test-key")
    monkeypatch.setattr("urllib.request.urlopen", refused)
    with pytest.raises(grok.ApiError):
        grok.chat([{"role": "user", "content": "hi"}])


# --- empty data ------------------------------------------------------------

def test_an_empty_string_is_rewritten_to_an_empty_string():
    assert rules.rewrite_offline("") == ""
    assert rules.changes("") == []
    result = rewriter.rewrite("", use_api=False)
    assert result["text"] == ""
    assert result["mode"] == "offline"


def test_whitespace_only_text_survives_the_rules():
    assert rules.rewrite_offline("   \n") == "   \n"


def test_an_empty_file_gives_no_text(tmp_path, capsys):
    empty = tmp_path / "empty.md"
    empty.write_text("", encoding="utf-8")
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["--file", str(empty)])
    assert exit_info.value.code == 2
    assert "give a text argument" in capsys.readouterr().err


def test_an_empty_term_table_changes_nothing(monkeypatch):
    monkeypatch.setattr(rules, "_ORDERED_TERMS", [])
    monkeypatch.setattr(rules, "_PROTECTED_NAMES", [])
    assert rules.localize_terms("這個視頻的軟件") == "這個視頻的軟件"
    assert rules.changes("這個視頻的軟件") == []


def test_empty_filler_and_connective_lists_change_nothing(monkeypatch):
    monkeypatch.setattr(rules, "FILLERS", ())
    monkeypatch.setattr(rules, "CONNECTIVES", ())
    text = "總的來說，這個方法值得一試。"
    assert rules.strip_fillers(text) == text


def test_an_empty_response_body_is_reported(monkeypatch):
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    monkeypatch.setattr("urllib.request.urlopen",
                        lambda *args, **kwargs: FakeResponse(b""))
    with pytest.raises(grok.ApiError):
        grok.chat([{"role": "user", "content": "hi"}])


def test_an_empty_model_answer_falls_back_to_the_offline_text(monkeypatch):
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    result = rewriter.rewrite("這個視頻不錯", chat_fn=lambda messages: "")
    assert result["mode"] == "offline"
    assert result["text"] == "這個影片不錯"
    assert "empty" in result["error"]


# --- no API key ------------------------------------------------------------

def test_without_a_key_the_rewriter_never_opens_a_connection(monkeypatch):
    def boom(*args, **kwargs):
        raise AssertionError("offline mode must not open a connection")

    monkeypatch.setattr("urllib.request.urlopen", boom)
    result = rewriter.rewrite("這個視頻不錯")
    assert result["mode"] == "offline"
    assert result["text"] == "這個影片不錯"
    assert any("離線" in note for note in result["notes"])
    assert result["error"] is None


def test_without_a_key_the_web_page_stays_offline(base_url, monkeypatch):
    def boom(*args, **kwargs):
        raise AssertionError("offline mode must not open a connection")

    monkeypatch.setattr("urllib.request.urlopen", boom)
    status, body = post_raw(base_url, "/rewrite", '{"text": "這個視頻不錯"}'.encode("utf-8"))
    payload = json.loads(body)
    assert status == 200
    assert payload["mode"] == "offline"
    assert payload["text"] == "這個影片不錯"
