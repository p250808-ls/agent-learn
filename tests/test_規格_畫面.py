"""把 specs/畫面.feature 接到真正的瀏覽器上（步驟定義，由 AI 維護）。

用 Playwright 打開本機建置好的網站，照規格操作、比對畫面。
步驟只負責把規格裡引號「」的字拿去比對；預期結果寫在規格裡，不寫死在這裡。
畫面上的元素用 data-testid 找，按鈕用畫面上的文字找。
"""
import importlib.util
import json
import re
from pathlib import Path
from urllib.parse import unquote

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

scenarios("../specs/畫面.feature")

SCREENS = {"電腦": (1280, 800), "窄螢幕": (700, 900), "手機": (375, 812),
           "手機，高 667": (375, 667), "手機，高 568": (320, 568)}
PAGES = {"首頁": "/", "第 1 關": "/level.html?n=1", "第 2 關": "/level.html?n=2", "第 3 關": "/level.html?n=3",
         "第 4 關": "/level.html?n=4", "第 5 關": "/level.html?n=5",
         "第 6 關": "/level.html?n=6", "第 7 關": "/level.html?n=7"}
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


@when(parsers.re(r"打開第「(?P<n>\d+)」關的(?P<part>程式在做什麼|完成檢查|動手弄壞它|常見錯誤|小挑戰)$"))
def _open_part(ui, n, part):
    _go(ui, f"/level.html?n={n}")
    _click(ui, part)
    _wait_scroll(ui["page"])  # 打開後會捲到標題；等它停下來再操作，結果才不會時好時壞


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


@then(parsers.re(r"收合按鈕依序是「(?P<labels>.+)」$"))
def _code_toggles(ui, labels):
    shown = ui["page"].locator('[data-testid="code-toggle"]:visible').all_inner_texts()
    assert "、".join(label.strip() for label in shown) == labels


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
    ui["notice"] = text  # 後面的「這個提示」就是這一則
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


# ── 動手弄壞它 ──

@then(parsers.re(r"「動手弄壞它」裡有「(?P<text>.+)」$"))
def _break_text(ui, text):
    assert text in ui["page"].get_by_test_id("break").inner_text()


@then(parsers.re(r"黑框和下面說明的距離是「(?P<px>\d+)」px$"))
def _box_gap(ui, px):
    gaps = ui["page"].locator(".md-pre:visible").evaluate_all("""els => els.map(el =>
        Math.round(el.nextElementSibling.getBoundingClientRect().top - el.getBoundingClientRect().bottom))""")
    assert [str(gap) for gap in gaps] == [px]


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


@when(parsers.re(r"點開「(?P<label>(?!看預期輸出).+)」$"))
def _unfold(ui, label):
    _problem(ui, label).locator("summary").click()


@when(parsers.re(r"收起「(?P<label>.+)」$"))
def _fold(ui, label):
    box = _problem(ui, label)
    assert box.evaluate("el => el.open"), f"「{label}」本來就沒有打開，沒辦法收起"
    box.locator("summary").click()


@then(parsers.re(r"「(?P<label>[^」]+)」是展開的$"))
def _unfolded(ui, label):
    if label == "我跟丟了":
        box = ui["page"].get_by_test_id("lost")
        assert box.locator("summary").inner_text().strip() == label
    else:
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


# ── 重畫頁面後，正在用的東西還在 ──

TURNS = {"橫的": [(812, 375)], "橫的，再轉回直的": [(812, 375), (375, 812)]}


def _settle(page):
    """等畫面跟著新的寬度重畫完（兩個影格），不是等固定的秒數。"""
    page.evaluate("new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")


@when(parsers.re(r"把手機轉成「(?P<turn>.+)」$"))
def _rotate(ui, turn):
    for width, height in TURNS[turn]:
        ui["page"].set_viewport_size({"width": width, "height": height})
        _settle(ui["page"])


@when(parsers.re(r"在比對框輸入「(?P<text>.+)」$"))
def _type_compare(ui, text):
    ui["pasted"] = text  # 後面的「貼上的內容」就是這一段
    ui["page"].get_by_test_id("compare-input").fill(text)


@when(parsers.re(r"重新點開「(?P<label>.+)」$"))
def _reopen_compare(ui, label):
    ui["page"].get_by_test_id("lost").locator("summary").click()
    _click(ui, label)


@when(parsers.re(r"點左邊的步驟「(?P<m>\d+)」$"))
def _click_step(ui, m):
    ui["page"].locator(f'[data-step-item="{m}"]').click()


def _compare_text(ui):
    """比對框裡的字；找不到比對框時是空的清單，算比對沒過，不是報錯。"""
    return ui["page"].locator('[data-testid="compare-input"]:visible').evaluate_all("els => els.map(e => e.value)")


@then(parsers.re(r"比對框裡是「(?P<text>.+)」$"))
def _compare_is(ui, text):
    assert _compare_text(ui) == [text]


@then(parsers.re(r"比對框裡有「(?P<count>\d+)」個字$"))
def _compare_count(ui, count):
    assert [str(len(text)) for text in _compare_text(ui)] == [count]


@then(parsers.re(r"比對結果裡有「(?P<count>\d+)」個字$"))
def _result_count(ui, count):
    results = ui["page"].get_by_test_id("compare-result").all_inner_texts()
    assert [str(len(text.strip())) for text in results] == [count]


# 瀏覽器能留下資料的每一個地方；Cookie 另外從瀏覽器讀，網頁讀不到的 Cookie 才不會漏掉
STORED = """async () => ({
  儲存空間: JSON.stringify({ ...localStorage }), 暫時儲存空間: JSON.stringify({ ...sessionStorage }),
  網址: location.href, 瀏覽紀錄: JSON.stringify(history.state), 視窗名稱: window.name,
  資料庫: JSON.stringify(await indexedDB.databases()), 快取: JSON.stringify(await caches.keys()),
})"""


def _decoded(text):
    """網址和 Cookie 裡的中文會被編碼，而且可能編了不只一次：還原到不會再變為止。"""
    while (plain := unquote(text)) != text:
        text = plain
    return text


@then(parsers.re(r"瀏覽器存下的資料裡，貼上的內容出現「(?P<count>\d+)」次$"))
def _stored_count(ui, count):
    page = ui["page"]
    stored = page.evaluate(STORED)
    assert "agent-learn" in stored["儲存空間"], f"瀏覽器沒有存下進度，等於沒檢查到：{stored}"
    stored["Cookie"] = json.dumps(page.context.cookies(), ensure_ascii=False)
    found = {place: _decoded(text).count(ui["pasted"]) for place, text in stored.items()}
    assert str(sum(found.values())) == count, f"貼上的內容存進了：{[place for place, n in found.items() if n]}"


@then(parsers.re(r"看得到的提示有「(?P<count>\d+)」則$"))
def _hints_count(ui, count):
    assert ui["page"].get_by_role("button", name="看答案", exact=True).is_visible(), "現在不在小挑戰這一頁"
    assert str(ui["page"].locator('[data-testid="hint-body"]:visible').count()) == count


@then(parsers.re(r"看得到的提示依序是「(?P<titles>.+)」$"))
def _hints_shown(ui, titles):
    shown = ui["page"].locator('[data-testid="hint-body"]:visible h3').all_inner_texts()
    assert "、".join(title.strip() for title in shown) == titles


# ── 完成檢查的提醒 ──

@when(parsers.re(r"取消勾選「(?P<count>\d+)」項$"))
def _uncheck_some(ui, count):
    boxes = ui["page"].get_by_test_id("checks").get_by_role("checkbox", checked=True)
    for _ in range(int(count)):
        boxes.last.uncheck()


@then(parsers.re(r"完成檢查的提醒剩下「(?P<count>\d+)」則$"))
def _reminders(ui, count):
    assert ui["page"].get_by_test_id("checks").is_visible(), "現在不在完成檢查這一頁"
    # 提醒在「下一關」按鈕下面；頁面最上面的提示區如果也出現，一樣算進去
    places = '[data-testid="checks-left"] p:visible, [data-testid="notices"] p:visible'
    assert str(ui["page"].locator(places).count()) == count


@then(parsers.re(r"「(?P<label>[^」]+)」按鈕沒有被突出顯示$"))
def _no_emphasis(ui, label):
    button = ui["page"].get_by_test_id("next-level")
    assert button.inner_text().strip() == label
    assert button.get_attribute("data-emphasis") == "false"


# ── 按下按鈕後，提示在看得到的地方 ──

DEVICES = {"手機，拿直的": (375, 812, True), "手機，拿橫的": (812, 375, True),
           "電腦": (1280, 800, False), "電腦，視窗縮窄": (700, 900, False)}
# 手機下方有固定按鈕，被它蓋住也算看不到
VISIBLE_END = """const bar = document.querySelector('[data-testid="mobile-bar"]');
  const end = bar ? bar.getBoundingClientRect().top : innerHeight;"""


@given(parsers.re(r"用「(?P<device>.+)」打開網站$"))
def _device(ui, device):
    width, height, touch = DEVICES[device]
    ui["page"].set_viewport_size({"width": width, "height": height})
    if touch:  # 讓瀏覽器知道主要是用手指操作
        session = ui["page"].context.new_cdp_session(ui["page"])
        session.send("Emulation.setTouchEmulationEnabled", {"enabled": True, "maxTouchPoints": 5})
    assert ui["page"].evaluate("matchMedia('(pointer: coarse)').matches") is touch, f"沒有成功模擬「{device}」"


@when("展開程式碼")
def _open_code(ui):
    if not ui["page"].get_by_test_id("code").evaluate("el => el.open"):
        ui["page"].get_by_test_id("code-toggle").click()


@when(parsers.re(r"把「(?P<label>.+)」捲到畫面「(?P<place>上面|中間|下面)」再按下去$"))
def _press_at(ui, label, place):
    button = ui["page"].get_by_role("button", name=label, exact=True).or_(
        ui["page"].get_by_role("link", name=label, exact=True)).first
    button.evaluate("(el, place) => { const box = el.getBoundingClientRect(); " + VISIBLE_END + """
        const top = { 上面: 20, 中間: (end - box.height) / 2, 下面: end - box.height - 20 }[place];
        window.scrollBy({ top: box.top - top, behavior: 'instant' }); }""", place)
    button.click()


def _wait_scroll(page):
    """等捲動停下來（連續 5 個影格位置都一樣）再量。"""
    page.evaluate("""new Promise(done => { let last = null, same = 0; const look = () => {
        same = window.scrollY === last ? same + 1 : 0; last = window.scrollY;
        if (same >= 5) done(); else requestAnimationFrame(look); }; look(); })""")


@then(parsers.re(r"這個提示的位置是「(?P<where>.+)」$"))
def _notice_where(ui, where):
    page = ui["page"]
    _wait_scroll(page)
    notice = page.locator('[role="status"]:visible p').filter(has_text=ui["notice"])
    assert notice.count() == 1, f"「{ui['notice']}」應該剛好出現一次"
    assert notice.evaluate("el => { const box = el.getBoundingClientRect(); " + VISIBLE_END + """
        if (box.top < 0) return '有一部分在畫面上方外面';
        return box.bottom > end ? '有一部分被蓋住或在畫面下方外面' : '整個在畫面內'; }""") == where


@then(parsers.re(r"提示裡沒有「(?P<text>.+)」$"))
def _notice_without(ui, text):
    notices = ui["page"].locator("[role=status]:visible, [role=alert]:visible").all_inner_texts()
    assert any(ui["notice"] in notice for notice in notices), "提示不見了，等於沒檢查到"
    assert not any(text in notice for notice in notices), f"提示裡有「{text}」：{notices}"


# ── 用鍵盤操作 ──

CODE_ITEMS = {"看程式碼": "code-toggle", "程式碼": "code-text", "複製": "copy", "預期輸出": "output"}


@when(parsers.re(r"用 Tab 移到程式碼框的「(?P<item>.+)」$"))
def _tab_to_code(ui, item):
    page = ui["page"]
    reached = "id => document.activeElement.dataset.testid === id"
    for _ in range(60):
        page.keyboard.press("Tab")
        if page.evaluate(reached, CODE_ITEMS[item]):
            break
    assert page.evaluate(reached, CODE_ITEMS[item]), f"用 Tab 找不到「{item}」"


@then(parsers.re(r"黃色外框看得到「(?P<count>\d+)」邊$"))
def _ring_sides(ui, count):
    # 外框的四邊各自和外層的可見範圍比：超出去的那一邊會被切掉，看不到
    sides = ui["page"].evaluate("""() => {
        const el = document.activeElement, css = getComputedStyle(el), box = el.getBoundingClientRect();
        if (css.outlineStyle === 'none' || css.outlineColor !== 'rgb(242, 169, 0)') return 0;
        const out = parseFloat(css.outlineOffset) + parseFloat(css.outlineWidth);
        const ring = [box.left - out, box.top - out, -box.right - out, -box.bottom - out], seen = [1, 1, 1, 1];
        for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) {
          if (getComputedStyle(p).overflowX === 'visible') continue;
          const edge = p.getBoundingClientRect();
          [edge.left, edge.top, -edge.right, -edge.bottom].forEach((v, i) => { if (ring[i] < v - 0.5) seen[i] = 0; });
        }
        return seen.reduce((a, b) => a + b); }""")
    assert str(sides) == count


# ── 常見錯誤：手機用卡片，其他寬度用表格 ──

def _errors(ui):
    return ui["page"].get_by_test_id("errors")


@then(parsers.re(r"常見錯誤有「(?P<count>\d+)」張卡片$"))
def _cards_count(ui, count):
    assert str(_errors(ui).locator('[data-testid="cards"] > li:visible').count()) == count
    assert _errors(ui).locator("table").count() == 0, "卡片和表格同時出現"


@then(parsers.re(r"每張卡片依序寫「(?P<names>.+)」$"))
def _cards_names(ui, names):
    cards = _errors(ui).locator('[data-testid="cards"] > li').evaluate_all("""els => els.map(el => ({
        names: [...el.querySelectorAll('dt')].map(e => e.innerText.trim()),
        texts: [...el.querySelectorAll('dd')].map(e => e.innerText.trim()) }))""")
    assert cards, "沒有卡片，等於沒檢查到"
    for card in cards:
        assert "、".join(card["names"]) == names
        assert len(card["texts"]) == len(card["names"]) and all(card["texts"]), f"有欄位是空的：{card}"


@then(parsers.re(r"常見錯誤超出畫面「(?P<px>\d+)」px$"))
def _errors_overflow(ui, px):
    # 看每一塊內容的右邊界；被外框切掉、要左右滑才看得到的也算超出
    over = _errors(ui).evaluate("""el => Math.max(0, ...[...el.querySelectorAll('*')].map(e =>
        Math.round(e.getBoundingClientRect().right - document.documentElement.clientWidth)))""")
    assert str(over) == px


@then(parsers.re(r"常見錯誤是「(?P<rows>\d+)」列的表格$"))
def _errors_table(ui, rows):
    assert str(_errors(ui).locator("table tbody tr:visible").count()) == rows


# ── 比對這一步：只標出真正不同的地方 ──

def _typo(line):
    """把這一行中間相鄰、不一樣的兩個字對調，像是打錯字。"""
    for i in range(len(line) // 2, len(line) - 1):
        if line[i] != line[i + 1]:
            return line[:i] + line[i + 1] + line[i] + line[i + 2:]
    raise ValueError(f"這一行沒辦法打錯字：{line!r}")


def _reindent(line, lead):
    """把這一行開頭的空白換成 lead。"""
    return lead + line.lstrip(" \t")


# 每一種改法：把完成版的那一行換成哪幾行
CHANGES = [
    (r"漏掉第「(\d+)」行", lambda line: []),
    (r"第「(\d+)」行打錯字", lambda line: [_typo(line)]),
    (r"第「(\d+)」行打錯字並改成縮排「(\d+)」格", lambda line, n: [_reindent(_typo(line), " " * int(n))]),
    (r"第「(\d+)」行打錯字並改成縮排「(\d+)」個 Tab", lambda line, n: [_reindent(_typo(line), "\t" * int(n))]),
    (r"第「(\d+)」行少了開頭的空格", lambda line: [line.lstrip(" ")]),
    (r"第「(\d+)」行重複寫了兩次", lambda line: [line, line]),
    (r"在第「(\d+)」行後面多一行空白", lambda line: [line, ""]),
    (r"在第「(\d+)」行後面多一行「(.+)」", lambda line, text: [line, text]),
]


@when(parsers.re(r"貼上完成版，但(?!把第)(?P<how>.+)$"))
def _paste_edited(ui, how):
    lines = [[line] for line in ui["page"].get_by_test_id("code-text").text_content().split("\n")]
    original = [line for [line] in lines]
    for part in how.split("，"):
        number, edit, extra = next(
            (int(found[1]), edit, found.groups()[1:]) for pattern, edit in CHANGES
            if (found := re.fullmatch(pattern, part)))
        lines[number - 1] = edit(original[number - 1], *extra)
        assert lines[number - 1] != [original[number - 1]], f"「{part}」沒有改到任何東西"
    ui["pasted_lines"] = [line for group in lines for line in group]
    ui["page"].get_by_test_id("compare-input").fill("\n".join(ui["pasted_lines"]))
    _click(ui, "比對")


@when(parsers.re(r"貼上第「(?P<n>\d+)」關步驟「(?P<m>\d+)」的程式碼$"))
def _paste_other_step(ui, n, m):
    code = ui["page"].evaluate("""async ([n, m]) => {
        const course = await (await fetch('data/course.json')).json();
        const theme = document.querySelector('[data-testid="theme-select"]').value;
        return course.levels[n].steps[m - 1].code[theme]; }""", [n, int(m)])
    ui["page"].get_by_test_id("compare-input").fill(code)
    _click(ui, "比對")


@when(parsers.re(r"比對框裡(?P<what>什麼都沒有|只有空白的行)，按下比對$"))
def _paste_blank(ui, what):
    ui["page"].get_by_test_id("compare-input").fill({"什麼都沒有": "", "只有空白的行": "  \n\n   \n"}[what])
    _click(ui, "比對")


@when(parsers.re(r"貼上「(?P<count>\d+)」行不一樣的內容$"))
def _paste_long(ui, count):
    # fill 是一行一行模擬打字，1 萬行要好幾分鐘；真的貼上不到 1 秒，所以直接放進去，再通知網頁內容變了
    ui["page"].get_by_test_id("compare-input").evaluate(
        "(el, text) => { el.value = text; el.dispatchEvent(new Event('input', { bubbles: true })); }",
        "\n".join(f"value_{i} = {i}" for i in range(int(count))))
    # 從按下去算到畫面真的畫出來（排版完成、再過兩個影格）
    ui["compare_ms"] = ui["page"].get_by_role("button", name="比對", exact=True).evaluate("""async button => {
        const start = performance.now();
        button.click();
        document.body.getBoundingClientRect();
        await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)));
        return performance.now() - start; }""")


@then(parsers.re(r"比對花的時間是「(?P<verdict>.+)」$"))
def _compare_time(ui, verdict):
    actual = "不到 2 秒" if ui["compare_ms"] < 2000 else "2 秒以上"
    assert actual == verdict, f"花了 {ui['compare_ms']:.0f} 毫秒"


@then(parsers.re(r"比對結果的標題依序是「(?P<titles>.+)」$"))
def _diff_titles(ui, titles):
    shown = ui["page"].get_by_test_id("compare-result").locator('[data-testid="diff-title"]:visible').all_inner_texts()
    assert "、".join(title.strip() for title in shown) == titles


# 把文字依畫面上的位置分成一行一行，回傳每一行最左邊的字在哪裡（不算空白）；ROWS(元素) 可以重複使用
ROWS = """el => {
  const rows = [], range = document.createRange();
  const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    for (let i = 0; i < node.length; i += 1) {
      if (!node.data[i].trim()) continue;
      range.setStart(node, i); range.setEnd(node, i + 1);
      const box = range.getBoundingClientRect(), middle = (box.top + box.bottom) / 2;
      const row = rows.find(r => Math.abs(r.middle - middle) < 8);
      if (row) { row.left = Math.min(row.left, box.left); row.right = Math.max(row.right, box.right); }
      else rows.push({ middle, left: box.left, right: box.right });
    }
  }
  return rows; }"""


@then(parsers.re(r"比對結果的標籤「(?P<labels>.+)」都排成「(?P<rows>\d+)」行$"))
def _labels_one_row(ui, labels, rows):
    found = ui["page"].get_by_test_id("compare-result").locator(".diff-label")
    assert "、".join(text.strip() for text in found.all_inner_texts()) == labels
    counts = found.evaluate_all(f"els => els.map({ROWS}).map(rows => rows.length)")
    assert {str(count) for count in counts} == {rows}, f"各標籤的行數：{counts}"


@then(parsers.re(r"表格標題「(?P<titles>.+)」都排成「(?P<rows>\d+)」行$"))
def _table_titles(ui, titles, rows):
    found = _explain(ui).get_by_test_id("explain-body").locator("th")
    assert "、".join(text.strip() for text in found.all_inner_texts()) == titles
    counts = found.evaluate_all(f"els => els.map({ROWS}).map(rows => rows.length)")
    assert {str(count) for count in counts} == {rows}, f"各標題的行數：{counts}"


@then(parsers.re(r"比對結果的程式碼超出外框「(?P<px>\d+)」px$"))
def _diff_overflow(ui, px):
    codes = ui["page"].get_by_test_id("compare-result").locator(".diff-list code")
    assert codes.count() > 0, "沒有比對結果，等於沒檢查到"
    over = codes.evaluate_all(f"""els => Math.max(0, ...els.flatMap(el =>
        ({ROWS})(el).map(row => Math.round(row.right - el.closest('li').getBoundingClientRect().right))))""")
    assert str(over) == px


@then(parsers.re(r"比對結果裡，換行後接續的部分比這一行的開頭多縮排「(?P<count>\d+)」格$"))
def _hanging(ui, count):
    # 一格的寬度，用這段程式碼的字體量「0」有多寬（開頭可能是 Tab，不能拿來量）；只有一行（沒有換行）的不列入
    codes = ui["page"].get_by_test_id("compare-result").locator(".diff-list code")
    found = codes.evaluate_all(f"""els => els.map(el => {{
        const rows = ({ROWS})(el), pen = document.createElement('canvas').getContext('2d');
        pen.font = getComputedStyle(el).font;
        const one = pen.measureText('0').width;
        return rows.slice(1).map(row => Math.round((row.left - rows[0].left) / one)); }})""")
    assert found and all(found), f"程式碼沒有換行，等於沒檢查到：{found}"
    assert {str(extra) for extras in found for extra in extras} == {count}, f"各段多縮排：{found}"


@then(parsers.re(r"比對結果的「(?P<label>[^」]+)」，開頭空「(?P<count>\d+)」格$"))
def _leading(ui, label, count):
    # 從程式碼區塊的左邊，到第一行第一個看得到的字；一格的寬度用字體量「0」有多寬
    found = ui["page"].get_by_test_id("compare-result").evaluate(f"""(root, label) =>
        [...root.querySelectorAll('.diff-label')].filter(el => el.innerText.trim() === label).map(el => {{
          const code = el.nextElementSibling, pen = document.createElement('canvas').getContext('2d');
          pen.font = getComputedStyle(code).font;
          const left = ({ROWS})(code)[0].left - code.getBoundingClientRect().left;
          return Math.round(left / pen.measureText('0').width); }})""", label)
    assert [str(cells) for cells in found] == [count]


@then(parsers.re(r"複製比對結果的「(?P<label>.+)」，內容和(?P<source>貼上|完成版)的第「(?P<line>\d+)」行一字不差$"))
def _copy_from_result(ui, label, source, line):
    page = ui["page"]
    # 選取那一段再讀出選到的字，就是按複製會拿到的內容；不碰真的系統剪貼簿
    copied = page.get_by_test_id("compare-result").evaluate("""(el, label) => {
        const selection = window.getSelection(), found = [];
        for (const name of el.querySelectorAll('.diff-label')) {
          if (name.innerText.trim() !== label) continue;
          selection.selectAllChildren(name.nextElementSibling);
          // 選取的字會略過結尾的換行，所以連底層的文字也一起比
          found.push(selection.toString(), name.nextElementSibling.textContent);
        }
        return found; }""", label)
    answer = page.get_by_test_id("code-text").text_content().split("\n")
    expected = {"貼上": ui["pasted_lines"], "完成版": answer}[source][int(line) - 1]
    assert copied == [expected, expected]


# ── 最後一步直接看得到預期輸出 ──

def _step_output(ui):
    return ui["page"].get_by_test_id("step-panel").get_by_test_id("step-output")


@when(parsers.re(r"點開「(?P<label>看預期輸出（.+）)」$"))
def _open_output(ui, label):
    _step_output(ui).locator("summary").get_by_text(label, exact=True).click()


@then(parsers.re(r"這一步的預期輸出第一行是「(?P<line>.+)」$"))
def _step_output_first(ui, line):
    shown = _step_output(ui).locator('[data-testid="output"]:visible').all_inner_texts()
    assert [text.split("\n")[0] for text in shown] == [line]


@then(parsers.re(r"這一步的預期輸出是(?P<state>展開|收合)的$"))
def _step_output_state(ui, state):
    box = _step_output(ui)
    assert box.count() == 1, "這一步沒有預期輸出"
    assert box.get_by_test_id("output").is_visible() is (state == "展開")


# ── 較矮的手機 ──

@then(parsers.re(r"這個提示被其他東西蓋住的地方有「(?P<count>\d+)」處$"))
def _notice_covered(ui, count):
    _wait_scroll(ui["page"])
    notice = ui["page"].locator('[role="status"]:visible p').filter(has_text=ui["notice"])
    assert notice.count() == 1, f"「{ui['notice']}」應該剛好出現一次"
    # 在提示上取 5 × 3 個點，看每個點最上面的是不是提示自己
    covered = notice.evaluate("""el => {
        const box = el.getBoundingClientRect(), own = el.closest('[role="status"]');
        const at = (x, y) => document.elementFromPoint(box.left + box.width * x, box.top + box.height * y);
        return [0.02, 0.25, 0.5, 0.75, 0.98].flatMap(x => [0.05, 0.5, 0.95].map(y => at(x, y)))
          .filter(top => !own.contains(top)).length; }""")
    assert str(covered) == count


# ── 手機：深色橫條 ──

# 深色橫條裡看得到的東西，依畫面上的位置分成一行一行；主題選單和「主題」兩個字合在一起算，看不到選單就不算
BAR_ROWS = """() => {
  const box = el => el.getBoundingClientRect();
  const seen = el => el.checkVisibility({ visibilityProperty: true, opacityProperty: true })
    && box(el).width > 1 && box(el).height > 1;
  const items = [];
  for (const el of document.querySelectorAll('.bar *')) {
    const own = [...el.childNodes].some(n => n.nodeType === Node.TEXT_NODE && n.data.trim());
    if (!own || el.closest('select') || !seen(el)) continue;
    const range = document.createRange();
    range.selectNodeContents(el);
    let { top, bottom, left } = range.getBoundingClientRect();
    if (el.tagName === 'LABEL') {
      if (!el.control || !seen(el.control)) continue;
      top = Math.min(top, box(el.control).top);
      bottom = Math.max(bottom, box(el.control).bottom);
    }
    items.push({ text: el.innerText.trim(), top, bottom, left });
  }
  for (const el of document.querySelectorAll('.bar [data-testid="stitches"]'))
    if (seen(el)) items.push({ text: '針腳', top: box(el).top, bottom: box(el).bottom, left: box(el).left });
  const rows = [];
  for (const item of items.sort((a, b) => a.top - b.top)) {
    const row = rows.find(r => item.top < r.bottom && item.bottom > r.top);
    if (!row) { rows.push({ top: item.top, bottom: item.bottom, items: [item] }); continue; }
    row.items.push(item);
    row.bottom = Math.max(row.bottom, item.bottom);
  }
  return rows.map(r => r.items.sort((a, b) => a.left - b.left).map(i => i.text).join('、'));
}"""
ROW_NUMBER = {"一": 0, "二": 1, "三": 2}
# 針腳看起來是哪一種：看畫出來的顏色和形狀，不看程式裡寫的狀態；顏色照 docs/UX設計.md 第 7 節
STITCH_LOOKS = {("rgb(156, 199, 223)", "長"): "已完成", ("rgb(242, 193, 78)", "長"): "現在",
                ("rgb(124, 148, 166)", "圓點"): "還沒做"}


@given(parsers.re(r"第「(?P<n>\d+)」關打勾的步驟是「(?P<steps>.+)」$"))
def _given_ticked(ui, n, steps):
    for m in [] if steps == "沒有" else steps.split("、"):
        _go(ui, f"/level.html?n={n}&step={m}")
        # 手機的按鈕是「完成」，電腦是「完成，下一步」
        ui["page"].get_by_role("button", name=re.compile("^完成(，下一步)?$")).click()


@then(parsers.re(r"深色橫條第(?P<number>一|二|三)行是「(?P<text>.+)」$"))
def _bar_row(ui, number, text):
    rows = ui["page"].evaluate(BAR_ROWS)
    assert rows[ROW_NUMBER[number]:][:1] == [text], f"深色橫條現在是 {rows}"


@then(parsers.re(r"深色橫條有「(?P<count>\d+)」行$"))
def _bar_row_count(ui, count):
    rows = ui["page"].evaluate(BAR_ROWS)
    assert str(len(rows)) == count, f"深色橫條現在是 {rows}"


@then(parsers.re(r"關卡名稱在整頁出現「(?P<count>\d+)」次$"))
def _title_once(ui, count):
    title = ui["page"].get_by_test_id("level-title").first.inner_text().strip()
    assert title, "找不到關卡名稱"
    assert str(ui["page"].locator("body").inner_text().count(title)) == count


@then(parsers.re(r"針腳依序是「(?P<states>.+)」$"))
def _stitch_states(ui, states):
    segments = ui["page"].locator('[data-testid="stitches"]:visible > *').evaluate_all("""segments =>
        segments.map(segment => [...segment.children].map(stitch => {
          const { width, height } = stitch.getBoundingClientRect();
          return [getComputedStyle(stitch).backgroundColor, width > height * 1.5 ? '長' : '圓點']; }))""")
    shown = []
    for segment in segments:
        looks = {STITCH_LOOKS.get(tuple(stitch), f"看不出來{stitch}") for stitch in segment}
        shown.append("和".join(sorted(looks)) or "空的")
    assert "、".join(shown) == states


@then(parsers.re(r"深色橫條裡的針腳有「(?P<count>\d+)」段$"))
def _stitch_count(ui, count):
    assert str(ui["page"].locator('.bar [data-testid="stitches"] > *').count()) == count


@then(parsers.re(r"螢幕閱讀器把進度讀成「(?P<text>.+)」$"))
def _progress_spoken(ui, text):
    # 瀏覽器給螢幕閱讀器的內容：深色橫條裡連結、標題、選單以外的文字，應該只有這一句
    lines = ui["page"].locator(".bar").aria_snapshot().splitlines()
    spoken = [m.group(1).strip('"') for line in lines if (m := re.match(r"\s*- (?:paragraph|text|img)[: ]+(.+)", line))]
    assert [words for words in spoken if words != "主題"] == [text], f"讀到的是 {lines}"


@then(parsers.re(r"關卡名稱被切掉「(?P<px>\d+)」px$"))
def _title_cut(ui, px):
    cut = ui["page"].locator('.bar [data-testid="level-title"]:visible').evaluate_all("""els => els.map(el => {
        const text = document.createRange();
        text.selectNodeContents(el);
        const words = text.getBoundingClientRect(), bar = el.closest('.bar').getBoundingClientRect();
        return Math.ceil(Math.max(0, el.scrollWidth - el.clientWidth, el.scrollHeight - el.clientHeight,
          words.right - innerWidth, -words.left, words.bottom - bar.bottom, bar.top - words.top)); })""")
    assert [str(value) for value in cut] == [px]


@then(parsers.re(r"關卡名稱和步驟數重疊「(?P<px>\d+)」px$"))
def _title_overlap(ui, px):
    overlap = ui["page"].evaluate("""() => {
        const words = id => [...document.querySelectorAll(`.bar [data-testid="${id}"]`)].flatMap(el => {
          const range = document.createRange();
          range.selectNodeContents(el);
          return [...range.getClientRects()]; });
        const title = words('level-title'), count = words('step-count');
        if (!title.length || !count.length) return '找不到關卡名稱或步驟數';
        return Math.ceil(Math.max(0, ...title.flatMap(a => count.map(b =>
          a.top < b.bottom && b.top < a.bottom ? Math.min(a.right, b.right) - Math.max(a.left, b.left) : 0)))); }""")
    assert str(overlap) == px


@then(parsers.re(r"比對結果只寫「(?P<text>.+)」$"))
def _result_only(ui, text):
    shown = ui["page"].locator('[data-testid="compare-result"]:visible').all_inner_texts()
    assert [words.strip() for words in shown] == [text]
