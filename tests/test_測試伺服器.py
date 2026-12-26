"""測試 conftest.py：測試用的網頁伺服器會重複使用連線，測試失敗時會留下網頁紀錄。"""
import http.client
from types import SimpleNamespace
from urllib.parse import urlsplit

import conftest
import pytest


def test_同一條連線可以拿好幾個檔案(site_url):
    connection = http.client.HTTPConnection(urlsplit(site_url).netloc, timeout=5)
    used = []
    for path, status in (("/", 200), ("/css/site.css", 200), ("/no-such-page", 404), ("/data/course.json", 200)):
        connection.request("GET", path)
        response = connection.getresponse()
        body = response.read()
        assert (response.status, len(body) > 0) == (status, True)
        used.append(connection.sock)
    connection.close()
    assert used[0] is not None, "伺服器拿完一個檔案就把連線關掉了"
    assert all(sock is used[0] for sock in used)


def test_沒載入和還沒回應的檔案都會記下來(page, site_url, request):
    page.route("**/js/ui/codebox.js", lambda route: route.abort())
    page.route("**/js/rules/diff.js", lambda _route: None)  # 一直不回應
    with page.expect_event("requestfailed"):
        page.goto(f"{site_url}/level.html?n=4&step=2", wait_until="commit")
    page.evaluate("console.error('網頁自己說的錯誤')")
    lines = request.node.page_log.text().splitlines()
    assert all(line.startswith(conftest.PAGE_LOG) for line in lines)
    assert any("沒有載入：js/ui/codebox.js（net::ERR_FAILED）" in line for line in lines)
    assert any("還沒回應：js/rules/diff.js（等了 " in line for line in lines)
    assert any("瀏覽器錯誤訊息：網頁自己說的錯誤" in line for line in lines)
    page.unroute_all(behavior="ignoreErrors")


def test_伺服器回報找不到檔案也會記下來(page, site_url, request):
    page.goto(f"{site_url}/no-such-page")
    assert "伺服器回 404：no-such-page" in request.node.page_log.text()


@pytest.mark.parametrize("failed, added", [(True, ["網頁紀錄"]), (False, [])], ids=["失敗", "通過"])
def test_失敗時才把網頁紀錄接在錯誤訊息後面(failed, added):
    sections = []
    longrepr = SimpleNamespace(addsection=lambda title, _text: sections.append(title))
    report = SimpleNamespace(failed=failed, longrepr=longrepr)
    item = SimpleNamespace(page_log=SimpleNamespace(text=lambda: "紀錄"))
    hook = conftest.pytest_runtest_makereport(item, None)
    next(hook)
    with pytest.raises(StopIteration) as done:
        hook.send(report)
    assert done.value.value is report
    assert sections == added
