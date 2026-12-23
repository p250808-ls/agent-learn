"""工具：資料、函式、給 Claude 看的說明、分派。"""

# 1. 模擬資料（正式系統會改成查資料庫或 API）
PRODUCTS = {
    "保溫瓶": {"name": "保溫瓶", "price": 680, "stock": 12},
    "帆布袋": {"name": "帆布袋", "price": 320, "stock": 0},
    "藍牙喇叭": {"name": "藍牙喇叭", "price": 1290, "stock": 3},
}


# 2. 真正做事的函式
def check_stock(name):
    """查詢一項商品的價格與庫存。"""
    product = PRODUCTS.get(name)
    if product is None:
        return {"success": False, "message": f"查不到商品：{name}。可查詢：{'、'.join(PRODUCTS)}"}
    return {"success": True, "data": product}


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
]

# 4. 工具名稱對應到函式
FUNCTIONS = {
    "check_stock": check_stock,
}


def execute_tool(name, arguments):
    """依名稱執行工具。出錯時回傳錯誤訊息，不讓程式中斷。"""
    function = FUNCTIONS.get(name)
    if function is None:
        return {"success": False, "message": f"沒有這個工具：{name}"}
    try:
        return function(**arguments)
    except TypeError as error:
        return {"success": False, "message": f"參數有誤：{error}"}
