"""讀取 .env 裡的設定。"""
import os

from dotenv import load_dotenv

load_dotenv()  # 從這個檔案的資料夾一路往上找 .env

API_KEY = os.getenv("ANTHROPIC_API_KEY")
BASE_URL = os.getenv("ANTHROPIC_BASE_URL", "https://api.anthropic.com")
MODEL = os.getenv("MODEL", "claude-haiku-5-5")

if not API_KEY:
    raise SystemExit("找不到 ANTHROPIC_API_KEY，請檢查 .env 的檔名、位置和內容。")
