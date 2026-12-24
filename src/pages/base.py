# -*- coding: utf-8 -*-
"""页面公共骨架：页头（固定）+ 可滚动内容 + 左右两栏。

页头照设计稿 .page-head：
    上下留白 20/16，左右 26，底部 1px 线，背景从 #FBFAF6 淡到 canvas
    面包屑 11px › 标题 27/700 行内可挂胶囊 › 说明 13px
"""
from __future__ import annotations

from typing import Sequence

from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QFont, QFontMetrics, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import (
    QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget,
)

import core
from state import Store
from theme import (
    C, F11, F12, F13, F16, F27, GAP, RAIL_W, W_DISPLAY, W_STRONG, W_UI,
    mono_font, qc, ui_font,
)
from widgets import Tag, VScroll, label

PAD_L = 28
PAD_R = 28


class PageHead(QWidget):
    """页头：面包屑 + 大标题（可带胶囊）+ 说明 + 右侧动作。"""

    def __init__(self, title: str, sub: str = "",
                 actions: Sequence[QWidget] = (), parent: QWidget | None = None,
                 crumb: str = "", pill: tuple[str, str] | None = None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        self._crumb = crumb or f"工作台 › {title}"

        lay = QHBoxLayout(self)
        lay.setContentsMargins(PAD_L, 22, PAD_R, 15)
        lay.setSpacing(20)

        box = QVBoxLayout()
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(0)

        self.crumb = QLabel(self._crumb)
        self.crumb.setFont(ui_font(F11))
        self.crumb.setStyleSheet(f"color:{C['faint']};")
        self.crumb.setFixedHeight(15)
        box.addWidget(self.crumb)
        box.addSpacing(7)

        # 标题行：标题 + 可选胶囊
        trow = QHBoxLayout()
        trow.setContentsMargins(0, 0, 0, 0)
        trow.setSpacing(10)
        self.title = QLabel(title)
        f = ui_font(F27, W_DISPLAY)
        f.setLetterSpacing(QFont.PercentageSpacing, 97.5)
        self.title.setFont(f)
        self.title.setStyleSheet(f"color:{C['text']};")
        trow.addWidget(self.title)
        self.pill = Tag(pill[0], pill[1], dot=True) if pill else None
        if self.pill:
            trow.addWidget(self.pill, 0, Qt.AlignVCenter)
        trow.addStretch(1)
        box.addLayout(trow)
        box.addSpacing(4)

        self.sub = QLabel(sub)
        self.sub.setFont(ui_font(F13))
        self.sub.setStyleSheet(f"color:{C['muted']};")
        box.addWidget(self.sub)
        lay.addLayout(box, 1)

        act = QWidget(self)
        al = QHBoxLayout(act)
        al.setContentsMargins(0, 0, 0, 2)
        al.setSpacing(8)
        self.actions = list(actions)
        for a in self.actions:
            al.addWidget(a, 0, Qt.AlignBottom)
        lay.addWidget(act, 0, Qt.AlignBottom)

        # 照设计稿 .page-head：padding 20/16、crumb 15、标题 35、说明 20
        self.setFixedHeight(22 + 15 + 7 + 35 + 4 + 20 + 15)

    def set_sub(self, text: str):
        self.sub.setText(text)

    def set_pill(self, text: str, kind: str = "ok"):
        if self.pill is None:
            return
        self.pill.set(text, kind)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, False)
        g = QLinearGradient(0, 0, 0, self.height())
        g.setColorAt(0.0, qc("surface_hover"))
        g.setColorAt(1.0, qc("bg"))
        p.fillRect(self.rect(), g)
        p.setPen(QPen(qc("line"), 1))
        p.drawLine(QPointF(0, self.height() - 0.5), QPointF(self.width(), self.height() - 0.5))
        p.end()


class Page(QWidget):
    """所有页面的基类。子类在 build() 里往 self.col / self.rail 塞内容。

    flush=True 时照设计稿 .page-body.is-flush：不留内边距、不滚动，
    内容自己撑满（日志页的终端要一直贴到窗口底部）。
    """

    key = ""
    title = ""
    crumb = ""
    flush = False

    def __init__(self, store: Store, parent: QWidget | None = None):
        super().__init__(parent)
        self.store = store
        self._built = False
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        self.head_host = QVBoxLayout()
        self.head_host.setContentsMargins(0, 0, 0, 0)
        self.head_host.setSpacing(0)
        outer.addLayout(self.head_host)
        if self.flush:
            self.scroll = None
            self.inner = QWidget(self)
            self.root = QVBoxLayout(self.inner)
            self.root.setContentsMargins(0, 0, 0, 0)
            self.root.setSpacing(0)
            outer.addWidget(self.inner, 1)
        else:
            self.scroll = VScroll((PAD_L, 20, PAD_R, 28), 0, self)
            outer.addWidget(self.scroll, 1)
            self.root = self.scroll.lay
            self.inner = self.scroll.inner
        self.head: PageHead | None = None
        self.col: QVBoxLayout | None = None
        self.rail: QVBoxLayout | None = None

    # ---- 构建工具 ----
    def add_head(self, title: str, sub: str, actions: Sequence[QWidget] = (),
                 pill: tuple[str, str] | None = None):
        self.head = PageHead(title, sub, actions, self,
                             crumb=self.crumb or f"工作台 › {title}", pill=pill)
        self.head_host.addWidget(self.head)
        return self.head

    def add_grid(self):
        host = QWidget(self.inner)
        gl = QHBoxLayout(host)
        gl.setContentsMargins(0, 0, 0, 0)
        gl.setSpacing(GAP)
        gl.setAlignment(Qt.AlignTop)
        left = QWidget(host)
        self.col = QVBoxLayout(left)
        self.col.setContentsMargins(0, 0, 0, 0)
        self.col.setSpacing(GAP)
        self.col.setAlignment(Qt.AlignTop)
        right = QWidget(host)
        right.setFixedWidth(RAIL_W)
        self.rail = QVBoxLayout(right)
        self.rail.setContentsMargins(0, 0, 0, 0)
        self.rail.setSpacing(GAP)
        self.rail.setAlignment(Qt.AlignTop)
        gl.addWidget(left, 1)
        gl.addWidget(right, 0)
        self.root.addWidget(host)
        return self.col, self.rail

    def add_col_only(self, spacing: int = GAP):
        host = QWidget(self.inner)
        lay = QVBoxLayout(host)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(spacing)
        self.root.addWidget(host)
        return lay

    def add_top(self, w: QWidget, gap: int = GAP):
        """在页头下面第一行插入一条通栏内容。"""
        host = QWidget(self.inner)
        hl = QVBoxLayout(host)
        hl.setContentsMargins(0, 0, 0, gap)
        hl.addWidget(w)
        self.root.insertWidget(0, host)
        return host

    # ---- 生命周期 ----
    def ensure_built(self):
        if not self._built:
            self._built = True
            self.build()

    # ---- 反馈 ----
    def notify(self, text: str, level: str = "ok"):
        """弹一条轻提示，同时写进运行日志。"""
        win = self.window()
        if hasattr(win, "notify"):
            win.notify(text, level)
        else:
            self.store.log(text, level)

    def open_path(self, path) -> bool:
        """在资源管理器里打开目录/文件，并把结果反馈给用户。"""
        res = core.open_path(path)
        if res.ok:
            self.notify(f"已在资源管理器中打开：{Path(str(path)).name}", "info")
        elif "不存在" in res.message:
            self.notify(res.message, "warn")
        else:
            self.notify(res.message, "error")
        return res.ok

    def run_plain(self, path) -> bool:
        res = core.run_plain(path)
        if res.ok:
            self.notify(f"已启动 {Path(str(path)).name}", "ok")
        else:
            self.notify(res.message, "error")
        return res.ok

    def run_shell(self, path, what: str = "") -> bool:
        """交给系统默认程序打开（.pack / .pdf / .doc …）。"""
        res = core.run_shell(path)
        label_ = what or Path(str(path)).name
        if res.ok:
            self.notify(f"正在打开 {label_}", "info")
        else:
            self.notify(res.message, "error")
        return res.ok

    def copy_text(self, text: str, what: str = "内容"):
        from PySide6.QtWidgets import QApplication
        QApplication.clipboard().setText(text)
        self.notify(f"已复制{what}到剪贴板", "ok")

    def build(self):
        pass

    def on_show(self):
        self.ensure_built()
        self.refresh()

    def refresh(self):
        pass


def sub_head(title: str, right: str = "") -> QWidget:
    w = QWidget()
    lay = QHBoxLayout(w)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.addWidget(label(title, F12, "text", W_STRONG))
    lay.addStretch(1)
    if right:
        lay.addWidget(label(right, F11, "faint"))
    return w
