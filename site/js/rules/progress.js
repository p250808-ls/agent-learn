// 規則：進度怎麼記、怎麼算。不碰畫面，也不直接碰瀏覽器儲存（交給 store.js）。
// 每個主題的進度分開記：打勾的步驟、完成檢查、上次停的位置。

export const DEFAULT_THEME = "電商";

export function emptyState() {
  return { theme: null, themes: {}, mobileNoticeShown: false };
}

/** 讀進來的資料不完整或格式不對時，補成可用的樣子（壞掉的資料不讓網站整個不能用）。 */
export function normalize(raw) {
  const state = emptyState();
  if (!raw || typeof raw !== "object") return state;
  if (typeof raw.theme === "string") state.theme = raw.theme;
  if (raw.themes && typeof raw.themes === "object") state.themes = raw.themes;
  state.mobileNoticeShown = raw.mobileNoticeShown === true;
  return state;
}

export function currentTheme(state) {
  return state.theme || DEFAULT_THEME;
}

function themeData(state, theme) {
  const data = state.themes[theme] || {};
  return { done: data.done || {}, checks: data.checks || {}, last: data.last || null };
}

function withTheme(state, theme, change) {
  const data = themeData(state, theme);
  change(data);
  return { ...state, themes: { ...state.themes, [theme]: data } };
}

export function hasProgress(state, theme) {
  const data = themeData(state, theme);
  return data.last !== null || Object.values(data.done).some((steps) => steps.length > 0);
}

export function isDone(state, theme, level, step) {
  return (themeData(state, theme).done[level] || []).includes(step);
}

export function setDone(state, theme, level, step, done) {
  return withTheme(state, theme, (data) => {
    const steps = (data.done[level] || []).filter((s) => s !== step);
    if (done) steps.push(step);
    data.done = { ...data.done, [level]: steps.sort((a, b) => a - b) };
  });
}

export function setLast(state, theme, level, step) {
  return withTheme(state, theme, (data) => {
    data.last = { level, step };
  });
}

export function last(state, theme) {
  return themeData(state, theme).last;
}

export function checked(state, theme, level) {
  return themeData(state, theme).checks[level] || [];
}

export function setChecked(state, theme, level, index, on) {
  return withTheme(state, theme, (data) => {
    const items = (data.checks[level] || []).filter((i) => i !== index);
    if (on) items.push(index);
    data.checks = { ...data.checks, [level]: items.sort((a, b) => a - b) };
  });
}

/** 這一關完成了幾步。 */
export function doneCount(state, theme, level, total) {
  return stitchStates(state, theme, level, total, null).filter((s) => s === "done").length;
}

/**
 * 針腳進度：每一步是 current（現在這一步）、done（已完成）或 todo（還沒做）。
 * 現在這一步打勾後還是 current，才看得出人在哪裡；看其他內容時沒有「現在這一步」，current 傳 null。
 */
export function stitchStates(state, theme, level, total, current) {
  return Array.from({ length: total }, (_, i) => {
    if (i + 1 === current) return "current";
    return isDone(state, theme, level, i + 1) ? "done" : "todo";
  });
}

/** 關卡地圖的標示：全部步驟都打勾是「完成」，上次停在這一關是「進行中」，其他沒有標示。 */
export function levelStatus(state, theme, level, stepCount) {
  const done = themeData(state, theme).done[level] || [];
  if (stepCount > 0 && done.length >= stepCount) return "done";
  const position = last(state, theme);
  if (position && position.level === level) return "current";
  return "none";
}

/** 首頁的主要按鈕：沒來過就「開始第 1 關」，來過就回到上次停的地方。 */
export function primaryAction(state, theme) {
  const position = last(state, theme);
  if (!position) return { resume: false, level: 1, step: 1 };
  return { resume: true, level: position.level, step: position.step };
}

/** 完成檢查還差幾項。 */
export function checksLeft(state, theme, level, total) {
  return total - checked(state, theme, level).length;
}
