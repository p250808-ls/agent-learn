// 元件：程式碼框（檔案路徑、改法、複製按鈕）與指令框。

import { T } from "../text.js";
import { h } from "./dom.js";

const COPIED_MS = 2000;

function selectAll(pre) {
  const range = document.createRange();
  range.selectNodeContents(pre);
  const selection = window.getSelection();
  selection.removeAllRanges();
  selection.addRange(range);
}

function copyButton(pre, notify) {
  const button = h("button", { type: "button", class: "btn-copy", testid: "copy" }, T.copy);
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(pre.textContent);
      button.textContent = T.copied;
      setTimeout(() => {
        button.textContent = T.copy;
      }, COPIED_MS);
    } catch {
      selectAll(pre);
      notify(T.copyFailed);
    }
  });
  return button;
}

export function lineCount(code) {
  return code.replace(/\n+$/, "").split("\n").length;
}

/** 程式碼框。手機先收合（open = false），電腦展開。 */
export function codeBox({ code, file, change, open, notify }) {
  const pre = h("pre", { class: "code-pre", tabindex: "0", testid: "code-text" }, code.replace(/\n+$/, ""));
  return h(
    "details",
    { class: "codebox", testid: "code", open },
    h("summary", { class: "code-toggle", testid: "code-toggle" }, T.showCode(lineCount(code))),
    h(
      "div",
      { class: "code-head", testid: "code-head" },
      h("span", { class: "code-file" }, file),
      h("span", { class: "code-change" }, change),
      copyButton(pre, notify),
    ),
    pre,
  );
}

/** 「只改這幾行」：上面是要找的那一行，下面是換上去的內容；複製按鈕只複製要換上去的。 */
export function editBox({ step, open, notify }) {
  const pre = h("pre", { class: "code-pre", tabindex: "0", testid: "code-text" }, step.new);
  return h(
    "details",
    { class: "codebox", testid: "code", open },
    h("summary", { class: "code-toggle", testid: "code-toggle" }, T.showCode(lineCount(step.new))),
    h(
      "div",
      { class: "code-head", testid: "code-head" },
      h("span", { class: "code-file" }, step.file),
      h("span", { class: "code-change" }, step.change),
      copyButton(pre, notify),
    ),
    h("p", { class: "code-label" }, T.findLine),
    h("pre", { class: "code-pre code-old", tabindex: "0", testid: "code-old" }, step.old),
    h("p", { class: "code-label" }, T.replaceWith),
    pre,
  );
}

/** 指令框（PowerShell）：一律展開，指令短，手機也看得到。 */
export function commandBox({ command, notify }) {
  const pre = h("pre", { class: "code-pre", tabindex: "0", testid: "command-text" }, command);
  return h(
    "div",
    { class: "codebox" },
    h("div", { class: "code-head" }, h("span", { class: "code-file" }, T.command), copyButton(pre, notify)),
    pre,
  );
}
