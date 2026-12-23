"""第 3 關：連續提問（還沒有記憶）。"""
from anthropic import APIConnectionError, APIStatusError

from llm import call_model
from prompts import SYSTEM_PROMPT

print("內部支援助手已啟動，輸入 exit 離開。")
while True:
    question = input("\n你：").strip()
    if question.lower() == "exit":
        break
    if not question:
        continue
    messages = [{"role": "user", "content": question}]
    try:
        print("助手：", call_model(messages, SYSTEM_PROMPT))
    except APIConnectionError:
        print("連不上 Claude。離線練習請先執行 python mock_server.py；使用真正的 Claude 請檢查網路。")
    except APIStatusError as error:
        print(f"Claude 回傳錯誤：{error.message}")
