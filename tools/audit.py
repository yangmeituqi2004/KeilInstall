# -*- coding: utf-8 -*-
"""版式审计：逐页检查文字被截断 / 子部件越界 / 卡片重叠。

没有肉眼也能查：QLabel 的实际需要宽度 vs 可用宽度、部件 rect 是否越界。
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from PySide6.QtCore import QRect
from PySide6.QtGui import QFontMetrics
from PySide6.QtWidgets import QApplication, QLabel, QWidget

from theme import BASE_QSS, button_qss

PAGES = None

try:  # 省略号标签故意截断，不算问题
    from widgets import ElideLabel
except Exception:  # pragma: no cover
    ElideLabel = ()  # type: ignore[assignment]

def report_page(key: str, page) -> list[str]:
    out: list[str] = []
    if getattr(page, "scroll", None) is None:
        # flush 页（日志）整页不滚动，直接量页面本身
        inner = page.inner
        vpw, vph = page.width(), page.height()
    else:
        inner = page.scroll.inner
        vpw = page.scroll.area.viewport().width()
        vph = page.scroll.area.viewport().height()
    if inner.width() > vpw + 1:
        out.append(f"内容区超出视口宽度：{inner.width()} > {vpw}")

    for w in inner.findChildren(QWidget):
        if not w.isVisible() or w.width() <= 0:
            continue
        parent = w.parentWidget()
        if parent is None:
            continue
        pr = parent.rect()
        g = w.geometry()
        if g.right() > pr.width() + 1 or g.bottom() > pr.height() + 1:
            name = type(w).__name__
            txt = w.text()[:24] if isinstance(w, QLabel) else ""
            out.append(f"越界 {name} '{txt}' geo={g.getRect()} "
                       f"parent={type(parent).__name__} {pr.width()}x{pr.height()}")

    # 文字截断：单行 QLabel 用 QFontMetrics 量（省略号标签是设计内的截断，跳过）
    for lb in inner.findChildren(QLabel):
        if not lb.isVisible() or lb.wordWrap():
            continue
        if ElideLabel and isinstance(lb, ElideLabel):
            continue
        txt = lb.text()
        if not txt or "\n" in txt:
            continue
        fm = QFontMetrics(lb.font())
        need = fm.horizontalAdvance(txt)
        have = lb.contentsRect().width()
        if need > have + 2:
            out.append(f"文字截断 [{need}>{have}] '{txt[:40]}' "
                       f"({type(lb.parentWidget()).__name__})")

    # 同父级兄弟重叠
    seen: dict[int, list[QWidget]] = {}
    for w in inner.findChildren(QWidget):
        if not w.isVisible() or w.width() <= 4 or w.height() <= 4:
            continue
        seen.setdefault(id(w.parentWidget()), []).append(w)
    for kids in seen.values():
        for i in range(len(kids)):
            for j in range(i + 1, len(kids)):
                a, b = kids[i], kids[j]
                inter = a.geometry().intersected(b.geometry())
                if inter.isEmpty():
                    continue
                area = inter.width() * inter.height()
                small = min(a.width() * a.height(), b.width() * b.height())
                if small and area / small > 0.22:
                    out.append(f"重叠 {type(a).__name__}/{type(b).__name__} "
                               f"{area}px² ({area / small:.0%})")
    return out


def main() -> int:
    size = sys.argv[1] if len(sys.argv) > 1 else "1280x800"
    w, h = (int(x) for x in size.split("x"))
    app = QApplication(sys.argv[:1])
    app.setStyleSheet(BASE_QSS + button_qss())

    from state import Store
    from shell import MainWindow
    from pages.home import HomePage
    from pages.keil import KeilPage
    from pages.packages import PackagesPage
    from pages.driver import DriverPage
    from pages.log import LogPage
    from pages.settings import SettingsPage
    from pages.tools import ToolsPage

    store = Store()
    store.refresh_env()
    win = MainWindow(store)
    win.resize(w, h)
    win.show()
    app.processEvents()
    classes = (HomePage, KeilPage, PackagesPage, DriverPage, LogPage, SettingsPage, ToolsPage)
    for cls in classes:
        win.register(cls.key, cls(store, win))

    total = 0
    for cls in classes:
        win.navigate(cls.key)
        for _ in range(6):
            app.processEvents()
        issues = report_page(cls.key, win.pages[cls.key])
        total += len(issues)
        print(f"\n=== {cls.key}: {len(issues)} 处")
        for i in issues:
            print("   -", i)
    print(f"\n合计 {total} 处")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
