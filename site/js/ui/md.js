// 把教材裡的簡單 Markdown（段落、清單、表格、`程式碼`、**粗體**、程式碼區塊）轉成畫面元素。
// 只產生元素和純文字，不解讀 HTML。

import { h, MOBILE } from "./dom.js";
import { T } from "../text.js";

const INLINE = /(`[^`]+`|\*\*[^*]+\*\*)/g;

export function inline(text) {
  return text.split(INLINE).filter(Boolean).map((part) => {
    if (part.startsWith("`") && part.endsWith("`") && part.length > 1) return h("code", {}, part.slice(1, -1));
    // 粗體裡也可以有 `程式碼`（例如第 3 關「不放進 `messages`」）
    if (part.startsWith("**") && part.endsWith("**") && part.length > 3) return h("strong", {}, inline(part.slice(2, -2)));
    return part;
  });
}

export function blocks(text) {
  const out = [];
  const lines = text.replace(/\r\n?/g, "\n").split("\n");
  let i = 0;
  while (i < lines.length) {
    const line = lines[i];
    if (/^\s*```/.test(line)) {
      const indent = line.match(/^\s*/)[0].length;
      const code = [];
      i += 1;
      while (i < lines.length && !/^\s*```/.test(lines[i])) {
        code.push(lines[i].slice(Math.min(indent, lines[i].match(/^\s*/)[0].length)));
        i += 1;
      }
      out.push(h("pre", { class: "md-pre", tabindex: "0" }, h("code", {}, code.join("\n"))));
      i += 1;
    } else if (/^\|/.test(line)) {
      const rows = [];
      while (i < lines.length && /^\|/.test(lines[i])) {
        rows.push(cells(lines[i]));
        i += 1;
      }
      out.push(table(rows));
    } else if (/^- /.test(line)) {
      const items = [];
      while (i < lines.length && /^- /.test(lines[i])) {
        items.push(h("li", {}, inline(lines[i].slice(2))));
        i += 1;
      }
      out.push(h("ul", {}, items));
    } else if (line.trim()) {
      const para = [];
      while (i < lines.length && lines[i].trim() && !/^\s*```/.test(lines[i]) && !/^(- |\|)/.test(lines[i])) {
        para.push(lines[i].trim());
        i += 1;
      }
      out.push(h("p", {}, inline(para.join(""))));
    } else {
      i += 1;
    }
  }
  return out;
}

// 「| a | b |」一列切成格子
function cells(line) {
  return line.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((cell) => cell.trim());
}

// 第一列是標題，第二列是「---」分隔線，之後是內容
// cards：手機太窄、表格會擠壞時，改成一列一張卡片，每格前面寫欄位名稱
export function table(rows, label = T.table, cards = false) {
  const [head, , ...body] = rows;
  if (cards) {
    return h("ul", { class: "cards", testid: "cards", "aria-label": label }, body.map((row) =>
      h("li", {}, h("dl", {}, row.map((text, i) => [h("dt", {}, inline(head[i])), h("dd", {}, inline(text))])))));
  }
  return h(
    "div",
    { class: "table-wrap", tabindex: "0", role: "region", "aria-label": label },
    h(
      "table",
      {},
      h("thead", {}, h("tr", {}, head.map((text) => h("th", { scope: "col" }, inline(text))))),
      h("tbody", {}, body.map((row) => h("tr", {}, row.map((text) => h("td", {}, inline(text)))))),
    ),
  );
}
