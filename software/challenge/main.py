"""挑戰關：會改動資料的工具，要先經過人確認。"""
from anthropic import APIConnectionError, APIStatusError

import memory
from agent import run_agent

print("內部支援助手已啟動。輸入 clear 清空記憶，exit 離開。")
while True:
    question = input("\n你：").strip()
    if question.lower() == "exit":
        break
    if question.lower() == "clear":
        memory.clear()
        print("記憶已清空。")
        continue
    if not question:
        continue
    try:
        run_agent(question)
    except APIConnectionError:
        print("連不上 Claude。離線練習請先執行 python mock_server.py；使用真正的 Claude 請檢查網路。")
    except APIStatusError as error:
        print(f"Claude 回傳錯誤：{error.message}")
