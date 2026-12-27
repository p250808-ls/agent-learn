// 規則：「比對這一步」比較使用者貼上的內容和完成版。只在瀏覽器裡算，不上傳。
// 先把兩邊一樣的行對齊，再找不同：漏寫一行時，後面的行不會跟著變成「不同」。

/** 還沒貼上任何東西：完全沒有字，或只有空白的行。 */
export function isBlank(text) {
  return !text.trim();
}

function lines(text) {
  // 統一換行符號，並忽略檔案最後多出來的空行
  return text.replace(/\r\n?/g, "\n").replace(/\n+$/, "").split("\n");
}

/** 比對前先算好每一行的樣子：行尾的空白不算；pairs 是每兩個相鄰的字各出現幾次。 */
function prepare(line) {
  const text = line.trim();
  const pairs = new Map();
  for (let i = 0; i + 1 < text.length; i += 1) {
    const pair = text.slice(i, i + 2);
    pairs.set(pair, (pairs.get(pair) || 0) + 1);
  }
  return { line, end: line.trimEnd(), total: Math.max(text.length - 1, 0), pairs };
}

/** 兩行有一半以上的字連在一起出現過，就當成「同一行打錯字」，不是另一行。 */
function similar(a, b) {
  if (!a.total || !b.total) return false;
  let shared = 0;
  for (const [pair, count] of a.pairs) shared += Math.min(count, b.pairs.get(pair) || 0);
  return (2 * shared) / (a.total + b.total) >= 0.5;
}

/** 把兩行放在一起的代價：一樣 0，打錯字 1，完全不同 2（等於漏一行再多一行）。 */
function swap(a, b) {
  if (a.end === b.end) return 0;
  return similar(a, b) ? 1 : 2;
}

/**
 * 回傳不同的地方：[{ kind, line, yours, answer }]
 * kind：changed 不一樣、missing 漏了、extra 多了。line 從 1 開始；多出來的行在完成版裡沒有位置，所以是你的第幾行。
 */
export function diffLines(yours, answer) {
  const a = lines(yours).map(prepare);
  const b = lines(answer).map(prepare);
  // cost[i][j]：從你的第 i 行、完成版的第 j 行比到最後，最少要改多少；從後面往前算
  const cost = Array.from({ length: a.length + 1 }, () => new Int32Array(b.length + 1));
  const swaps = a.map((mine) => Uint8Array.from(b, (theirs) => swap(mine, theirs)));
  for (let i = a.length; i >= 0; i -= 1) {
    for (let j = b.length; j >= 0; j -= 1) {
      cost[i][j] = i === a.length || j === b.length
        ? a.length - i + b.length - j
        : Math.min(cost[i + 1][j + 1] + swaps[i][j], cost[i + 1][j] + 1, cost[i][j + 1] + 1);
    }
  }
  const result = [];
  let i = 0;
  let j = 0;
  while (i < a.length || j < b.length) {
    if (i < a.length && j < b.length && cost[i][j] === cost[i + 1][j + 1] + swaps[i][j]) {
      if (swaps[i][j]) result.push({ kind: "changed", line: j + 1, yours: a[i].line, answer: b[j].line });
      i += 1;
      j += 1;
    } else if (j < b.length && cost[i][j] === cost[i][j + 1] + 1) {
      result.push({ kind: "missing", line: j + 1, yours: null, answer: b[j].line });
      j += 1;
    } else {
      result.push({ kind: "extra", line: i + 1, yours: a[i].line, answer: null });
      i += 1;
    }
  }
  return result;
}

/** 這一行開頭空了幾格（Tab 算 4 格）；換行後接續的部分要比它多縮排。 */
export function indentOf(line) {
  return line.match(/^[ \t]*/)[0].replace(/\t/g, "    ").length;
}
