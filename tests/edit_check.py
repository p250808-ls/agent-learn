"""「只改這幾行」的比對：把每一處真的換上去，整份內容要和完成版相同（由 AI 維護）。

規格步驟（test_規格_教材內容.py）和證明它會變紅的單元測試（test_content.py）用同一份，證明的就是真正在用的檢查。
"""


def assert_found_once(text: str, old: str) -> int:
    """要找的內容在檔案裡剛好出現一次，回傳從第幾行開始；找不到或有好幾處，讀者都會改錯。

    兩種數法都要剛好 1 次：比對文字片段（剛好是另一行的結尾也算），和比對完整的行。
    """
    pieces = text.count(old + "\n")
    assert pieces == 1, f"要找的內容（文字片段）出現 {pieces} 次，應該剛好 1 次：\n{old}"
    lines, wanted = text.split("\n"), old.split("\n")
    places = [i for i in range(len(lines)) if lines[i:i + len(wanted)] == wanted]
    assert len(places) == 1, f"要找的內容（完整的行）出現 {len(places)} 次，應該剛好 1 次：\n{old}"
    return places[0]


def _is_note(line: str) -> bool:
    """這一行是不是整行的說明文字，例如三個引號包起來的「第 5 關：串流輸出。」。"""
    return len(line) >= 6 and line.startswith('"""') and line.endswith('"""')


def assert_same_after_edits(before: str, after: str, edits: list[dict], theme: str) -> None:
    """改之前的整份檔案，每一處都換成這個主題的內容後，要和完成版相同；只有第一行的說明可以不同。"""
    assert edits, "沒有任何一處要改，等於什麼都沒比對"
    changed, finished = before.split("\n"), after.split("\n")
    for edit in edits:
        start = assert_found_once("\n".join(changed), edit["old"])
        changed[start:start + len(edit["old"].split("\n"))] = edit["new"][theme].split("\n")
    if _is_note(changed[0]) and _is_note(finished[0]):
        changed, finished = changed[1:], finished[1:]
    different = [f"{mine!r} ≠ {done!r}" for mine, done in zip(changed, finished, strict=False) if mine != done]
    assert changed == finished, f"改完和完成版不同（{len(changed)} 行、{len(finished)} 行）：{different[:3]}"
