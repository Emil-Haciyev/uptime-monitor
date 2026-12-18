import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from monitor.checker import check, check_once


class Handler(BaseHTTPRequestHandler):
    failures_left = 0

    def do_GET(self):
        if self.path == "/slow":
            time.sleep(1)
        broken = self.path == "/broken"
        if self.path == "/flaky" and Handler.failures_left > 0:
            Handler.failures_left -= 1
            broken = True
        self.send_response(500 if broken else 200)
        self.end_headers()
        try:
            self.wfile.write("Salam, dünya".encode())
        except BrokenPipeError:
            pass

    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def server():
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_port}"
    httpd.shutdown()


def test_working_site_is_up(server):
    result = check_once({"url": server})
    assert result.ok and result.ms is not None


def test_server_error_is_down(server):
    assert check_once({"url": f"{server}/broken"}).error == "HTTP 500"


def test_slow_site_times_out(server):
    assert check_once({"url": f"{server}/slow", "timeout": 0.2}).error == "Timed out"


def test_unreachable_site_is_down():
    result = check_once({"url": "http://127.0.0.1:1"})
    assert not result.ok and "Connection failed" in result.error


def test_keyword_must_be_on_the_page(server):
    assert check_once({"url": server, "keyword": "dünya"}).ok
    assert not check_once({"url": server, "keyword": "Sifariş"}).ok


def test_short_glitch_is_not_an_outage(server):
    Handler.failures_left = 2
    assert check({"url": f"{server}/flaky"}, attempts=3, wait=0).ok


def test_lasting_failure_is_reported(server):
    assert not check({"url": f"{server}/broken"}, attempts=2, wait=0).ok
