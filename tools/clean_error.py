"""錯誤訊息寫進報表前先整理：拿掉電腦上的資料夾位置，遮住金鑰和密碼。

報表會貼到公開的 PR 上，所以 tools/report.py、tools/spec_mutation.py 和 tests/conftest.py 都用這一份規則。
只整理文字，不判斷測試有沒有通過。
"""
import os
import re
from collections.abc import Mapping

HIDDEN = "（已隱藏）"
LIMIT = 300

# 環境變數的名稱有這些字，就把它的值當成金鑰
SECRET_NAME = re.compile(r"KEY|TOKEN|SECRET|PASSWORD|PASSWD|CREDENTIAL", re.IGNORECASE)
# 前面不是英文、數字才算開頭。不用 \b：中文字後面直接接金鑰（沒有空格）時，\b 會認不出來
_BEFORE = r"(?<![A-Za-z0-9_])"
# 常見服務的金鑰格式：Anthropic／OpenAI、GitHub、AWS、Google、Slack、JWT
SECRET_VALUE = re.compile(
    _BEFORE + r"(?:sk-[\w-]{6,}|gh[a-z]_\w{16,}|github_pat_\w{16,}|AKIA[0-9A-Z]{12,}|AIza[\w-]{20,}"
    r"|xox[a-z]-[\w-]{8,}|eyJ[\w-]{8,}\.[\w-]+(?:\.[\w-]+)?)", re.ASCII)
PRIVATE_KEY = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)", re.DOTALL)
BEARER = re.compile(_BEFORE + r"(Bearer|Basic)\s+[\w.~+/=-]{8,}", re.IGNORECASE)
# 「名稱=值」「"名稱": "值"」：名稱留著，值遮住
ASSIGNED = re.compile(
    r"((?:api[_-]?key|token|secret|password|passwd|credential)[\w-]{0,40}[\"']?\s*[=:]\s*[\"']?)"
    r"[!-&(-~]{8,}", re.IGNORECASE)
URL_LOGIN = re.compile(r"(://)[^\s/@:]+:[^\s/@]+@")

# 絕對路徑：引號裡的可以有空格；沒有引號的到空格為止。只留最後的檔名
_START = r"(?:file:/{2,3})?(?:[A-Za-z]:[\\/]|\\\\[\w.$?-]+[\\/]|/(?=[^\s/'\"]+/))"
QUOTED_PATH = re.compile(r"(?P<q>['\"])" + _START + r"[^'\"\n]*(?P=q)")
_REST = r"[^\s'\"<>|，。；：、「」（）()\[\]]"
# 中間的資料夾名稱可以有空格（後面還有斜線才算）；「x.py 說明」這種檔名後面接文字的不算資料夾
_WORD = r"[^\s\\/'\"<>|:，。；：、]+"
_INNER = r"(?:[\\/]+(?!" + _REST + r"*\.\w{1,6}[\s:])" + _WORD + "(?: " + _WORD + r")*(?=[\\/]))*"
BARE_PATH = re.compile(r"(?<![A-Za-z0-9_:/.\\…-])" + _START + _REST + "+")


def _name(path: str) -> str:
    """只留最後一段。最後一段就是個人資料夾時（C:/Users/某某、/home/某某），那是使用者名稱，也拿掉。"""
    parts = [p for p in re.split(r"[\\/]+", path) if p]
    if len(parts) < 2 or parts[-2].lower() in ("users", "home"):
        return "…"
    return "…/" + parts[-1]


def _folders(env: Mapping[str, str]) -> list[str]:
    """這台電腦的個人和暫存資料夾：名稱有空格、又沒有引號時，靠這份清單才拿得乾淨。"""
    names = ("USERPROFILE", "HOME", "LOCALAPPDATA", "APPDATA", "TEMP", "TMP", "TMPDIR", "GITHUB_WORKSPACE")
    found = {env[n].rstrip("\\/") for n in names if len(env.get(n, "").rstrip("\\/")) > 3}
    return sorted({*found, os.getcwd()}, key=len, reverse=True)


def clean(text: str, env: Mapping[str, str] | None = None) -> str:
    """拿掉資料夾位置、遮住金鑰。env 平常不用給，測試時才換成假的環境變數。"""
    env = os.environ if env is None else env
    secrets = {v for k, v in env.items() if SECRET_NAME.search(k) and len(v) >= 8}
    for value in sorted(secrets, key=len, reverse=True):
        text = text.replace(value, HIDDEN)
    text = PRIVATE_KEY.sub(HIDDEN, text)
    text = SECRET_VALUE.sub(HIDDEN, text)
    text = BEARER.sub(lambda m: f"{m[1]} {HIDDEN}", text)
    text = ASSIGNED.sub(lambda m: m[1] + HIDDEN, text)
    text = URL_LOGIN.sub(lambda m: m[1] + HIDDEN + "@", text)
    text = QUOTED_PATH.sub(lambda m: m["q"] + _name(m[0][1:-1]) + m["q"], text)
    for folder in _folders(env):
        # 同一個資料夾可能寫成 C:\a、C:/a 或 C:\\a
        pattern = r"[\\/]+".join(re.escape(p) for p in re.split(r"[\\/]+", folder))
        pattern += r"(?![A-Za-z0-9_-])" + _INNER + r"(?:[\\/]" + _REST + "*)?"
        text = re.sub(pattern, lambda m: _name(m[0]), text, flags=re.IGNORECASE)
    return BARE_PATH.sub(lambda m: _name(m[0]), text)


def one_line(text: str, limit: int = LIMIT) -> str:
    """整理成一行，太長就截斷。先遮金鑰再截斷，才不會剩下半段金鑰認不出來。"""
    text = " ".join(clean(text).split())
    return text if len(text) <= limit else text[:limit] + "…"
