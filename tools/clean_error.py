"""錯誤訊息寫進報表前先整理：拿掉電腦上的資料夾位置，遮住金鑰和密碼。

報表會貼到公開的 PR 上，所以 tools/report.py、tools/spec_mutation.py 和 tests/conftest.py 都用這一份規則。
只整理文字，不判斷測試有沒有通過。

遮不到的（硬要遮，報表就看不懂）：
- 前後沒有名稱、也沒有固定開頭的一串亂碼，或轉成 base64 的金鑰（看起來和提交編號一樣）
- 被換行切成兩段的金鑰，後半段會留下
- 中文名稱後面接的中文、純英文或太短的值，例如「金鑰是 某某」（和「金鑰是空的」分不出來）
- 沒有引號的中文密碼；沒有引號、又全是英文或全是數字的短密碼（和「password: missing」分不出來）
- password: 'a b c'：名稱沒有引號、用冒號接一句有空格的話（和「password: 'must be …'」分不出來）

還沒補規則、目前也遮不到的（值有固定開頭時，例如 Anthropic 金鑰，還是會遮）：
- 名稱是這些時：API key:（中間是空格）、KEY=、ENCRYPTION_KEY:、signing_key=、AccountKey=、auth=、jwt=、sid=、
  密鑰、令牌、口令
- 網址的 ?code=、Discord 通知網址、Telegram 機器人網址
- 只遮到一半：Cookie 第二個以後的值有引號時；單引號裡用兩個單引號代表一個引號的密碼
- 網址的密碼是數字開頭、後面接斜線時（和「主機:連接埠/」分不出來）
待辦：這個檔案搬進起手包給別的專案用之前，要先補 API key: 和 …_KEY 這兩類。
"""
import os
import re
from collections.abc import Mapping
from urllib.parse import quote, unquote

HIDDEN = "（已隱藏）"
LIMIT = 300

# 環境變數的名稱有這些字，就把它的值當成金鑰
# （PWD、OLDPWD 是資料夾位置，GIT_AUTHOR_NAME 是名字，SSH_AUTH_SOCK 是檔案位置，都不算）
SECRET_NAME = re.compile(r"KEY|TOKEN|SECRET|PASSWORD|PASSWD|PASSPHRASE|CREDENTIAL|(?:^|_)(?:PASS|AUTH)$|_PWD$",
                         re.IGNORECASE)
# 前面不是英文、數字才算開頭。不用 \b：中文字後面直接接金鑰（沒有空格）時，\b 會認不出來
# 「\\n」「\\t」「\\r」這兩個字（錯誤訊息常把換行印成這樣）後面也算開頭
_BEFORE = r"(?:(?<![A-Za-z0-9_])|(?<=\\[ntr]))"
# 常見服務的金鑰格式：Anthropic／OpenAI、GitHub、AWS、Google、Slack、JWT、Stripe、Hugging Face、npm、SendGrid、GitLab
# sk-ant-、github_pat_、glpat- 夠特別，前面黏著別的字也認；其他的要在開頭（不然 task-list-123 也會被遮）
SECRET_VALUE = re.compile(
    r"(?:sk-ant-|glpat-)[\w-]{6,}|github_pat_\w{16,}|"
    + _BEFORE + r"(?:sk-[\w-]{6,}|gh[a-z]_\w{16,}|A[KS]IA[0-9A-Z]{12,}|AIza[\w-]{20,}|ya29\.[\w-]{10,}"
    r"|xox[a-z]-[\w-]{8,}|xapp-[\w-]{8,}|[sr]k_(?:live|test)_\w{8,}|whsec_\w{8,}|hf_[A-Za-z0-9]{16,}"
    r"|npm_[A-Za-z0-9]{16,}|SG\.[\w-]{10,}\.[\w-]{10,}|eyJ[\w-]{8,4000}\.[\w-]+(?:\.[\w-]+)?)", re.ASCII)
PRIVATE_KEY = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)", re.DOTALL)
BEARER = re.compile(_BEFORE + r"(Bearer:?|Basic)\s+[\w.~+/=-]{8,}", re.IGNORECASE)

# ── 「名稱=值」「"名稱": "值"」：名稱留著，值遮住 ──
# 值的字；單引號後面還接英文或數字時，也算值的一部分
_VALUE = r"(?:[!-&(-~]|'(?=[A-Za-z0-9]))"
# 看起來像金鑰：同時有英文和數字。純英文多半是說明，純數字多半是數量
_MIXED = r"(?=[^\s,;&'\"]{0,60}\d)(?=[^\s,;&'\"]{0,60}[A-Za-z])"
# max_tokens=4096000000 是數量，不是金鑰
_COUNT = r"(?!s[\\\"']*\s*[=:]\s*\d[\d_]*(?![\w-]))"
_LOGIN_WORD = r"(?:password|passwd|passphrase|(?<![A-Za-z])pwd)"
_NAME = (r"(?:api[_-]?key|access[_-]?key|private[_-]?key|token" + _COUNT
         + r"|secret|password|passwd|passphrase|credential)")
_SHORT_NAME = r"(?<![A-Za-z])(?:pwd|pass|session|authorization)"      # 太常見的字：前面不可以是英文（bypass 不算）
_TAIL = r"[\w-]{0,40}[\"']?\s*"
_NOT_FOLDER = r"(?!/|[A-Za-z]:[\\/])"                                # pwd=/home/x 是資料夾，不是密碼

# 有引號的值：遮到同一種引號為止，中間可以有空格；引號前面可以有反斜線（錯誤訊息裡的 JSON）
QUOTED = re.compile(
    r"(?P<name>(?:" + _NAME + "|" + _SHORT_NAME + r")[\w-]{0,40})(?P<sep>\\*[\"']?\s*(?:=>|=|:|：)\s*b?)"
    r"(?P<q>\\*[\"'])(?P<value>[^\n]{1,500}?)(?<!\\)(?P=q)", re.IGNORECASE)
# 引號裡是這些字時是說明，不是金鑰
PLAIN = {"必填", "選填", "空的", "沒有", "none", "null", "true", "false", "required", "optional", "missing", "invalid"}
# ('x-api-key', '值')、(b'x-api-key', b'值')
PAIR = re.compile(r"((?:" + _NAME + "|" + _SHORT_NAME + r")[\w-]{0,40}[\"'],\s*b?[\"'])" + _MIXED + r"[^\s\"']{8,}",
                  re.IGNORECASE)
COOKIE = re.compile(r"(cookie[\"']?\s*[:=]\s*[\"']?)[\w.-]+=[^\s;\"']*(?:;\s?[\w.-]+=[^\s;\"']*)*", re.IGNORECASE)
ASSIGNED = [re.compile(pattern, re.IGNORECASE) for pattern in (
    "(" + _NAME + _TAIL + r"(?:=>|[=:])\s*[\"']?)" + _VALUE + "{8,}",
    # 不到 8 個字、常見的字、全形冒號：要同時有英文和數字才遮，說明文字才不會不見
    "(" + _LOGIN_WORD + _TAIL + r"[=:：]\s*[\"']?)" + _NOT_FOLDER + _MIXED + _VALUE + "{4,}",
    "(" + _NAME + _TAIL + r"=\s*[\"']?)" + _MIXED + _VALUE + "{6,}",
    "(" + _NAME + _TAIL + r"：\s*[\"']?)" + _MIXED + _VALUE + "{8,}",
    "(" + _SHORT_NAME + _TAIL + r"=\s*[\"']?)" + _NOT_FOLDER + _MIXED + _VALUE + "{4,}",
    "(" + _SHORT_NAME + _TAIL + r"[:：]\s*[\"']?(?:[A-Za-z]{1,20}\s+)?)" + _NOT_FOLDER + _MIXED + _VALUE + "{8,}",
    r"(api[_-]?key\s+)" + _MIXED + _VALUE + "{16,}",
    r"(密碼(?:是|為|[=:：])\s*[「\"']?)" + _MIXED + _VALUE + "{6,}",
    r"((?:金鑰|權杖)(?:是|為|[=:：])\s*[「\"']?)" + _MIXED + _VALUE + "{8,}",
)]

# ── 網址 ──
URL_LOGIN = [re.compile(pattern) for pattern in (
    # 密碼裡有 @ 或斜線、只有密碼。「主機:連接埠/」後面的 @ 是網址的一部分，不是帳密
    r"(://)(?![^\s/@:]*:\d{1,5}[/?#])[^\s/@:\"']{0,200}:[^\s\"']{1,200}@",
    r"(://)[^\s/@:]+:[^\s/@]+@",
    r"(://)[^\s/@:?#\"']{8,200}@",
)]
URL_PARAMETER = re.compile(r"([?&](?:[\w-]{0,40}[_-])?(?:key|sig|signature|auth)=)[^\s&#\"'<>]{6,}", re.IGNORECASE)
URL_HOOK = re.compile(r"(hooks\.slack\.com/services/)[\w/-]+")
ENV_LOGIN = re.compile(r"://([^\s/@:]*)(?::(\S*))?@")

# 絕對路徑：引號裡的可以有空格；沒有引號的到空格為止。只留最後的檔名
_START = r"(?:file:/{2,3})?(?:[A-Za-z]:[\\/]|\\\\[\w.$?-]+[\\/]|/(?=[^\s/'\"]+/))"
QUOTED_PATH = re.compile(r"(?P<q>['\"])" + _START + r"[^'\"\n]*(?P=q)")
_REST = r"[^\s'\"<>|，。；：、「」（）()\[\]]"
# 中間的資料夾名稱可以有空格（後面還有斜線才算）；「x.py 說明」這種檔名後面接文字的不算資料夾
_WORD = r"[^\s\\/'\"<>|:，。；：、]+"
# 往後看檔名最多 200 個字：不設上限的話，沒有空格的長訊息會每一層都掃到底，很久才結束
_INNER = r"(?:[\\/]+(?!" + _REST + r"{0,200}\.\w{1,6}[\s:])" + _WORD + "(?: " + _WORD + r")*(?=[\\/]))*"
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


def _hide_quoted(m: re.Match) -> str:
    """「password: '一句話'」留著：名稱沒有引號、用冒號、值有空格時，多半是說明。"""
    value, sep = m["value"], m["sep"]
    sentence = "=" not in sep and not re.search(r"[\"']", sep) and re.search(r"\s", value)
    if sentence or value.strip().lower() in PLAIN or re.fullmatch(r"\d{1,7}", value):
        return m[0]
    return m["name"] + sep + m["q"] + HIDDEN + m["q"]


def _secrets(env: Mapping[str, str]) -> list[str]:
    """環境變數裡的金鑰，以及它換個樣子出現時的寫法（一行一行、網址編碼過）。長的排前面，先遮。"""
    values = set()
    for name, value in env.items():
        if SECRET_NAME.search(name):
            values |= {value, *value.splitlines()}
        elif login := ENV_LOGIN.search(value):        # DATABASE_URL 這類網址：只有裡面的密碼是金鑰
            values |= {login[2] or login[1], unquote(login[2] or login[1])}
    # 6、7 個字的要同時有英文和數字才算：普通的短字也遮的話，報表會看不懂
    values = {v for v in values if len(v) >= 8 or re.fullmatch(r"(?=.*\d)(?=.*[A-Za-z]).{6,}", v)}
    return sorted(values | {quote(v, safe=safe) for v in values for safe in ("", "/")}, key=len, reverse=True)


def clean(text: str, env: Mapping[str, str] | None = None) -> str:
    """拿掉資料夾位置、遮住金鑰。env 平常不用給，測試時才換成假的環境變數。"""
    env = os.environ if env is None else env
    for value in _secrets(env):
        text = text.replace(value, HIDDEN)
    text = PRIVATE_KEY.sub(HIDDEN, text)
    text = SECRET_VALUE.sub(HIDDEN, text)
    text = BEARER.sub(lambda m: f"{m[1]} {HIDDEN}", text)
    for pattern in URL_LOGIN:
        text = pattern.sub(lambda m: m[1] + HIDDEN + "@", text)
    text = QUOTED.sub(_hide_quoted, text)
    for pattern in (COOKIE, PAIR, *ASSIGNED, URL_PARAMETER, URL_HOOK):
        text = pattern.sub(lambda m: m[1] + HIDDEN, text)
    text = QUOTED_PATH.sub(lambda m: m["q"] + _name(m[0][1:-1]) + m["q"], text)
    for folder in _folders(env):
        # 同一個資料夾可能寫成 C:\a、C:/a 或 C:\\a
        pattern = r"[\\/]+".join(re.escape(p) for p in re.split(r"[\\/]+", folder))
        # 開頭是斜線的資料夾只從第一個斜線找起，不然一長串斜線會每個都重掃一次，很長的訊息會卡住
        pattern = (r"(?<![\\/])" if folder[0] in "\\/" else "") + pattern
        pattern += r"(?![A-Za-z0-9_-])" + _INNER + r"(?:[\\/]" + _REST + "*)?"
        text = re.sub(pattern, lambda m: _name(m[0]), text, flags=re.IGNORECASE)
    return BARE_PATH.sub(lambda m: _name(m[0]), text)


def one_line(text: str, limit: int = LIMIT) -> str:
    """整理成一行，太長就截斷。先遮金鑰再截斷，才不會剩下半段金鑰認不出來。"""
    text = " ".join(clean(text).split())
    return text if len(text) <= limit else text[:limit] + "…"
