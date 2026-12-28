// 規則：從建置好的教材資料（data/course.json）找出某一關、某一步。

export async function loadCourse(fetchFn = fetch) {
  const response = await fetchFn("data/course.json");
  if (!response.ok) throw new Error(`course.json ${response.status}`);
  return response.json();
}

export function getLevel(course, n) {
  return course.levels[String(n)] || null;
}

/** 網址上的步驟編號超出範圍時，拉回到第一步或最後一步。 */
export function clampStep(level, step) {
  const total = level.steps.length;
  const n = Number.parseInt(step, 10);
  if (Number.isNaN(n) || n < 1) return 1;
  return Math.min(n, total);
}

export function stepCount(course, n) {
  const level = getLevel(course, n);
  return level ? level.steps.length : 0;
}

/** 「本關其他內容」的項目，照這個順序列出；電腦的左欄和手機的頁面最下面用同一份。教材沒寫「動手弄壞它」就不列。 */
export function levelSections(level) {
  return ["explain", "checks", ...(level.break_it ? ["break"] : []), "errors", "challenge"];
}

/** 「要解決的問題」要不要收合：手機只有步驟 1 直接展開，之後收成一行；其他寬度一律展開。 */
export function problemFolded(step, mobile) {
  return mobile && step > 1;
}

/** 這一步顯示的程式碼：依主題取完成版的內容。 */
export function stepCode(step, theme) {
  return step.code ? step.code[theme] : null;
}

/** 「只改這幾行」的每一處：要找的內容，和這個主題要換上去的內容。 */
export function stepEdits(step, theme) {
  return (step.edits || []).map((edit) => ({ old: edit.old, code: edit.new[theme] }));
}

/** 這個主題的預期輸出。 */
export function levelOutput(level, theme) {
  return level.output[theme];
}

/** 預期輸出要不要直接放在這一步：每一關的最後一步都是執行，做完就要對照結果。 */
export function showsOutput(level, step) {
  return step === level.steps.length;
}

/** 這個主題「從本關起點重來」的下載檔。 */
export function restartFile(level, theme) {
  return level.restart[theme];
}

/** 「我跟丟了」第三個選擇在畫面上的名稱：第 1 關直接寫要做的事，其他關寫「從本關起點重來」。 */
export function restartLabel(level, restartText) {
  return level.number === 1 ? level.lost[2] : restartText;
}
