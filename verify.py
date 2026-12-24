"""自動檢查兩個主題的每一關完成版。會自行啟動模擬伺服器，不需要金鑰。

執行：python verify.py        加上 -v 可看到每一關的完整輸出
"""
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).parent
ENV = {**os.environ, "ANTHROPIC_API_KEY": "offline", "MODEL": "claude-haiku-5-5",
       "ANTHROPIC_BASE_URL": "http://127.0.0.1:8765", "PYTHONUTF8": "1",
       "NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1", "PYTHONDONTWRITEBYTECODE": "1"}
ASK = {
    "software": {"one": "付款 API 現在正常嗎？", "one_ok": "狀態：異常",
                 "bad": "郵件系統正常嗎？", "bad_ok": "查不到服務：郵件系統",
                 "two": "T-1002 處理到哪了？另外登入服務正常嗎？",
                 "two_ok": ["get_ticket", "get_service_status", "負責人：小博", "狀態：正常"],
                 "write": "請建立工單：會議室投影機故障", "write_ok": "T-1003"},
    "shop": {"one": "保溫瓶還有貨嗎？", "one_ok": "庫存：12",
             "bad": "雨傘還有貨嗎？", "bad_ok": "查不到商品：雨傘",
             "two": "A1002 到哪了？另外帆布袋還有貨嗎？",
             "two_ok": ["get_order", "check_stock", "狀態：配送中", "庫存：0"],
             "write": "A1001 我要退貨", "write_ok": "R-A1001"},
}
BEFORE = "我剛才問了什麼？"


def run(folder, lines=(), script="main.py", keep=False, **env):
    history = folder / "history.json"
    if not keep:
        history.unlink(missing_ok=True)
    # 執行本專案的完成版程式，不經過命令列、沒有外來輸入
    done = subprocess.run([sys.executable, script], cwd=folder,  # noqa: S603
                          input="\n".join(lines) + "\n",
                          capture_output=True, text=True, encoding="utf-8", timeout=60, env={**ENV, **env})
    if "-v" in sys.argv:
        print(f"--- {folder.relative_to(ROOT)}/{script} {list(lines)}\n{done.stdout}{done.stderr}")
    return done.stdout + done.stderr


def wait_server():
    for _ in range(50):
        try:
            urllib.request.build_opener(urllib.request.ProxyHandler({})).open("http://127.0.0.1:8765")
        except urllib.error.HTTPError:
            return
        except OSError:
            time.sleep(0.1)
    raise SystemExit("模擬伺服器沒有啟動")


def main():
    failed = 0

    def check(label, output, *needles, absent=()):
        nonlocal failed
        ok = all(n in output for n in needles) and "Traceback" not in output and not any(a in output for a in absent)
        failed += not ok
        print(("通過" if ok else "失敗"), label)
        if not ok:
            print(output)

    for theme, q in ASK.items():
        d = ROOT / theme
        check(f"{theme} 第 1 關 設定", run(d / "level1"), "設定讀取成功")
        check(f"{theme} 第 2 關 對話", run(d / "level2", ["你好"]), "你好")
        check(f"{theme} 第 2 關 金鑰錯誤", run(d / "level2", ["你好"], ANTHROPIC_API_KEY="wrong"),
              "401", "authentication_error")
        check(f"{theme} 第 2 關 連不上", run(d / "level2", ["你好"], ANTHROPIC_BASE_URL="http://127.0.0.1:9"),
              "連不上 Claude")
        check(f"{theme} 第 3 關 沒有記憶", run(d / "level3", [q["one"], BEFORE, "exit"]), "[Token]", "看不到先前的對話")
        for n in (4, 5):
            run(d / f"level{n}", [q["one"], "exit"])
            check(f"{theme} 第 {n} 關 重開後仍記得", run(d / f"level{n}", [BEFORE, "clear", BEFORE, "exit"], keep=True),
                  f"你剛才問的是：「{q['one']}」", "記憶已清空", "看不到先前的對話")
        check(f"{theme} 第 6 關 工具", run(d / "level6", script="try_tools.py"), "想用的工具", "'success': False")
        for name, n in (("level7", 7), ("level8", 8)):
            check(f"{theme} 第 {n} 關 使用工具", run(d / name, [q["one"], "exit"]), "[第 1 步]", q["one_ok"])
            check(f"{theme} 第 {n} 關 查無資料", run(d / name, [q["bad"], "exit"]), q["bad_ok"])
            check(f"{theme} 第 {n} 關 工具後仍有記憶", run(d / name, [q["one"], BEFORE, "exit"]),
                  f"你剛才問的是：「{q['one']}」")
        check(f"{theme} 第 8 關 一次用兩個工具", run(d / "level8", [q["two"], "exit"]), *q["two_ok"])
        check(f"{theme} 挑戰 同意執行", run(d / "challenge", [q["write"], "y", "exit"]),
              q["write_ok"], "'success': True")
        check(f"{theme} 挑戰 拒絕執行", run(d / "challenge", [q["write"], "n", "exit"]),
              "沒有任何資料被改動", absent=["'success': True"])
        for f in d.glob("*/history.json"):
            f.unlink()
    print("\n全部通過" if not failed else f"\n有 {failed} 項失敗")
    return failed


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    # 啟動本專案的離線模擬伺服器，指令寫死
    server = subprocess.Popen([sys.executable, str(ROOT / "mock_server.py")],  # noqa: S603
                              stdout=subprocess.DEVNULL, env=ENV)
    try:
        wait_server()
        sys.exit(1 if main() else 0)
    finally:
        server.terminate()
