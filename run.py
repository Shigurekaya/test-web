"""启动入口"""

import os
import sys
import threading
import time
import webbrowser

from app import create_app

app = create_app()

URL = "http://127.0.0.1:5000"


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


if __name__ == "__main__":
    # 双击运行时给出可见反馈：打印地址并自动打开浏览器
    if getattr(sys, "frozen", False):
        print("=" * 56)
        print("  智慧企业知识财富库系统 V2.0")
        print(f"  访问地址：{URL}")
        print("  演示账号：admin / admin123")
        print("  关闭本窗口即停止服务")
        print("=" * 56)
        if os.environ.get("KB_OPEN_BROWSER", "1") != "0":
            threading.Thread(target=_open_browser, daemon=True).start()
    app.run(host="127.0.0.1", port=5000)
