// 把教材裡的簡單 Markdown（段落、清單、`程式碼`、**粗體**、程式碼區塊）轉成畫面元素。
// 只產生元素和純文字，不解讀 HTML。

import { h } from "./dom.js";

const INLINE = /(`[^`]+`|\*\*[^*]+\*\*)/g;

export function inline(text) {
  return text.split(INLINE).filter(Boolean).map((part) => {
    if (part.startsWith("`") && part.endsWith("`") && part.length > 1) return h("code", {}, part.slice(1, -1));
    if (part.startsWith("**") && part.endsWith("**") && part.length > 3) return h("strong", {}, part.slice(2, -2));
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
    } else if (/^- /.test(line)) {
      const items = [];
      while (i < lines.length && /^- /.test(lines[i])) {
        items.push(h("li", {}, inline(lines[i].slice(2))));
        i += 1;
      }
      out.push(h("ul", {}, items));
    } else if (line.trim()) {
      const para = [];
      while (i < lines.length && lines[i].trim() && !/^\s*```/.test(lines[i]) && !/^- /.test(lines[i])) {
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
