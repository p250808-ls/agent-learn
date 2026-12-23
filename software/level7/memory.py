"""把對話存成檔案，讓程式重開後還記得。"""
import json
from pathlib import Path

HISTORY_FILE = Path(__file__).with_name("history.json")


def load():
    """讀取歷史；檔案不存在或損壞時，回傳空清單。"""
    try:
        return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def save(history):
    text = json.dumps(history, ensure_ascii=False, indent=2)
    HISTORY_FILE.write_text(text, encoding="utf-8")


def clear():
    save([])
