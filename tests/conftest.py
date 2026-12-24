"""畫面測試共用的設定：建置網站、在本機開一個只給測試用的網頁伺服器。

網站內容由 tools/build_site.py 從教材和完成版產生（另開一個 Python 執行，不算進規則程式的覆蓋率）。
伺服器只聽 127.0.0.1、連接埠由系統挑空的，不連外部網路。
安全設定照 site/_headers 送出，找不到的頁面回 404.html，和正式網站（Cloudflare）一樣。
"""
import functools
import subprocess
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"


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


@pytest.fixture(scope="session")
def site_url():
    subprocess.run([sys.executable, "tools/build_site.py"], cwd=ROOT, check=True)
    handler = functools.partial(_QuietHandler, directory=str(SITE))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
