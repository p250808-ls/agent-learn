# Agent 實戰練習包（Claude 版）

兩個主題（軟體公司、電商），各 8 關加 1 個挑戰。預設離線練習，不需要金鑰。

- 想學習：從 `docs/專案一逐關教材.md` 開始。
- 要做成網站：把 `docs/網站規格.md` 交給 Claude Code。

| 位置 | 內容 |
| --- | --- |
| `software/`、`shop/` | 兩個主題各關的完成版；某一關的起始碼就是上一關的完成版 |
| `mock_server.py` | 離線模擬伺服器，用關鍵字規則回應，不是 AI |
| `verify.py` | 自動檢查所有完成版 |
| `docs/範例訊息_*.json` | 第 8 關實際產生的訊息紀錄，供網站模擬器使用 |

## 快速檢查

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python verify.py
```

最後一行應顯示「全部通過」。

程式在 Linux、Python 3.13、anthropic 2.25.0 搭配離線模擬伺服器測試通過；尚未用真正的 Claude API 金鑰與 Windows 實測。

AI程式設計者 張司憲
