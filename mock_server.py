"""離線模擬伺服器：模仿 Claude 的 Messages API，讓你不用金鑰也能練習。

它不是 AI，只用關鍵字規則產生回應。用途是看懂訊息怎麼流動。
執行：python mock_server.py （停止：Ctrl+C）
"""
import json
import re
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = 8765
SERVICES = ["付款 API", "登入服務", "報表系統"]
PRODUCTS = ["保溫瓶", "帆布袋", "藍牙喇叭"]
LABELS = {
    "name": "名稱", "status": "狀態", "note": "說明", "stock": "庫存",
    "price": "價格", "ticket_id": "工單", "title": "主旨", "owner": "負責人",
    "order_id": "訂單", "item": "商品", "eta": "預計送達", "request_id": "申請編號",
}


def find_calls(text, names):
    """用關鍵字決定要呼叫哪些工具，回傳 [(工具名稱, 參數)]。"""
    calls = []
    order = re.search(r"([A-Z]\d{4})", text)
    if "create_return" in names and order and "退貨" in text:
        return [("create_return", {"order_id": order[1], "reason": "使用者要求退貨"})]
    if "create_ticket" in names and re.search(r"(建立|開)(一張)?工單", text):
        return [("create_ticket", {"title": re.split(r"[：:]", text)[-1].strip()})]
    if "get_service_status" in names:
        compact = text.replace(" ", "").upper()
        hits = [s for s in SERVICES if s.replace(" ", "").upper() in compact]
        if not hits:
            m = re.search(r"([\u4e00-\u9fff]{2,4}(?:系統|服務))", text)
            hits = [m[1]] if m else []
        calls += [("get_service_status", {"name": s}) for s in hits]
    if "get_ticket" in names:
        calls += [("get_ticket", {"ticket_id": t}) for t in re.findall(r"T-\d{4}", text)]
    if "check_stock" in names:
        hits = [p for p in PRODUCTS if p in text]
        if not hits:
            m = re.search(r"([\u4e00-\u9fff]{2,4}?)(?:現在)?還?有(?:沒有)?貨", text)
            hits = [m[1]] if m else []
        calls += [("check_stock", {"name": p}) for p in hits]
    if "get_order" in names and order:
        calls.append(("get_order", {"order_id": order[1]}))
    return calls


def describe(content):
    """把工具結果（JSON 字串）改寫成一句話。"""
    try:
        r = json.loads(content)
    except ValueError:
        return content
    if not r.get("success"):
        return r.get("message", "工具執行失敗。")
    return "，".join(f"{LABELS.get(k, k)}：{v}" for k, v in r.get("data", {}).items()) + "。"


def is_result(message):
    """這則 user 訊息是不是工具結果（內容是清單，不是文字）。"""
    return isinstance(message["content"], list) and any(
        b.get("type") == "tool_result" for b in message["content"])


def text_of(message):
    c = message["content"]
    return c if isinstance(c, str) else "".join(b.get("text", "") for b in c)


def decide(messages, names):
    """回傳 (文字, 工具呼叫)。"""
    if is_result(messages[-1]):
        results = [b["content"] for b in messages[-1]["content"] if b["type"] == "tool_result"]
        return "查詢結果如下。" + "".join(describe(c) for c in results), []
    question = text_of(messages[-1])
    calls = find_calls(question, names)
    if calls:
        return "", calls
    if re.search(r"(剛才|剛剛|上一).*(問|說)", question):
        before = [text_of(m) for m in messages[:-1] if m["role"] == "user" and not is_result(m)]
        if before:
            return f"你剛才問的是：「{before[-1]}」", []
        return "我看不到先前的對話，所以不知道你剛才問了什麼。", []
    return f"（離線模擬）我收到你的問題：「{question}」。我沒有查詢資料的工具，無法確認實際狀況。", []


def validate(body, key):
    """檢查請求，回傳 (狀態碼, 錯誤類型, 錯誤訊息) 或 None。"""
    bad = "invalid_request_error"
    if key == "wrong":
        return 401, "authentication_error", "金鑰錯誤（模擬）"
    if "max_tokens" not in body:
        return 400, bad, "max_tokens: Field required（模擬：一定要填）"
    for name in ("temperature", "top_p", "top_k"):
        if name in body:
            return 400, bad, f"{name}（模擬：這個模型不接受此參數）"
    messages = body.get("messages") or []
    if not messages or messages[0]["role"] != "user":
        return 400, bad, "messages 的第一則必須是 user（模擬）"
    waiting = []
    for m in messages:
        blocks = m["content"] if isinstance(m["content"], list) else []
        if m["role"] not in ("user", "assistant"):
            return 400, bad, f"不支援的角色：{m['role']}（模擬：系統提示詞要放在 system 參數）"
        done = [b["tool_use_id"] for b in blocks if b.get("type") == "tool_result"]
        if waiting and set(waiting) - set(done):
            return 400, bad, ("tool_use ids were found without tool_result blocks immediately after: "
                              + ", ".join(sorted(set(waiting) - set(done))))
        if set(done) - set(waiting):
            return 400, bad, "tool_result 找不到對應的 tool_use（模擬）：" + ", ".join(sorted(set(done) - set(waiting)))
        waiting = [b["id"] for b in blocks if b.get("type") == "tool_use"]
    if waiting:
        return 400, bad, "最後一則是 tool_use，還沒有交回 tool_result（模擬）：" + ", ".join(waiting)
    return None


def count(text):
    return max(1, round(len(text) * 0.6))  # 粗估，不是真實的 Token 計算


class Handler(BaseHTTPRequestHandler):
    serial = 0

    def log_message(self, *args):
        pass

    def send_json(self, code, obj):
        data = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        key = self.headers.get("Authorization", "").removeprefix("Bearer ")
        error = validate(body, key or self.headers.get("x-api-key", ""))
        if error:
            print(f"← {error[0]} {error[2]}", flush=True)
            return self.send_json(error[0], {"type": "error", "error": {"type": error[1], "message": error[2]}})
        messages = body["messages"]
        names = [t["name"] for t in body.get("tools") or []]
        text, calls = decide(messages, names)
        print(f"→ 收到 {len(messages)} 則訊息，工具 {len(names)} 個；"
              f"回覆：{'呼叫 ' + '、'.join(c[0] for c in calls) if calls else '文字'}", flush=True)
        content = [{"type": "text", "text": text}] if text else []
        for name, args in calls:
            Handler.serial += 1
            content.append({"type": "tool_use", "id": f"toolu_{Handler.serial:03d}", "name": name, "input": args})
        n_in = count(json.dumps([body.get("system", ""), messages, body.get("tools") or []], ensure_ascii=False))
        n_out = count(text or json.dumps(calls, ensure_ascii=False))
        reason = "tool_use" if calls else "end_turn"
        base = {"id": "msg_mock", "type": "message", "role": "assistant", "model": body["model"], "stop_sequence": None}
        if not body.get("stream"):
            return self.send_json(200, {**base, "content": content, "stop_reason": reason,
                                        "usage": {"input_tokens": n_in, "output_tokens": n_out}})
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()

        def emit(kind, **data):
            line = json.dumps({"type": kind, **data}, ensure_ascii=False)
            self.wfile.write(f"event: {kind}\ndata: {line}\n\n".encode())
            self.wfile.flush()
            time.sleep(0.02)

        emit("message_start", message={**base, "content": [], "stop_reason": None,
                                       "usage": {"input_tokens": n_in, "output_tokens": 1}})
        for i, block in enumerate(content):
            if block["type"] == "text":
                emit("content_block_start", index=i, content_block={"type": "text", "text": ""})
                for k in range(0, len(text), 3):
                    emit("content_block_delta", index=i, delta={"type": "text_delta", "text": text[k:k + 3]})
            else:  # 參數故意切碎，和真實 API 一樣
                emit("content_block_start", index=i, content_block={**block, "input": {}})
                args = json.dumps(block["input"], ensure_ascii=False)
                for k in range(0, len(args), 5):
                    emit("content_block_delta", index=i,
                         delta={"type": "input_json_delta", "partial_json": args[k:k + 5]})
            emit("content_block_stop", index=i)
        emit("message_delta", delta={"stop_reason": reason, "stop_sequence": None}, usage={"output_tokens": n_out})
        emit("message_stop")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(f"模擬伺服器已啟動：http://127.0.0.1:{PORT} （Ctrl+C 停止）", flush=True)
    try:
        ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
    except KeyboardInterrupt:
        print("已停止")
