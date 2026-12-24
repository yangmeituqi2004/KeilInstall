# -*- coding: utf-8 -*-
"""Keil 装机助手 2.4 —— 入口。

无边框主窗口 + 六个页面；所有环境检测、提权安装都走 core，界面只负责呈现。
"""
from __future__ import annotations

import sys
from pathlib import Path

# 以源码方式运行时，保证 src 在 sys.path 里
_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import QApplication

import core
from state import Store
from theme import BASE_QSS, button_qss, ui_font


def build_app(argv: list[str]) -> QApplication:
    app = QApplication(argv)
    app.setApplicationName(core.APP_NAME)
    app.setApplicationDisplayName(core.APP_NAME)
    app.setOrganizationName("KeilTool")
    app.setApplicationVersion(core.APP_VERSION)
    app.setWindowIcon(QIcon(str(core.ROOT / "assets" / "app.ico")))
    app.setFont(ui_font(13))
    app.setStyleSheet(BASE_QSS + button_qss())
    return app


def main() -> int:
    app = build_app(sys.argv[:1])

    from shell import MainWindow
    from pages.home import HomePage
    from pages.keil import KeilPage
    from pages.packages import PackagesPage
    from pages.driver import DriverPage
    from pages.log import LogPage
    from pages.settings import SettingsPage
    from pages.tools import ToolsPage

    store = Store()
    win = MainWindow(store)

    for cls in (HomePage, KeilPage, PackagesPage, DriverPage, LogPage,
                SettingsPage, ToolsPage):
        win.register(cls.key, cls(store, win))

    store.log(f"启动 {core.APP_NAME} v{core.APP_VERSION}", "info", "app")
    store.log(f"资源目录 {store.assets}", "info", "app")

    win.navigate("home")
    win.show()

    # 首屏先出来，再跑一次完整检测
    app.processEvents()
    env = store.refresh_env()
    store.log(
        "环境检测完成：Keil " + ("已安装" if env.keil_ok else "未安装")
        + "，CH340 " + ("已注册" if env.ch340 else "未安装")
        + f"，UV4 索引 {len(env.uv4)} 处，串口 {len(env.ports)} 个",
        "ok" if env.keil_ok else "warn", "scan")
    if not env.admin:
        store.log("当前为标准用户，安装时会请求管理员权限", "info", "app")

    win.pages["home"].refresh()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
