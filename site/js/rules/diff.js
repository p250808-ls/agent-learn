// 規則：「比對這一步」逐行比較使用者貼上的內容和完成版。只在瀏覽器裡算，不上傳。

function lines(text) {
  // 統一換行符號，並忽略檔案最後多出來的空行
  return text.replace(/\r\n?/g, "\n").replace(/\n+$/, "").split("\n");
}

/** 回傳不同的行：[{ line: 第幾行（從 1 開始）, yours: 你的內容, answer: 完成版內容 }] */
export function diffLines(yours, answer) {
  const a = lines(yours);
  const b = lines(answer);
  const result = [];
  for (let i = 0; i < Math.max(a.length, b.length); i += 1) {
    const mine = a[i] ?? "";
    const theirs = b[i] ?? "";
    if (mine.trimEnd() !== theirs.trimEnd()) result.push({ line: i + 1, yours: mine, answer: theirs });
  }
  return result;
}
