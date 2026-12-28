"""app/content.py 的單元測試：規格沒寫到、但網站會顯示的教材內容（由 AI 維護）。

預期值直接取自真實教材 docs/專案一逐關教材.md 的原文。
"""
from pathlib import Path

import pytest
from edit_check import assert_found_once, assert_same_after_edits

from app.content import THEMES, Course, _below, _edits, _output, _step, load_course, pack_files, plain, restart_files

ROOT = Path(__file__).resolve().parents[1]


# 每個測試各自讀一次教材（不共用）：變異測試才會讓每個測試都跑到被改壞的程式
@pytest.fixture
def course():
    return load_course(ROOT)


def test_全部關卡標題都讀得到(course):
    assert course.titles == {1: "準備環境與金鑰", 2: "第一次對話", 3: "角色設定與 Token", 4: "加上記憶",
                             5: "串流輸出", 6: "定義工具", 7: "Agent 迴圈", 8: "自己挑工具"}


def test_只解析做成網頁的關卡(course):
    assert sorted(course.levels) == [1, 2, 3, 4, 5, 6, 7]   # 使用者定案：第 7 關也做成網頁
    assert load_course(ROOT, built=(1,)).levels.keys() == {1}


def test_要解決的問題(course):
    assert course.level(1).problem.startswith("金鑰像提款卡密碼")
    assert course.level(2).problem == "讓程式問 Claude 一個問題，並拿到回答。"


def test_步驟第一行與指令(course):
    step = course.level(1).step(2)
    assert step.intro == "建立並啟用虛擬環境，讓這個專案的套件不影響其他專案。"
    assert step.command == "py -m venv .venv\n.\\.venv\\Scripts\\Activate.ps1\npip install -r requirements.txt"
    assert step.file is None and step.change is None
    assert step.command_lines()[0] == "py -m venv .venv"


def test_沒有程式碼也沒有指令的步驟(course):
    step = course.level(2).step(4)
    assert step.command is None and step.file is None
    assert step.command_lines() == [""]


def test_程式碼步驟沒有指令(course):
    assert course.level(1).step(5).command is None


def test_程式在做什麼與預期輸出(course):
    level = course.level(1)
    assert level.explain.startswith("- `load_dotenv()` 從")
    assert level.explain.endswith("比後面才出現難懂的錯誤好查。")
    # 教材只寫一份輸出時，兩個主題看到的一樣
    same = "設定讀取成功\n金鑰長度： 7\n連線位置： http://127.0.0.1:8765\n模型名稱： claude-haiku-5-5"
    assert level.output == {"電商": same, "軟體公司": same}
    assert (level.output_before, level.output_after) == ("", "")


def test_預期輸出依主題分開_框外的說明也留著(course):
    level = course.level(3)
    shop, software = level.output["電商"], level.output["軟體公司"]
    assert shop.startswith("電商客服助手已啟動") and "保溫瓶" in shop and "付款 API" not in shop
    assert software.startswith("內部支援助手已啟動") and "付款 API" in software and "保溫瓶" not in software
    assert shop.endswith("\n你：exit") and software.endswith("\n你：exit")
    assert level.output_before == ""
    assert level.output_after == ("助手不記得上一題。原因是每次迴圈都重新建立 `messages`，裡面只有這一次的問題。")


def test_預期輸出前後的說明_不含主題名稱():
    # 第 4 關的寫法：框前面有一句「第二次執行時：」；主題名稱只是分類標籤，不放進說明
    before, output, after = _output("第二次執行時：\n\n**電商**\n\n```text\n甲\n\n乙\n```\n\n"
                                    "**軟體公司**\n\n```text\n丙\n```\n\n最後說明")
    assert before == "第二次執行時："
    assert output == {"電商": "甲\n\n乙", "軟體公司": "丙"}
    assert after == "最後說明"


def test_完成檢查(course):
    assert course.level(1).checks == ["看到「設定讀取成功」", "程式沒有印出金鑰本身",
                                      "能說明為什麼金鑰不能寫在 `.py` 裡"]


def test_常見錯誤的三欄(course):
    errors = course.level(2).errors
    assert len(errors) == 7
    assert errors[0] == {"see": "連不上 Claude", "cause": "模擬伺服器沒有開，或視窗被關掉",
                         "fix": "重新執行 `python mock_server.py`"}
    assert errors[-1]["fix"] == "使用原本那個，或先關閉它"


def test_清單和表格下方的說明也留著(course):
    assert course.level(1).checks_note == ("**有用 Claude Code 的人請注意：** 金鑰只放在這個專案的 `.env`，"
                                           "不要設成 Windows 環境變數，以免其他程式也讀到並使用它。")
    assert course.level(1).errors_note == ""
    level = course.level(4)
    assert level.checks_note == ""
    assert level.errors_note == ("**正式系統要注意：** `history.json` 是明文，而且所有人共用一份。"
                                 "多人使用時，必須依使用者分開儲存，並避免存入個資。")
    assert [e["see"] for e in level.errors] == ["重開後忘記", "只記得問題，不記得回答", "檔案裡是 `\\u` 開頭的文字"]


def test_下方的說明有好幾段時_分段保留():
    assert _below("- [ ] 甲\n- [ ] 乙\n\n第一段\n\n第二段", "- [ ] ") == "第一段\n\n第二段"


def test_小挑戰與分層提示(course):
    level = course.level(2)
    assert level.challenge == "讓程式多印出「Claude 為什麼停止回答」。"
    assert [h["title"] for h in level.hints] == ["第一層：方向", "第二層：關鍵字", "第三層：答案"]
    assert level.hints[1]["body"] == "欄位名稱是 `stop_reason`。"
    assert course.level(1).hints[0]["title"] == "提示與答案"


def test_動手弄壞它_只有教材有寫的關卡才有():
    course = load_course(ROOT, built=(6, 7))
    text = course.level(7).break_it
    assert text.startswith("把 `agent.py` 裡 `history.append(")
    assert text.endswith("確認後把程式改回來。")
    assert course.level(7).to_dict()["break_it"] == text
    assert course.level(6).break_it == ""
    assert "break_it" not in course.level(6).to_dict()


def test_轉成網站用的資料(course):
    data = course.level(2).to_dict()
    assert data["number"] == 2 and data["title"] == "第一次對話"
    assert data["problem"] == course.level(2).problem
    assert data["steps"][2] == {"number": 3, "intro": "把 `main.py` 全部換成：", "name": "更新 main.py",
                                "what": course.level(2).step(3).what, "see": course.level(2).step(3).see,
                                "file": "my-agent/main.py", "change": "整份換掉", "command": None}
    assert data["steps"][0]["command"].endswith("python mock_server.py")
    for key in ("explain", "output", "output_before", "output_after", "checks", "checks_note", "errors", "errors_note",
                "challenge", "hints"):
        assert data[key] == getattr(course.level(2), key)


def test_只改這幾行_保留程式碼原本的縮排(course):
    # 換上去的程式碼少了縮排，Python 會執行失敗
    step = course.level(5).step(2)
    old = '        print("助手：", reply(question))'
    new = '        print("助手：", end="")\n        reply(question)  # call_model 會邊收邊印'
    # 剛好一處；教材只寫一份時，兩個主題共用
    assert step.edits == [{"old": old, "new": {"電商": new, "軟體公司": new}}]
    # 給網站的資料：原本的欄位都在，再多這一欄
    assert step.to_dict() == {"number": 2, "intro": step.intro, "name": "改 main.py 的一行", "what": step.what,
                              "see": step.see, "file": "my-agent/main.py", "change": "只改這幾行", "command": None,
                              "edits": step.edits}


def test_不是只改幾行的步驟_沒有要找和換成的內容(course):
    step = course.level(5).step(1)
    assert step.edits == []
    assert "edits" not in step.to_dict()


# 假教材：一步要改兩處，第 2 處兩個主題不同
TWO_PLACES = """修改 `main.py` 兩個地方：

   第 1 處，找到這一行：

   ```python
   from agent import old
   ```

   換成：

   ```python
   from agent import new
   ```

   第 2 處，找到這 2 行：

   ```python
       print("開始")
       old()
   ```

   換成（依主題選一份）：

   **軟體公司**

   ```python
       new("服務")
   ```

   **電商**

   ```python
       new("商品")
   ```

   <!-- 步驟名稱：改兩個地方 -->

   **這段在做什麼：** 換成新的函式。

   **做完應該看到什麼：** 存檔就好。
"""
BEFORE = '"""第 1 關"""\nfrom agent import old\n\nif True:\n    print("開始")\n    old()\n'
AFTER = '"""第 2 關"""\nfrom agent import new\n\nif True:\n    new("商品")\n'


def test_一步要改兩處_每一處都對到自己的內容():
    step = _step(3, TWO_PLACES)
    assert (step.file, step.change) == ("my-agent/main.py", "只改這幾行")
    first = "from agent import new"
    assert step.edits == [
        {"old": "from agent import old", "new": {"電商": first, "軟體公司": first}},
        {"old": '    print("開始")\n    old()', "new": {"電商": '    new("商品")', "軟體公司": '    new("服務")'}},
    ]


def test_教材第一個字就是找到這一行_也讀得到():
    body = "找到這一行：\n\n```python\na\n```\n\n換成：\n\n```python\nb\n```\n"
    assert _edits(body) == [{"old": "a", "new": {"電商": "b", "軟體公司": "b"}}]


def test_改完比對_兩處都寫對就通過_第一行的說明可以不同():
    edits = _step(3, TWO_PLACES).edits
    assert_same_after_edits(BEFORE, AFTER, edits, "電商")
    assert_same_after_edits(BEFORE, AFTER.replace("商品", "服務"), edits, "軟體公司")


@pytest.mark.parametrize("missing", ["第 1 處", "第 2 處"])
def test_改完比對_教材少寫一處會變紅(missing):
    # 假教材真的少寫一處：從「第 N 處」刪到下一處（或步驟名稱）之前
    start = TWO_PLACES.index(missing)
    end = TWO_PLACES.index("第 2 處" if missing == "第 1 處" else "<!--")
    edits = _step(3, TWO_PLACES[:start] + TWO_PLACES[end:]).edits
    assert len(edits) == 1
    with pytest.raises(AssertionError, match="改完和完成版不同"):
        assert_same_after_edits(BEFORE, AFTER, edits, "電商")


def test_改完比對_換上去的少了縮排會變紅():
    edits = _step(3, TWO_PLACES.replace('       new("商品")', '   new("商品")')).edits
    with pytest.raises(AssertionError, match="改完和完成版不同"):
        assert_same_after_edits(BEFORE, AFTER, edits, "電商")


def test_改完比對_第一行是程式碼時不可以不同():
    edits = _step(3, TWO_PLACES).edits
    before, after = BEFORE.replace('"""第 1 關"""', "import a"), AFTER.replace('"""第 2 關"""', "import b")
    with pytest.raises(AssertionError, match="改完和完成版不同"):
        assert_same_after_edits(before, after, edits, "電商")


@pytest.mark.parametrize("before", [BEFORE.replace("from agent import old\n", ""),
                                    BEFORE.replace("\n\n", "\nfrom agent import old\n\n")])
def test_改完比對_要找的內容不是剛好一處會變紅(before):
    with pytest.raises(AssertionError, match="應該剛好 1 次"):
        assert_same_after_edits(before, AFTER, _step(3, TWO_PLACES).edits, "電商")


def test_要找的內容_兩種數法都剛好一次才通過():
    assert assert_found_once("a\nold()\nb\n", "old()") == 1   # 從第 0 行算起


@pytest.mark.parametrize(("text", "kind"), [
    ("old()\nx = old()\n", "文字片段"),    # 剛好也是另一行的結尾：完整的行只有 1 次，文字片段有 2 次
    ("x = old()\n", "完整的行"),           # 只是某一行的後半段：文字片段有 1 次，完整的行是 0 次
])
def test_要找的內容_只有一種數法剛好一次會變紅(text, kind):
    with pytest.raises(AssertionError, match=f"{kind}.*應該剛好 1 次"):
        assert_found_once(text, "old()")


def test_改完比對_沒有任何一處要改會變紅():
    with pytest.raises(AssertionError, match="什麼都沒比對"):
        assert_same_after_edits(BEFORE, BEFORE, [], "電商")


def test_去掉_markdown_記號():
    assert plain("從 `.env` 讀出 **金鑰**") == "從 .env 讀出 金鑰"


def test_程式碼讀完成版的位置(course):
    assert course.code("軟體公司", 2, 2) == (ROOT / "software/level2/llm.py").read_text(encoding="utf-8")
    assert set(THEMES.values()) == {"shop", "software"}


def test_下載檔指到真正的檔案():
    assert restart_files(ROOT, "軟體公司", 2)[0][1] == ROOT / "software/level1/config.py"
    assert pack_files(ROOT)[1][1] == ROOT / "mock_server.py"


def test_關卡內容到分隔線為止_後面的章節不混進來():
    # 假教材：第 1 關後面接著另一個章節（像第 8 關後面接挑戰關），那個章節也有「小挑戰」
    one = ("**要解決的問題：** 問題\n\n### 步驟\n\n1. 第一步\n\n<!-- 步驟名稱：第一步 -->\n\n"
           "**這段在做什麼：** 做事\n\n**做完應該看到什麼：** 看到\n\n### 程式在做什麼\n\n說明\n\n"
           "### 預期輸出\n\n```text\n輸出\n```\n\n### 做到這裡才算完成\n\n- [ ] 完成\n\n"
           "### 常見錯誤\n\n| 看到 | 原因 | 怎麼修 |\n|---|---|---|\n| 甲 | 乙 | 丙 |\n\n"
           "### 小挑戰\n\n本關的挑戰\n\n<details><summary>提示</summary>\n本關提示\n</details>\n")
    other = "\n---\n\n## 挑戰關\n\n### 小挑戰\n\n別的挑戰\n\n---\n"
    level = Course(ROOT, "## 第 1 關：假關卡\n\n" + one + other, (1,)).level(1)
    assert level.challenge == "本關的挑戰"
    assert level.hints == [{"title": "提示", "body": "本關提示"}]


def test_我跟丟了的三個選擇(course):
    # docs/UX設計.md 第 6 節：比對這一步、看本關常見錯誤、回到本關起點（第 1 關沒有上一關）
    assert course.lost_options(1) == ["比對這一步", "看本關常見錯誤", "刪除 my-agent 後重做步驟 4"]
    assert course.lost_options(2) == ["比對這一步", "看本關常見錯誤", "下載第 1 關完成版"]


def test_讀教材和完成版都指定_UTF_8(monkeypatch):
    # 不管電腦的語言設定是什麼，讀檔都要明確要求 UTF-8：把讀檔換成會記錄的替身，看每次要求的編碼
    asked = []
    real = Path.read_text

    def record(self, *args, **kwargs):
        asked.append((self.name, kwargs.get("encoding")))
        return real(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", record)
    load_course(ROOT).code("電商", 1, 5)
    assert asked == [("專案一逐關教材.md", "utf-8"), ("config.py", "utf-8")]
