"""測試 tools/spec_mutation.py：跑太久、步驟出錯和真的抓到，要分清楚。

跑太久用假的執行結果測，不會真的等。金鑰全部是假的。
"""
import importlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
tool = importlib.import_module("spec_mutation")
Run = tool.Run

FEATURE = """# language: zh-TW
功能: 支出

  場景: 合計
    當 算錢
    那麼 金額是「120」
    而且 說明是「餐飲」
"""


@pytest.fixture
def project(tmp_path, monkeypatch):
    """只有一份規格的小專案；不真的跑 pytest，由各個測試決定每次執行的結果。"""
    (tmp_path / "specs").mkdir()
    feature = tmp_path / "specs" / "支出.feature"
    feature.write_text(FEATURE, encoding="utf-8")
    bound = {feature: {"test": tmp_path / "test_支出.py", "scenarios": {"合計"}}}
    monkeypatch.setattr(tool, "bound_features", lambda _project: bound)
    return tmp_path


def _main(project: Path, monkeypatch, answer) -> tuple[dict, list[str]]:
    """answer(規格內容) 決定這次執行的結果。回傳（結果檔, 跑過的規格內容）。"""
    seen = []

    def run_one(_copy, _feature, _test, text):
        seen.append(text)
        return answer(text)
    monkeypatch.setattr(tool, "run_one", run_one)
    out = project / "out.json"
    assert tool.main(["--project", str(project), "--out", str(out), "--jobs", "1"]) == 0
    return json.loads(out.read_text(encoding="utf-8")), seen


def test_跑太久不算抓到_會寫出是哪一句和幾秒(project, monkeypatch):
    def answer(text):
        if "「120」" not in text:
            return Run("timeout", "", 300.4)
        return Run("passed" if "「餐飲」" in text else "failed")
    result, seen = _main(project, monkeypatch, answer)
    assert (result["total"], result["killed"], result["survived"]) == (1, 1, [])
    assert result["timeouts"] == [{"file": "specs/支出.feature", "line": 6, "text": "那麼 金額是「120」",
                                   "changed": "「120」改成「121」", "seconds": 300}]
    assert [s["line"] for s in result["unchecked"]] == [6]
    assert "跑太久，300 秒還沒跑完" in result["unchecked"][0]["reason"]
    assert (result["then_total"], result["then_checked"]) == (2, 1)
    assert len(seen) == 3, "跑太久的那個值不可以再重跑"


def test_還沒改任何值就跑太久_裡面的句子都列為沒被檢查(project, monkeypatch):
    result, seen = _main(project, monkeypatch, lambda _text: Run("timeout", "", 300))
    assert (result["total"], result["killed"]) == (0, 0)
    assert [t["line"] for t in result["timeouts"]] == [6, 7]
    assert all(t["changed"] == "還沒改任何值，單獨跑這個場景" for t in result["timeouts"])
    assert result["then_checked"] == 0
    assert len(seen) == 1


def test_步驟出錯不算抓到_會附上原始錯誤(project, monkeypatch):
    def answer(text):
        if "「餐飲」" not in text:
            return Run("error", "ValueError: 沒有這個分類")
        return Run("passed" if "「120」" in text else "failed")
    result, _seen = _main(project, monkeypatch, answer)
    assert (result["total"], result["killed"], result["timeouts"]) == (1, 1, [])
    assert [(s["line"], s["error"]) for s in result["unchecked"]] == [(7, "ValueError: 沒有這個分類")]


def test_改掉以後照樣通過_列為沒抓到(project, monkeypatch):
    result, _seen = _main(project, monkeypatch, lambda _text: Run("passed"))
    assert (result["total"], result["killed"]) == (2, 0)
    assert [s["changed_to"] for s in result["survived"]] == ["121", "✗餐飲"]


def test_門檻試到跑太久就停_不再換別的值():
    tried = []

    def run(value):
        tried.append(value)
        return Run("timeout", "", 300)
    done, value = tool.tighter(run, "5", "0")
    assert (done.status, tried, value) == ("timeout", ["3"], "3")


def _run_one(tmp_path, monkeypatch, fake):
    """用假的 pytest 結果執行一次 run_one；回傳（結果, 執行時的規格內容, 執行後的規格內容）。"""
    target = tmp_path / "a.feature"
    target.write_text("原本的規格", encoding="utf-8")
    during = []

    def run(command, **options):
        during.append(target.read_text(encoding="utf-8"))
        return fake(command, options)
    monkeypatch.setattr(tool.subprocess, "run", run)
    done = tool.run_one(tmp_path, Path("a.feature"), Path("test_a.py"), "改過的規格")
    return done, during, target.read_text(encoding="utf-8")


def test_超過時間上限會停掉_並還原規格(tmp_path, monkeypatch):
    limits = []

    def fake(command, options):
        limits.append(options["timeout"])
        raise subprocess.TimeoutExpired(command, options["timeout"])
    done, during, after = _run_one(tmp_path, monkeypatch, fake)
    assert (done.status, limits, during, after) == ("timeout", [tool.TIMEOUT], ["改過的規格"], "原本的規格")


@pytest.mark.parametrize("code, output, status", [
    (0, "1 passed", "passed"),
    (1, "FAILED test_a.py::test_合計 - AssertionError: assert '1' == '2'", "failed"),
    (1, "FAILED test_a.py::test_合計 - assert '1' == '2'", "failed"),
    (1, "FAILED test_a.py::test_合計 - ValueError: 轉不過去", "error"),
    (1, "E   pytest_bdd.exceptions.StepDefinitionNotFoundError: 沒有這一句", "no_step"),
], ids=["通過", "比對沒過", "比對沒過（沒寫說明）", "步驟出錯", "對不上步驟"])
def test_依照執行結果分類(tmp_path, monkeypatch, code, output, status):
    done, _during, after = _run_one(
        tmp_path, monkeypatch, lambda command, _options: subprocess.CompletedProcess(command, code, output, ""))
    assert (done.status, after) == (status, "原本的規格")


def test_步驟出錯時留下原始錯誤和網頁紀錄_金鑰已遮住():
    secret = "sk-" + "ant-" + "FAKE0fake1FAKE2fake3"
    page = tool.PAGE_LOG + "沒有載入：js/ui/level.js（net::ERR_FAILED）"
    text = tool.original_error(f"{page}\n{page}\nFAILED test_a.py::test_合計 - ValueError: 金鑰 {secret} 不對")
    assert text == f"ValueError: 金鑰 （已隱藏） 不對；{page}"
    assert tool.original_error("什麼都沒有") == "沒有留下錯誤訊息"
