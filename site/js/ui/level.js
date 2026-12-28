// 畫面：關卡頁。只負責顯示和接收操作；進度、比對、找步驟都呼叫 rules/。

import {
  clampStep, getLevel, levelOutput, levelSections, loadCourse, problemFolded, restartFile, restartLabel, showsOutput,
  stepCode, stepEdits,
} from "../rules/course.js";
import { diffLines, indentOf, isBlank } from "../rules/diff.js";
import * as P from "../rules/progress.js";
import { keepWork, NO_WORK } from "../rules/work.js";
import { loadState, saveState } from "../store.js";
import { MAP, T } from "../text.js";
import { codeBox, commandBox, editBox, lineCount } from "./codebox.js";
import { append, clear, h, MOBILE, noticeSlot, scrollBehavior, showNear } from "./dom.js";
import { blocks, inline, table } from "./md.js";

const app = {
  course: null,
  state: null,
  storage: true,
  n: 1,
  step: 1,
  view: "step",
  problemOpen: false,   // 收成一行的「要解決的問題」有沒有被點開
  outputOpen: false,    // 手機最後一步的「看預期輸出」有沒有被點開
  drawnStep: null,      // 畫面上現在是哪一步；換步驟時上面兩個重來
  work: NO_WORK,        // 「我跟丟了」和小挑戰做到一半的東西；留不留由 rules/work.js 決定
  notices: [],
  focus: null,
};

function theme() {
  return P.currentTheme(app.state);
}

function save(next) {
  app.state = next;
  saveState(next);
}

function notify(text) {
  const region = document.querySelector('[data-testid="notices"]');
  region.hidden = false;
  const line = h("p", {}, text);
  region.append(line);
  return line;
}

function go({ step = app.step, view = "step", focus = null } = {}) {
  app.step = step;
  app.view = view;
  app.focus = focus;
  const url = new URL(window.location.href);
  url.searchParams.set("n", String(app.n));
  url.searchParams.set("step", String(step));
  window.history.replaceState(null, "", url);
  render();
}

// ── 頁首 ──

// 手機的第二、三行：關卡名稱和步驟數、針腳。還沒做好的關卡沒有 level，只放名稱
function barLevel(level, title) {
  if (!MOBILE.matches) return null;
  const name = h("h1", { class: "bar-title", testid: "level-title" }, title);
  if (!level) return h("div", { class: "bar-level" }, name);
  const total = level.steps.length;
  const current = app.view === "step" ? app.step : null;
  const done = P.doneCount(app.state, theme(), app.n, total);
  const spoken = current
    ? T.spokenStep(current, total, done, P.isDone(app.state, theme(), app.n, current))
    : T.spokenDone(total, done);
  const each = Math.max(1, Math.round(16 / total));   // 每一步縫幾針：4 步的關卡 4 針，7 步的 2 針
  const segment = (state) => h("span", { class: `segment is-${state}` },
    Array.from({ length: state === "todo" ? each * 2 : each }, () => h("span")));   // 針孔比針短，放兩倍
  return h(
    "div",
    { class: "bar-level" },
    h("div", { class: "bar-row" }, name, current
      ? h("span", { class: "bar-count", testid: "step-count", "aria-hidden": "true" }, T.stepCount(current, total))
      : null),
    h("p", { class: "spoken" }, spoken),
    h("div", { class: "bar-stitches", testid: "stitches", "aria-hidden": "true" },
      P.stitchStates(app.state, theme(), app.n, total, current).map(segment)),
  );
}

function header(level, title) {
  const select = h(
    "select",
    { testid: "theme-select", id: "theme-select" },
    app.course.themes.map((t) => h("option", { value: t, selected: t === theme() }, t)),
  );
  select.addEventListener("change", () => {
    const next = select.value;
    if (!P.hasProgress(app.state, next)) app.notices.push(T.themesSeparate(next));
    save({ ...app.state, theme: next });
    render();
  });
  return h(
    "header",
    { class: "bar" },
    h(
      "div",
      { class: "bar-inner" },
      h("a", { href: "./", class: "bar-brand" }, T.site),
      h("a", { href: "./#map", class: "bar-link" }, T.allLevels),
      h("label", { class: "bar-theme", for: "theme-select" }, T.theme),
      select,
    ),
    barLevel(level, title),
  );
}

// ── 左欄 ──

// 關卡名稱：手機放在深色橫條裡，其他寬度放在內容這邊
function sideTitle(title) {
  return MOBILE.matches ? null : h("h1", { class: "side-title", testid: "level-title" }, title);
}

function sideNav(level) {
  const items = level.steps.map((s) => {
    const done = P.isDone(app.state, theme(), app.n, s.number);
    const current = app.view === "step" && s.number === app.step;
    return h(
      "li",
      { class: `stitch-item${done ? " is-done" : ""}${current ? " is-current" : ""}` },
      h("span", { class: "stitch", "aria-hidden": "true" }),
      h(
        "button",
        {
          type: "button",
          "data-step-item": String(s.number),
          "data-done": String(done),
          "aria-current": current ? "step" : null,
          onclick: () => go({ step: s.number }),
        },
        h("span", { class: "step-no" }, `${s.number}`),
        h("span", { class: "step-name" }, s.name),
        done ? h("span", { class: "step-done" }, T.stepDone) : null,
      ),
    );
  });
  return h(
    "aside",
    { class: "side" },
    h("p", { class: "side-of" }, T.levelOf(app.n, 8)),
    sideTitle(T.levelTitle(app.n, level.title)),
    h("nav", { "aria-label": T.steps, testid: "step-nav", class: "step-nav" }, h("ol", {}, items)),
    h(
      "nav",
      { "aria-label": T.more, class: "side-links" },
      levelSections(level).map((view) =>
        h("button", { type: "button", class: "side-link", onclick: () => go({ view, focus: "view" }) }, T[view])),
    ),
  );
}

// ── 步驟 ──

function stepActions(level, step, done) {
  const last = step.number === level.steps.length;
  const after = () => (last ? go({ view: "explain", focus: "view" }) : go({ step: step.number + 1, focus: "step" }));
  if (MOBILE.matches) {
    const toggle = done
      ? h("button", { type: "button", class: "btn-secondary", onclick: () => mark(step, false) }, T.undo)
      : h("button", { type: "button", class: "btn-secondary", onclick: () => mark(step, true, true) }, T.markDone);
    return [h("div", { class: "actions" }, toggle), noticeSlot()];
  }
  const primary = h(
    "button",
    {
      type: "button",
      class: "btn-primary",
      onclick: () => {
        save(P.setDone(app.state, theme(), app.n, step.number, true));
        after();
      },
    },
    T.doneNext,
  );
  if (!done) return h("div", { class: "actions" }, primary);
  return h(
    "div",
    { class: "actions" },
    h("button", { type: "button", class: "btn-primary", onclick: after }, T.next),
    h("button", { type: "button", class: "btn-secondary", onclick: () => mark(step, false) }, T.undo),
  );
}

function mark(step, done, mobileNotice = false) {
  let next = P.setDone(app.state, theme(), app.n, step.number, done);
  const explain = mobileNotice && !next.mobileNoticeShown;
  if (explain) next = { ...next, mobileNoticeShown: true };
  save(next);
  render();
  if (explain) showNear(document.querySelector(".actions + .notices-near"), T.mobileNoSync);
}

function stepPanel(level) {
  const step = level.steps[app.step - 1];
  const done = P.isDone(app.state, theme(), app.n, step.number);
  const code = stepCode(step, theme());
  const what = h("section", { class: "explain" }, h("h3", {}, T.what), h("p", {}, inline(step.what)));
  const see = h("section", { class: "explain" }, h("h3", {}, T.see), h("p", {}, inline(step.see)));
  let box = null;
  if (code !== null) {
    const edits = stepEdits(step, theme());
    box = edits.length
      ? edits.map((edit, i) =>
        editBox({ step, ...edit, place: i + 1, total: edits.length, open: !MOBILE.matches, notify }))
      : codeBox({ code, file: step.file, change: step.change, open: !MOBILE.matches, notify });
  } else if (step.command) {
    box = commandBox({ command: step.command, notify });
  }
  const mobile = MOBILE.matches;
  return h(
    "section",
    { class: "step-panel", testid: "step-panel", "aria-labelledby": "step-title" },
    h("h2", { id: "step-title", testid: "step-title", tabindex: "-1" }, T.stepTitle(step.number, step.name)),
    h("p", { class: "step-intro" }, inline(step.intro)),
    mobile ? [what, box] : [box, h("div", { class: "explain-grid" }, what, see)],
    mobile ? see : null,
    showsOutput(level, step.number) ? stepOutput(level) : null,
    mobile ? h("p", { class: "tip" }, T.mobileTip) : null,
    stepActions(level, step, done),
    lostBox(level, step, code),
  );
}

// 最後一步的預期輸出：電腦直接顯示，手機先收合
function stepOutput(level) {
  if (!MOBILE.matches) {
    return h("section", { class: "step-output", testid: "step-output" }, h("h3", {}, T.output), outputBody(level));
  }
  return h(
    "details",
    { class: "codebox step-output", testid: "step-output", open: app.outputOpen },
    h("summary", { class: "code-toggle" }, T.showOutput(lineCount(levelOutput(level, theme())))),
    outputBody(level),
  );
}

// 預期輸出和前後的說明；最後一步和「程式在做什麼」用同一份
function outputBody(level) {
  return [
    h("div", { class: "output-lead", testid: "output-before" }, blocks(level.output_before)),
    h("pre", { class: "md-pre", tabindex: "0", testid: "output" }, h("code", {}, levelOutput(level, theme()))),
    h("div", { class: "output-note", testid: "output-after" }, blocks(level.output_after)),
  ];
}

// ── 我跟丟了 ──

// 比對結果的一行。換行後接續的部分用樣式縮排，不加任何字，複製時才不會多出東西
// 開頭的空白和 Tab 另外包起來，寬度才能照樣式固定
function diffSide(label, line) {
  if (line === null) return null;
  const lead = line.match(/^[ \t]*/)[0];
  const code = h("code", {}, lead ? h("span", { class: "diff-lead" }, lead) : null, line.slice(lead.length));
  code.style.setProperty("--indent", String(indentOf(line)));
  return [h("span", { class: "diff-label" }, label), line.trim() ? code : h("span", { class: "diff-blank" }, T.blankLine)];
}

function lostBox(level, step, code) {
  const area = h("div", { class: "lost-area" });
  const option = (label, action) =>
    h("button", { type: "button", class: "link-button", testid: "lost-option", onclick: action }, label);

  const showCompare = () => {
    clear(area);
    app.work = { ...app.work, area: "compare" };
    if (code === null) {
      append(area, [h("p", { role: "status" }, T.compareNone)]);
      return;
    }
    const input = h("textarea", { id: "compare-input", testid: "compare-input", rows: "10", spellcheck: "false" });
    input.value = app.work.text;
    input.addEventListener("input", () => {
      app.work = { ...app.work, text: input.value };
    });
    const result = h("div", { testid: "compare-result", class: "compare-result" });
    const showResult = (text) => {
      clear(result);
      if (isBlank(text)) {
        append(result, [h("p", { role: "status" }, T.compareBlank)]);
        return;
      }
      const diff = diffLines(text, code);
      if (diff.length === 0) {
        append(result, [h("p", { role: "status" }, T.compareSame)]);
        return;
      }
      append(result, [
        h("p", { role: "status" }, T.compareDiff(diff.length)),
        h(
          "ol",
          { class: "diff-list" },
          diff.map((d) =>
            h(
              "li",
              { "data-diff-line": String(d.line) },
              h("span", { class: "diff-no", testid: "diff-title" }, T.diffKind[d.kind](d.line)),
              diffSide(T.yours, d.yours),
              diffSide(T.answer, d.answer),
            ),
          ),
        ),
      ]);
    };
    const run = () => {
      app.work = { ...app.work, compared: input.value };
      showResult(input.value);
    };
    append(area, [
      h("p", { role: "status", class: "warn" }, T.compareWarn),
      h("label", { for: "compare-input" }, T.compareLabel),
      input,
      h("button", { type: "button", class: "btn-secondary", onclick: run }, T.compareButton),
      result,
    ]);
    if (app.work.compared !== null) showResult(app.work.compared);
  };

  const openCompare = () => {
    showCompare();
    area.querySelector("textarea")?.focus();
  };

  const restart = () => {
    clear(area);
    app.work = { ...app.work, area: "restart" };
    if (app.n === 1) {
      append(area, [
        h("p", { role: "status" }, T.redoWarn),
        h("button", { type: "button", class: "btn-secondary", onclick: () => go({ step: 4, focus: "step" }) },
          T.goStep(4)),
      ]);
      return;
    }
    append(area, [
      h("p", { role: "status" }, T.restartWarn),
      h("a", { href: restartFile(level, theme()), download: "", class: "btn-secondary" }, T.restartDownload(app.n - 1)),
    ]);
  };

  if (app.work.area === "compare") showCompare();
  if (app.work.area === "restart") restart();
  return h(
    "details",
    { class: "lost", testid: "lost", open: app.work.open },
    h("summary", {}, T.lost),
    h("p", {}, T.lostIntro),
    h(
      "ol",
      { class: "lost-options" },
      h("li", {}, option(T.compare, openCompare)),
      h("li", {}, option(T.lookErrors, () => go({ view: "errors", focus: "view" }))),
      h("li", {}, option(restartLabel(level, T.restart), restart)),
    ),
    area,
  );
}

// ── 完成檢查、動手弄壞它、常見錯誤、小挑戰 ──

function backButton() {
  return h("button", { type: "button", class: "btn-secondary", onclick: () => go({ focus: "step" }) }, T.backToStep);
}

function checksPanel(level) {
  const total = level.checks.length;
  const ticked = P.checked(app.state, theme(), app.n);
  const left = () => P.checksLeft(app.state, theme(), app.n, total);
  const slot = noticeSlot();   // 提醒放在按鈕下面：放在頁面最上面時，較矮的手機會看不到
  slot.dataset.testid = "checks-left";
  let warned = null;   // 按過「下一關」後出現的提醒；之後跟著勾選更新
  const next = h(
    "a",
    { href: `level.html?n=${app.n + 1}`, class: "btn-primary", testid: "next-level", "data-emphasis": String(left() === 0) },
    T.nextLevel,
  );
  next.addEventListener("click", (event) => {
    if (left() > 0 && !warned) {
      event.preventDefault();
      showNear(slot, T.checksLeft(left(), app.n + 1));
      warned = slot.firstElementChild;
    }
  });
  const items = level.checks.map((text, i) => {
    const id = `check-${i}`;
    const box = h("input", { type: "checkbox", id, checked: ticked.includes(i) });
    box.addEventListener("change", () => {
      save(P.setChecked(app.state, theme(), app.n, i, box.checked));
      next.dataset.emphasis = String(left() === 0);
      if (warned) {
        warned.textContent = T.checksLeft(left(), app.n + 1);
        slot.hidden = left() === 0;
      }
    });
    return h("li", {}, box, h("label", { for: id }, inline(text)));
  });
  return h(
    "section",
    { class: "view-panel", testid: "checks", "aria-labelledby": "view-title" },
    h("h2", { id: "view-title", tabindex: "-1" }, T.checksTitle),
    h("ul", { class: "checklist" }, items),
    note(level.checks_note, "checks-note"),
    h("div", { class: "actions" }, next, backButton()),
    slot,
  );
}

// 清單、表格下方的說明；教材沒寫就不顯示
function note(text, testid) {
  return text ? h("div", { class: "panel-note", testid }, blocks(text)) : null;
}

function breakPanel(level) {
  return h(
    "section",
    { class: "view-panel", testid: "break", "aria-labelledby": "view-title" },
    h("h2", { id: "view-title", tabindex: "-1" }, T.break),
    blocks(level.break_it),
    h("div", { class: "actions" }, backButton()),
  );
}

function errorsPanel(level) {
  return h(
    "section",
    { class: "view-panel", testid: "errors", "aria-labelledby": "view-title" },
    h("h2", { id: "view-title", tabindex: "-1" }, T.errors),
    table([T.errorsHead, null, ...level.errors.map((e) => [e.see, e.cause, e.fix])], T.errors, MOBILE.matches),
    note(level.errors_note, "errors-note"),
    h("div", { class: "actions" }, backButton()),
  );
}

function challengePanel(level) {
  const list = h("div", { class: "hints" });
  let shown = 0;
  const controls = h("div", { class: "actions" });
  const show = (count) => {
    shown = Math.max(shown, count);
    app.work = { ...app.work, hints: shown };
    clear(list);
    level.hints.slice(0, shown).forEach((hint) =>
      list.append(h("section", { class: "hint", testid: "hint-body" },
        h("h3", { tabindex: "-1" }, hint.title), blocks(hint.body))),
    );
    clear(controls);
    if (shown < level.hints.length - 1) {
      controls.append(h("button", { type: "button", class: "btn-secondary", onclick: () => reveal(shown + 1) },
        T.showLayer(level.hints[shown].title)));
    }
    if (shown < level.hints.length) {
      controls.append(h("button", { type: "button", class: "btn-secondary", onclick: () => reveal(level.hints.length) },
        T.showAnswer));
    }
    controls.append(backButton());
  };
  // 按下去的按鈕會消失，所以焦點移到新出現的第一則提示
  const reveal = (count) => {
    const first = shown;
    show(count);
    list.children[first].querySelector("h3").focus();
  };
  show(app.work.hints);
  return h(
    "section",
    { class: "view-panel", testid: "challenge", "aria-labelledby": "view-title" },
    h("h2", { id: "view-title", tabindex: "-1" }, T.challenge),
    blocks(level.challenge),
    list,
    controls,
  );
}

// ── 程式在做什麼、預期輸出 ──

function explainPanel(level) {
  return h(
    "section",
    { class: "view-panel", testid: "explain", "aria-labelledby": "view-title" },
    h("h2", { id: "view-title", tabindex: "-1" }, T.explain),
    h("div", { testid: "explain-body" }, blocks(level.explain)),
    h("h3", {}, T.output),
    outputBody(level),
    h("div", { class: "actions" }, h("button", { type: "button", class: "btn-primary",
      onclick: () => go({ view: "checks", focus: "view" }) }, T.checks), backButton()),
  );
}

// 要解決的問題：可能不只一段（例如第 3 關多一段「白話解釋 Token」），標題放在第一段前面
// 手機從步驟 2 起收成一行，點了才展開
function problemBox(level) {
  const parts = blocks(level.problem);
  if (problemFolded(app.step, MOBILE.matches)) {
    return h("details", { class: "problem", testid: "problem", open: app.problemOpen },
      h("summary", {}, T.problemFold), parts);
  }
  parts[0].prepend(h("strong", {}, T.problem));
  return h("div", { class: "problem", testid: "problem" }, parts);
}

// ── 手機：頁面最下面的「本關其他內容」 ──

function moreNav(level) {
  if (!MOBILE.matches) return null;
  const row = (view) => {
    const current = view === app.view;
    return h("li", {}, h(
      "button",
      { type: "button", "aria-current": current ? "page" : null, onclick: () => go({ view, focus: "view" }) },
      h("span", { class: "more-name", testid: "more-name" }, T[view]),
      current ? [" ", h("span", { class: "more-here", testid: "more-here" }, T.here)] : null,
    ));
  };
  return h(
    "nav",
    { class: "more", testid: "more", "aria-labelledby": "more-title" },
    h("h2", { id: "more-title" }, T.more),
    h("ul", {}, levelSections(level).map(row)),
  );
}

// ── 手機下方按鈕 ──

function mobileBar(level) {
  if (!MOBILE.matches || app.view !== "step") return null;
  const prev = h("button", { type: "button", class: "btn-secondary", disabled: app.step === 1,
    onclick: () => go({ step: app.step - 1, focus: "step" }) }, T.prev);
  const last = app.step === level.steps.length;
  const next = h("button", { type: "button", class: "btn-primary",
    onclick: () => (last ? go({ view: "explain", focus: "view" }) : go({ step: app.step + 1, focus: "step" })) },
  T.readNext);
  return h("div", { class: "mobile-bar", testid: "mobile-bar" }, prev, next);
}

// ── 整頁 ──

function notBuilt(root) {
  const title = `${T.levelLabel(app.n)}：${app.course.titles[String(app.n)] || MAP[app.n - 1]?.name || ""}`;
  append(root, [
    header(null, title),
    h(
      "main",
      { class: "page", "data-ready": "" },
      sideTitle(title),
      h("p", { role: "status" }, T.notBuilt),
      h("p", {}, h("a", { href: T.textbookUrl }, T.textbook), "　", h("a", { href: "./#map" }, T.allLevels)),
    ),
  ]);
}

// 打勾、切換主題會重畫整頁：重畫前先記住「要解決的問題」和「看預期輸出」現在開著還是收著；換步驟就重來
function rememberOpen(root) {
  const problem = root.querySelector("details.problem");
  const output = root.querySelector("details.step-output");
  if (problem) app.problemOpen = problem.open;
  if (output) app.outputOpen = output.open;
  if (app.drawnStep !== app.step) {
    app.problemOpen = false;
    app.outputOpen = false;
  }
  app.drawnStep = app.step;
}

// 重畫前先記住「我跟丟了」開著還是收著；做到一半的東西要不要留，由規則決定
function rememberWork(root) {
  const box = root.querySelector("details.lost");
  if (box) app.work = { ...app.work, open: box.open };
  app.work = keepWork(app.work, app.step, theme());
}

function render() {
  const root = document.getElementById("app");
  rememberOpen(root);
  rememberWork(root);
  clear(root);
  const level = getLevel(app.course, app.n);
  if (!level) {
    notBuilt(root);
    return;
  }
  document.title = `${T.levelTitle(app.n, level.title)}｜${T.site}`;
  save(P.setLast(app.state, theme(), app.n, app.step));
  const views = { step: stepPanel, explain: explainPanel, checks: checksPanel, break: breakPanel,
    errors: errorsPanel, challenge: challengePanel };
  const notices = h("div", { role: "status", testid: "notices", class: "notices", hidden: app.notices.length === 0 },
    app.notices.map((text) => h("p", {}, text)));
  app.notices = [];
  append(root, [
    header(level, T.levelTitle(app.n, level.title)),
    h(
      "main",
      { class: "page level", "data-ready": "" },
      app.storage ? null : h("p", { role: "status", class: "notice" }, T.noStorage),
      h(
        "div",
        { class: "layout" },
        sideNav(level),
        h(
          "div",
          { class: "content" },
          app.view === "step" ? problemBox(level) : null,
          notices,
          views[app.view](level),
          moreNav(level),
        ),
      ),
      mobileBar(level),
    ),
  ]);
  const target = app.focus === "step" ? "step-title" : app.focus === "view" ? "view-title" : null;
  if (target) {
    const el = document.getElementById(target);
    el.focus({ preventScroll: true });
    el.scrollIntoView({ behavior: scrollBehavior(), block: "start" });
  }
  app.focus = null;
}

export async function start() {
  const { state, available } = loadState();
  app.state = state;
  app.storage = available;
  const params = new URLSearchParams(window.location.search);
  app.n = Number.parseInt(params.get("n") || "1", 10) || 1;
  try {
    app.course = await loadCourse();
  } catch {
    document.getElementById("app").append(h("main", { "data-ready": "" }, h("p", { role: "alert" }, T.loadFailed)));
    return;
  }
  const level = getLevel(app.course, app.n);
  if (level) app.step = clampStep(level, params.get("step"));
  render();
  MOBILE.addEventListener("change", render);
}
