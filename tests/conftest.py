"""畫面測試共用的設定：建置網站、在本機開一個只給測試用的網頁伺服器。

網站內容由 tools/build_site.py 從教材和完成版產生（另開一個 Python 執行，不算進規則程式的覆蓋率）。
伺服器只聽 127.0.0.1、連接埠由系統挑空的，不連外部網路。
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


class _QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):  # 測試時不要洗版
        pass


@pytest.fixture(scope="session")
def site_url():
    subprocess.run([sys.executable, "tools/build_site.py"], cwd=ROOT, check=True)
    handler = functools.partial(_QuietHandler, directory=str(SITE))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
