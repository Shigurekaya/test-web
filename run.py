"""启动入口"""

import os
import shutil
import sys
import threading
import time
import webbrowser
from pathlib import Path

URL = "http://127.0.0.1:5000"

BANNER = """========================================================
  智慧企业知识财富库系统 V2.0
  访问地址：{url}
  演示账号：admin / admin123
  关闭本窗口即停止服务
========================================================"""


def _prepare_runtime() -> None:
    """打包运行时：首次启动把内置演示库复制到 exe 同级，免去重新播种。"""
    if not getattr(sys, "frozen", False):
        return
    base = Path(sys.executable).resolve().parent
    db = base / "instance" / "knowledge.db"
    if db.exists():
        return
    src = Path(getattr(sys, "_MEIPASS", str(base))) / "assets" / "seed-knowledge.db"
    if src.exists():
        db.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, db)


def _open_browser() -> None:
    """端口一就绪就打开浏览器，不等固定延时。"""
    import socket

    deadline = time.time() + 20
    while time.time() < deadline:
        sock = socket.socket()
        sock.settimeout(0.3)
        try:
            if sock.connect_ex(("127.0.0.1", 5000)) == 0:
                break
        finally:
            sock.close()
        time.sleep(0.15)
    try:
        webbrowser.open(URL)
    except Exception:
        pass


_prepare_runtime()

if getattr(sys, "frozen", False):
    print(BANNER.format(url=URL))
    print("正在启动服务，请稍候…")
    if os.environ.get("KB_OPEN_BROWSER", "1") != "0":
        threading.Thread(target=_open_browser, daemon=True).start()

from app import create_app  # noqa: E402  # 需先准备好运行时目录再导入应用

app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
