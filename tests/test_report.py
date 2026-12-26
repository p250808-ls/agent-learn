"""測試 tools/report.py：錯誤怎麼分類、跑太久怎麼寫、原始錯誤有沒有遮住金鑰。

報表平常用 python tools/report.py 執行，所以這裡一樣從 tools/ 資料夾載入。金鑰全部是假的。
"""
import importlib
import json
import sys
from pathlib import Path
from xml.sax.saxutils import escape

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
report = importlib.import_module("report")

SECRET = "sk-" + "ant-" + "FAKE0fake1FAKE2fake3"
GOOD = {"total": 3, "killed": 3, "survived": [], "unchecked": [], "fixed": [], "timeouts": [],
        "then_total": 3, "then_checked": 3, "features": ["specs/支出.feature"]}
PLACE = {"file": "specs/支出.feature", "line": 5, "text": "那麼 金額是「120」"}


def _results(error: str | None = None) -> list:
    """一個場景的測試結果；error 是出錯那一句的錯誤訊息。"""
    result = {"status": "failed", "error_message": error} if error else {"status": "passed"}
    step = {"keyword": "那麼", "name": "金額是「120」", "result": result}
    return [{"name": "支出", "uri": "specs/支出.feature",
             "elements": [{"id": "test_合計", "name": "合計", "steps": [step]}]}]


def _build(spec_mutation: dict, **more) -> tuple[str, bool]:
    return report.build(_results(), {}, None, 100, more.pop("changed", []), "測試報表", spec_mutation=spec_mutation)


@pytest.mark.parametrize("error, kind", [
    ("AssertionError: assert '1' == '2'", "結果和規格不一樣"),
    ("assert '1' == '2'", "結果和規格不一樣"),
    ("playwright._impl._errors.Error: Page.goto: net::ERR_CONNECTION_REFUSED at http://127.0.0.1:1/", "網頁打不開"),
    ("playwright._impl._errors.TimeoutError: Locator.click: Timeout 5000ms exceeded.", "等太久"),
    ("subprocess.TimeoutExpired: Command 'x' timed out after 5 seconds", "等太久"),
    ("ValueError: invalid literal for int()", "步驟出錯"),
    ("KeyError: 'token'", "步驟出錯"),
])
def test_錯誤分成四種(error, kind):
    assert report.failure_kind(error) == kind
    assert report.explain(f"第一行\nE   {error}\n第三行").startswith(kind + "：")


def test_比對沒過時_訊息裡提到逾時也不算等太久():
    assert report.failure_kind("AssertionError: 畫面寫著 Timeout 5000ms exceeded") == "結果和規格不一樣"


def test_跑太久會寫出是哪一句和幾秒_但不擋合併():
    slow = PLACE | {"changed": "「120」改成「121」", "seconds": 300}
    text, ok = _build(GOOD | {"timeouts": [slow]})
    assert ok
    assert "有 1 個跑太久" in text
    assert "`specs/支出.feature` 第 5 行：那麼 金額是「120」（「120」改成「121」，跑了 300 秒）" in text


def test_沒有跑太久時_報表不會提到():
    text, ok = _build(GOOD)
    assert ok
    assert "跑太久" not in text


def test_改掉預期值還是通過_會擋合併():
    missed = PLACE | {"value": "120", "changed_to": "121"}
    text, ok = _build(GOOD | {"killed": 2, "survived": [missed]})
    assert not ok
    assert "「120」改成「121」照樣通過" in text


def test_沒被檢查的句子會附上原始錯誤_金鑰和資料夾已遮住():
    error = f"ValueError: 讀不到 /home/bob/x/main.py，金鑰 {SECRET}"
    text, ok = _build(GOOD | {"unchecked": [PLACE | {"reason": "步驟出錯，沒辦法判斷", "error": error}]})
    assert ok
    assert "步驟出錯，沒辦法判斷" in text
    assert "原本的錯誤：`ValueError: 讀不到 …/main.py，金鑰 （已隱藏）`" in text


def test_沒通過的場景會寫出原因和網頁紀錄_同一行只寫一次(tmp_path, capsys):
    line = report.PAGE_LOG + "沒有載入：js/ui/level.js（net::ERR_FAILED）"
    error = "playwright._impl._errors.TimeoutError: Timeout 5000ms exceeded."
    trace = f"E   {error}\n{line}\n{line}\n{report.PAGE_LOG}瀏覽器錯誤訊息：{SECRET}"
    (tmp_path / "report.json").write_text(json.dumps(_results(f"E   {error}")), encoding="utf-8")
    (tmp_path / "report.xml").write_text(
        f'<testsuites><testsuite><testcase name="test_合計"><failure message="{escape(error)}">{escape(trace)}'
        "</failure></testcase></testsuite></testsuites>", encoding="utf-8")
    code = report.main([str(tmp_path / "report.json"), "--junit", str(tmp_path / "report.xml")])
    text = capsys.readouterr().out
    assert code == 1
    assert "等太久：" in text
    assert text.count("沒有載入：js/ui/level.js（net::ERR_FAILED）") == 1
    assert "瀏覽器錯誤訊息：（已隱藏）" in text and SECRET not in text


def test_改到遮蔽規則時_報表會標示動到自動關卡():
    text, _ok = _build(GOOD, changed=["tools/clean_error.py", "app/grade.py"])
    assert "這次修改動到了自動關卡" in text
    assert "- `tools/clean_error.py`" in text and "- `app/grade.py`" not in text
