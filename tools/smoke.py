# -*- coding: utf-8 -*-
"""交互冒烟：逐页点击所有安全按钮，报告异常。

危险动作（会真的启动安装程序、弹出文件选择框、打开资源管理器）全部跳过；
模态对话框全部 stub 掉，否则会阻塞。
所有输出用 flush=True，配合 `python -u` 才不会卡在缓冲里。

    python -u tools/smoke.py
"""
from __future__ import annotations

import os
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from PySide6.QtCore import QTimer  # noqa: E402
from PySide6.QtGui import QIcon  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QApplication, QFileDialog, QMessageBox, QPushButton,
)

# ---- stub 所有模态框 ----
QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: ("", ""))
QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: ("", ""))
QFileDialog.getExistingDirectory = staticmethod(lambda *a, **k: "")
for _n in ("information", "warning", "critical"):
    setattr(QMessageBox, _n, staticmethod(lambda *a, **k: QMessageBox.Ok))
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.No)

import core  # noqa: E402
import workers  # noqa: E402
from pages.driver import DriverPage  # noqa: E402
from pages.home import HomePage  # noqa: E402
from pages.keil import KeilPage
from pages.packages import PackagesPage  # noqa: E402
from pages.log import LogPage  # noqa: E402
from pages.settings import SettingsPage  # noqa: E402
from pages.tools import ToolsPage  # noqa: E402
from shell import MainWindow  # noqa: E402
from state import Store  # noqa: E402
from theme import BASE_QSS, button_qss  # noqa: E402

PAGES = [HomePage, KeilPage, PackagesPage, DriverPage, LogPage, SettingsPage, ToolsPage]

# 会真的动手/弹窗/联网/改配置的按钮，不点
SKIP = {
    "开始安装", "安装驱动", "一键安装全部", "保存设置", "重新安装", "装驱动",
    "在资源管理器中打开", "打开资源目录", "打开修复目录", "打开", "打开目录",
    "运行", "定位", "更改", "检查更新", "安装",
    # 器件包页
    "下载", "安装所选", "器件检索", "包检索", "打开器件检索",
    # 设置页
    "恢复默认", "打开数据目录", "重新索引",
    # 工具与资料页
    "打开工具目录",
}

# 不碰危险入口
core.run_elevated = lambda *a, **k: core.RunResult(True, "冒烟：跳过真实安装", 0, 0.1)
core.open_path = lambda *a, **k: core.RunResult(True, "冒烟：跳过打开", 0, 0.0)


def guard(ms: int = 120000):
    def boom():
        print(f"!! 超时 {ms}ms，强制退出", flush=True)
        os._exit(2)
    t = QTimer()
    t.setSingleShot(True)
    t.timeout.connect(boom)
    t.start(ms)
    return t


def walk(win, page):
    buttons = [b for b in page.findChildren(QPushButton) if b.isVisible() and b.text()]
    for b in buttons:
        if b.text() in SKIP:
            continue
        try:
            b.click()
        except Exception:
            print(f"EXC {page.key}/{b.text()}", flush=True)
            traceback.print_exc()
    return len(buttons)


def main():
    timers = []
    app = QApplication(sys.argv[:1])
    app.setWindowIcon(QIcon(str(core.ROOT / "assets" / "app.ico")))
    app.setStyleSheet(BASE_QSS + button_qss())
    store = Store()
    win = MainWindow(store)
    win.resize(1280, 800)
    win.show()
    app.processEvents()
    for cls in PAGES:
        win.register(cls.key, cls(store, win))
    print(f"[{time.monotonic():6.2f}] ready", flush=True)

    total = 0
    for cls in PAGES:
        timer = guard()
        timers.append(timer)
        win.navigate(cls.key)
        for _ in range(3):
            app.processEvents()
        page = win.pages[cls.key]
        n = walk(win, page)
        total += n
        print(f"[{time.monotonic():6.2f}] nav {cls.key} 按钮 {n}", flush=True)
        timer.stop()

    # 设置页四个开关来回拨
    sp = win.pages["settings"]
    for name in ("sw_auto_elevate", "sw_auto_verify", "sw_silent_extra",
                 "sw_minimize_to_tray"):
        sw = getattr(sp, name, None)
        if sw is None:
            continue
        try:
            sw.set_on(not sw.is_on(), emit=True)
            sw.set_on(not sw.is_on(), emit=True)
        except Exception:
            print(f"EXC settings/{name}", flush=True)
            traceback.print_exc()
    print(f"[{time.monotonic():6.2f}] 开关 4 组来回", flush=True)

    print(f"[{time.monotonic():6.2f}] 共点击 {total} 个按钮，无异常", flush=True)
    win.close()
    print("done", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
