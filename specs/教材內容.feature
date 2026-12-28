# language: zh-TW
# 草稿：網站怎麼從教材和完成版讀出內容（第 1、2 關樣板的範圍）。
# 依 docs/網站規格.md〈內容來源〉與 docs/UX設計.md 第 5、6 節擬稿，經使用者同意後才算數。

功能: 從教材和完成版產生關卡內容
  - 教材內容以 docs/專案一逐關教材.md 為準，網站不另外複製一份
  - 網站上的程式碼直接讀取 software/、shop/ 的完成版檔案
  - 每一步要看得到：步驟名稱、改哪個檔案、怎麼改、這段在做什麼、做完應該看到什麼

  場景大綱: 每一關有幾個步驟
    當 讀取第「<關卡>」關
    那麼 這一關有「<步驟數>」個步驟

    例子:
      | 關卡 | 步驟數 |
      | 1    | 7      |
      | 2    | 4      |
      | 3    | 4      |
      | 4    | 4      |
      | 5    | 3      |
      | 6    | 4      |
      | 7    | 4      |

  場景大綱: 步驟名稱與說明來自教材
    當 讀取第「<關卡>」關的步驟「<步驟>」
    那麼 步驟名稱是「<名稱>」
    而且 「這段在做什麼」開頭是「<做什麼開頭>」
    而且 「做完應該看到什麼」開頭是「<看到開頭>」

    例子:
      | 關卡 | 步驟 | 名稱             | 做什麼開頭             | 看到開頭                     |
      | 1    | 1    | 進入練習包資料夾 | 進入練習包資料夾       | 命令列顯示的路徑             |
      | 1    | 5    | 新增 config.py   | 從 .env 讀出金鑰       | 這一步還不用執行             |
      | 1    | 7    | 執行             | 執行主程式             | 出現下面「預期輸出」的 4 行  |
      | 2    | 1    | 啟動模擬伺服器   | 啟動離線模擬伺服器     | 這個視窗顯示                 |
      | 2    | 4    | 執行並輸入「你好」 | 第一次真的送出問題   | 出現下面「預期輸出」的回答   |
      | 3    | 1    | 新增 prompts.py  | 寫下系統提示詞         | 這一步還不用執行             |
      | 3    | 4    | 執行並連問兩題   | 確認角色設定有效       | 出現下面「預期輸出」的內容   |
      | 4    | 2    | 新增 agent.py    | 先讀出舊對話           | 這一步還不用執行             |
      | 4    | 4    | 執行兩次         | 確認程式關掉再開       | 第二次執行時                 |
      | 5    | 2    | 改 main.py 的一行 | 文字已經在 llm.py 邊收邊印 | 這一步還不用執行        |
      | 5    | 3    | 執行並觀察       | 確認文字是一段一段出現 | 出現下面「預期輸出」的內容   |
      | 6    | 1    | 新增 tools.py    | 寫好一個查詢工具       | 這一步還不用執行             |
      | 6    | 2    | 在 prompts.py 加第 4 條規則 | 要求 Claude 先查再回答 | 這一步還不用執行  |
      | 6    | 3    | 新增 try_tools.py | 先自己呼叫工具        | 這一步還不用執行             |
      | 6    | 4    | 執行 try_tools.py | 確認 Claude 只是「要求」使用工具 | 出現下面「預期輸出」的內容 |
      | 7    | 1    | 換掉 llm.py      | 送出問題時附上工具說明書 | 這一步還不用執行           |
      | 7    | 2    | 換掉 agent.py    | 這就是 Agent 迴圈      | 這一步還不用執行             |
      | 7    | 3    | 改 main.py 的兩個地方 | 讓主程式改用新的 Agent 迴圈 | 這一步還不用執行   |
      | 7    | 4    | 執行並問兩題     | 確認 Claude 會自己決定用工具 | 出現下面「預期輸出」的內容 |

  場景大綱: 程式碼框標出檔案路徑和改法
    當 讀取第「<關卡>」關的步驟「<步驟>」
    那麼 程式碼框的檔案是「<檔案>」
    而且 程式碼框的改法是「<改法>」

    例子:
      | 關卡 | 步驟 | 檔案               | 改法     |
      | 1    | 5    | my-agent/config.py | 新檔案   |
      | 1    | 6    | my-agent/main.py   | 新檔案   |
      | 2    | 2    | my-agent/llm.py    | 新檔案   |
      | 2    | 3    | my-agent/main.py   | 整份換掉 |
      | 3    | 1    | my-agent/prompts.py | 新檔案  |
      | 3    | 2    | my-agent/llm.py    | 整份換掉 |
      | 3    | 3    | my-agent/main.py   | 整份換掉 |
      | 4    | 1    | my-agent/memory.py | 新檔案   |
      | 4    | 2    | my-agent/agent.py  | 新檔案   |
      | 4    | 3    | my-agent/main.py   | 整份換掉 |
      | 5    | 1    | my-agent/llm.py    | 整份換掉 |
      | 5    | 2    | my-agent/main.py   | 只改這幾行 |
      | 6    | 1    | my-agent/tools.py  | 新檔案   |
      | 6    | 2    | my-agent/prompts.py | 只改這幾行 |
      | 6    | 3    | my-agent/try_tools.py | 新檔案 |
      | 7    | 1    | my-agent/llm.py    | 整份換掉 |
      | 7    | 2    | my-agent/agent.py  | 整份換掉 |
      | 7    | 3    | my-agent/main.py   | 只改這幾行 |

  場景大綱: 只有指令的步驟顯示 PowerShell 指令
    當 讀取第「<關卡>」關的步驟「<步驟>」
    那麼 這一步沒有程式碼框
    而且 指令是「<指令>」

    例子:
      | 關卡 | 步驟 | 指令                           |
      | 1    | 3    | Copy-Item .env.example .env    |
      | 2    | 1    | python mock_server.py          |

  場景大綱: 程式碼和完成版檔案完全相同
    假設 主題是「<主題>」
    當 讀取第「<關卡>」關的步驟「<步驟>」
    那麼 程式碼框的內容和「<完成版>」完全相同

    例子:
      | 主題     | 關卡 | 步驟 | 完成版                   |
      | 電商     | 1    | 5    | shop/level1/config.py    |
      | 電商     | 2    | 3    | shop/level2/main.py      |
      | 軟體公司 | 1    | 6    | software/level1/main.py  |
      | 軟體公司 | 2    | 2    | software/level2/llm.py   |
      | 電商     | 3    | 1    | shop/level3/prompts.py   |
      | 軟體公司 | 3    | 3    | software/level3/main.py  |
      | 電商     | 4    | 1    | shop/level4/memory.py    |
      | 軟體公司 | 4    | 3    | software/level4/main.py  |
      | 電商     | 5    | 1    | shop/level5/llm.py       |
      | 電商     | 6    | 1    | shop/level6/tools.py     |
      | 軟體公司 | 6    | 3    | software/level6/try_tools.py |
      | 電商     | 7    | 1    | shop/level7/llm.py       |
      | 軟體公司 | 7    | 2    | software/level7/agent.py |

  場景大綱: 「只改這幾行」改完會和完成版一樣
    假設 主題是「<主題>」
    當 讀取第「<關卡>」關的步驟「<步驟>」
    那麼 要找的那一行在「<改之前>」裡找得到
    而且 換上去的內容在「<完成版>」裡找得到

    例子:
      | 主題     | 關卡 | 步驟 | 改之前                     | 完成版                     |
      | 電商     | 5    | 2    | shop/level4/main.py        | shop/level5/main.py        |
      | 軟體公司 | 5    | 2    | software/level4/main.py    | software/level5/main.py    |
      | 電商     | 6    | 2    | shop/level5/prompts.py     | shop/level6/prompts.py     |
      | 軟體公司 | 6    | 2    | software/level5/prompts.py | software/level6/prompts.py |
      | 電商     | 7    | 3    | shop/level6/main.py        | shop/level7/main.py        |
      | 軟體公司 | 7    | 3    | software/level6/main.py    | software/level7/main.py    |

  場景大綱: 「我跟丟了」的第三個選擇
    當 讀取第「<關卡>」關的「我跟丟了」
    那麼 第三個選擇是「<選擇>」

    例子:
      | 關卡 | 選擇                                   |
      | 1    | 刪除 my-agent 後重做步驟 4              |
      | 2    | 下載第 1 關完成版                       |
      | 3    | 下載第 2 關完成版                       |
      | 4    | 下載第 3 關完成版                       |
      | 5    | 下載第 4 關完成版                       |
      | 6    | 下載第 5 關完成版                       |
      | 7    | 下載第 6 關完成版                       |

  場景大綱: 「我跟丟了」下載的完成版只有該主題的檔案
    假設 主題是「<主題>」
    當 準備第「<關卡>」關「我跟丟了」的下載檔
    那麼 下載檔裡的檔案是「<檔案>」

    例子:
      | 主題     | 關卡 | 檔案                |
      | 電商     | 2    | config.py、main.py  |
      | 軟體公司 | 2    | config.py、main.py  |
      | 電商     | 3    | config.py、llm.py、main.py |
      | 軟體公司 | 4    | config.py、llm.py、main.py、prompts.py |
      | 電商     | 5    | agent.py、config.py、llm.py、main.py、memory.py、prompts.py |
      | 軟體公司 | 6    | agent.py、config.py、llm.py、main.py、memory.py、prompts.py |
      | 電商     | 7    | agent.py、config.py、llm.py、main.py、memory.py、prompts.py、tools.py、try_tools.py |

  場景: 練習包不含完成版
    當 準備「下載練習包」的檔案
    那麼 下載檔裡的檔案是「agent-lab/.env.example、agent-lab/mock_server.py、agent-lab/requirements.txt」
