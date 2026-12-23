"""工具：資料、函式、給 Claude 看的說明、分派。"""

# 1. 模擬資料（正式系統會改成查資料庫或 API）
SERVICES = {
    "付款 API": {"name": "付款 API", "status": "異常", "note": "10:20 起回應變慢，處理中"},
    "登入服務": {"name": "登入服務", "status": "正常", "note": "沒有已知問題"},
    "報表系統": {"name": "報表系統", "status": "維護中", "note": "預計 18:00 完成"},
}

TICKETS = {
    "T-1001": {"ticket_id": "T-1001", "title": "筆電無法連線印表機", "status": "已完成", "owner": "小安"},
    "T-1002": {"ticket_id": "T-1002", "title": "申請測試環境權限", "status": "處理中", "owner": "小博"},
}


# 2. 真正做事的函式
def get_service_status(name):
    """查詢一項服務目前的狀態。"""
    service = SERVICES.get(name)
    if service is None:
        return {"success": False, "message": f"查不到服務：{name}。可查詢：{'、'.join(SERVICES)}"}
    return {"success": True, "data": service}


def get_ticket(ticket_id):
    """用工單編號查詢處理進度。"""
    ticket = TICKETS.get(ticket_id)
    if ticket is None:
        return {"success": False, "message": f"查不到工單：{ticket_id}"}
    return {"success": True, "data": ticket}


def create_ticket(title):
    """建立一張新工單。"""
    ticket_id = f"T-{1001 + len(TICKETS)}"
    TICKETS[ticket_id] = {"ticket_id": ticket_id, "title": title, "status": "待處理", "owner": "未指派"}
    return {"success": True, "data": TICKETS[ticket_id]}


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
    {
        "name": "get_ticket",
        "description": "用工單編號查詢處理進度。使用者提到 T- 開頭的編號時使用。",
        "input_schema": {
            "type": "object",
            "properties": {
                "ticket_id": {"type": "string", "description": "工單編號，格式是 T- 加四位數字，例如：T-1002"},
            },
            "required": ["ticket_id"],
        },
    },
    {
        "name": "create_ticket",
        "description": "建立一張新的支援工單。只有使用者明確要求建立工單時才使用。",
        "input_schema": {
            "type": "object",
            "properties": {"title": {"type": "string", "description": "工單主旨，用一句話描述問題"}},
            "required": ["title"],
        },
    },
]

# 4. 工具名稱對應到函式
FUNCTIONS = {
    "get_service_status": get_service_status,
    "get_ticket": get_ticket,
    "create_ticket": create_ticket,
}

# 會改動資料的工具，執行前一定要有人確認
NEED_CONFIRM = {"create_ticket"}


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
