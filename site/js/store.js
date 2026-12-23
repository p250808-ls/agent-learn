// 進度存在這台裝置的瀏覽器（localStorage）。瀏覽器不讓存時不出錯，只回報「無法儲存」。

import { emptyState, normalize } from "./rules/progress.js";

const KEY = "agent-learn:v1";

export function loadState() {
  try {
    const text = window.localStorage.getItem(KEY);
    return { state: normalize(text ? JSON.parse(text) : null), available: true };
  } catch {
    return { state: emptyState(), available: false };
  }
}

export function saveState(state) {
  try {
    window.localStorage.setItem(KEY, JSON.stringify(state));
    return true;
  } catch {
    return false;
  }
}
