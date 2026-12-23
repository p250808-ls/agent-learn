"""第 6 關：先測工具，再看 Claude 怎麼「要求」使用工具。"""
from anthropic import APIConnectionError, APIStatusError

from config import MODEL
from llm import MAX_TOKENS, NO_THINKING, client
from prompts import SYSTEM_PROMPT
from tools import TOOLS, execute_tool

print("一、自己呼叫工具")
print(execute_tool("check_stock", {"name": "保溫瓶"}))
print(execute_tool("check_stock", {"name": "雨傘"}))

print("\n二、請 Claude 決定")
try:
    message = client.messages.create(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": "保溫瓶還有貨嗎？"}],
        tools=TOOLS,
        thinking=NO_THINKING,
    )
    print("停止原因：", message.stop_reason)
    for block in message.content:
        if block.type == "text":
            print("文字內容：", block.text)
        if block.type == "tool_use":
            print("想用的工具：", block.name)
            print("想傳的參數：", block.input)
except APIConnectionError:
    print("連不上 Claude。離線練習請先執行 python mock_server.py；使用真正的 Claude 請檢查網路。")
except APIStatusError as error:
    print(f"Claude 回傳錯誤：{error.message}")
