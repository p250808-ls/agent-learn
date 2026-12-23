"""組合上下文：歷史 + 這次的問題，並附上系統提示詞。"""
import memory
from llm import call_model
from prompts import SYSTEM_PROMPT


def reply(question):
    history = memory.load()
    history.append({"role": "user", "content": question})

    answer = call_model(history, SYSTEM_PROMPT)

    if answer:  # 成功拿到回答才存檔
        history.append({"role": "assistant", "content": answer})
        memory.save(history)
    return answer
