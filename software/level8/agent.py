"""Agent 迴圈：Claude 決定要用什麼工具，Python 負責執行。"""
import json

import memory
from llm import call_model
from prompts import SYSTEM_PROMPT
from tools import TOOLS, execute_tool

MAX_STEPS = 5  # 最多問 Claude 幾次，避免停不下來


def run_agent(question):
    history = memory.load()
    history.append({"role": "user", "content": question})

    for step in range(1, MAX_STEPS + 1):
        message = call_model(history, SYSTEM_PROMPT, TOOLS)
        # 把 Claude 的回應原樣加入歷史（轉成字典才能存成 JSON）
        blocks = [block.model_dump(mode="json", exclude_none=True) for block in message.content]
        history.append({"role": "assistant", "content": blocks})

        if message.stop_reason == "end_turn":
            memory.save(history)
            return
        if message.stop_reason != "tool_use":
            print(f"回答沒有正常結束（{message.stop_reason}），這次對話不存檔。")
            return

        results = []
        for block in message.content:
            if block.type != "tool_use":
                continue
            print(f"[第 {step} 步] 呼叫工具 {block.name}，參數 {block.input}")
            result = execute_tool(block.name, block.input)
            print(f"[第 {step} 步] 工具結果 {result}")
            results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": json.dumps(result, ensure_ascii=False),
                "is_error": not result["success"],
            })
        history.append({"role": "user", "content": results})

    print("已達步數上限，這次對話不存檔。")
