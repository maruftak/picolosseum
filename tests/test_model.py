import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from picolosseum.model import ModelError, Ollama


@pytest.fixture
def server():
    class Handler(BaseHTTPRequestHandler):
        status, answer = 200, {"message": {"content": "hi"}}

        def do_POST(self):
            Handler.seen = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            self.send_response(Handler.status)
            self.end_headers()
            self.wfile.write(json.dumps(Handler.answer).encode())

        def log_message(self, *_):
            pass

    httpd = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield Handler, f"http://127.0.0.1:{httpd.server_port}"
    httpd.shutdown()
    httpd.server_close()


def test_sends_the_chat_and_returns_text(server):
    handler, url = server
    assert Ollama("m", url).ask("sys", "user", 7) == "hi"
    assert handler.seen["options"]["seed"] == 7
    assert [m["content"] for m in handler.seen["messages"]] == ["sys", "user"]


def test_reports_errors_clearly(server):
    handler, url = server
    handler.status, handler.answer = 404, {"error": "model not found"}
    with pytest.raises(ModelError, match="model not found"):
        Ollama("m", url).ask("s", "u", 0)
    with pytest.raises(ModelError, match="No usable answer"):
        Ollama("m", "http://127.0.0.1:9").ask("s", "u", 0)
