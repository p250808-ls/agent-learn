"""從逐關教材和完成版讀出每一關的內容（規則程式，不碰畫面）。

教材是 docs/專案一逐關教材.md，程式碼是 software/、shop/ 底下的完成版；這裡只負責讀，不另外複製一份。
"""
import re
from dataclasses import dataclass, field
from pathlib import Path

TEXTBOOK = "docs/專案一逐關教材.md"
# 讀檔一律用 UTF-8。寫成 "UTF-8"（大寫）意思完全一樣、任何測試都分不出來，所以這一行不做變異測試（使用者同意）
ENCODING = "utf-8"  # pragma: no mutate
THEMES = {"電商": "shop", "軟體公司": "software"}
BUILT = (1, 2, 3, 4, 5, 6, 7)  # 已經做成網頁的關卡
PACK = ("agent-lab/.env.example", "agent-lab/mock_server.py", "agent-lab/requirements.txt")

LEVEL_HEADING = re.compile(r"^## 第 (\d+) 關：(.+)$", re.M)
SECTION = re.compile(r"^### (.+)$", re.M)
ITEM = re.compile(r"^(\d+)\. (.+)$", re.M)
FENCE = re.compile(r"^ *```(\w+)\n(.*?)^ *```$", re.M | re.S)
NAME = re.compile(r"<!-- 步驟名稱：(.+?) -->")
WHAT = re.compile(r"\*\*這段在做什麼：\*\*\s*(.+)")
SEE = re.compile(r"\*\*做完應該看到什麼：\*\*\s*(.+)")
FILE = re.compile(r"`([\w.]+\.py)`")
LABEL = re.compile(r"^ *\*\*(\S+)\*\*\n\n\Z", re.M)   # 程式碼框的上一段是主題名稱
DETAILS = re.compile(r"<details><summary>(.+?)</summary>\n(.*?)</details>", re.S)
# 預期輸出的框；分主題寫時，框的上一段是「**電商**」或「**軟體公司**」
OUTPUT = re.compile(r"(?:^\*\*(\S+)\*\*\n\n)?^```text\n(.*?)\n```$", re.M | re.S)
MARKS = re.compile(r"`|\*\*")


def plain(text: str) -> str:
    """去掉 Markdown 記號（`程式碼`、**粗體**），只留下讀者看到的字。"""
    return MARKS.sub("", text)


def _dedent(block: str) -> str:
    lines = block.removesuffix("\n").split("\n")   # 只去掉結尾那一個換行
    indent = min(len(line) - len(line.lstrip(" ")) for line in lines if line.strip())
    return "\n".join(line[indent:] for line in lines)


@dataclass
class Step:
    number: int
    intro: str
    name: str
    what: str
    see: str
    file: str | None = None
    change: str | None = None
    command: str | None = None
    edits: list[dict] = field(default_factory=list)   # 只改這幾行：每一處的 old（要找的）和 new（主題 → 換上去的）

    def plain(self, part: str) -> str:
        return plain(getattr(self, part))

    def command_lines(self) -> list[str]:
        return (self.command or "").split("\n")

    def to_dict(self) -> dict:
        data = {"number": self.number, "intro": self.intro, "name": self.name, "what": self.what, "see": self.see,
                "file": self.file, "change": self.change, "command": self.command}
        if self.edits:   # 只有「只改這幾行」的步驟才有
            data["edits"] = self.edits
        return data


def _code(fence: re.Match) -> str:
    """程式碼框的內容，只去掉清單的縮排，保留程式碼自己的縮排。"""
    indent = len(fence.group()) - len(fence.group().lstrip(" "))
    return "\n".join(line[indent:] for line in fence.group(2).removesuffix("\n").split("\n"))


def _label(before: str) -> str | None:
    """程式碼框上一段的主題名稱；沒寫就是兩個主題共用。"""
    found = LABEL.search(before)
    return found and found.group(1)


def _edits(body: str) -> list[dict]:
    """「只改這幾行」的每一處：「找到這……」下面是要找的，後面到下一處之前是換上去的。"""
    found, end = [], 0
    for fence in FENCE.finditer(body):
        before, end = body[end:fence.start()], fence.end()
        if "找到這" in before:
            found.append((_code(fence), {}))
        else:
            found[-1][1][_label(before)] = _code(fence)
    return [{"old": old, "new": {theme: codes.get(theme) or codes[None] for theme in THEMES}} for old, codes in found]


def _step(number: int, body: str) -> Step:
    intro = body.partition("\n")[0]
    fence = FENCE.search(body)
    step = Step(number, intro, NAME.search(body).group(1), WHAT.search(body).group(1), SEE.search(body).group(1))
    if fence and fence.group(1) == "python":
        step.file = "my-agent/" + FILE.findall(intro)[-1]
        step.change = "整份換掉" if "全部換成" in intro else "新檔案"
        if "找到這" in body[:fence.start()]:
            step.change = "只改這幾行"
            step.edits = _edits(body)
    elif fence:
        step.command = _dedent(fence.group(2))
    return step


@dataclass
class Level:
    number: int
    title: str
    problem: str = ""
    steps: list[Step] = field(default_factory=list)
    explain: str = ""
    output: dict[str, str] = field(default_factory=dict)   # 主題 → 預期輸出
    output_before: str = ""
    output_after: str = ""
    checks: list[str] = field(default_factory=list)
    checks_note: str = ""
    break_it: str = ""   # 動手弄壞它：只有部分關卡才有
    errors: list[dict] = field(default_factory=list)
    errors_note: str = ""
    challenge: str = ""
    hints: list[dict] = field(default_factory=list)

    def step(self, number: int) -> Step:
        return self.steps[number - 1]

    def to_dict(self) -> dict:
        data = {"number": self.number, "title": self.title, "problem": self.problem,
                "steps": [s.to_dict() for s in self.steps], "explain": self.explain, "output": self.output,
                "output_before": self.output_before, "output_after": self.output_after,
                "checks": self.checks, "checks_note": self.checks_note,
                "errors": self.errors, "errors_note": self.errors_note,
                "challenge": self.challenge, "hints": self.hints}
        if self.break_it:   # 教材沒寫「動手弄壞它」的關卡，不放這一項
            data["break_it"] = self.break_it
        return data


def _items(text: str) -> list[tuple[int, str]]:
    """切出每一步（編號、內容）。程式碼框裡的「1. 2.」（例如提示詞的規則）不算新的一步。"""
    # 先把程式碼框換成一樣長的空白再找編號，位置不變，內容從原文切
    masked = FENCE.sub(lambda m: " " * len(m.group()), text)
    starts = list(ITEM.finditer(masked))
    cuts = [m.start() for m in starts] + [len(text)]
    return [(int(m.group(1)), text[m.start(2):cuts[i + 1]]) for i, m in enumerate(starts)]


def _sections(text: str) -> dict[str, str]:
    parts = SECTION.split(text)
    return {parts[i]: parts[i + 1].strip() for i in range(1, len(parts), 2)}


def _below(text: str, mark: str) -> str:
    """清單或表格下方的說明：拿掉開頭是 mark 的那些行，剩下的就是說明。"""
    return "\n".join(line for line in text.split("\n") if not line.startswith(mark)).strip()


def _output(text: str) -> tuple[str, dict[str, str], str]:
    """預期輸出：框前面的說明、每個主題的輸出、框後面的說明。教材只寫一份時，兩個主題共用。"""
    found = list(OUTPUT.finditer(text))
    codes = {m.group(1): m.group(2) for m in found}
    output = {theme: codes.get(theme) or codes[None] for theme in THEMES}
    return text[:found[0].start()].strip(), output, text[found[-1].end():].strip()


def _level(number: int, title: str, text: str) -> Level:
    level = Level(number, title, problem=text.partition("### ")[0].strip().removeprefix("**要解決的問題：** "))
    sec = _sections(text.partition("\n---")[0])   # 這一關到第一條分隔線為止，後面的章節不算
    level.steps = [_step(number, body) for number, body in _items(sec["步驟"])]
    level.explain = sec["程式在做什麼"]
    level.output_before, level.output, level.output_after = _output(sec["預期輸出"])
    level.checks = re.findall(r"^- \[ \] (.+)$", sec["做到這裡才算完成"], re.M)
    level.checks_note = _below(sec["做到這裡才算完成"], "- [ ] ")
    level.break_it = sec.get("動手弄壞它", "")
    table = [line for line in sec["常見錯誤"].split("\n") if line.startswith("|")]
    rows = [line.removeprefix("| ").removesuffix(" |").split(" | ") for line in table[2:]]
    level.errors = [{"see": r[0], "cause": r[1], "fix": r[2]} for r in rows]
    level.errors_note = _below(sec["常見錯誤"], "|")
    level.challenge = sec["小挑戰"].partition("<details>")[0].strip()
    level.hints = [{"title": t, "body": b.strip()} for t, b in DETAILS.findall(sec["小挑戰"])]
    return level


class Course:
    """整份教材：關卡標題（全部）＋已做成網頁的關卡內容。"""

    def __init__(self, root: Path, text: str, built: tuple[int, ...]):
        self.root = Path(root)
        parts = LEVEL_HEADING.split(text)
        self.titles = {int(parts[i]): parts[i + 1] for i in range(1, len(parts), 3)}
        bodies = {int(parts[i]): parts[i + 2] for i in range(1, len(parts), 3)}
        self.levels = {n: _level(n, self.titles[n], bodies[n]) for n in built}

    def level(self, number: int) -> Level:
        return self.levels[number]

    def code_path(self, theme: str, level: int, step: int) -> Path:
        """這一步程式碼框讀的是哪個完成版檔案：主題資料夾/level關卡/檔名。"""
        name = self.level(level).step(step).file.removeprefix("my-agent/")
        return self.root / THEMES[theme] / f"level{level}" / name

    def code(self, theme: str, level: int, step: int) -> str:
        """這一步程式碼框顯示的內容：直接讀該主題該關的完成版檔案。"""
        return self.code_path(theme, level, step).read_text(encoding=ENCODING)

    def lost_options(self, level: int) -> list[str]:
        """「我跟丟了」的三個選擇（第三個是要做的事）。第 1 關沒有上一關，改成重做建立資料夾那一步。"""
        third = "刪除 my-agent 後重做步驟 4" if level == 1 else f"下載第 {level - 1} 關完成版"
        return ["比對這一步", "看本關常見錯誤", third]


def load_course(root: Path, built: tuple[int, ...] = BUILT) -> Course:
    root = Path(root)
    return Course(root, (root / TEXTBOOK).read_text(encoding=ENCODING), built)


def restart_files(root: Path, theme: str, level: int) -> list[tuple[str, Path]]:
    """「從本關起點重來」要下載的檔案：該主題上一關的完成版（只有 .py）。"""
    folder = Path(root) / THEMES[theme] / f"level{level - 1}"
    # 逐一比對副檔名（區分大小寫），Windows 和 Linux 結果一樣
    return [(p.name, p) for p in sorted(folder.iterdir()) if p.suffix == ".py"]


def pack_files(root: Path) -> list[tuple[str, Path]]:
    """練習包：只有離線練習要用的檔案，不含完成版。"""
    return [(name, Path(root) / name.removeprefix("agent-lab/")) for name in PACK]
