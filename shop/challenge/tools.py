"""工具：資料、函式、給 Claude 看的說明、分派。"""

# 1. 模擬資料（正式系統會改成查資料庫或 API）
PRODUCTS = {
    "保溫瓶": {"name": "保溫瓶", "price": 680, "stock": 12},
    "帆布袋": {"name": "帆布袋", "price": 320, "stock": 0},
    "藍牙喇叭": {"name": "藍牙喇叭", "price": 1290, "stock": 3},
}

ORDERS = {
    "A1001": {"order_id": "A1001", "item": "保溫瓶", "status": "已送達", "eta": "已完成"},
    "A1002": {"order_id": "A1002", "item": "藍牙喇叭", "status": "配送中", "eta": "明天"},
}


# 2. 真正做事的函式
def check_stock(name):
    """查詢一項商品的價格與庫存。"""
    product = PRODUCTS.get(name)
    if product is None:
        return {"success": False, "message": f"查不到商品：{name}。可查詢：{'、'.join(PRODUCTS)}"}
    return {"success": True, "data": product}


def get_order(order_id):
    """用訂單編號查詢配送進度。"""
    order = ORDERS.get(order_id)
    if order is None:
        return {"success": False, "message": f"查不到訂單：{order_id}"}
    return {"success": True, "data": order}


def create_return(order_id, reason):
    """替已送達的訂單申請退貨。"""
    order = ORDERS.get(order_id)
    if order is None:
        return {"success": False, "message": f"查不到訂單：{order_id}"}
    if order["status"] != "已送達":
        return {"success": False, "message": f"訂單 {order_id} 目前是「{order['status']}」，還不能申請退貨"}
    order["status"] = "退貨處理中"
    return {"success": True, "data": {"request_id": f"R-{order_id}", "order_id": order_id, "status": order["status"]}}


# 3. 給 Claude 看的說明書
TOOLS = [
    {
        "name": "check_stock",
        "description": "查詢商品的價格與庫存數量。使用者詢問有沒有貨、多少錢時使用。",
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "商品名稱，例如：保溫瓶、帆布袋、藍牙喇叭"},
            },
            "required": ["name"],
        },
    },
    {
        "name": "get_order",
        "description": "用訂單編號查詢配送進度。使用者提到 A 開頭的編號時使用。",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string", "description": "訂單編號，格式是 A 加四位數字，例如：A1002"},
            },
            "required": ["order_id"],
        },
    },
    {
        "name": "create_return",
        "description": "替已送達的訂單申請退貨。只有使用者明確要求退貨時才使用。",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string", "description": "訂單編號，例如：A1001"},
                "reason": {"type": "string", "description": "退貨原因，用一句話描述"},
            },
            "required": ["order_id", "reason"],
        },
    },
]

# 4. 工具名稱對應到函式
FUNCTIONS = {
    "check_stock": check_stock,
    "get_order": get_order,
    "create_return": create_return,
}

# 會改動資料的工具，執行前一定要有人確認
NEED_CONFIRM = {"create_return"}


def execute_tool(name, arguments):
    """依名稱執行工具。出錯時回傳錯誤訊息，不讓程式中斷。"""
    function = FUNCTIONS.get(name)
    if function is None:
        return {"success": False, "message": f"沒有這個工具：{name}"}
    if name in NEED_CONFIRM:
        print(f"[需要確認] 即將執行 {name}，參數 {arguments}")
        if input("允許執行嗎？(y/n)：").strip().lower() != "y":
            return {"success": False, "message": "使用者拒絕執行，沒有任何資料被改動"}
    try:
        return function(**arguments)
    except TypeError as error:
        return {"success": False, "message": f"參數有誤：{error}"}
