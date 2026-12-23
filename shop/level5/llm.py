"""負責和 Claude 溝通。"""
from anthropic import Anthropic

from config import API_KEY, BASE_URL, MODEL

client = Anthropic(api_key=API_KEY, base_url=BASE_URL)
MAX_TOKENS = 1000  # 一次回答最多幾個 Token，Claude 規定一定要填
NO_THINKING = {"type": "disabled"}  # 關閉思考模式，教學時流程比較單純


def get_text(message):
    """從回應的內容區塊中，取出文字部分。"""
    return "".join(block.text for block in message.content if block.type == "text")


def show_usage(usage):
    total = usage.input_tokens + usage.output_tokens
    print(f"[Token] 輸入 {usage.input_tokens}，輸出 {usage.output_tokens}，總計 {total}")


def call_model(messages, system):
    """送出訊息，邊收邊印，最後回傳完整文字。"""
    with client.messages.stream(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        system=system,
        messages=messages,
        thinking=NO_THINKING,
    ) as stream:
        for piece in stream.text_stream:
            print(piece, end="", flush=True)
        message = stream.get_final_message()
    print()
    show_usage(message.usage)
    return get_text(message)
