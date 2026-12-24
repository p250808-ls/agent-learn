"""specs/資安.feature 的步驟：網站送出的安全設定（由 AI 維護）。

測試用的伺服器照 site/_headers 送出標頭（和 Cloudflare 一樣），找不到的頁面回 404.html。
步驟只拿「」裡的字去比對。
"""
import pytest
from pytest_bdd import parsers, scenarios, then, when

scenarios("../specs/資安.feature")

PAGES = {"首頁": "/", "第 1 關": "/level.html?n=1", "第 2 關": "/level.html?n=2", "找不到的頁面": "/沒有這一頁"}

# 在網站自己的程式執行前就開始記錄：安全設定擋下了什麼
RECORD_BLOCKED = """
window.__blocked = [];
document.addEventListener('securitypolicyviolation', (e) => {
  window.__blocked.push(e.violatedDirective + ' ' + (e.blockedURI || 'inline'));
});
"""


@pytest.fixture
def sec(page, site_url):
    page.set_default_timeout(5000)
    page.add_init_script(RECORD_BLOCKED)
    return {"page": page, "url": site_url}


@when(parsers.re(r"打開「(?P<name>.+)」"))
def _open(sec, name):
    sec["response"] = sec["page"].goto(sec["url"] + PAGES[name])
    sec["page"].wait_for_load_state("networkidle")


@then(parsers.re(r"回應帶有「(?P<header>.+)」安全設定"))
def _has_header(sec, header):
    names = {name.lower() for name in sec["response"].headers}
    assert header.lower() in names, f"沒有送出 {header}，送出的是：{sorted(names)}"


@then("頁面沒有任何東西被安全設定擋下")
def _nothing_blocked(sec):
    blocked = sec["page"].evaluate("window.__blocked")
    assert blocked == [], f"被安全設定擋下：{blocked}"
