# -*- coding: utf-8 -*-
"""开发期渲染脚本：不开真窗口，直接把某页渲染成 PNG 检查版式。

用法： python tools/shot.py home out.png [1280x800]
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QApplication


def main() -> int:
    page_key = sys.argv[1] if len(sys.argv) > 1 else "home"
    out = Path(sys.argv[2] if len(sys.argv) > 2 else ROOT / ".piptmp" / f"{page_key}.png")
    size = sys.argv[3] if len(sys.argv) > 3 else "1280x800"
    w, h = (int(x) for x in size.split("x"))

    app = QApplication(sys.argv[:1])
    from theme import BASE_QSS, button_qss
    app.setStyleSheet(BASE_QSS + button_qss())
    from state import Store
    from shell import MainWindow

    store = Store()
    store.refresh_env()
    win = MainWindow(store)
    win.resize(w, h)
    win.show()
    app.processEvents()

    from pages.home import HomePage
    from pages.keil import KeilPage
    from pages.packages import PackagesPage
    from pages.driver import DriverPage
    from pages.log import LogPage
    from pages.settings import SettingsPage
    from pages.tools import ToolsPage

    for cls in (HomePage, KeilPage, PackagesPage, DriverPage, LogPage, SettingsPage, ToolsPage):
        win.register(cls.key, cls(store, win))

    win.navigate(page_key)
    for _ in range(6):
        app.processEvents()

    pm = QPixmap(win.size())
    win.render(pm)
    out.parent.mkdir(parents=True, exist_ok=True)
    pm.save(str(out))
    print("saved", out, pm.width(), "x", pm.height())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
