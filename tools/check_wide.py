# -*- coding: utf-8 -*-
"""1440×900 版式检查：确认内容区随窗口拉伸、右栏固定 320、无横向溢出。

    python tools/check_wide.py 1440x900
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from PySide6.QtWidgets import QApplication  # noqa: E402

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


def main(argv):
    size = argv[1] if len(argv) > 1 else "1440x900"
    w, h = (int(v) for v in size.lower().split("x"))
    app = QApplication(sys.argv[:1])
    app.setStyleSheet(BASE_QSS + button_qss())
    store = Store()
    store.refresh_env(with_ports=False)
    win = MainWindow(store)
    win.resize(w, h)
    win.show()
    app.processEvents()
    for cls in PAGES:
        win.register(cls.key, cls(store, win))
    print(f"窗口 {w}x{h}")
    problems = 0
    for cls in PAGES:
        win.navigate(cls.key)
        for _ in range(4):
            app.processEvents()
        page = win.pages[cls.key]
        if getattr(page, "scroll", None) is None:  # flush 页（日志）不滚动
            print(f"  {cls.key:9s} flush 页 {page.width()}x{page.height()}  ok")
            continue
        vp = page.scroll.area.viewport().width()
        inner = page.scroll.inner.width()
        rail = page.rail.parentWidget().width() if page.rail is not None else 0
        col = page.col.parentWidget().width() if page.col is not None else 0
        over = "OVERFLOW" if inner > vp + 1 else "ok"
        if inner > vp + 1:
            problems += 1
        print(f"  {cls.key:9s} viewport {vp:4d} inner {inner:4d} "
              f"col {col:4d} rail {rail:4d}  {over}")
    print("问题数：", problems)
    win.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
