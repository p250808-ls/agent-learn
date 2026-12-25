// 規則：在「我跟丟了」和小挑戰裡做到一半的東西，什麼時候留著、什麼時候清空。
// 只放在這一頁的記憶體裡：不存進瀏覽器，也不上傳（使用者可能貼錯東西）。

/** 還沒開始的樣子。area：打開的是哪個選擇；text：貼上的內容；compared：按「比對」當時的內容；hints：看到第幾層提示。 */
export const NO_WORK = { place: null, theme: null, open: false, area: null, text: "", compared: null, hints: 0 };

/** 重畫頁面時要留下什麼：換到別的步驟就清空；只換主題時留著貼上的內容，但清掉比對結果（完成版不同了）。 */
export function keepWork(work, place, theme) {
  if (work.place !== place) return { ...NO_WORK, place, theme };
  if (work.theme !== theme) return { ...work, theme, compared: null };
  return work;
}
