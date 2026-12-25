// 畫面小工具：用程式建立元素。文字一律當成純文字放進去（不用 innerHTML），內容裡的符號不會被當成網頁程式碼。

export const MOBILE = window.matchMedia("(max-width: 599px)");
export const TOUCH = window.matchMedia("(pointer: coarse)");   // 主要用手指操作：手機、平板

export function h(tag, attrs = {}, ...children) {
  const el = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (value === null || value === undefined || value === false) continue;
    if (key === "class") el.className = value;
    else if (key === "testid") el.dataset.testid = value;
    else if (key.startsWith("on")) el.addEventListener(key.slice(2), value);
    else if (key in el && typeof value !== "string") el[key] = value;
    else el.setAttribute(key, value === true ? "" : value);
  }
  append(el, children);
  return el;
}

export function append(el, children) {
  for (const child of children.flat(Infinity)) {
    if (child === null || child === undefined || child === false) continue;
    el.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return el;
}

export function clear(el) {
  el.replaceChildren();
  return el;
}

/** 放在按鈕下面的提示位置：平常看不到，也不佔空間。 */
export function noticeSlot() {
  return h("div", { role: "status", class: "notices notices-near", hidden: true });
}

/** 把提示寫在剛按的按鈕下面；被畫面邊緣或下方按鈕擋住時，捲到剛好看得到。 */
export function showNear(slot, text) {
  slot.hidden = false;
  clear(slot).append(h("p", {}, text));
  slot.scrollIntoView({ behavior: scrollBehavior(), block: "nearest" });
}

/** 系統設定「減少動態效果」時不捲動動畫。 */
export function scrollBehavior() {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth";
}
