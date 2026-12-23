"""第 1 關：確認環境設定正確（不會呼叫模型）。"""
from config import API_KEY, BASE_URL, MODEL

print("設定讀取成功")
print("金鑰長度：", len(API_KEY))  # 只印長度，不要印出金鑰本身
print("連線位置：", BASE_URL)
print("模型名稱：", MODEL)
