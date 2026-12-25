"""把 specs/畫面.feature 接到真正的瀏覽器上（步驟定義，由 AI 維護）。

用 Playwright 打開本機建置好的網站，照規格操作、比對畫面。
步驟只負責把規格裡引號「」的字拿去比對；預期結果寫在規格裡，不寫死在這裡。
畫面上的元素用 data-testid 找，按鈕用畫面上的文字找。
"""
import importlib.util
import json
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

scenarios("../specs/畫面.feature")

SCREENS = {"電腦": (1280, 800), "窄螢幕": (700, 900), "手機": (375, 812)}
PAGES = {"首頁": "/", "第 1 關": "/level.html?n=1", "第 2 關": "/level.html?n=2", "第 3 關": "/level.html?n=3",
         "第 4 關": "/level.html?n=4", "第 5 關": "/level.html?n=5",
         "第 6 關": "/level.html?n=6"}
# axe 的嚴重程度：嚴重 = critical、重大 = serious
IMPACTS = {"嚴重": "critical", "重大": "serious"}

# 讓瀏覽器「無法儲存」：一碰 localStorage 就出錯（像關掉儲存功能的瀏覽器）
NO_STORAGE = """
Object.defineProperty(window, 'localStorage', {
  configurable: true,
  get() { throw new DOMException('儲存功能被關掉了', 'SecurityError'); },
});
"""
# 假的剪貼簿：允許時記下內容，不允許時一律失敗；不碰真的系統剪貼簿
CLIPBOARD = """
Object.defineProperty(navigator, 'clipboard', {
  configurable: true,
  value: { writeText: (text) => %s },
});
"""
ALLOW_COPY = CLIPBOARD % "(window.__copied = text, Promise.resolve())"
DENY_COPY = CLIPBOARD % "Promise.reject(new DOMException('不允許複製', 'NotAllowedError'))"


def _axe_script() -> str:
    """axe-core 的程式（套件附的 axe.min.js），用 UTF-8 讀，Windows 上才不會出錯。"""
    folder = importlib.util.find_spec("axe_playwright_python").submodule_search_locations[0]
    return (Path(folder) / "axe.min.js").read_text(encoding="utf-8")


@pytest.fixture
def ui(page, site_url):
    page.set_viewport_size({"width": 1280, "height": 800})
    page.set_default_timeout(5000)  # 本機靜態網站，5 秒還等不到就是真的沒有
    return {"page": page, "url": site_url}


def _go(ui, path):
    ui["page"].goto(ui["url"] + path)
    ui["page"].wait_for_selector("[data-ready]")


def _main_text(ui):
    return ui["page"].locator("main").inner_text()


def _click(ui, label):
    ui["page"].get_by_role("button", name=label, exact=True).or_(
        ui["page"].get_by_role("link", name=label, exact=True)).first.click()


# ── 假設 ──

@given("這台裝置沒有任何進度")
def _fresh(ui):
    pass  # 每個場景都開全新的瀏覽器環境，本來就沒有進度


@given(parsers.re(r"螢幕是「(?P<screen>.+)」"))
def _screen(ui, screen):
    width, height = SCREENS[screen]
    ui["page"].set_viewport_size({"width": width, "height": height})


@given(parsers.re(r"主題是「(?P<theme>.+)」"))
def _given_theme(ui, theme):
    _go(ui, "/")
    ui["page"].locator(f'[data-theme-option="{theme}"]').click()


@given(parsers.re(r"上次停在第「(?P<n>\d+)」關的步驟「(?P<m>\d+)」"))
def _given_last(ui, n, m):
    _go(ui, f"/level.html?n={n}&step={m}")


@given(parsers.re(r"第「(?P<n>\d+)」關已完成"))
def _given_done(ui, n):
    _go(ui, f"/level.html?n={n}")
    count = ui["page"].locator("[data-step-item]").count()
    for m in range(1, count + 1):
        _go(ui, f"/level.html?n={n}&step={m}")
        _click(ui, "完成，下一步")


@given(parsers.re(r"第「(?P<n>\d+)」關的步驟「(?P<m>\d+)」已打勾"))
def _given_checked(ui, n, m):
    _go(ui, f"/level.html?n={n}&step={m}")
    _click(ui, "完成，下一步")


@given("瀏覽器允許複製")
def _allow_copy(ui):
    ui["page"].add_init_script(ALLOW_COPY)
    ui["page"].clock.install()


@given("瀏覽器不允許複製")
def _deny_copy(ui):
    ui["page"].add_init_script(DENY_COPY)


@given("瀏覽器無法儲存資料")
def _no_storage(ui):
    ui["page"].add_init_script(NO_STORAGE)


# ── 當 ──

@when("打開首頁")
def _open_home(ui):
    _go(ui, "/")


@when(parsers.re(r"打開「(?P<name>.+)」"))
def _open_named(ui, name):
    _go(ui, PAGES[name])


@when(parsers.re(r"打開第「(?P<n>\d+)」關$"))
def _open_level(ui, n):
    _go(ui, f"/level.html?n={n}")


@when(parsers.re(r"打開第「(?P<n>\d+)」關的步驟「(?P<m>\d+)」"))
def _open_step(ui, n, m):
    _go(ui, f"/level.html?n={n}&step={m}")
    ui["opened_step"] = m  # 「剛才操作的那一步」：在打開時記下來，不事後看畫面停在哪一步


@when(parsers.re(r"打開第「(?P<n>\d+)」關的(?P<part>程式在做什麼|完成檢查|常見錯誤|小挑戰)$"))
def _open_part(ui, n, part):
    _go(ui, f"/level.html?n={n}")
    _click(ui, part)


@when(parsers.re(r"打開第「(?P<n>\d+)」關的「我跟丟了」"))
def _open_lost(ui, n):
    _go(ui, f"/level.html?n={n}")
    ui["page"].locator('[data-testid="lost"] summary').click()


@when(parsers.re(r"打開第「(?P<n>\d+)」關步驟「(?P<m>\d+)」的「比對這一步」"))
def _open_compare(ui, n, m):
    _go(ui, f"/level.html?n={n}&step={m}")
    ui["page"].locator('[data-testid="lost"] summary').click()
    _click(ui, "比對這一步")


@when(parsers.re(r"選主題「(?P<theme>.+)」"))
def _choose_theme(ui, theme):
    ui["page"].locator(f'[data-theme-option="{theme}"]').click()


@when(parsers.re(r"切換主題成「(?P<theme>.+)」"))
def _switch_theme(ui, theme):
    ui["page"].get_by_test_id("theme-select").select_option(label=theme)


@when(parsers.re(r"(?:按|選)「(?P<label>.+)」$"))
def _press(ui, label):
    _click(ui, label)


@when(parsers.re(r"點左欄的「(?P<name>.+)」"))
def _click_nav(ui, name):
    ui["page"].get_by_test_id("step-nav").get_by_role("button", name=name).click()


@when(parsers.re(r"點關卡地圖的第「(?P<n>\d+)」關"))
def _click_map(ui, n):
    ui["page"].locator(f'[data-testid="level-map"] [data-level="{n}"]').click()
    ui["page"].wait_for_selector("[data-ready]")


@when(parsers.re(r"勾選全部「(?P<count>\d+)」項"))
def _check_all(ui, count):
    boxes = ui["page"].get_by_test_id("checks").get_by_role("checkbox")
    assert boxes.count() == int(count)
    for i in range(boxes.count()):
        boxes.nth(i).check()


@when(parsers.re(r"勾選「(?P<count>\d+)」項"))
def _check_some(ui, count):
    boxes = ui["page"].get_by_test_id("checks").get_by_role("checkbox")
    for i in range(int(count)):
        boxes.nth(i).check()


@when(parsers.re(r"貼上完成版，但把第「(?P<line>\d+)」行改成「(?P<text>.+)」$"))
def _paste_changed(ui, line, text):
    lines = ui["page"].get_by_test_id("code-text").text_content().split("\n")
    lines[int(line) - 1] = text
    ui["page"].get_by_test_id("compare-input").fill("\n".join(lines))
    _click(ui, "比對")


@when("貼上完成版")
def _paste_same(ui):
    ui["page"].get_by_test_id("compare-input").fill(ui["page"].get_by_test_id("code-text").text_content())
    _click(ui, "比對")


@when("重新整理頁面")
def _reload(ui):
    ui["page"].reload()
    ui["page"].wait_for_selector("[data-ready]")


@when(parsers.re(r"只用 Tab 和 Enter 按「(?P<label>.+)」"))
def _keyboard(ui, label):
    page = ui["page"]
    for _ in range(60):
        page.keyboard.press("Tab")
        if page.evaluate("document.activeElement.textContent.trim()") == label:
            break
    assert page.evaluate("document.activeElement.textContent.trim()") == label, f"用 Tab 找不到「{label}」"
    page.keyboard.press("Enter")


# ── 那麼 ──

@then(parsers.re(r"主要按鈕是「(?P<label>.+)」"))
def _primary(ui, label):
    assert ui["page"].get_by_test_id("primary").inner_text().strip() == label


@then(parsers.re(r"按鈕旁邊寫「(?P<note>.+)」"))
def _primary_note(ui, note):
    assert ui["page"].get_by_test_id("primary-note").inner_text().strip() == note


@then(parsers.re(r"畫面顯示「(?P<text>.+)」"))
def _shows(ui, text):
    assert text in _main_text(ui), f"畫面上沒有「{text}」"


@then(parsers.re(r"目前步驟是「(?P<title>.+)」"))
def _current_step(ui, title):
    assert ui["page"].get_by_test_id("step-title").inner_text().strip() == title


@then(parsers.re(r"示範對話的第一句是「(?P<text>.+)」"))
def _demo_first(ui, text):
    assert ui["page"].get_by_test_id("demo-text").first.inner_text().strip() == text


@then(parsers.re(r"關卡地圖第「(?P<n>\d+)」關的名稱是「(?P<name>.+)」"))
def _map_name(ui, n, name):
    item = ui["page"].locator(f'[data-testid="level-map"] [data-level="{n}"] [data-name]')
    assert item.inner_text().strip() == name


@then(parsers.re(r"關卡地圖有「(?P<count>\d+)」個關卡"))
def _map_count(ui, count):
    assert ui["page"].locator('[data-testid="level-map"] [data-level]').count() == int(count)


@then("每個關卡都可以點進去")
def _map_links(ui):
    items = ui["page"].locator('[data-testid="level-map"] [data-level]')
    for i in range(items.count()):
        href = items.nth(i).get_attribute("href")
        assert href and "level.html?n=" in href
        assert items.nth(i).get_attribute("aria-disabled") is None


@then(parsers.re(r"第「(?P<n>\d+)」關標示「(?P<status>.+)」"))
def _map_status(ui, n, status):
    item = ui["page"].locator(f'[data-testid="level-map"] [data-level="{n}"] [data-status]')
    # 找不到標示也算比對沒過（不是報錯）
    assert item.count() == 1, f"第 {n} 關沒有標示，應該標示「{status}」"
    assert item.inner_text().strip() == status


@then(parsers.re(r"左欄列出「(?P<count>\d+)」個步驟"))
def _nav_count(ui, count):
    nav = ui["page"].get_by_test_id("step-nav")
    panel = ui["page"].get_by_test_id("step-panel")
    assert nav.locator("[data-step-item]").count() == int(count)
    assert nav.bounding_box()["x"] < panel.bounding_box()["x"], "步驟清單不在左邊"


@then(parsers.re(r"右邊只顯示「(?P<title>.+)」"))
def _only_one(ui, title):
    assert ui["page"].locator('[data-testid="step-panel"]:visible').count() == 1
    assert ui["page"].get_by_test_id("step-title").inner_text().strip() == title


@then(parsers.re(r"右邊顯示「(?P<title>.+)」"))
def _right_shows(ui, title):
    assert ui["page"].get_by_test_id("step-title").inner_text().strip() == title


@then("步驟清單在內容上方")
def _nav_on_top(ui):
    nav = ui["page"].get_by_test_id("step-nav").bounding_box()
    panel = ui["page"].get_by_test_id("step-panel").bounding_box()
    assert nav["y"] + nav["height"] <= panel["y"]


@then("整頁沒有左右捲動")
def _no_hscroll(ui):
    assert ui["page"].evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")


@then(parsers.re(r"程式碼是(?P<state>展開|收合)的"))
def _code_state(ui, state):
    is_open = ui["page"].get_by_test_id("code").evaluate("el => el.open")
    assert is_open == (state == "展開")


@then(parsers.re(r"收合按鈕寫「(?P<label>.+)」"))
def _code_toggle(ui, label):
    assert ui["page"].get_by_test_id("code-toggle").inner_text().strip() == label


@then(parsers.re(r"程式碼框上方寫「(?P<text>.+)」"))
def _code_head(ui, text):
    assert text in ui["page"].get_by_test_id("code-head").inner_text()


@then(parsers.re(r"按鈕變成「(?P<label>.+)」"))
def _copy_label(ui, label):
    assert ui["page"].get_by_test_id("copy").inner_text().strip() == label


@then(parsers.re(r"「(?P<seconds>\d+)」秒後按鈕變回「(?P<label>.+)」"))
def _copy_back(ui, seconds, label):
    page = ui["page"]
    page.clock.run_for(int(seconds) * 1000 - 100)
    assert page.get_by_test_id("copy").inner_text().strip() != label, "時間還沒到就變回去了"
    page.clock.run_for(100)
    assert page.get_by_test_id("copy").inner_text().strip() == label


@then("整段程式碼被選取")
def _selected(ui):
    page = ui["page"]
    code = page.get_by_test_id("code-text").text_content()
    assert page.evaluate("window.getSelection().toString()") == code


@then(parsers.re(r"提示「(?P<text>.+)」$"))
def _notice(ui, text):
    notices = ui["page"].locator("[role=status]:visible, [role=alert]:visible").all_inner_texts()
    assert any(text in notice for notice in notices), f"提示裡沒有「{text}」，實際是 {notices}"


@then(parsers.re(r"步驟「(?P<m>\d+)」打勾"))
def _done(ui, m):
    item = ui["page"].locator(f'[data-step-item="{m}"]')
    assert item.get_attribute("data-done") == "true"


@then(parsers.re(r"步驟「(?P<m>\d+)」沒有打勾"))
def _not_done(ui, m):
    item = ui["page"].locator(f'[data-step-item="{m}"]')
    assert item.get_attribute("data-done") == "false"
    # 另外確認：說的是剛才打開、操作的那一步（不然換成任何一個本來就沒打勾的步驟都會通過）
    assert m == ui.get("opened_step"), f"剛才操作的是步驟 {ui.get('opened_step')}，不是步驟 {m}"


@then(parsers.re(r"焦點移到「(?P<text>.+)」"))
def _focus(ui, text):
    assert ui["page"].evaluate("document.activeElement.textContent.trim()") == text


@then(parsers.re(r"「(?P<label>[^」]+)」按鈕被突出顯示"))
def _emphasis(ui, label):
    button = ui["page"].get_by_test_id("next-level")
    assert button.inner_text().strip() == label
    assert button.get_attribute("data-emphasis") == "true"


@then(parsers.re(r"可以前往第「(?P<n>\d+)」關"))
def _can_go(ui, n):
    page = ui["page"]
    page.get_by_test_id("next-level").click()
    page.wait_for_selector("[data-ready]")
    assert page.get_by_test_id("level-title").inner_text().startswith(f"第 {n} 關")


@then(parsers.re(r"列出「(?P<count>\d+)」個常見錯誤"))
def _error_count(ui, count):
    assert ui["page"].locator('[data-testid="errors"] tbody tr').count() == int(count)


@then(parsers.re(r"第一個是「(?P<text>.+)」"))
def _error_first(ui, text):
    first = ui["page"].locator('[data-testid="errors"] tbody tr').first.locator("td").first
    assert first.inner_text().strip() == text


@then("看不到答案")
def _answer_hidden(ui):
    assert ui["page"].locator('[data-testid="hint-body"]:visible').count() == 0


@then(parsers.re(r"按「(?P<label>[^」]+)」後看到「(?P<text>.+)」$"))
def _reveal(ui, label, text):
    _click(ui, label)
    bodies = ui["page"].locator('[data-testid="hint-body"]:visible').all_inner_texts()
    assert any(text in body for body in bodies), f"答案裡沒有「{text}」"


@then(parsers.re(r"「(?P<label>[^」]+)」是收合的"))
def _collapsed(ui, label):
    # 「要解決的問題」看它自己那一塊；其他一律看「我跟丟了」，檢查方式相同
    box = ui["page"].get_by_test_id("problem" if label == "要解決的問題" else "lost")
    assert box.locator("summary").count() == 1, f"「{label}」沒有可以點開的標題"
    assert box.locator("summary").inner_text().strip() == label
    assert box.evaluate("el => el.open") is False


@then(parsers.re(r"選擇依序是「(?P<choices>.+)」"))
def _choices(ui, choices):
    labels = [t.strip() for t in ui["page"].get_by_test_id("lost-option").all_inner_texts()]
    assert labels == choices.split("、")


@then(parsers.re(r"標出不同的行是「(?P<lines>.+)」"))
def _diff_lines(ui, lines):
    marked = ui["page"].locator("[data-diff-line]").evaluate_all("els => els.map(e => e.dataset.diffLine)")
    assert marked == lines.split("、")


@then(parsers.re(r"主題是「(?P<theme>.+)」"))
def _theme_is(ui, theme):
    selected = ui["page"].get_by_test_id("theme-select").evaluate("el => el.selectedOptions[0].textContent")
    assert selected.strip() == theme


@then(parsers.re(r"無障礙檢查沒有「(?P<a>.+)」或「(?P<b>.+)」問題"))
def _axe(ui, a, b):
    assert a in IMPACTS and b in IMPACTS, f"不認得的嚴重程度：{a}、{b}"
    page = ui["page"]
    # 網站只准執行自己的程式（安全設定），所以 axe 不塞進網頁，改從測試工具的通道直接執行
    page.evaluate(_axe_script())
    result = page.evaluate("async () => JSON.stringify(await axe.run())")
    bad = [v for v in json.loads(result)["violations"] if v["impact"] in (IMPACTS[a], IMPACTS[b])]
    assert not bad, "；".join(f"{v['id']}（{v['impact']}）：{v['help']}" for v in bad)


# ── 程式在做什麼 ──

def _explain(ui):
    return ui["page"].get_by_test_id("explain")


@then(parsers.re(r"看到「(?P<title>[^」]+)」和「(?P<sub>[^」]+)」$"))
def _explain_titles(ui, title, sub):
    panel = _explain(ui)
    assert panel.locator("h2").inner_text().strip() == title
    assert sub in [text.strip() for text in panel.locator("h3").all_inner_texts()]


@then(parsers.re(r"預期輸出第一行是「(?P<line>.+)」$"))
def _output_first_line(ui, line):
    assert _explain(ui).get_by_test_id("output").inner_text().split("\n")[0] == line


@then(parsers.re(r"預期輸出的說明有「(?P<text>.+)」$"))
def _output_note(ui, text):
    assert text in _explain(ui).get_by_test_id("output-after").inner_text()


@then(parsers.re(r"「(?P<title>[^」]+)」有一張「(?P<rows>\d+)」列的表格$"))
def _explain_table(ui, title, rows):
    panel = _explain(ui)
    assert panel.locator("h2").inner_text().strip() == title
    assert panel.get_by_test_id("explain-body").locator("table tbody tr").count() == int(rows)


# ── 清單、表格下方的說明 ──

@then(parsers.re(r"(?P<part>完成檢查|常見錯誤)的說明有「(?P<text>.+)」$"))
def _panel_note(ui, part, text):
    note = {"完成檢查": "checks-note", "常見錯誤": "errors-note"}[part]
    assert text in ui["page"].get_by_test_id(note).inner_text()


# ── 只改這幾行 ──

def _under(ui, label):
    """程式碼框裡，標題「label」下面那一段程式碼。"""
    title = ui["page"].get_by_test_id("code").locator("p").get_by_text(label, exact=True)
    assert title.count() == 1, f"程式碼框裡沒有「{label}」"
    return title.locator("xpath=following-sibling::pre[1]").inner_text()


@then(parsers.re(r"「(?P<label>[^」]+)」下面是「(?P<code>.+)」$"))
def _code_under(ui, label, code):
    assert _under(ui, label).strip() == code


@then(parsers.re(r"「(?P<label>[^」]+)」下面第一行是「(?P<code>.+)」$"))
def _first_under(ui, label, code):
    assert _under(ui, label).split("\n")[0].strip() == code


@then(parsers.re(r"「(?P<label>[^」]+)」下面第二行是「(?P<code>.+)」$"))
def _second_under(ui, label, code):
    lines = _under(ui, label).split("\n")
    assert [line.strip() for line in lines[1:2]] == [code]


@then(parsers.re(r"按「(?P<button>[^」]+)」時只複製「(?P<label>[^」]+)」的內容$"))
def _copy_only(ui, button, label):
    ui["page"].evaluate(ALLOW_COPY)
    found = ui["page"].get_by_test_id("code").get_by_role("button", name=button, exact=True)
    assert found.count() == 1, f"程式碼框裡沒有「{button}」按鈕"
    found.click()
    assert ui["page"].evaluate("window.__copied") == _under(ui, label)


# ── 手機：要解決的問題 ──

def _problem(ui, label):
    """「要解決的問題」那一塊；標題要和規格寫的一樣（直接展開時，標題後面多一個冒號）。"""
    box = ui["page"].get_by_test_id("problem")
    assert box.count() == 1, f"畫面上沒有「{label}」"
    title = box.locator("summary, strong").first.text_content().strip().removesuffix("：")
    assert title == label
    return box


def _in_problem(ui, label, text):
    found = _problem(ui, label).get_by_text(text)
    assert found.count() == 1, f"「{label}」裡沒有「{text}」"   # 看不到時也要確定內容還在，只是收起來
    return found


@when(parsers.re(r"點開「(?P<label>.+)」$"))
def _unfold(ui, label):
    _problem(ui, label).locator("summary").click()


@when(parsers.re(r"收起「(?P<label>.+)」$"))
def _fold(ui, label):
    box = _problem(ui, label)
    assert box.evaluate("el => el.open"), f"「{label}」本來就沒有打開，沒辦法收起"
    box.locator("summary").click()


@then(parsers.re(r"「(?P<label>[^」]+)」是展開的$"))
def _unfolded(ui, label):
    box = _problem(ui, label)
    assert box.is_visible(), f"「{label}」沒有顯示"
    # 沒有收合功能（整塊直接顯示），或有收合功能而且是打開的
    assert box.evaluate("el => el.tagName !== 'DETAILS' || el.open")


@then(parsers.re(r"「(?P<label>[^」]+)」裡看得到「(?P<text>.+)」$"))
def _problem_shows(ui, label, text):
    assert _in_problem(ui, label, text).is_visible()


@then(parsers.re(r"「(?P<label>[^」]+)」裡看不到「(?P<text>.+)」$"))
def _problem_hides(ui, label, text):
    assert not _in_problem(ui, label, text).is_visible()


# ── 手機：本關其他內容 ──

def _more(ui, label):
    """手機頁面最下面的「本關其他內容」；標題要和規格寫的一樣。"""
    nav = ui["page"].get_by_test_id("more")
    assert nav.count() == 1, f"頁面最下面沒有「{label}」"
    assert nav.locator("h2").inner_text().strip() == label
    return nav


def _names(rows):
    return [text.strip() for text in rows.get_by_test_id("more-name").all_inner_texts()]


@when("滑到頁面最底")
def _to_bottom(ui):
    ui["page"].evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")


@then(parsers.re(r"頁面最下面的「(?P<label>[^」]+)」依序是「(?P<names>.+)」$"))
def _more_names(ui, label, names):
    nav = _more(ui, label)
    assert _names(nav) == names.split("、")
    above = ui["page"].get_by_test_id("lost").bounding_box()
    assert nav.bounding_box()["y"] >= above["y"] + above["height"], f"「{label}」不在頁面最下面"


@then(parsers.re(r"「(?P<label>[^」]+)」沒有標示目前所在的項目$"))
def _more_none(ui, label):
    nav = _more(ui, label)
    assert nav.locator("button").count() > 0
    assert nav.locator("[aria-current]").count() == 0
    assert nav.get_by_test_id("more-here").count() == 0


@then(parsers.re(r"「(?P<label>[^」]+)」只標示「(?P<name>.+)」是目前所在的項目$"))
def _more_current(ui, label, name):
    assert _names(_more(ui, label).locator("[aria-current]")) == [name]


@then(parsers.re(r"只有目前所在的項目是「(?P<weight>.+)」，旁邊寫著「(?P<text>.+)」$"))
def _more_not_color_only(ui, weight, text):
    assert weight == "粗體", f"不認得的字體：{weight}"
    rows = ui["page"].get_by_test_id("more").locator("button").evaluate_all("""els => els.map(el => ({
        current: el.getAttribute('aria-current') === 'page',
        bold: Number(getComputedStyle(el.querySelector('[data-testid="more-name"]')).fontWeight) >= 700,
        here: [...el.querySelectorAll('[data-testid="more-here"]')].map(e => e.innerText) }))""")
    assert sum(row["current"] for row in rows) == 1
    assert all(row["bold"] == row["current"] for row in rows), "粗體的項目和目前所在的項目不一致"
    assert [row["here"] for row in rows] == [[text] if row["current"] else [] for row in rows]
    assert ui["page"].get_by_test_id("more-here").is_visible()


@then(parsers.re(r"螢幕閱讀器把目前所在的項目讀成「(?P<name>.+)」$"))
def _more_spoken(ui, name):
    # 用瀏覽器給螢幕閱讀器的名稱去找，還要標成「目前頁面」
    found = ui["page"].get_by_test_id("more").get_by_role("button", name=name, exact=True)
    assert found.count() == 1, f"螢幕閱讀器讀不到「{name}」"
    assert found.get_attribute("aria-current") == "page"


@then(parsers.re(r"「(?P<label>[^」]+)」的最後一項是「(?P<name>.+)」$"))
def _more_last(ui, label, name):
    assert _names(_more(ui, label))[-1:] == [name]


@then(parsers.re(r"最後一項整個在下方按鈕「(?P<button>.+)」的上面$"))
def _more_not_covered(ui, button):
    page = ui["page"]
    bar = page.get_by_test_id("mobile-bar")
    assert bar.get_by_role("button", name=button, exact=True).count() == 1, f"下方沒有「{button}」按鈕"
    last, below = page.get_by_test_id("more").locator("button").last.bounding_box(), bar.bounding_box()
    assert last["y"] >= 0, "最後一項不在畫面上"
    assert last["y"] + last["height"] <= below["y"], "最後一項被下方按鈕蓋住了"


# ── 手機：左右捲動 ──

@when(parsers.re(r"逐一打開第「(?P<n>\d+)」關的每一步和每一項其他內容，能展開的都展開$"))
def _visit_all(ui, n):
    page = ui["page"]
    ui["visited"] = {}

    def record(name):
        # 從最後一個往前點，前面的展開後不會影響後面的順序
        for summary in reversed(page.locator("details:not([open]) > summary:visible").all()):
            summary.click()
        ui["visited"][name] = page.evaluate(
            "document.documentElement.scrollWidth - document.documentElement.clientWidth")

    _go(ui, f"/level.html?n={n}")
    for m in range(1, page.locator("[data-step-item]").count() + 1):
        _go(ui, f"/level.html?n={n}&step={m}")
        record(f"步驟 {m}")
    ui["sections"] = page.get_by_test_id("more-name").all_inner_texts()
    for name in ui["sections"]:
        _go(ui, f"/level.html?n={n}")
        _click(ui, name)
        answer = page.get_by_role("button", name="看答案", exact=True)
        if answer.count():
            answer.click()
        record(name)


@then("每一頁都沒有左右捲動")
def _none_hscroll(ui):
    assert ui["sections"], "沒有找到任何一項其他內容，等於沒檢查到"
    assert len(ui["visited"]) > len(ui["sections"]), "沒有檢查到任何一步"
    wide = {name: extra for name, extra in ui["visited"].items() if extra > 0}
    assert not wide, f"這幾頁會左右捲動（多出幾 px）：{wide}"


# ── 程式碼字級、電腦和窄螢幕的排法 ──

@then(parsers.re(r"步驟裡的程式碼框，字級是「(?P<size>.+)」px$"))
def _code_size(ui, size):
    assert ui["page"].get_by_test_id("code-text").evaluate("el => getComputedStyle(el).fontSize") == f"{size}px"


@then(parsers.re(r"「(?P<title>[^」]+)」的每個黑框，字級都是「(?P<size>.+)」px$"))
def _output_size(ui, title, size):
    panel = _explain(ui)
    assert panel.locator("h2").inner_text().strip() == title
    # 量裡面真正顯示的字（code），不是外框（pre）的設定
    sizes = panel.locator("pre code").evaluate_all("els => els.map(el => getComputedStyle(el).fontSize)")
    assert sizes and set(sizes) == {f"{size}px"}, f"實際是 {sizes}"


@then(parsers.re(r"步驟清單下面的連結依序是「(?P<names>.+)」$"))
def _side_links(ui, names):
    links = ui["page"].locator(".side-links")
    assert links.locator("button:visible").all_inner_texts() == names.split("、")
    steps = ui["page"].get_by_test_id("step-nav").bounding_box()
    assert links.bounding_box()["y"] >= steps["y"] + steps["height"]


@then(parsers.re(r"頁面最下面沒有「(?P<label>.+)」$"))
def _no_more(ui, label):
    # 同一組連結已經在步驟清單下面（名稱相同），最下面不可以再出現一次
    assert ui["page"].locator(".side-links").get_attribute("aria-label") == label
    assert ui["page"].get_by_test_id("more").count() == 0
