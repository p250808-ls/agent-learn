"""工具：資料、函式、給 Claude 看的說明、分派。"""

# 1. 模擬資料（正式系統會改成查資料庫或 API）
SERVICES = {
    "付款 API": {"name": "付款 API", "status": "異常", "note": "10:20 起回應變慢，處理中"},
    "登入服務": {"name": "登入服務", "status": "正常", "note": "沒有已知問題"},
    "報表系統": {"name": "報表系統", "status": "維護中", "note": "預計 18:00 完成"},
}


# 2. 真正做事的函式
def get_service_status(name):
    """查詢一項服務目前的狀態。"""
    service = SERVICES.get(name)
    if service is None:
        return {"success": False, "message": f"查不到服務：{name}。可查詢：{'、'.join(SERVICES)}"}
    return {"success": True, "data": service}


# 3. 給 Claude 看的說明書
TOOLS = [
    {
        "name": "get_service_status",
        "description": "查詢公司某一項服務目前是否正常。使用者詢問服務能不能用、有沒有故障時使用。",
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "服務名稱，例如：付款 API、登入服務、報表系統"},
            },
            "required": ["name"],
        },
    },
]

# 4. 工具名稱對應到函式
FUNCTIONS = {
    "get_service_status": get_service_status,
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
