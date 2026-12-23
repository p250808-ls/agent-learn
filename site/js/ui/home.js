// 畫面：首頁。主要按鈕、關卡地圖的標示都由 rules/progress.js 算出來，這裡只負責顯示。

import { loadCourse, stepCount } from "../rules/course.js";
import * as P from "../rules/progress.js";
import { loadState, saveState } from "../store.js";
import { MAP, T, THEMES } from "../text.js";
import { append, clear, h } from "./dom.js";

const app = { course: null, state: null, storage: true };

function theme() {
  return P.currentTheme(app.state);
}

function stepName(level, step) {
  const data = app.course.levels[String(level)];
  return data ? data.steps[step - 1].name : "";
}

function hero() {
  const action = P.primaryAction(app.state, theme());
  const options = Object.entries(THEMES).map(([name, info]) =>
    h(
      "button",
      {
        type: "button",
        class: "theme-card",
        "data-theme-option": name,
        "aria-pressed": String(name === theme()),
        onclick: () => {
          app.state = { ...app.state, theme: name };
          saveState(app.state);
          render();
        },
      },
      h("span", { class: "theme-name" }, name),
      h("span", { class: "theme-sub" }, info.sub),
    ),
  );
  return h(
    "div",
    { class: "hero-text" },
    h("h1", { class: "hero-title" }, T.heroTitle),
    h("p", {}, T.heroText),
    h("fieldset", { class: "themes" }, h("legend", {}, T.chooseTheme), h("div", { class: "theme-row" }, options)),
    h(
      "div",
      { class: "primary-row" },
      h(
        "a",
        { class: "btn-primary", testid: "primary", href: `level.html?n=${action.level}&step=${action.step}` },
        action.resume ? T.resume(action.level) : T.start,
      ),
      h(
        "span",
        { class: "primary-note", testid: "primary-note" },
        action.resume ? T.resumeNote(action.step, stepName(action.level, action.step)) : T.startNote,
      ),
    ),
    h("p", { class: "pack" }, h("a", { href: app.course.pack, download: "" }, T.pack), "　", T.packNote),
  );
}

function demo() {
  const roles = { 使用者: "user", Claude: "claude", Python: "python" };
  return h(
    "section",
    { class: "demo", testid: "demo", "aria-labelledby": "demo-title" },
    h("h2", { id: "demo-title" }, T.demoTitle),
    THEMES[theme()].demo.map(([who, text]) =>
      h("p", { class: "msg" }, h("span", { class: `who who-${roles[who]}` }, who),
        h("span", { testid: "demo-text" }, text)),
    ),
  );
}

function map() {
  const items = MAP.map(({ n, name, gain }) => {
    const status = P.levelStatus(app.state, theme(), n, stepCount(app.course, n));
    const label = status === "done" ? T.statusDone : status === "current" ? T.statusCurrent : "";
    return h(
      "li",
      { class: `map-item is-${status}` },
      h(
        "a",
        { href: `level.html?n=${n}`, "data-level": String(n) },
        h("span", { class: "map-stitch", "aria-hidden": "true" }),
        h("span", { class: "map-label" }, T.levelLabel(n), label ? h("span", { "data-status": "" }, label) : null),
        h("span", { class: "map-name", "data-name": "" }, name),
        h("span", { class: "map-gain" }, gain),
      ),
    );
  });
  return h(
    "section",
    { id: "map", class: "map", "aria-labelledby": "map-title" },
    h("div", { class: "map-head" }, h("h2", { id: "map-title" }, T.mapTitle), h("p", {}, T.mapNote)),
    h("ol", { testid: "level-map", class: "map-list" }, items),
  );
}

function render() {
  const root = clear(document.getElementById("app"));
  append(root, [
    h(
      "header",
      { class: "home-bar" },
      h("a", { href: "./", class: "home-brand" }, T.site),
      h("nav", { "aria-label": "主選單" }, h("a", { href: "#map" }, T.mapTitle)),
    ),
    h(
      "main",
      { class: "page home", "data-ready": "" },
      app.storage ? null : h("p", { role: "status", class: "notice" }, T.noStorage),
      h("section", { class: "hero" }, hero(), demo()),
      map(),
    ),
    h(
      "footer",
      { class: "foot" },
      h(
        "div",
        { class: "foot-inner" },
        h("span", {}, T.footerAuthor),
        h("span", {}, T.footerLocal),
        h("p", { class: "foot-credit" }, T.creditBefore, h("a", { href: T.creditUrl }, T.creditLink), T.creditAfter),
      ),
    ),
  ]);
}

export async function start() {
  const { state, available } = loadState();
  app.state = state;
  app.storage = available;
  try {
    app.course = await loadCourse();
  } catch {
    document.getElementById("app").append(h("main", { "data-ready": "" }, h("p", { role: "alert" }, T.loadFailed)));
    return;
  }
  render();
}
