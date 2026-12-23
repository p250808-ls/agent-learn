"""第 2 關：問一個問題，得到一個回答。"""
from anthropic import APIConnectionError, APIStatusError

from llm import call_model

question = input("你：").strip()
messages = [{"role": "user", "content": question}]
try:
    print("助手：", call_model(messages))
except APIConnectionError:
    print("連不上 Claude。離線練習請先執行 python mock_server.py；使用真正的 Claude 請檢查網路。")
except APIStatusError as error:
    print(f"Claude 回傳錯誤：{error.message}")
