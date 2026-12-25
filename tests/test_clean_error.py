"""測試 tools/clean_error.py：報表會貼到公開的 PR，錯誤訊息裡的金鑰和資料夾位置要先拿掉。

這裡的金鑰全部是假的，而且拆開來寫，金鑰掃描才不會誤認成真的金鑰。
"""
import pytest

from tools.clean_error import HIDDEN, LIMIT, clean, one_line

NO_ENV: dict[str, str] = {}
FAKE_BODY = "FAKE0fake1FAKE2fake3FAKE4fake5FAKE6fake7"


@pytest.mark.parametrize("before, secret", [
    ("", "sk-" + "ant-" + "api03-" + FAKE_BODY),
    ("", "gh" + "p_" + FAKE_BODY),
    ("", "github" + "_pat_" + FAKE_BODY),
    ("", "AK" + "IA" + "FAKEFAKEFAKEFAKE"),
    ("", "AI" + "za" + FAKE_BODY),
    ("", "xo" + "xb-" + FAKE_BODY),
    ("", "ey" + "J" + FAKE_BODY + "." + FAKE_BODY + "." + FAKE_BODY),
    ("Authorization: Bearer ", FAKE_BODY),
    ("api_key=", FAKE_BODY),
    ('"password": "', FAKE_BODY),
], ids=["Anthropic", "GitHub", "GitHub 新式", "AWS", "Google", "Slack", "JWT", "Bearer", "等號", "JSON"])
def test_金鑰會被遮住(before, secret):
    result = clean(f"連線失敗 {before}{secret} 請重試", NO_ENV)
    assert secret not in result
    assert "連線失敗" in result and HIDDEN in result and "請重試" in result


def test_私鑰整段都遮住():
    dashes = "-" * 5
    text = f"讀到 {dashes}BEGIN PRIVATE KEY{dashes}\n{FAKE_BODY}\n{dashes}END PRIVATE KEY{dashes} 就停了"
    assert clean(text, NO_ENV) == f"讀到 {HIDDEN} 就停了"


def test_網址裡的帳號密碼會被遮住():
    assert clean(f"打不開 https://user:{FAKE_BODY}@example.com/a", NO_ENV) == f"打不開 https://{HIDDEN}@example.com/a"


def test_環境變數裡的金鑰看不出格式也會被遮住():
    result = clean("伺服器說 plain-looking-value 不對", {"MY_API_KEY": "plain-looking-value"})
    assert result == f"伺服器說 {HIDDEN} 不對"


def test_中文字後面沒有空格也認得出金鑰和資料夾():
    secret = "sk-" + "ant-" + FAKE_BODY
    assert clean(f"金鑰{secret}不對", NO_ENV) == f"金鑰{HIDDEN}不對"
    assert clean("讀不到C:\\Users\\王 小明\\main.py", {"HOME": "C:\\Users\\王 小明"}) == "讀不到…/main.py"
    assert clean("讀不到/home/bob/x/main.py", {"HOME": "/home/amy"}) == "讀不到…/main.py"


def test_太長時先遮金鑰再截斷():
    secret = "sk-" + "ant-" + FAKE_BODY
    result = one_line("字" * (LIMIT - 7) + secret)  # 先截斷的話只剩「sk-ant-」，格式不完整就認不出來
    assert "sk-" not in result


@pytest.mark.parametrize("home, path", [
    ("C:\\Users\\amy", "C:\\Users\\amy\\proj\\main.py"),
    ("C:\\Users\\amy", "C:/Users/amy/proj/main.py"),
    ("C:\\Users\\amy", "C:\\\\Users\\\\amy\\\\proj\\\\main.py"),
    ("C:\\Users\\amy", "file:///C:/Users/amy/proj/main.py"),
    ("C:\\Users\\王 小明", "C:\\Users\\王 小明\\我的 專案\\main.py"),
    ("/Users/amy", "/Users/amy/proj/main.py"),
    ("/Users/王 小明", "/Users/王 小明/我的 專案/main.py"),
    ("/home/amy", "/home/amy/proj/main.py"),
    ("/home/王 小明", "/home/王 小明/我的 專案/main.py"),
], ids=["Windows", "Windows 正斜線", "Windows 兩條斜線", "file 網址", "Windows 空格和中文",
        "Mac", "Mac 空格和中文", "Linux", "Linux 空格和中文"])
@pytest.mark.parametrize("quote", ["", "'"], ids=["沒有引號", "有引號"])
def test_使用者資料夾會被拿掉_留下檔名(home, path, quote):
    result = clean(f"找不到 {quote}{path}{quote} 這個檔案", {"HOME": home})
    assert result == f"找不到 {quote}…/main.py{quote} 這個檔案"


@pytest.mark.parametrize("path", ["C:\\Users\\bob\\x\\main.py", "/Users/bob/x/main.py", "/home/bob/x/main.py"],
                         ids=["Windows", "Mac", "Linux"])
def test_別台電腦的使用者資料夾也會被拿掉(path):
    assert clean(f"{path}:12: ValueError", {"HOME": "/home/amy"}) == "…/main.py:12: ValueError"


def test_別台電腦有空格的資料夾_有引號時也會被拿掉():
    assert clean("找不到 'C:\\Users\\王 小明\\我的 專案\\main.py'", {"HOME": "/home/amy"}) == "找不到 '…/main.py'"


@pytest.mark.parametrize("path", ["C:\\Users\\amy", "/Users/amy", "/home/amy"], ids=["Windows", "Mac", "Linux"])
def test_只寫到使用者資料夾時不會留下使用者名稱(path):
    assert clean(f"不能寫入 {path} 請檢查", {"HOME": path}) == "不能寫入 … 請檢查"


@pytest.mark.parametrize("text", [
    "AssertionError: assert '14px' == '16px'",
    "assert '3/4' == '2/4'",
    "ValueError: invalid literal for int() with base 10: '✗餐飲'",
    "Page.goto: net::ERR_CONNECTION_REFUSED at http://127.0.0.1:5123/level.html?n=4&step=2",
    "Locator.click: Timeout 5000ms exceeded.",
    "沒有載入：js/ui/codebox.js（net::ERR_CONNECTION_REFUSED）",
    "KeyError: 'token'",
    "Token：每次 / 全部，日期 12/25/2026",
])
def test_一般的錯誤訊息一個字都不會少(text):
    assert clean(text, NO_ENV) == text
