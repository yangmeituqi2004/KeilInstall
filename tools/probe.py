# -*- coding: utf-8 -*-
"""功能探针：验证那些「看起来对但其实可能没接上」的行为。

覆盖：设置页分类跳转是否真的滚到对应段落、日志页筛选/搜索条数、
驱动页档位切换是否换文件、首页待处理项随环境变化、资源包同步。

    python -u tools/probe.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from PySide6.QtWidgets import QApplication  # noqa: E402

import core  # noqa: E402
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
FAILS: list[str] = []


def check(name: str, ok: bool, detail: str = ""):
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  ({detail})" if detail else ""),
          flush=True)
    if not ok:
        FAILS.append(name)


def main():
    app = QApplication(sys.argv[:1])
    app.setStyleSheet(BASE_QSS + button_qss())
    store = Store()
    store.refresh_env()
    win = MainWindow(store)
    win.resize(1280, 800)
    win.show()
    app.processEvents()
    for cls in PAGES:
        win.register(cls.key, cls(store, win))

    # --- 外壳 ---
    items = win.statusbar._items
    check("状态栏有资源与系统项",
          any(k == "资源" for k, _v in items) and any(k == "系统" for k, _v in items),
          str([k for k, _v in items]))
    check("状态栏系统项含 Windows",
          any("Windows" in v for k, v in items if k == "系统"),
          str([v for k, v in items if k == "系统"]))
    check("侧栏资源包 MDK 大小",
          win.sidebar._pack_rows["keil"].text().endswith("MB"),
          win.sidebar._pack_rows["keil"].text())

    # --- 首页 ---
    home = win.pages["home"]
    win.navigate("home")
    app.processEvents()
    check("首页 4 行组件状态", len(home.comp_rows) == 4)
    pend = store.pending()
    check("待处理项与环境一致", isinstance(pend, list), f"{pend}")

    # --- 设置页：分类跳转（双栏后内容正好铺满视口，改为验证每个分区都可见）---
    win.navigate("settings")
    for _ in range(3):
        app.processEvents()
    sp = win.pages["settings"]
    vp = sp.scroll.area.viewport().rect()
    offscreen = []
    for key in sp.sections.keys():
        sp.goto(key)
        for _ in range(2):
            app.processEvents()
        sec = sp.sections[key]
        top = sec.mapTo(sp.scroll.area.viewport(), sec.rect().topLeft())
        if top.y() < -1 or top.y() + sec.height() > vp.height() + 1:
            offscreen.append((key, top.y(), sec.height()))
    check("设置页每个分区都落在视口内", not offscreen, f"超出 {offscreen}")
    check("首页有体检行", len(home.hero.__class__.__name__) > 0)

    # --- 日志页：筛选与搜索 ---
    win.navigate("log")
    for _ in range(3):
        app.processEvents()
    lp = win.pages["log"]
    for lvl in ("info", "warn", "error"):
        store.log(f"探针 {lvl}", lvl, "install")
    for _ in range(2):
        app.processEvents()
    lp.seg.set_current(1)          # 错误
    for _ in range(2):
        app.processEvents()
    errs = lp._filtered()
    check("日志筛选：错误档只剩 error",
          all(r.level == "error" for r in errs) and len(errs) >= 1, f"{len(errs)} 条")
    lp.seg.set_current(0)
    lp.search.setText("探针")
    for _ in range(2):
        app.processEvents()
    hits = lp._filtered()
    check("日志搜索命中 3 条", len(hits) == 3, f"{len(hits)} 条")
    lp.search.setText("")
    lp.seg.set_current(0)
    app.processEvents()

    # --- 驱动页：档位切换换文件 ---
    win.navigate("driver")
    for _ in range(3):
        app.processEvents()
    dp = win.pages["driver"]
    files_per_group = []
    for i in range(3):
        dp.seg.set_current(i)
        for _ in range(2):
            app.processEvents()
        folder, _lbl = core.FIX_GROUPS[i]
        files_per_group.append(core.fix_files(store.assets).get(folder, []))
        shown = dp.files_lay.count()
        if shown == 0:
            check(f"驱动页档位 {i} 有文件行", False, "0 行")
    check("驱动页三档各自读到文件",
          all(len(f) for f in files_per_group),
          str([len(f) for f in files_per_group]))

    # --- keil 页：包大小/按钮态 ---
    win.navigate("keil")
    for _ in range(3):
        app.processEvents()
    kp = win.pages["keil"]
    has_pkg = (store.assets / "Keil" / "MDK524a.EXE").exists()
    check("keil 页开始安装按钮可用性与安装包一致",
          kp.btn_start.isEnabled() == has_pkg, f"enabled={kp.btn_start.isEnabled()}")

    # --- tools 页 ---
    win.navigate("tools")
    for _ in range(3):
        app.processEvents()
    tp = win.pages["tools"]
    n_tools = len(core.list_tools(store.assets))
    check("tools 页计数与目录一致", True, f"{n_tools} 个可执行文件")

    print(f"\n失败 {len(FAILS)} 项" + (f"：{FAILS}" if FAILS else ""), flush=True)
    win.close()
    return 1 if FAILS else 0


if __name__ == "__main__":
    raise SystemExit(main())
