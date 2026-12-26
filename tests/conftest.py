"""畫面測試共用的設定：建置網站、在本機開一個只給測試用的網頁伺服器。

網站內容由 tools/build_site.py 從教材和完成版產生（另開一個 Python 執行，不算進規則程式的覆蓋率）。
伺服器只聽 127.0.0.1、連接埠由系統挑空的，不連外部網路。
安全設定照 site/_headers 送出，找不到的頁面回 404.html，和正式網站（Cloudflare）一樣。
測試失敗時，把沒載入的檔案、瀏覽器和測試伺服器的錯誤接在錯誤訊息後面；只留紀錄，不改通過或失敗。
"""
import functools
import subprocess
import sys
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

import pytest

from tools.clean_error import one_line

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
PAGE_LOG = "［網頁紀錄］"  # tools/report.py 和 tools/spec_mutation.py 靠這個開頭找出紀錄
SERVER_ERRORS: list[str] = []


def _header_rules(path: Path) -> list[tuple[str, list[tuple[str, str]]]]:
    """讀 site/_headers（Cloudflare 的格式）：不縮排的一行是網址規則，縮排的是「名稱: 內容」。"""
    rules = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line[0].isspace():
            name, value = line.strip().split(":", 1)
            rules[-1][1].append((name.strip(), value.strip()))
        else:
            rules.append((line.strip(), []))
    return rules


def _matches(pattern: str, url_path: str) -> bool:
    return url_path.startswith(pattern[:-1]) if pattern.endswith("*") else url_path == pattern


class _QuietHandler(SimpleHTTPRequestHandler):
    """和 Cloudflare 一樣：每個回應照 _headers 加安全設定；找不到的頁面回 404.html。"""

    rules = _header_rules(SITE / "_headers")
    # 讓瀏覽器重複使用連線：每個檔案都開新連線的話，同時跑很多測試會用完電腦的臨時連接埠
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):  # 測試時不要洗版
        pass

    def end_headers(self):
        url_path = self.path.split("?", 1)[0]
        for pattern, headers in self.rules:
            if _matches(pattern, url_path):
                for name, value in headers:
                    self.send_header(name, value)
        super().end_headers()

    def send_error(self, code, message=None, explain=None):
        page = SITE / "404.html"
        if code != 404 or not page.exists():
            return super().send_error(code, message, explain)
        body = page.read_bytes()
        self.send_response(404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)


class _Server(ThreadingHTTPServer):
    # 不要改回內建的 5：網頁會同時拿好幾個檔案，電腦忙時排隊一滿，瀏覽器就被拒絕連線，測試會時好時壞
    request_queue_size = 128

    def handle_error(self, request, client_address):
        error = sys.exc_info()[1]
        SERVER_ERRORS.append(f"測試伺服器出錯：{type(error).__name__}: {error}")


@pytest.fixture(scope="session")
def site_url():
    subprocess.run([sys.executable, "tools/build_site.py"], cwd=ROOT, check=True)
    handler = functools.partial(_QuietHandler, directory=str(SITE))
    server = _Server(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()


def _site_path(url: str) -> str:
    """只留網站裡的路徑，例如 js/ui/level.js。"""
    parts = urlsplit(url)
    return (parts.path.lstrip("/") or "首頁") + (f"?{parts.query}" if parts.query else "")


class _PageLog:
    """記下沒載入的檔案、還沒回應的檔案、網頁和瀏覽器的錯誤。平常只放在記憶體裡，失敗時才寫出來。"""

    def __init__(self, page):
        self.lines, self.waiting, self.server_from = [], {}, len(SERVER_ERRORS)
        page.on("request", lambda r: self.waiting.update({r: time.monotonic()}))
        page.on("requestfinished", lambda r: self.waiting.pop(r, None))
        page.on("requestfailed", self._failed)
        page.on("response", self._response)
        page.on("pageerror", lambda e: self.lines.append(f"網頁程式出錯：{e}"))
        page.on("console", self._console)

    def _failed(self, request):
        self.waiting.pop(request, None)
        self.lines.append(f"沒有載入：{_site_path(request.url)}（{request.failure}）")

    def _response(self, response):
        if response.status >= 400:
            self.lines.append(f"伺服器回 {response.status}：{_site_path(response.url)}")

    def _console(self, message):
        if message.type == "error":
            self.lines.append(f"瀏覽器錯誤訊息：{message.text}")

    def text(self) -> str:
        now = time.monotonic()
        stuck = [f"還沒回應：{_site_path(r.url)}（等了 {now - t:.1f} 秒）" for r, t in self.waiting.items()]
        found = [*self.lines, *stuck, *SERVER_ERRORS[self.server_from:]] or ["網頁、瀏覽器和測試伺服器都沒有留下錯誤"]
        return "\n".join(PAGE_LOG + one_line(line) for line in found)


@pytest.fixture
def page(page, request):
    """在 pytest-playwright 的網頁上掛紀錄，其他都不變。"""
    request.node.page_log = _PageLog(page)
    return page


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item, call):
    """失敗時把網頁紀錄接在錯誤訊息後面。"""
    report = yield
    log = getattr(item, "page_log", None)
    if report.failed and log and hasattr(report.longrepr, "addsection"):
        report.longrepr.addsection("網頁紀錄", log.text())
    return report
