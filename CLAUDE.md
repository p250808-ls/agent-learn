# Agent 實戰練習包與學習網站（CLAUDE.md）

> 這是「AI 開發守門員」起手包的專案規則。
> 這個檔案寫的是「拜託 AI 遵守」的規則；真正不能破的，另外用 `.claude/settings.json` 強制。

## 這個專案在做什麼

給會一點 Python、沒做過 Agent 的人自學：一套 Claude Agent 練習包（軟體公司、電商兩個主題，8 關加挑戰關），加上一個靜態教學網站，讓人在自己電腦上做出會用工具的 Agent，並說得出它怎麼運作。

## 使用者

使用者**不會寫程式**：程式、測試、部署都由你（AI）負責；使用者只寫中文規格、看中文報表、決定合併。
跟使用者說話用繁體中文白話，不要假設他看得懂程式碼。

## 最重要的規則：規格是合約，不能為了過測試去改

1. `specs/*.feature` 由使用者決定。不可以為了讓測試通過而修改預期結果、刪除場景或例子列。
   - 使用者口述要加的場景，可以幫忙寫進檔案，寫完請他確認。
   - 認為規格有錯或互相矛盾：停下來，用白話指出是哪兩個場景、為什麼，由使用者決定。
2. 不可以削弱自動關卡：不可以降低覆蓋率門檻、跳過或刪除測試、拿掉 CI 的檢查步驟、修改 `.claude/` 或這個檔案。
   真的過不了，說明原因，由使用者決定。
3. 改這些檔案時會跳出確認視窗；這是預期的，不要想辦法繞過（例如換別的指令改檔案）。

## 畫面與使用體驗（避免之後大改）

- 本專案畫面的定案來源是 `docs/UX設計.md`（流程、互動、視覺規則）和 `docs/ux/畫面/`（定案圖）。
  外觀以 `docs/ux/畫面/` 的 PNG 為準，行為以 `docs/UX設計.md` 第 5、6 節為準。
  這兩處由使用者決定，跟規格一樣不能自己改；覺得設計有問題（例如少了錯誤狀態），停下來用白話說明，由使用者決定。
- 本專案不使用 `ux/設計.json` 和設計工作台。畫面行為寫在 `specs/畫面.feature`，依 `docs/UX設計.md` 第 5、6 節擬稿，
  經使用者同意後才算數。
- `docs/ux/畫面/` 的 HTML 只是靜態參考檔，不可以直接當正式網站；要拆成可重複使用的元件，顏色設成共用變數。
- 還沒有定案圖的頁面，先用 `docs/UX設計.md` 第 7 節的元件做一張靜態畫面，經使用者同意後才寫互動。
- **規則程式和畫面程式分開**：進度計算、主題切換、答案判斷這類規則不准寫在畫面裡，畫面只負責呼叫規則、顯示結果。
- 按鈕、提示、錯誤訊息等介面文字集中在一個文案檔；教材內容和程式碼直接讀取 `docs/`、`software/`、`shop/`，
  不可以另外複製一份。
- `docs/UX設計.md` 第 6 節列出的每一種狀態（平常、完成、出問題）都要做出來，不可以省略。
- 改畫面時，規則規格必須照樣全綠；規則規格變紅，代表改畫面動到了規則，要先停下來說明。
- 有畫面的專案，E2E 要包含無障礙檢查（axe），沒有「嚴重」或「重大」等級的問題才算通過。
- 每個有畫面的 PR，照 `docs/UX設計.md` 第 9 節檢查表檢查，附電腦與手機截圖，並寫出和定案圖的差異。

## 每次修改的流程

1. 在新分支工作，不直接改 `main`。
2. 新功能或修 bug：先確認對應的場景存在而且是紅的，再寫程式。修 bug 時，先把 bug 寫成場景，請使用者確認。
3. 規格裡有還沒接上的句子：`tests/` 平常是鎖住的，先請使用者在訊息開頭打 `#解鎖測試`（只解鎖那一輪），再在 `tests/` 補步驟。
   被測試鎖擋下時要停下來請使用者解鎖，不可以改用腳本或其他指令繞過。
   步驟只負責把引號「」裡的字拿去比對，預期值一律從規格傳進來。
   步驟比對一律用 `assert`：值不對時要是比對沒過，不可以是報錯（例如先把預期值轉成日期或選項，轉不過去就報錯）；
   規格變異測試只把比對沒過算成抓到，報錯會被列為沒辦法檢查。
   「」裡放的是檔名、路徑這類輸入、不是預期答案時，不要為了變成 assert 先加「存在」檢查；讓它報錯、列為沒辦法檢查就好。
4. 測試不可以連真的外部服務（資料庫、LINE、網路、電腦時鐘）：用假的物件，日期由規格的「假設 今天是……」決定。
5. 每次改完跑全部檢查，並把中文報表貼給使用者。只說「測試通過了」不夠。
6. 全部檢查通過後，照下面的〈審查流程〉請審查員看過。
7. 推上 GitHub、開 PR；PR 說明用白話寫「這次新增或改變了哪些行為、對應哪些場景」，並附上審查結果。
8. 開 PR 前執行 `/security-review`（Claude 資安審查），把結果用白話寫進 PR 說明；有問題先修好，修不了就告訴使用者。
   CI 的「資安檢查」（套件漏洞、金鑰掃描）和 ruff 資安規則（S）也要全綠；不可以為了過關加 `# noqa`，真的是誤報要寫出原因。

## 審查流程（開 PR 前）

1. 呼叫 `reviewer` 子代理（`.claude/agents/reviewer.md`）審查。只告訴它這次的任務和對應的規格，不要替自己的寫法辯護。
2. 🔴 必修全部修好、重跑檢查後，再請它審一次。最多審 2 輪；還有 🔴 就停下來，用白話告訴使用者卡在哪裡。
3. 把審查員的報告原文給使用者看，不要只給摘要。🟡 建議不擋，由使用者決定要不要做。
4. 不同意審查員的意見時，寫出理由，由使用者決定；不可以自己跳過 🔴。
5. 不可以自己修改 `reviewer.md` 讓審查變鬆。審查通過不等於同意合併，合併由使用者決定。
6. 這次有改到網站畫面時，再呼叫 `design-reviewer` 子代理（`.claude/agents/design-reviewer.md`）。
   先準備好它要的截圖，放在專案以外的暫存資料夾。
   🔴 修好後再審一次，最多 2 輪；還有 🔴 就停下來問使用者。
   原本就有的差異列為待辦，不擋這次的 PR。報告原文和它挑的圖都要給使用者看。
   不可以自己修改 `design-reviewer.md` 讓審查變鬆。

## 指令

```bash
uv run --no-project --with-requirements requirements.txt python verify.py   # 練習程式全部完成版（34 項）
uv run --group dev ruff check .                                                 # 含資安規則（S）
uv export --all-groups --no-hashes --no-emit-project -o all-requirements.txt && uvx pip-audit -r all-requirements.txt -r requirements.txt   # 套件漏洞
uv run --group dev pytest --cov --cov-report=term --cov-report=json:coverage.json \
    --cucumberjson=report.json --junitxml=report.xml
uv run --group dev --group mutation mutmut run && uv run --group mutation mutmut export-cicd-stats
uv run --group dev python tools/spec_mutation.py --out spec-mutation.json      # 規格變異測試
uv run --no-project python tools/report.py report.json --junit report.xml \
    --mutation mutants/mutmut-cicd-stats.json --coverage-json coverage.json --spec-mutation spec-mutation.json
```

變異測試有「沒抓到」的時候：先用白話告訴使用者「哪個行為改壞了也沒人發現」，建議補哪一句規格，由使用者決定。
規格變異測試（故意改掉規格「」裡的預期值）有「沒抓到」的時候：代表那一句的步驟沒有真的在比對這個值，
要修的是步驟，不是規格；先用白話說明是哪一句，再修。

## 結構

- `docs/UX設計.md`、`docs/網站規格.md`、`docs/ux/`：網站規格與畫面的定案來源（使用者的）
- `specs/`：規格（使用者的），包含 `specs/畫面.feature`
- `tests/`：步驟定義與單元測試（你的）
- `app/`：程式（你的）。如果改了資料夾名稱，記得同步 pyproject.toml 的 coverage 和 mutmut 設定，並先問使用者。
- `software/`、`shop/`：兩個主題各關的完成版（教材的一部分）；`mock_server.py`：離線模擬伺服器；
  `verify.py`：檢查所有完成版。改了練習程式要重跑 `verify.py`，並同步更新教材的預期輸出。
- `docs/`：網站規格、UX 設計、逐關教材與範例訊息
- `.claude/agents/reviewer.md`：審查員，開 PR 前檢查這次的改動，並用白話說明模組
- `.claude/agents/design-reviewer.md`：畫面審查員，有改到畫面時，拿截圖和定案圖比對
- `tools/report.py`：中文報表；`tools/spec_mutation.py`：規格變異測試；`.github/workflows/ci.yml`：自動關卡
