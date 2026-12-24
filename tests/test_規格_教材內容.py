"""把 specs/教材內容.feature 接到程式上（步驟定義，由 AI 維護）。

步驟只負責把規格裡引號「」的字拿去比對；預期結果寫在規格裡，不寫死在這裡。
教材、完成版都讀專案裡的真實檔案（docs/、software/、shop/），不另外複製。
"""
from pathlib import Path

import pytest
from edit_check import assert_found_once, assert_same_after_edits
from pytest_bdd import given, parsers, scenarios, then, when

from app.content import load_course, pack_files, restart_files

ROOT = Path(__file__).resolve().parents[1]
SECTIONS = {"這段在做什麼": "what", "做完應該看到什麼": "see"}

scenarios("../specs/教材內容.feature")


# 每個場景各自讀一次教材（不共用）：變異測試才會讓每個場景都跑到被改壞的程式
@pytest.fixture
def course():
    return load_course(ROOT)


@pytest.fixture
def world():
    return {"theme": "電商"}


@given(parsers.re(r"主題是「(?P<theme>.+)」"))
def _theme(world, theme):
    world["theme"] = theme


@when(parsers.re(r"讀取第「(?P<n>\d+)」關$"))
def _read_level(world, course, n):
    world["level"] = course.level(int(n))


@when(parsers.re(r"讀取第「(?P<n>\d+)」關的步驟「(?P<m>\d+)」"))
def _read_step(world, course, n, m):
    world["level"] = course.level(int(n))
    world["step"] = world["level"].step(int(m))


@when(parsers.re(r"讀取第「(?P<n>\d+)」關的「我跟丟了」"))
def _read_lost(world, course, n):
    world["lost"] = course.lost_options(int(n))


@when(parsers.re(r"準備第「(?P<n>\d+)」關「我跟丟了」的下載檔"))
def _restart(world, n):
    world["files"] = [name for name, _ in restart_files(ROOT, world["theme"], int(n))]


@when("準備「下載練習包」的檔案")
def _pack(world):
    world["files"] = [name for name, _ in pack_files(ROOT)]


@then(parsers.re(r"這一關有「(?P<count>\d+)」個步驟"))
def _step_count(world, count):
    assert len(world["level"].steps) == int(count)


@then(parsers.re(r"步驟名稱是「(?P<name>.+)」$"))
def _step_name(world, name):
    assert world["step"].name == name


@then(parsers.re(r"「(?P<section>[^」]+)」開頭是「(?P<start>.+)」$"))
def _section_start(world, section, start):
    assert section in SECTIONS, f"沒有這一段：{section}"
    text = world["step"].plain(SECTIONS[section])
    assert text.startswith(start), f"實際是「{text}」"


@then(parsers.re(r"程式碼框的檔案是「(?P<path>.+)」"))
def _code_file(world, path):
    assert world["step"].file == path


@then(parsers.re(r"程式碼框的改法是「(?P<change>.+)」"))
def _code_change(world, change):
    assert world["step"].change == change


@then("這一步沒有程式碼框")
def _no_code(world):
    assert world["step"].file is None


@then(parsers.re(r"指令是「(?P<command>.+)」"))
def _command(world, command):
    # 指令可能有好幾行（例如先 cd 再執行）；規格寫的是這一步要執行的那一行
    assert command in world["step"].command_lines(), f"實際是 {world['step'].command_lines()}"


@then(parsers.re(r"程式碼框的內容和「(?P<path>.+)」完全相同"))
def _code_same(world, course, path):
    level, step = world["level"].number, world["step"].number
    # 位置：code() 實際讀的那個檔案，必須就是規格寫的完成版
    assert course.code_path(world["theme"], level, step) == ROOT / path
    # 內容：和那個檔案一字不差
    expected = (ROOT / path).read_text(encoding="utf-8")   # 「」裡是檔名（輸入），讀不到就報錯
    assert course.code(world["theme"], level, step) == expected


@then(parsers.re(r"要找的那一行在「(?P<path>.+)」裡找得到"))
def _old_in(world, path):
    world["before"] = (ROOT / path).read_text(encoding="utf-8")   # 「」裡是檔名（輸入），讀不到就報錯
    assert world["step"].edits, "這一步沒有要改的地方"
    for edit in world["step"].edits:
        assert_found_once(world["before"], edit["old"])


@then(parsers.re(r"換上去的內容在「(?P<path>.+)」裡找得到"))
def _new_in(world, course, path):
    # 位置：必須就是這個主題、這一關的完成版（別關的檔案也可能剛好有同樣幾行）
    assert course.code_path(world["theme"], world["level"].number, world["step"].number) == ROOT / path
    after = (ROOT / path).read_text(encoding="utf-8")
    for edit in world["step"].edits:
        assert edit["new"][world["theme"]] + "\n" in after
    # 真的把每一處都換上去，整份要和完成版相同（只有第一行的說明可以不同）
    assert_same_after_edits(world["before"], after, world["step"].edits, world["theme"])


@then(parsers.re(r"第三個選擇是「(?P<choice>.+)」"))
def _third(world, choice):
    assert world["lost"][2] == choice


@then(parsers.re(r"下載檔裡的檔案是「(?P<files>.+)」"))
def _files(world, files):
    assert world["files"] == files.split("、")
