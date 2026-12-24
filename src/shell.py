# -*- coding: utf-8 -*-
"""主窗口外壳：46 深墨标题栏 + 236 深墨侧栏 + 内容区 + 26 状态栏。

版式照设计稿 .app 网格：
    236px | 1fr
 46 ──────┬────────────────
          │
 1fr      │
          │
 26 ──────┴────────────────
"""
from __future__ import annotations

import ctypes
import sys
from pathlib import Path

from PySide6.QtCore import QPoint, QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import (
    QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPen,
)
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget,
)

import core
from icons import paint_icon
from theme import (
    C, F11, F12, F13, RAD_SM, SB_W, STB_H, TB_H, mono_font, qc, rgba, ui_font,
)
from widgets import Dot, IconWidget, NavItem, Toast, label

NAV_GROUPS = [
    ("工作台", [
        ("home", "概览", "i-box", ""),
        ("keil", "安装 Keil", "i-shield", ""),
        ("packages", "STM32 器件包", "i-download", ""),
        ("driver", "驱动与修复", "i-usb", ""),
        ("log", "运行日志", "i-terminal", ""),
    ]),
    ("维护", [
        ("tools", "工具与资料", "i-wrench", ""),
        ("settings", "设置", "i-gear", ""),
    ]),
]

SYS_BTN_W = 46


class TitleBar(QWidget):
    """46px 深墨标题栏：品牌 + 全局搜索 + 网络状态 + 三个系统按钮。"""

    def __init__(self, window: "MainWindow"):
        super().__init__(window)
        self.win = window
        self.setFixedHeight(TB_H)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self._hover_btn = ""
        self.setMouseTracking(True)

        # ---- 全局搜索 ----
        self.search = QWidget(self)
        self.search.setFixedSize(340, 30)
        self.search.setAttribute(Qt.WA_Hover, True)
        self._search_hover = False
        self.search.enterEvent = self._search_enter      # type: ignore[assignment]
        self.search.leaveEvent = self._search_leave      # type: ignore[assignment]
        self.search.paintEvent = self._paint_search      # type: ignore[assignment]
        self.search.setCursor(Qt.PointingHandCursor)
        self.search.mouseReleaseEvent = lambda _e: self.win.focus_global_search()

    def _search_enter(self, e):
        self._search_hover = True
        self.search.update()

    def _search_leave(self, e):
        self._search_hover = False
        self.search.update()

    def _paint_search(self, _e):
        p = QPainter(self.search)
        p.setRenderHint(QPainter.Antialiasing, True)
        r = QRectF(self.search.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(r, RAD_SM, RAD_SM)
        p.fillPath(path, QColor(255, 255, 255, 36 if self._search_hover else 22))
        p.setPen(QPen(QColor(255, 255, 255, 48 if self._search_hover else 26), 1))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)

        paint_icon(p, "i-search", QRectF(11, 7, 16, 16), rgba("on_dark2", .85))
        p.setFont(ui_font(F12))
        p.setPen(rgba("on_dark2", .9))
        p.drawText(QRectF(32, 0, 210, 30),
                   int(Qt.AlignLeft | Qt.AlignVCenter), "搜索资源包、驱动、日志…")

        # 右侧 Ctrl K 键帽
        f = mono_font(F11)
        fm = QFontMetrics(f)
        txt = "Ctrl K"
        kw = fm.horizontalAdvance(txt) + 10
        kr = QRectF(340 - 8 - kw, 5.5, kw, 19)
        kp = QPainterPath()
        kp.addRoundedRect(kr, 4, 4)
        p.fillPath(kp, QColor(255, 255, 255, 15))
        p.setPen(QPen(QColor(255, 255, 255, 36), 1))
        p.drawPath(kp)
        p.setFont(f)
        p.setPen(QColor("#AEB6C4"))
        p.drawText(kr, int(Qt.AlignCenter), txt)
        p.end()

    # ---- 系统按钮区 ----
    BTN_W = SYS_BTN_W

    def _btn_at(self, x: int) -> str:
        x0 = self.width() - self.BTN_W * 3
        if x < x0:
            return ""
        i = int((x - x0) // self.BTN_W)
        return ("min", "max", "close")[min(i, 2)]

    def mouseMoveEvent(self, e):
        k = self._btn_at(int(e.position().x()))
        if k != self._hover_btn:
            self._hover_btn = k
            self.update()
        super().mouseMoveEvent(e)

    def leaveEvent(self, e):
        self._hover_btn = ""
        self.update()
        super().leaveEvent(e)

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        k = self._btn_at(int(e.position().x()))
        if k == "min":
            self.win.showMinimized()
        elif k == "max":
            self.win.toggle_max()
        elif k == "close":
            self.win.close()
        super().mouseReleaseEvent(e)

    def mouseDoubleClickEvent(self, e):
        if self._btn_at(int(e.position().x())) == "":
            self.win.toggle_max()
        super().mouseDoubleClickEvent(e)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and self._btn_at(int(e.position().x())) == "":
            self.win.start_system_drag()
        super().mousePressEvent(e)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.search.move(SB_W + 16, (TB_H - 30) // 2)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.fillRect(self.rect(), qc("ink950"))
        p.setPen(QPen(rgba("line_dark", .55), 1))
        p.drawLine(0, self.height() - 1, self.width(), self.height() - 1)

        # ---- 品牌区（宽 236，右边框）----
        p.setPen(QPen(rgba("line_dark", .55), 1))
        p.drawLine(SB_W - 1, 0, SB_W - 1, self.height() - 1)

        mr = QRectF(14, (TB_H - 24) / 2, 24, 24)
        mp = QPainterPath()
        mp.addRoundedRect(mr, 6, 6)
        p.fillPath(mp, qc("primary"))
        paint_icon(p, "i-chip", mr.adjusted(4.5, 4.5, -4.5, -4.5), qc("primary_ink"))

        name_f = ui_font(F13, 600)
        p.setFont(name_f)
        p.setPen(qc("on_dark"))
        fm = QFontMetrics(name_f)
        nx = 14 + 24 + 9
        name = core.APP_NAME
        p.drawText(QRectF(nx, 0, fm.horizontalAdvance(name) + 4, TB_H),
                   int(Qt.AlignLeft | Qt.AlignVCenter), name)
        nx += fm.horizontalAdvance(name) + 7

        # 版本小片
        vf = mono_font(F11)
        vfm = QFontMetrics(vf)
        vt = f"v{core.APP_VERSION}"
        vw = vfm.horizontalAdvance(vt) + 10
        vr = QRectF(nx, (TB_H - 17) / 2, vw, 17)
        vp = QPainterPath()
        vp.addRoundedRect(vr, 4, 4)
        p.fillPath(vp, QColor(255, 255, 255, 18))
        p.setFont(vf)
        p.setPen(qc("on_dark2"))
        p.drawText(vr, int(Qt.AlignCenter), vt)

        # ---- 右侧网络状态（给系统按钮留 138）----
        rx = self.width() - self.BTN_W * 3 - 14
        p.setFont(ui_font(F11))
        p.setPen(qc("on_dark2"))
        right_txt = f"镜像清华源 · {_speed_text()}"
        tw = QFontMetrics(ui_font(F11)).horizontalAdvance(right_txt)
        p.drawText(QRectF(rx - tw - 11, 0, tw, TB_H),
                   int(Qt.AlignLeft | Qt.AlignVCenter), right_txt)
        # 呼吸圆点
        p.setPen(Qt.NoPen)
        p.setBrush(qc("primary"))
        p.drawEllipse(QPointF(rx - tw - 20, TB_H / 2), 3, 3)
        p.setBrush(rgba("primary", .16))
        p.drawEllipse(QPointF(rx - tw - 20, TB_H / 2), 6, 6)

        # ---- 系统按钮 ----
        bw = self.BTN_W
        x0 = self.width() - bw * 3
        if self._hover_btn == "close":
            p.fillRect(QRectF(x0 + bw * 2, 0, bw, self.height()), QColor("#E4471F"))
        elif self._hover_btn in ("min", "max"):
            p.fillRect(QRectF(x0 + (0 if self._hover_btn == "min" else bw), 0,
                              bw, self.height()), QColor(255, 255, 255, 22))
        line = QColor("#FFFFFF") if self._hover_btn == "close" else qc("on_dark2")
        cy = self.height() / 2
        p.setPen(QPen(line, 1.0))

        cx = x0 + bw / 2
        p.drawLine(QPointF(cx - 5, cy), QPointF(cx + 5, cy))
        cx = x0 + bw * 1.5
        if self.win.isMaximized():
            p.drawRect(QRectF(cx - 4, cy - 3.5, 7, 7))
            p.drawLine(QPointF(cx - 2, cy - 6), QPointF(cx + 4.5, cy - 6))
        else:
            p.drawRect(QRectF(cx - 4.5, cy - 4.5, 9, 9))
        cx = x0 + bw * 2.5
        p.drawLine(QPointF(cx - 4, cy - 4), QPointF(cx + 4, cy + 4))
        p.drawLine(QPointF(cx + 4, cy - 4), QPointF(cx - 4, cy + 4))
        p.end()


def _speed_text() -> str:
    return "12.6 MB/s"


class HealthCard(QWidget):
    """侧栏底部环境健康卡：环形分数 + 两行字 + 链接。"""

    clicked = Signal()

    H = 96

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._score = 0
        self._pass = 0
        self._total = 0
        self.setFixedHeight(self.H)
        self.setCursor(Qt.PointingHandCursor)
        self._hover = False
        self.setAttribute(Qt.WA_Hover, True)

    def set_score(self, score: int, passed: int, total: int):
        self._score, self._pass, self._total = score, passed, total
        self.update()

    def enterEvent(self, e):
        self._hover = True
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hover = False
        self.update()
        super().leaveEvent(e)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.clicked.emit()
        super().mouseReleaseEvent(e)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(r, 9, 9)
        p.fillPath(path, QColor(255, 255, 255, 15 if self._hover else 12))
        p.setPen(QPen(rgba("line_dark", .6), 1))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)

        # 环形分数
        ring = QRectF(12, 14, 40, 40)
        p.setPen(QPen(QColor(255, 255, 255, 26), 4))
        p.drawEllipse(ring)
        pct = max(0.0, min(1.0, self._score / 100))
        pen = QPen(qc("primary"), 4)
        pen.setCapStyle(Qt.RoundCap)
        p.setPen(pen)
        p.drawArc(ring, 90 * 16, -int(360 * 16 * pct))

        p.setFont(mono_font(F12, 600))
        p.setPen(qc("on_dark"))
        p.drawText(ring, int(Qt.AlignCenter), str(self._score))

        # 文字
        tx = 62
        p.setFont(ui_font(F12, 600))
        p.setPen(qc("on_dark"))
        p.drawText(QRectF(tx, 18, self.width() - tx - 12, 17),
                   int(Qt.AlignLeft | Qt.AlignVCenter), "环境健康")
        p.setFont(ui_font(F11))
        p.setPen(QColor("#8A93A3"))
        sub = f"{self._pass} 项通过 · {max(0, self._total - self._pass)} 项可选"
        p.drawText(QRectF(tx, 35, self.width() - tx - 12, 15),
                   int(Qt.AlignLeft | Qt.AlignVCenter), sub)

        # 链接
        p.setPen(QPen(rgba("line_dark", .55), 1))
        p.drawLine(QPointF(12, self.H - 30), QPointF(self.width() - 12, self.H - 30))
        p.setFont(ui_font(F11, 500))
        p.setPen(qc("lime400"))
        p.drawText(QRectF(12, self.H - 26, self.width() - 40, 20),
                   int(Qt.AlignLeft | Qt.AlignVCenter), "查看体检报告")
        paint_icon(p, "i-chevron", QRectF(self.width() - 26, self.H - 23, 13, 13),
                   qc("lime400"))
        p.end()


class AcctRow(QWidget):
    """侧栏最底部账户行。"""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setFixedHeight(36)
        self._user = "YG"
        self._line1 = "本机 · DESKTOP"
        self._line2 = ""

    def set_info(self, line1: str, line2: str = ""):
        self._line1 = line1
        self._line2 = line2
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        g = _AVATAR_GRAD
        p.setPen(Qt.NoPen)
        p.setBrush(g)
        p.drawEllipse(QRectF(4, 6, 24, 24))
        p.setFont(ui_font(F11, 600))
        p.setPen(QColor("#D7DEEA"))
        p.drawText(QRectF(4, 6, 24, 24), int(Qt.AlignCenter), self._user)

        p.setFont(ui_font(F11, 500))
        p.setPen(qc("on_dark"))
        p.drawText(QRectF(36, 5, self.width() - 60, 14),
                   int(Qt.AlignLeft | Qt.AlignVCenter), self._line1)
        if self._line2:
            p.setFont(ui_font(F11))
            p.setPen(QColor("#8A93A3"))
            p.drawText(QRectF(36, 19, self.width() - 60, 14),
                       int(Qt.AlignLeft | Qt.AlignVCenter), self._line2)
        paint_icon(p, "i-chevron", QRectF(self.width() - 21, 11, 13, 13),
                   QColor("#8A93A3"))
        p.end()


from PySide6.QtGui import QLinearGradient  # noqa: E402

_AVATAR_GRAD = QLinearGradient(0, 0, 24, 24)
_AVATAR_GRAD.setColorAt(0, QColor("#3B4658"))
_AVATAR_GRAD.setColorAt(1, QColor("#232B38"))


class NavLabel(QWidget):
    """侧栏分组标签：11/500、大写、字距 .12em、#8A93A3。"""

    def __init__(self, text: str, arrow: bool = False, parent: QWidget | None = None):
        super().__init__(parent)
        self._text, self._arrow = text, arrow
        self.setFixedHeight(20)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        f = ui_font(F11, 500)
        f.setLetterSpacing(QFont.AbsoluteSpacing, 1.3)
        p.setFont(f)
        p.setPen(QColor("#8A93A3"))
        p.drawText(QRectF(10, 0, self.width() - 24, self.height()),
                   int(Qt.AlignLeft | Qt.AlignVCenter), self._text)
        if self._arrow:
            paint_icon(p, "i-chevron", QRectF(self.width() - 23, 3, 13, 13),
                       rgba("#8A93A3", .7))
        p.end()


class Sidebar(QWidget):
    navigate = Signal(str)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setFixedWidth(SB_W)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(f"background:{C['ink950']};")

        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 12, 10, 8)
        lay.setSpacing(2)

        self.items: dict[str, NavItem] = {}
        for gi, (group, rows) in enumerate(NAV_GROUPS):
            if gi:
                lay.addSpacing(16)
            lay.addWidget(NavLabel(group))
            lay.addSpacing(4)
            for key, text, icon, badge in rows:
                it = NavItem(key, text, icon, badge, self)
                it.clicked.connect(self.navigate)
                lay.addWidget(it)
                self.items[key] = it

        lay.addStretch(1)

        # ---- 资源包卡 ----
        pack = QWidget(self)
        pack.setObjectName("sbPack")
        pl = QVBoxLayout(pack)
        pl.setContentsMargins(11, 10, 11, 9)
        pl.setSpacing(5)
        head = QHBoxLayout()
        head.setContentsMargins(0, 0, 0, 0)
        head.setSpacing(6)
        head.addWidget(IconWidget("i-folder", 15, "lime400", pack))
        head.addWidget(label("资源包", F11, "on_dark", 600))
        head.addStretch(1)
        pl.addLayout(head)
        pl.addSpacing(2)
        self._pack_rows: dict[str, QLabel] = {}
        for key, text in (("keil", "MDK524a"), ("ch340", "CH340 驱动"), ("fix", "修复文件")):
            r = QWidget(pack)
            rl = QHBoxLayout(r)
            rl.setContentsMargins(0, 1, 0, 1)
            rl.setSpacing(8)
            rl.addWidget(label(text, F11, "nav_dim"))
            rl.addStretch(1)
            v = label("—", F11, "on_dark2", mono=True)
            rl.addWidget(v)
            self._pack_rows[key] = v
            pl.addWidget(r)
        pl.addSpacing(3)
        open_link = label("打开资源目录 ›", F11, "lime400", 500)
        open_link.setCursor(Qt.PointingHandCursor)
        open_link.mouseReleaseEvent = lambda _e: self.window().notify(
            f"资源目录：{core.ASSETS}", "info") or core.open_path(core.ASSETS)
        pl.addWidget(open_link)
        lay.addWidget(pack)

        pack.setStyleSheet(
            f"#sbPack{{background:rgba(255,255,255,0.045);"
            f"border:1px solid rgba(255,255,255,0.06);border-radius:9px;}}")

        # ---- 健康卡 ----
        lay.addSpacing(8)
        self.health = HealthCard(self)
        self.health.clicked.connect(lambda: self.navigate.emit("home"))
        lay.addWidget(self.health)

        # ---- 账户 ----
        lay.addSpacing(2)
        self.acct = AcctRow(self)
        lay.addWidget(self.acct)
        self._pack = pack

    def set_active(self, key: str):
        for k, it in self.items.items():
            it.set_on(k == key)

    def set_pack(self, text: dict[str, str]):
        for k, v in text.items():
            if k in self._pack_rows:
                self._pack_rows[k].setText(v)

    def set_badge(self, key: str, text: str):
        it = self.items.get(key)
        if it:
            it.set_badge(text)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.fillRect(self.rect(), qc("ink950"))
        p.setPen(QPen(rgba("line_dark", .5), 1))
        p.drawLine(self.width() - 1, 0, self.width() - 1, self.height())
        p.end()


class StatusBar(QWidget):
    """26px 浅米底状态栏。"""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setFixedHeight(STB_H)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self._items: list[tuple[str, str]] = []

    def set_items(self, items: list[tuple[str, str]]):
        """items: [(标签, 值)]，值为空时只当普通文本。"""
        self._items = list(items)
        self.update()

    def update_env(self, env: core.Env, assets: Path | None = None):
        base = assets or core.ASSETS
        packs = core.asset_inventory(base)
        n_ok = sum(1 for it in packs if it.path.exists())
        self.set_items([
            ("后台就绪", ""),
            ("资源", f"{n_ok}/{len(packs)} 完整"),
            ("权限", "管理员" if env.admin else "标准用户"),
            ("UV4", f"{len(env.uv4)} 处"),
            ("系统", core.windows_label()),
        ])

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.fillRect(self.rect(), qc("statusbar"))
        p.setPen(QPen(qc("line"), 1))
        p.drawLine(0, 0, self.width(), 0)

        x = 14.0
        f = ui_font(F11)
        fm = QFontMetrics(f)
        for i, (k, v) in enumerate(self._items):
            if i:
                p.setPen(QPen(qc("line2"), 1))
                p.drawLine(QPointF(x, 8), QPointF(x, STB_H - 8))
                x += 12
            if i == 0:
                p.setPen(Qt.NoPen)
                p.setBrush(qc("primary_press"))
                p.drawEllipse(QPointF(x + 3, STB_H / 2), 3, 3)
                x += 11
            p.setFont(f)
            p.setPen(qc("muted"))
            p.drawText(QRectF(x, 0, fm.horizontalAdvance(k) + 2, STB_H),
                       int(Qt.AlignLeft | Qt.AlignVCenter), k)
            x += fm.horizontalAdvance(k) + 6
            if v:
                mf = mono_font(F11)
                p.setFont(mf)
                p.setPen(qc("text2"))
                p.drawText(QRectF(x, 0, QFontMetrics(mf).horizontalAdvance(v) + 2, STB_H),
                           int(Qt.AlignLeft | Qt.AlignVCenter), v)
                x += QFontMetrics(mf).horizontalAdvance(v) + 6

        # 右侧标语
        p.setFont(ui_font(F11))
        p.setPen(qc("muted"))
        tail = "本地运行 · 不上传工程文件"
        tw = QFontMetrics(ui_font(F11)).horizontalAdvance(tail)
        p.drawText(QRectF(self.width() - tw - 14, 0, tw, STB_H),
                   int(Qt.AlignRight | Qt.AlignVCenter), tail)
        paint_icon(p, "i-shield", QRectF(self.width() - tw - 33, 6, 14, 14),
                   qc("faint"))
        p.end()


class MainWindow(QWidget):
    """应用主窗体：外壳 + 页面栈；页面切换由 navigate(key) 驱动。"""

    def __init__(self, store=None):
        super().__init__()
        self.store = store
        self.setWindowTitle(core.APP_NAME)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowSystemMenuHint |
                            Qt.WindowMinMaxButtonsHint)
        self.setMinimumSize(1100, 700)
        self.resize(1280, 800)
        self.setFont(ui_font(F13))
        self._drag_off: QPoint | None = None
        self.pages: dict[str, QWidget] = {}
        self.current = ""

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self.titlebar = TitleBar(self)
        outer.addWidget(self.titlebar)

        body = QWidget(self)
        bl = QHBoxLayout(body)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.setSpacing(0)
        self.sidebar = Sidebar(body)
        self.sidebar.navigate.connect(self.navigate)
        bl.addWidget(self.sidebar)

        self.stack_host = QWidget(body)
        self.stack_host.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.stack_lay = QVBoxLayout(self.stack_host)
        self.stack_lay.setContentsMargins(0, 0, 0, 0)
        self.stack_lay.setSpacing(0)
        bl.addWidget(self.stack_host, 1)
        outer.addWidget(body, 1)

        self.statusbar = StatusBar(self)
        outer.addWidget(self.statusbar)

        # 全局轻提示：叠在最上层，任何动作都能立刻给一句反馈
        self.toast = Toast(self)
        self.toast.hide()

        if self.store is not None:
            self.store.env_changed.connect(self.sync_shell)
            self.store.config_changed.connect(self.sync_shell)
            self.store.notified.connect(self.toast.pop)
            self.sync_shell()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if getattr(self, "toast", None) is not None:
            self.toast._place()

    def notify(self, text: str, level: str = "ok"):
        """弹一条轻提示。日志由调用方按需要自己写，避免重复。"""
        self.toast.pop(text, level if level in ("ok", "info", "warn", "error") else "ok")

    def paintEvent(self, _e):
        p = QPainter(self)
        p.fillRect(self.rect(), qc("bg"))
        p.end()

    def focus_global_search(self):
        page = self.pages.get(self.current)
        if page is not None and hasattr(page, "focus_search"):
            page.focus_search()
        else:
            self.navigate("log")

    # ---- 系统拖动 ----
    def start_system_drag(self):
        if sys.platform == "win32":
            try:
                hwnd = int(self.winId())
                ctypes.windll.user32.ReleaseCapture()
                ctypes.windll.user32.SendMessageW(hwnd, 0x00A1, 2, 0)
                return
            except Exception:
                pass
        self._drag_off = self.cursor().pos() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, e):
        if self._drag_off is not None and e.buttons() & Qt.LeftButton:
            self.move(e.globalPosition().toPoint() - self._drag_off)
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e):
        self._drag_off = None
        super().mouseReleaseEvent(e)

    def toggle_max(self):
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    # ---- 页面 ----
    def register(self, key: str, page: QWidget):
        self.pages[key] = page
        self.stack_lay.addWidget(page)
        page.hide()

    def navigate(self, key: str):
        if key not in self.pages:
            return
        for k, p in self.pages.items():
            p.setVisible(k == key)
        self.current = key
        self.sidebar.set_active(key)
        page = self.pages[key]
        if hasattr(page, "on_show"):
            page.on_show()

    # ---- 外壳数据同步 ----
    def sync_shell(self):
        if self.store is None:
            return
        env = self.store.env
        assets = self.store.assets

        def size_of(path: Path) -> str:
            try:
                return core.human_size(path.stat().st_size) if path.exists() else "缺失"
            except OSError:
                return "缺失"

        fixes = sum(len(v) for v in core.fix_files(assets).values())
        self.sidebar.set_pack({
            "keil": size_of(assets / "Keil" / "MDK524a.EXE"),
            "ch340": size_of(assets / "CH340" / "SETUP.EXE"),
            "fix": f"{fixes} 个" if fixes else "缺失",
        })
        self.sidebar.acct.set_info(
            f"本机 · {core.windows_label().split()[0] if core.windows_label() else 'Windows'}",
            "本地账户")

        # 体检分数：4 项核心检查
        checks = [
            env.keil_ok,
            env.ch340,
            bool(env.uv4),
            env.admin,
        ]
        passed = sum(1 for c in checks if c)
        self.sidebar.health.set_score(int(passed / len(checks) * 100), passed, len(checks))
        self.sidebar.set_badge("keil", "" if env.keil_ok else "1")
        self.sidebar.set_badge("driver", "" if env.ch340 else "1")

        self.statusbar.update_env(env, assets)
