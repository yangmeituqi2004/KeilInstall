# -*- coding: utf-8 -*-
"""页面级零件：勾选项、路径行、时间线、分段控件、搜索框、日志行。"""
from __future__ import annotations

from typing import Callable, Sequence

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFontMetrics, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QHBoxLayout, QLabel, QLineEdit, QVBoxLayout, QWidget,
)

from icons import paint_icon
from theme import (
    C, F11, F12, F13, RAD_MD, RAD_SM, W_BODY, W_UI, mono_font, qc, ui_font,
)
from widgets import ElideLabel, IconWidget, btn, label

# 深色终端用色（不在浅色 token 里）
TERM_TS = "#7A8394"
TERM_TXT = "#AEB6C4"
TERM_WHITE = "#EAEDF2"
LV_COLOR = {"info": "#7FC7F0", "ok": "#C6F24E", "warn": "#F6C266",
            "error": "#FF8A72", "done": "#C6F24E"}
LV_TEXT = {"info": "INFO", "ok": "OK", "warn": "WARN",
           "error": "ERR", "done": "OK"}


class CheckRow(QWidget):
    """可点的多选行：方框 + 标题 + 说明。"""

    changed = Signal(bool)

    def __init__(self, title: str, sub: str = "", on: bool = True,
                 parent: QWidget | None = None):
        super().__init__(parent)
        self._on = on
        self._hover = False
        self.setAttribute(Qt.WA_Hover, True)
        self.setCursor(Qt.PointingHandCursor)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(11, 8, 12, 8)
        lay.setSpacing(10)
        self._box = QWidget(self)
        self._box.setFixedSize(15, 15)
        self._box.paintEvent = self._paint_box      # type: ignore[assignment]
        lay.addWidget(self._box, 0, Qt.AlignTop)
        box = QVBoxLayout()
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(2)
        t = label(title, F12, "text", W_UI)
        t.setFixedHeight(19)
        box.addWidget(t)
        self._sub = QLabel(sub)
        self._sub.setFont(ui_font(F11))
        self._sub.setStyleSheet(f"color:{C['muted']};")
        self._sub.setWordWrap(True)
        self._sub.setFixedHeight(17)
        if sub:
            box.addWidget(self._sub)
        lay.addLayout(box, 1)

    def is_on(self) -> bool:
        return self._on

    def set_on(self, on: bool):
        self._on = on
        self._box.update()
        self.update()

    def set_sub(self, text: str):
        self._sub.setText(text)
        self._sub.setVisible(bool(text))

    def _paint_box(self, _e):
        p = QPainter(self._box)
        p.setRenderHint(QPainter.Antialiasing, True)
        r = QRectF(0.75, 0.75, 13.5, 13.5)
        path = QPainterPath()
        path.addRoundedRect(r, 4, 4)
        if self._on:
            p.fillPath(path, qc("primary"))
            p.setPen(QPen(qc("lime700"), 1.2))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)
            pen = QPen(qc("primary_ink"), 1.9)
            pen.setCapStyle(Qt.RoundCap)
            pen.setJoinStyle(Qt.RoundJoin)
            p.setPen(pen)
            p.drawPolyline([QPointF(3.8, 8.0), QPointF(6.4, 10.6), QPointF(11.2, 4.9)])
        else:
            p.fillPath(path, qc("surface"))
            p.setPen(QPen(QColor("#C2BFB2") if self._hover else qc("line2"), 1.5))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)
        p.end()

    def enterEvent(self, e):
        self._hover = True
        self._box.update()
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hover = False
        self._box.update()
        self.update()
        super().leaveEvent(e)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.set_on(not self._on)
            self.changed.emit(self._on)
        super().mouseReleaseEvent(e)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        if self._hover:
            p.fillRect(self.rect(), qc("surface_hover"))
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(r, RAD_MD, RAD_MD)
        p.fillPath(path, qc("surface_hover") if self._hover else qc("surface"))
        on = self._on
        p.setPen(QPen(qc("lime700") if on else
                      (QColor("#C2BFB2") if self._hover else qc("line2")), 1))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)
        p.end()


class PathRow(QWidget):
    """只读路径行：图标 + mono 路径 + 右侧小按钮。"""

    def __init__(self, path: str, action: str | None = "更改",
                 on_action: Callable[[], None] | None = None,
                 icon: str = "i-folder", parent: QWidget | None = None):
        super().__init__(parent)
        self.setFixedHeight(32)
        self._hover = False
        self.setAttribute(Qt.WA_Hover, True)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 0, 4, 0)
        lay.setSpacing(8)
        lay.addWidget(IconWidget(icon, 16, "faint", self))
        self._text = path
        # 路径可能很长：用省略号标签，别把整行最小宽度撑爆
        self._lbl = ElideLabel(path, F12, "text2", W_BODY, mono=True, parent=self)
        lay.addWidget(self._lbl, 1)
        self._action = None
        if action:
            self._action = btn(action, "ghost", "sm")
            self._action.setFixedHeight(24)
            if on_action:
                self._action.clicked.connect(lambda: on_action())
            lay.addWidget(self._action)

    def minimumSizeHint(self) -> QSize:
        return QSize(180, 32)

    def set_path(self, path: str):
        self._text = path
        self._lbl.set_text(path)
        self._lbl.setToolTip(path)

    def path(self) -> str:
        return self._text

    def enterEvent(self, e):
        self._hover = True
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hover = False
        self.update()
        super().leaveEvent(e)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(r, RAD_SM, RAD_SM)
        p.fillPath(path, qc("surface"))
        p.setPen(QPen(QColor("#C2BFB2") if self._hover else qc("line2"), 1))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)
        p.end()


class Timeline(QWidget):
    """竖向步骤时间线：done / now / todo 三态。"""

    def __init__(self, steps: Sequence[tuple[str, str]], parent: QWidget | None = None):
        super().__init__(parent)
        self.steps = list(steps)
        self.states = ["todo"] * len(self.steps)
        self.setMinimumHeight(1)

    def set_states(self, states: Sequence[str]):
        self.states = list(states)
        self.update()

    def _row_h(self, sub: str) -> int:
        fm = QFontMetrics(ui_font(F12))
        sfm = QFontMetrics(mono_font(F11))
        return 8 + fm.height() + (sfm.height() + 1 if sub else 0) + 8

    def sizeHint(self) -> QSize:
        h = sum(self._row_h(sub) for _t, sub in self.steps)
        return QSize(200, h + 4)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        fm = QFontMetrics(ui_font(F12))
        sfm = QFontMetrics(mono_font(F11))
        y = 4.0
        cx = 12.0
        for i, (title, sub) in enumerate(self.steps):
            st = self.states[i] if i < len(self.states) else "todo"
            row_h = self._row_h(sub)
            cy = y + 8 + fm.height() / 2.0
            # 连线
            if i < len(self.steps) - 1:
                p.setPen(QPen(qc("line"), 1))
                p.drawLine(QPointF(cx, cy + 9), QPointF(cx, y + row_h + 3))
            # 状态点
            if st == "now":
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(198, 242, 78, 66))
                p.drawEllipse(QPointF(cx, cy), 8.5, 8.5)
                p.setBrush(qc("primary"))
                p.drawEllipse(QPointF(cx, cy), 5, 5)
            elif st == "done":
                p.setPen(Qt.NoPen)
                p.setBrush(qc("ink900"))
                p.drawEllipse(QPointF(cx, cy), 5.5, 5.5)
                p.setPen(QPen(qc("primary"), 1.6))
                p.setBrush(Qt.NoBrush)
                p.drawPolyline([QPointF(cx - 2.4, cy + .2), QPointF(cx - .2, cy + 2.2),
                                QPointF(cx + 2.6, cy - 2.2)])
            else:
                p.setPen(QPen(qc("line2"), 1))
                p.setBrush(qc("surface"))
                p.drawEllipse(QPointF(cx, cy), 4.5, 4.5)

            tx = cx + 14
            p.setFont(ui_font(F12, 600 if st == "now" else 400))
            p.setPen(qc("text" if st in ("done", "now") else "muted"))
            p.drawText(QRectF(tx, y + 10, self.width() - tx - 4, fm.height()),
                       int(Qt.AlignLeft | Qt.AlignVCenter), title)
            if sub:
                p.setFont(mono_font(F11))
                p.setPen(qc("faint"))
                p.drawText(QRectF(tx, y + 10 + fm.height() + 1,
                                  self.width() - tx - 4, sfm.height()),
                           int(Qt.AlignLeft | Qt.AlignVCenter), sub)
            y += row_h
        p.end()


class Seg(QWidget):
    """分段控件：一组小按钮，只有一个 is-on。"""

    changed = Signal(int)

    H = 28
    BTN_H = 24

    def __init__(self, items: Sequence[tuple[str, str]], current: int = 0,
                 parent: QWidget | None = None):
        super().__init__(parent)
        self._items = list(items)
        self._cur = current
        self._hover = -1
        self.setMouseTracking(True)
        self.setFixedHeight(self.H)
        self.setCursor(Qt.PointingHandCursor)

    def set_current(self, i: int, emit: bool = True):
        if not 0 <= i < len(self._items):
            return
        changed = i != self._cur
        self._cur = i
        self.update()
        if emit and changed:
            self.changed.emit(i)

    def current(self) -> int:
        return self._cur

    def _width(self) -> int:
        return self.sizeHint().width()

    def _hit(self, x: int) -> int:
        cx = 2.0
        fm = QFontMetrics(ui_font(F12, W_UI))
        for i, (text, n) in enumerate(self._items):
            w = fm.horizontalAdvance(text) + (16 if n else 0) + 20
            if x < cx + w:
                return i
            cx += w
        return len(self._items) - 1

    def _rects(self):
        fm = QFontMetrics(ui_font(F12, W_UI))
        out, x = [], 2.0
        for text, n in self._items:
            w = fm.horizontalAdvance(text) + (16 if n else 0) + 20
            out.append((QRectF(x, 2, w, self.BTN_H), text, n))
            x += w
        return out

    def sizeHint(self) -> QSize:
        rs = self._rects()
        return QSize(int(rs[-1][0].right() + 2) if rs else 60, self.H)

    def mouseMoveEvent(self, e):
        i = self._hit(int(e.position().x()))
        if i != self._hover:
            self._hover = i
            self.update()
        super().mouseMoveEvent(e)

    def leaveEvent(self, e):
        self._hover = -1
        self.update()
        super().leaveEvent(e)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.set_current(self._hit(int(e.position().x())))
        super().mouseReleaseEvent(e)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        bg = QPainterPath()
        bg.addRoundedRect(QRectF(0, 0, self._width(), self.H), RAD_SM, RAD_SM)
        p.fillPath(bg, qc("surface2"))
        p.setPen(QPen(qc("line"), 1))
        p.setBrush(Qt.NoBrush)
        p.drawPath(bg)
        for i, (r, text, n) in enumerate(self._rects()):
            if i == self._cur:
                path = QPainterPath()
                path.addRoundedRect(r, 5, 5)
                p.fillPath(path, qc("surface"))
                p.setPen(QPen(QColor(22, 26, 34, 18), 1))
                p.setBrush(Qt.NoBrush)
                p.drawPath(path)
            elif i == self._hover:
                path = QPainterPath()
                path.addRoundedRect(r, 5, 5)
                p.fillPath(path, QColor(255, 255, 255, 130))
            p.setFont(ui_font(F12, 600 if i == self._cur else W_UI))
            p.setPen(qc("text" if i == self._cur else "muted"))
            p.drawText(r, int(Qt.AlignCenter), text)
        p.end()


class SearchBox(QLineEdit):
    def __init__(self, placeholder: str = "搜索…", parent: QWidget | None = None):
        super().__init__(parent)
        self.setPlaceholderText(placeholder)
        self.setFixedHeight(30)
        self.setFont(ui_font(F12))
        self.setClearButtonEnabled(True)
        self.setStyleSheet(
            f"QLineEdit{{background:{C['surface']};border:1px solid {C['line2']};"
            f"border-radius:{RAD_SM}px;padding-left:9px;font-size:{F12}px;"
            f"color:{C['text']};}}"
            f"QLineEdit:hover{{border-color:#C2BFB2;}}"
            f"QLineEdit:focus{{border-color:{C['lime700']};"
            f"background:{C['surface']};}}")


class LogRow(QWidget):
    """深色终端里的一行：时间 / 级别 / 消息。"""

    def __init__(self, clock: str, msg: str, level: str = "info",
                 width_cols: int = 1200, parent: QWidget | None = None):
        super().__init__(parent)
        self.clock, self.msg, self.level = clock, msg, level
        self.setAttribute(Qt.WA_Hover, True)
        self._hover = False
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 3, 14, 3)
        lay.setSpacing(10)
        t = QLabel(clock)
        t.setFont(mono_font(F12))
        t.setStyleSheet(f"color:{TERM_TS};")
        t.setFixedWidth(60)
        lay.addWidget(t, 0, Qt.AlignTop)
        lv = QLabel(LV_TEXT.get(level, "INFO"))
        lv.setFont(mono_font(F11, 600))
        lv.setStyleSheet(f"color:{LV_COLOR.get(level, TERM_TXT)};")
        lv.setFixedWidth(38)
        lay.addWidget(lv, 0, Qt.AlignTop)
        m = QLabel(msg)
        m.setFont(mono_font(F12))
        m.setWordWrap(True)
        m.setTextInteractionFlags(Qt.TextSelectableByMouse)
        m.setStyleSheet(f"color:{TERM_WHITE if level in ('error', 'ok', 'done') else TERM_TXT};")
        lay.addWidget(m, 1)

    def enterEvent(self, e):
        self._hover = True
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hover = False
        self.update()
        super().leaveEvent(e)

    def paintEvent(self, _e):
        p = QPainter(self)
        if self._hover:
            p.fillRect(self.rect(), QColor(255, 255, 255, 9))
        p.end()
