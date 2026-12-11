"""Tests for the local web page and the command line."""
import http.client
import json
import threading

import pytest

from grok_tw import cli, web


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


def post(base_url, path, payload):
    host, port = base_url.split("//")[1].split(":")
    conn = http.client.HTTPConnection(host, int(port), timeout=10)
    body = json.dumps(payload).encode("utf-8")
    conn.request("POST", path, body=body,
                 headers={"Content-Type": "application/json"})
    response = conn.getresponse()
    raw = response.read().decode("utf-8")
    status = response.status
    conn.close()
    return status, json.loads(raw)


def get(base_url, path):
    host, port = base_url.split("//")[1].split(":")
    conn = http.client.HTTPConnection(host, int(port), timeout=10)
    conn.request("GET", path)
    response = conn.getresponse()
    raw = response.read().decode("utf-8")
    status = response.status
    conn.close()
    return status, raw


def test_the_page_is_served(base_url):
    status, body = get(base_url, "/")
    assert status == 200
    assert "<textarea" in body


def test_the_page_rewrites_text(base_url, monkeypatch):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    status, body = post(base_url, "/rewrite", {"text": "這個視頻很好, 軟件也順"})
    assert status == 200
    assert body["text"] == "這個影片很好，軟體也順"
    assert body["mode"] == "offline"


def test_the_page_can_stay_offline(base_url, monkeypatch):
    monkeypatch.setenv("XAI_API_KEY", "test-key")

    def boom(*args, **kwargs):
        raise AssertionError("offline mode must not call the model")

    monkeypatch.setattr("grok_tw.grok.chat", boom)
    status, body = post(base_url, "/rewrite",
                        {"text": "這個視頻很好", "offline": True})
    assert status == 200
    assert body["mode"] == "offline"


def test_the_page_only_binds_to_localhost():
    with pytest.raises(ValueError):
        web.create_server(host="0.0.0.0")


def test_the_command_line_prints_the_rewritten_text(capsys, monkeypatch):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    assert cli.main(["這個視頻很好"]) == 0
    captured = capsys.readouterr()
    assert captured.out.strip() == "這個影片很好"


def test_the_command_line_can_emit_json(capsys, monkeypatch):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    assert cli.main(["這個視頻很好", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["text"] == "這個影片很好"
    assert payload["mode"] == "offline"
