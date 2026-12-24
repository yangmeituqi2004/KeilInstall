# -*- coding: utf-8 -*-
"""基础部件：卡片、按钮、胶囊、表格、导航项、开关、进度。全部按设计稿手绘。

设计口径（来自 tokens.css / app.css）：
- 按钮三档高度 28 / 32 / 38，圆角 7，主按钮青柠底墨字
- 胶囊高 21，圆角全，字号 11，前置 5px 圆点
- 卡片圆角 13，1px 线，极淡投影
- 表头高 34（sunken 底、11/500、字距 .05em），行高 40
- 开关 36×24（轨道内缩 2px，滑块 16）
"""
from __future__ import annotations

from typing import Callable, Iterable, Sequence

from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor, QFont, QFontMetrics, QIcon, QLinearGradient, QPainter, QPainterPath,
    QPen, QPixmap, QRadialGradient,
)
from PySide6.QtWidgets import (
    QLayout,
    QFrame, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QVBoxLayout, QWidget,
)

from icons import paint_icon
from theme import (
    C, F11, F12, F13, F16, RAD_LG, RAD_MD, RAD_SM, RAD_XS, W_BODY, W_DISPLAY,
    W_STRONG, W_UI, mono_font, qc, rgba, ui_font,
)


# ---------------- 图标 ----------------
def make_icon(name: str, size: int = 16, color: str | None = None,
              stroke: float | None = None) -> QIcon:
    dpr = 2
    pm = QPixmap(size * dpr, size * dpr)
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    paint_icon(p, name, QRectF(0, 0, size, size), qc(color or "faint"), stroke)
    p.end()
    return QIcon(pm)


class IconWidget(QWidget):
    """单个线稿图标。线宽默认按尺寸自动算，需要铁定粗细时才传 stroke。"""

    def __init__(self, name: str, size: int = 16, color: str = "faint",
                 parent: QWidget | None = None, stroke: float | None = None):
        super().__init__(parent)
        self._name, self._color, self._stroke = name, color, stroke
        self.setFixedSize(size, size)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)

    def set_color(self, color: str):
        if color != self._color:
            self._color = color
            self.update()

    def set_icon(self, name: str):
        if name != self._name:
            self._name = name
            self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        paint_icon(p, self._name, QRectF(self.rect()), qc(self._color), self._stroke)
        p.end()


class Mark(QWidget):
    """品牌标记：青柠圆角方块 + 墨色芯片图形。"""

    def __init__(self, size: int = 24, parent: QWidget | None = None):
        super().__init__(parent)
        self.setFixedSize(size, size)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        r = QRectF(self.rect())
        path = QPainterPath()
        path.addRoundedRect(r, 6, 6)
        p.fillPath(path, qc("primary"))
        s = r.width()
        paint_icon(p, "i-chip", r.adjusted(s * .2, s * .2, -s * .2, -s * .2),
                   qc("primary_ink"))
        p.end()


# ---------------- 点 / 胶囊 ----------------
DOT_COLORS = {
    "ok": "dot_ok", "warn": "dot_warn", "busy": "dot_busy", "idle": "dot_idle",
    "accent": "accent", "danger": "danger", "primary": "primary",
}


class Dot(QWidget):
    def __init__(self, kind: str = "idle", d: int = 6, parent: QWidget | None = None):
        super().__init__(parent)
        self._kind = kind
        self.setFixedSize(d, d)

    def set_kind(self, kind: str):
        self._kind = kind
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setPen(Qt.NoPen)
        p.setBrush(qc(DOT_COLORS.get(self._kind, "dot_idle")))
        p.drawEllipse(QRectF(self.rect()))
        p.end()


# 胶囊配色：(底色, 字色, 字重)
PILL_STYLE = {
    "ok": ("ok_soft", "ok", W_UI),
    "warn": ("warn_soft", "warn", W_UI),
    "busy": ("primary_soft", "primary_ink", W_STRONG),
    "lime": ("primary", "primary_ink", W_STRONG),
    "idle": ("surface2", "muted", W_UI),
    "neutral": ("surface2", "muted", W_UI),
    "accent": ("accent_soft", "danger", W_UI),
    "danger": ("danger_soft", "danger", W_UI),
    "live": ("ok_soft", "ok", W_UI),
}

PILL_DOT = {
    "ok": "ok", "warn": "dot_warn", "busy": "primary", "lime": "primary_ink",
    "idle": "dot_idle", "neutral": "dot_idle", "accent": "accent",
    "danger": "danger", "live": "ok",
}


class Tag(QWidget):
    """状态胶囊：高 21，圆角全，可带 5px 圆点。"""

    H = 21

    def __init__(self, text: str = "", kind: str = "idle", dot: bool = False,
                 parent: QWidget | None = None):
        super().__init__(parent)
        self._text, self._kind, self._dot = text, kind, dot
        self._font = ui_font(F11, PILL_STYLE.get(kind, PILL_STYLE["idle"])[2])
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self._resize()

    def _resize(self):
        fm = QFontMetrics(self._font)
        w = fm.horizontalAdvance(self._text) + 16 + (10 if self._dot else 0)
        self.setFixedSize(max(w, 22), self.H)

    def set(self, text: str, kind: str | None = None):
        self._text = text
        if kind:
            self._kind = kind
            self._font = ui_font(F11, PILL_STYLE.get(kind, PILL_STYLE["idle"])[2])
        self._resize()
        self.update()

    def set_kind(self, kind: str):
        self.set(self._text, kind)

    def text(self) -> str:
        return self._text

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        bg, fg, _w = PILL_STYLE.get(self._kind, PILL_STYLE["idle"])
        path = QPainterPath()
        path.addRoundedRect(QRectF(self.rect()), self.H / 2, self.H / 2)
        p.fillPath(path, qc(bg))
        x = 8.0
        if self._dot:
            p.setPen(Qt.NoPen)
            p.setBrush(qc(PILL_DOT.get(self._kind, "dot_idle")))
            p.drawEllipse(QRectF(x, (self.H - 5) / 2, 5, 5))
            x += 10
        p.setFont(self._font)
        p.setPen(qc(fg))
        p.drawText(QRectF(x, 0, self.width() - x - 8, self.H),
                   int(Qt.AlignLeft | Qt.AlignVCenter), self._text)
        p.end()


# ---------------- 按钮 ----------------
HEIGHTS = {"sm": 28, "md": 32, "lg": 38}
PADX = {"sm": 10, "md": 13, "lg": 18}
FONTS = {"sm": (F12, W_UI), "md": (F13, W_UI), "lg": (F13, W_UI)}
ICON_SZ = {"sm": 14, "md": 15, "lg": 16}


class Btn(QPushButton):
    """统一按钮：kind=normal|primary|ghost|danger|link；size=sm|md|lg。"""

    def __init__(self, text: str = "", kind: str = "normal", size: str = "md",
                 icon: str | None = None, parent: QWidget | None = None):
        super().__init__(text, parent)
        size = size if size in HEIGHTS else "md"
        self.setCursor(Qt.PointingHandCursor)
        self.setProperty("kind", kind if kind != "normal" else "")
        self.setProperty("size", size)
        self.setFixedHeight(HEIGHTS[size])
        fsize, fw = FONTS[size]
        if kind == "primary":
            fw = W_STRONG
        self.setFont(ui_font(fsize, fw))
        self._icon_name = icon
        self._icon_widget: IconWidget | None = None
        self._kind = kind
        self._size = size
        self._layout_icon()
        self.ensurePolished()

    def _icon_color(self) -> str:
        if self._kind == "primary":
            return "primary_ink"
        if self._kind == "link":
            return "lime700"
        if self._kind == "danger":
            return "danger"
        if self._kind == "onDark":
            return "on_dark"
        return "muted"

    def _layout_icon(self):
        if not self._icon_name:
            return
        sz = ICON_SZ[self._size]
        self._icon_widget = IconWidget(self._icon_name, sz, self._icon_color(),
                                      self, stroke=1.8)
        pad = PADX[self._size]
        self._icon_widget.move(pad, (self.height() - sz) // 2)
        self._icon_widget.show()
        # 文字让出图标位：左内边距 = 左距 + 图标 + 7
        self.setStyleSheet(
            f"text-align:left;padding-left:{pad + sz + 7}px;padding-right:{pad}px;")

    def set_icon_name(self, name: str):
        self._icon_name = name
        if self._icon_widget:
            self._icon_widget.deleteLater()
            self._icon_widget = None
        self._layout_icon()

    def set_kind(self, kind: str):
        self._kind = kind
        self.setProperty("kind", kind if kind != "normal" else "")
        self.style().unpolish(self)
        self.style().polish(self)
        if self._icon_widget:
            self._icon_widget.set_color(self._icon_color())
        self.update()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if self._icon_widget:
            sz = ICON_SZ[self._size]
            self._icon_widget.move(PADX[self._size], (self.height() - sz) // 2)

    def sizeHint(self) -> QSize:
        fm = QFontMetrics(self.font())
        pad = PADX[self._size]
        extra = (ICON_SZ[self._size] + 7) if self._icon_name else 0
        w = fm.horizontalAdvance(self.text()) + pad * 2 + extra
        return QSize(max(w, 56), self.height())


def btn(text: str, kind: str = "normal", size: str = "md",
        icon: str | None = None,
        clicked: "Callable[[], None] | None" = None) -> Btn:
    b = Btn(text, kind, size, icon)
    if clicked is not None:
        b.clicked.connect(lambda _checked=False: clicked())
    return b


# ---------------- 卡片 ----------------
class Card(QFrame):
    """白底、1px 描边、13 圆角、极淡投影。"""

    def __init__(self, parent: QWidget | None = None, radius: int = RAD_LG):
        super().__init__(parent)
        self._radius = radius
        self.setAttribute(Qt.WA_StyledBackground, False)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        for i, a in ((2, 7), (1, 10)):
            sp = QPainterPath()
            sp.addRoundedRect(r.adjusted(-i * 0.6, i * 0.4, i * 0.6, i * 0.4 + 1),
                              self._radius + i, self._radius + i)
            p.fillPath(sp, QColor(22, 26, 34, a))
        body = QPainterPath()
        body.addRoundedRect(r, self._radius, self._radius)
        p.fillPath(body, qc("surface"))
        p.setPen(QPen(qc("line"), 1.0))
        p.setBrush(Qt.NoBrush)
        p.drawPath(body)
        p.end()


class CardHead(QWidget):
    """卡片标题条（照设计稿 .panel-head）。

    左：13/600 标题 + 12/muted 说明两行（说明用 hint 传入且无 on_hint 时）；
    右：可点的 11px 动作文字（传了 on_hint 时 hint 落在右侧）。
    设计稿这里没有分隔线，只有 padding: 13px 18px 0。
    """

    def __init__(self, title: str, hint: str = "", on_hint: Callable[[], None] | None = None,
                 hint_color: str = "faint", parent: QWidget | None = None,
                 wrap: bool = False, icon: str = "", hint_side: str = "auto"):
        super().__init__(parent)
        self._wrap = wrap

        lay = QHBoxLayout(self)
        lay.setContentsMargins(18, 12, 18, 0)
        lay.setSpacing(12)

        col = QVBoxLayout()
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(2)

        head = QHBoxLayout()
        head.setContentsMargins(0, 0, 0, 0)
        head.setSpacing(8)
        self.ico: IconWidget | None = None
        if icon:
            self.ico = IconWidget(icon, 17, "lime700", self)
            head.addWidget(self.ico, 0, Qt.AlignVCenter)
        self.title = ElideLabel(title, F13, "text", W_STRONG, parent=self)
        head.addWidget(self.title, 1)
        col.addLayout(head)

        self.sub = QLabel("")
        self.sub.setFont(ui_font(F12))
        self.sub.setStyleSheet(f"color:{C['muted']};")
        self.sub.setWordWrap(True)
        col.addWidget(self.sub)
        self.sub.setVisible(False)

        self.hint = QLabel("")
        self.hint.setFont(ui_font(F11, W_STRONG if on_hint else W_UI))
        self.hint.setStyleSheet(f"color:{C[hint_color] if hint_color in C else hint_color};")
        if on_hint:
            self.hint.setCursor(Qt.PointingHandCursor)
            self.hint.mouseReleaseEvent = lambda _e: on_hint()

        self._side = hint_side if hint_side in ("sub", "right") else (
            "right" if on_hint else "sub")
        lay.addLayout(col, 1)
        if self._side == "right":
            lay.addWidget(self.hint, 0, Qt.AlignVCenter)
        else:
            self.hint = self.sub
        if hint:
            self.set_hint(hint, None)

    def set_hint(self, text: str, color: str | None = None):
        self.hint.setText(text)
        self.hint.setVisible(bool(text))
        if color:
            self.hint.setStyleSheet(f"color:{C[color] if color in C else color};")

    def set_sub(self, text: str):
        self.sub.setText(text)
        self.sub.setVisible(bool(text))

    def set_title(self, title: str, sub: str = "", icon: str = ""):
        """同一个卡片切换标题/说明/图标（工具页在「工具」与「资料」间切换时用）。"""
        if hasattr(self.title, "set_text"):
            self.title.set_text(title)
        else:
            self.title.setText(title)
        if sub:
            self.set_sub(sub)
        if icon:
            if self.ico is None:
                row = self.title.parentWidget()
                head = self.title.layout()
                if head is not None:
                    self.ico = IconWidget(icon, 17, "lime700", self)
                    head.insertWidget(0, self.ico, 0, Qt.AlignVCenter)
            else:
                self.ico.set_icon(icon)
        self.updateGeometry()


class CardBox(QWidget):
    """带标题的卡片容器。"""

    def __init__(self, title: str, hint: str = "", on_hint: Callable[[], None] | None = None,
                 hint_color: str = "faint", parent: QWidget | None = None,
                 hint_wrap: bool = False, icon: str = ""):
        super().__init__(parent)
        self.card = Card(self)
        self.head = CardHead(title, hint, on_hint, hint_color, self.card,
                             wrap=hint_wrap, icon=icon)
        self.body = QVBoxLayout()
        # .panel-body padding: 12px 18px 16px，页内块自身再留 18 的左右
        self.body.setContentsMargins(0, 6, 0, 6)
        self.body.setSpacing(0)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        inner = QVBoxLayout(self.card)
        inner.setContentsMargins(0, 0, 0, 0)
        inner.setSpacing(0)
        inner.addWidget(self.head)
        inner.addLayout(self.body)
        outer.addWidget(self.card)

    def add(self, w: QWidget, stretch: int = 0):
        self.body.addWidget(w, stretch)
        return w

    def set_title(self, title: str, sub: str = "", icon: str = ""):
        self.head.set_title(title, sub, icon)


# ---------------- 图标方块 / 勾选框 / 分区卡 ----------------
class GlyphTile(QWidget):
    """28×28 浅青柠圆角方块 + 居中图标（设计稿 .set-head .ico）。"""

    def __init__(self, name: str, size: int = 28, color: str = "lime700",
                 bg: str = "primary_soft", parent: QWidget | None = None):
        super().__init__(parent)
        self.icon, self._color, self._bg = name, color, bg
        self.setFixedSize(size, size)

    def set_icon(self, name: str):
        self.icon = name
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(r, RAD_SM, RAD_SM)
        p.fillPath(path, qc(self._bg))
        inset = r.width() * 0.22
        paint_icon(p, self.icon, r.adjusted(inset, inset, -inset, -inset),
                   qc(self._color))
        p.end()


class Cbx(QWidget):
    """方形勾选框（18×18）：勾中青柠底墨色勾。"""

    changed = Signal(bool)

    S = 18

    def __init__(self, on: bool = False, parent: QWidget | None = None):
        super().__init__(parent)
        self._on = on
        self._hover = False
        self.setFixedSize(self.S, self.S)
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_Hover, True)
        self._tip()

    def _tip(self):
        self.setToolTip("已选中，点击取消" if self._on else "点击选中")

    def is_on(self) -> bool:
        return self._on

    def set_on(self, on: bool, emit: bool = False):
        if on == self._on:
            return
        self._on = on
        self._tip()
        self.update()
        if emit:
            self.changed.emit(on)

    def toggle(self, emit: bool = True):
        self.set_on(not self._on, emit)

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
            self.toggle(True)
        super().mouseReleaseEvent(e)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        r = QRectF(0.75, 0.75, self.S - 1.5, self.S - 1.5)
        path = QPainterPath()
        path.addRoundedRect(r, 4.5, 4.5)
        if self._on:
            p.fillPath(path, qc("primary"))
            p.setPen(QPen(qc("lime700"), 1.2))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)
            pen = QPen(qc("primary_ink"), 1.9)
            pen.setCapStyle(Qt.RoundCap)
            pen.setJoinStyle(Qt.RoundJoin)
            p.setPen(pen)
            p.drawPolyline([QPointF(4.4, 9.2), QPointF(7.4, 12.2),
                            QPointF(13.2, 5.8)])
        else:
            p.fillPath(path, qc("surface"))
            p.setPen(QPen(QColor("#C2BFB2") if self._hover else qc("line2"), 1.4))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)
        p.end()


class Section(QWidget):
    """设置页分区卡：图标方块 + 标题 + 可选胶囊，下面是一组行（照 .set-card）。"""

    def __init__(self, title: str, icon: str = "i-gear",
                 pill: tuple[str, str] | None = None, parent: QWidget | None = None,
                 sub: str = ""):
        super().__init__(parent)
        self.card = Card(self)
        head = QWidget(self.card)
        hl = QHBoxLayout(head)
        hl.setContentsMargins(18, 12, 18, 4)
        hl.setSpacing(10)
        hl.addWidget(GlyphTile(icon, 28), 0, Qt.AlignVCenter)
        box = QVBoxLayout()
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(1)
        self.title = label(title, F13, "text", W_STRONG)
        box.addWidget(self.title)
        self.sub = ElideLabel(sub, F11, "muted", parent=self)
        self.sub.setVisible(bool(sub))
        box.addWidget(self.sub)
        hl.addLayout(box, 1)
        self.pill: Tag | None = None
        if pill:
            self.pill = Tag(pill[0], pill[1], dot=True)
            hl.addWidget(self.pill, 0, Qt.AlignVCenter)
        self.body = QVBoxLayout()
        self.body.setContentsMargins(0, 2, 0, 8)
        self.body.setSpacing(0)
        inner = QVBoxLayout(self.card)
        inner.setContentsMargins(0, 0, 0, 0)
        inner.setSpacing(0)
        inner.addWidget(head)
        inner.addLayout(self.body)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self.card)

    def add(self, w: QWidget, stretch: int = 0):
        self.body.addWidget(w, stretch)
        return w

    def set_pill(self, text: str, kind: str = "idle"):
        if self.pill is not None:
            self.pill.set(text, kind)


# ---------------- 表格 ----------------
class TableHead(QWidget):
    """表头：34 高，sunken 底，11/500，字距 .05em。"""

    def __init__(self, cols: Sequence[tuple[str, int]], parent: QWidget | None = None):
        super().__init__(parent)
        self._cols = list(cols)
        self.setFixedHeight(34)
        f = ui_font(F11, W_UI)
        f.setLetterSpacing(QFont.AbsoluteSpacing, 0.55)
        self.setFont(f)

    def set_cols(self, cols: Sequence[tuple[str, int]]):
        """换列定义（同一张表在两种视图间复用时用）。"""
        self._cols = list(cols)
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, False)
        p.fillRect(self.rect(), qc("surface2"))
        p.setPen(QPen(qc("line"), 1))
        p.drawLine(0, self.height() - 1, self.width(), self.height() - 1)
        p.setFont(self.font())
        p.setPen(qc("muted"))
        x = 14.0
        total = sum(w for _t, w in self._cols)
        spare = max(0.0, self.width() - total - 14)
        for text, w in self._cols:
            col_w = (w + spare) if w == 0 else w
            p.drawText(QRectF(x, 0, col_w - 14, self.height()),
                       int(Qt.AlignLeft | Qt.AlignVCenter), text)
            x += col_w
        p.end()


class TableRow(QWidget):
    """一行：按列放部件。宽 0 的列吃掉剩余宽度。"""

    hovered = Signal(bool)

    def __init__(self, cols: Sequence[int], height: int = 40,
                 parent: QWidget | None = None, last: bool = False):
        super().__init__(parent)
        self._cols = list(cols)
        self._hover = False
        self._last = last
        self.setFixedHeight(height)
        self.setAttribute(Qt.WA_Hover, True)
        self._slots: list[QHBoxLayout | None] = []
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        for w in self._cols:
            cell = QWidget(self)
            h = QHBoxLayout(cell)
            h.setContentsMargins(14, 0, 0, 0)
            h.setSpacing(8)
            if w > 0:
                cell.setFixedWidth(w)
                lay.addWidget(cell)
            else:
                cell.setMinimumWidth(40)
                lay.addWidget(cell, 1)
            self._slots.append(h)
        flex = any(w == 0 for w in self._cols)
        if self._cols and self._cols[-1] > 0 and not flex:
            lay.addStretch(1)

    def cell(self, i: int) -> QHBoxLayout:
        assert self._slots[i] is not None
        return self._slots[i]  # type: ignore[return-value]

    def set_last(self, last: bool):
        self._last = last
        self.update()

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
            p.fillRect(self.rect(), qc("surface_hover"))
            p.fillRect(QRectF(0, 0, 2, self.height()), qc("lime600"))
        if not self._last:
            p.setPen(QPen(qc("line"), 1))
            p.drawLine(0, self.height() - 1, self.width(), self.height() - 1)
        p.end()


# ---------------- 文本 / 分隔 ----------------
def label(text: str, size: int = F12, color: str = "text", weight: int = W_BODY,
          mono: bool = False, wrap: bool = False) -> QLabel:
    lb = QLabel(text)
    lb.setFont(mono_font(size, weight) if mono else ui_font(size, weight))
    lb.setStyleSheet(f"color:{C.get(color, color)};")
    if wrap:
        lb.setWordWrap(True)
    return lb


def hline(color: str = "line", h: int = 1) -> QFrame:
    f = QFrame()
    f.setFixedHeight(h)
    f.setStyleSheet(f"background:{C.get(color, color)};")
    return f


# ---------------- 导航 ----------------
class NavItem(QWidget):
    """侧栏导航项：34 高，深底，选中时青柠淡底 + 白字 + 青柠图标。"""

    clicked = Signal(str)

    def __init__(self, key: str, text: str, icon: str, badge: str = "",
                 parent: QWidget | None = None):
        super().__init__(parent)
        self.key = key
        self._text = text
        self._badge = badge
        self._on = False
        self._hover = False
        self.setFixedHeight(34)
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_Hover, True)
        self._ico = IconWidget(icon, 18, "on_dark2", self)
        self._ico.move(10, 9)

    def set_badge(self, text: str):
        self._badge = text
        self.update()

    def set_on(self, on: bool):
        if on != self._on:
            self._on = on
            self._ico.set_color("primary" if on else "on_dark2")
            self.update()

    def set_active(self, on: bool):
        self.set_on(on)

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
            self.clicked.emit(self.key)
        super().mouseReleaseEvent(e)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        r = QRectF(self.rect())
        path = QPainterPath()
        path.addRoundedRect(r, RAD_SM, RAD_SM)
        if self._on:
            p.fillPath(path, QColor(198, 242, 78, 26))
        elif self._hover:
            p.fillPath(path, QColor(255, 255, 255, 14))

        # 徽标：数字胶囊
        right = self.width() - 10
        if self._badge:
            bf = mono_font(F11, W_STRONG)
            fm = QFontMetrics(bf)
            bw = max(20, fm.horizontalAdvance(self._badge) + 10)
            br = QRectF(right - bw, (self.height() - 18) / 2, bw, 18)
            bp = QPainterPath()
            bp.addRoundedRect(br, 9, 9)
            if self._on:
                p.fillPath(bp, qc("primary"))
                p.setPen(qc("primary_ink"))
            else:
                p.fillPath(bp, QColor(198, 242, 78, 41))
                p.setPen(qc("lime400"))
            p.setFont(bf)
            p.drawText(br, int(Qt.AlignCenter), self._badge)
            right = br.left() - 8

        p.setFont(ui_font(F13, W_STRONG if self._on else W_UI))
        p.setPen(QColor("#ffffff") if self._on else (
            qc("on_dark") if self._hover else qc("on_dark2")))
        p.drawText(QRectF(34, 0, max(0, right - 34), self.height()),
                   int(Qt.AlignLeft | Qt.AlignVCenter), self._text)
        p.end()


# ---------------- 开关 ----------------
class Switch(QWidget):
    """36×24 的点击区，轨道内缩 2px，滑块 16。"""

    toggled = Signal(bool)

    def __init__(self, on: bool = False, parent: QWidget | None = None):
        super().__init__(parent)
        self._on = on
        self._hover = False
        self.setFixedSize(36, 24)
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_Hover, True)

    def is_on(self) -> bool:
        return self._on

    def set_on(self, on: bool, emit: bool = False):
        if on != self._on:
            self._on = on
            self.update()
            if emit:
                self.toggled.emit(on)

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
            self.set_on(not self._on, emit=True)
        super().mouseReleaseEvent(e)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        track = QRectF(0, 2, 36, 20)
        path = QPainterPath()
        path.addRoundedRect(track, 10, 10)
        if self._on:
            p.fillPath(path, qc("primary_hover" if self._hover else "primary_press"))
        else:
            p.fillPath(path, QColor("#CBC8BC" if self._hover else "#D8D5CA"))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#FFFFFF"))
        x = 18.0 if self._on else 2.0
        p.drawEllipse(QRectF(x, 4, 16, 16))
        p.end()


# ---------------- 进度条 ----------------
class Bar(QWidget):
    """6 高进度：sunken 轨道 + 青柠渐变填充。"""

    def __init__(self, parent: QWidget | None = None, h: int = 6, radius: int = 3):
        super().__init__(parent)
        self._v = 0.0
        self._h, self._r = h, radius
        self.setFixedHeight(h)

    def set_value(self, v: float):
        self._v = max(0.0, min(1.0, v))
        self.update()

    def value(self) -> float:
        return self._v

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        track = QPainterPath()
        track.addRoundedRect(QRectF(self.rect()), self._r, self._r)
        p.fillPath(track, qc("surface2"))
        if self._v > 0:
            w = max(self._h, self.width() * self._v)
            fill = QPainterPath()
            fill.addRoundedRect(QRectF(0, 0, w, self.height()), self._r, self._r)
            g = QLinearGradient(0, 0, w, 0)
            g.setColorAt(0, qc("lime600"))
            g.setColorAt(1, qc("lime500"))
            p.fillPath(fill, g)
        p.end()


# ---------------- 滚动区 ----------------
class VScroll(QWidget):
    """纵向滚动容器（QScrollArea 的轻封装）。"""

    def __init__(self, margins: tuple[int, int, int, int] = (0, 0, 0, 0),
                 spacing: int = 0, parent: QWidget | None = None):
        super().__init__(parent)
        from PySide6.QtWidgets import QScrollArea
        self.area = QScrollArea(self)
        self.area.setWidgetResizable(True)
        self.area.setFrameShape(QFrame.NoFrame)
        self.area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        # 滚动条不占位：内容宽度与设计稿一致（1280 下 26px 右边距）
        self.area.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        inner = QWidget()
        self.lay = QVBoxLayout(inner)
        self.lay.setContentsMargins(*margins)
        self.lay.setSpacing(spacing)
        self.lay.setSizeConstraint(QLayout.SetMinAndMaxSize)
        self.area.setWidget(inner)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self.area)
        self.inner = inner
        self._ind = _ScrollInd(self)
        self._ind.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._ind.hide()
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._ind.hide)
        self.area.verticalScrollBar().valueChanged.connect(lambda _v: self._sync_ind(True))
        self.area.verticalScrollBar().rangeChanged.connect(lambda *_: self._sync_ind(False))

    def _sync_ind(self, show: bool = False):
        bar = self.area.verticalScrollBar()
        if bar.maximum() <= 0:
            self._ind.hide()
            return
        self._ind.setGeometry(self.width() - 8, 0, 6, self.height())
        self._ind.set_state(bar.value(), bar.maximum(), bar.pageStep())
        if show:
            self._ind.show()
            self._ind.raise_()
            self._timer.start(1200)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._sync_ind()


class _ScrollInd(QWidget):
    """叠在右侧的 5px 滚动指示条（不占布局宽度）。"""

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self._v = 0.0
        self._p = 1.0

    def set_state(self, value: int, maximum: int, page: int):
        self._v = value / max(1, maximum)
        self._p = min(1.0, page / max(1, maximum + page))
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        track = self.height() - 8
        h = max(36.0, track * self._p)
        y = 4 + (track - h) * self._v
        path = QPainterPath()
        path.addRoundedRect(QRectF(0.5, y, 5, h), 2.5, 2.5)
        p.fillPath(path, QColor(207, 204, 193, 235))
        p.end()


# ---------------- 省略号文本 ----------------
class ElideLabel(QLabel):
    """单行、超宽自动加省略号。"""

    def __init__(self, text: str = "", size: int = F12, color: str = "text",
                 weight: int = W_BODY, mono: bool = False, right_pad: int = 0,
                 parent: QWidget | None = None):
        super().__init__(text, parent)
        self._full = text
        self._pad = right_pad
        self._col = QColor(C.get(color, color))
        self._font_ = mono_font(size, weight) if mono else ui_font(size, weight)
        self.setFont(self._font_)
        self.setStyleSheet(f"color:{C.get(color, color)};")
        self.setMinimumWidth(40)
        # 省略号标签本身不参与撑宽：最小宽度只留 40，剩下的交给布局压缩
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.setToolTip(text)

    def minimumSizeHint(self) -> QSize:
        return QSize(40, QFontMetrics(self._font_).height() + 2)

    def sizeHint(self) -> QSize:
        fm = QFontMetrics(self._font_)
        return QSize(fm.horizontalAdvance(self._full) + 2,
                     fm.height() + 2)

    def set_text(self, text: str):
        self._full = text
        self.setToolTip(text)
        self.update()

    def full_text(self) -> str:
        return self._full

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setFont(self._font_)
        p.setPen(self._col)
        fm = QFontMetrics(self._font_)
        avail = max(10, self.width() - self._pad)
        p.drawText(QRectF(0, 0, avail, self.height()),
                   int(Qt.AlignLeft | Qt.AlignVCenter),
                   fm.elidedText(self._full, Qt.ElideRight, avail))
        p.end()


class NameCell(QWidget):
    """表格首列：30×30 圆角图标底 + 主标题 + 说明。"""

    def __init__(self, icon: str, title: str, sub: str = "",
                 parent: QWidget | None = None):
        super().__init__(parent)
        self._ico = QWidget(self)
        self._ico.setFixedSize(30, 30)
        self._icon_name = icon
        self._ico.paintEvent = self._paint_ico  # type: ignore[assignment]
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)
        lay.addWidget(self._ico)
        box = QVBoxLayout()
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(1)
        self.title = ElideLabel(title, F13, "text", W_UI, parent=self)
        box.addWidget(self.title)
        self.sub = ElideLabel(sub, F11, "muted", parent=self)
        box.addWidget(self.sub)
        lay.addLayout(box, 1)

    def _paint_ico(self, _e):
        p = QPainter(self._ico)
        p.setRenderHint(QPainter.Antialiasing, True)
        path = QPainterPath()
        path.addRoundedRect(QRectF(self._ico.rect()), RAD_SM, RAD_SM)
        p.fillPath(path, qc("surface2"))
        paint_icon(p, self._icon_name, QRectF(6, 6, 18, 18), qc("muted"))
        p.end()


class StepRow(QWidget):
    """推荐顺序里的一步：序号圆圈 + 标题说明 + 右侧按钮。"""

    def __init__(self, n: int, title: str, desc: str, action: QWidget | None = None,
                 current: bool = False, parent: QWidget | None = None):
        super().__init__(parent)
        self._n, self._cur = n, current
        lay = QHBoxLayout(self)
        lay.setContentsMargins(18, 11, 18, 11)
        lay.setSpacing(12)
        num = QLabel(str(n))
        num.setAlignment(Qt.AlignCenter)
        num.setFixedSize(24, 24)
        num.setFont(mono_font(F11, W_STRONG))
        if current:
            num.setStyleSheet(
                f"background:{C['primary']};color:{C['primary_ink']};border-radius:12px;")
        else:
            num.setStyleSheet(
                f"background:{C['surface2']};color:{C['muted']};border-radius:12px;")
        lay.addWidget(num, 0, Qt.AlignTop)
        box = QVBoxLayout()
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(2)
        box.addWidget(label(title, F13, "text", W_STRONG if current else W_UI))
        d = QLabel(desc)
        d.setFont(ui_font(F11))
        d.setStyleSheet(f"color:{C['muted']};")
        d.setWordWrap(True)
        box.addWidget(d)
        lay.addLayout(box, 1)
        if action:
            lay.addWidget(action, 0, Qt.AlignVCenter)


class KVRow(QWidget):
    """键值行：左名右值。"""

    def __init__(self, k: str, v: str, mono: bool = False,
                 parent: QWidget | None = None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        lay.addWidget(label(k, F12, "muted"))
        lay.addStretch(1)
        self.val = label(v, F11, "faint", mono=mono)
        lay.addWidget(self.val)


class TipRow(QWidget):
    """带图标的提示行。"""

    def __init__(self, icon: str, text: str, parent: QWidget | None = None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        ico = IconWidget(icon, 16, "faint", self)
        lay.addWidget(ico, 0, Qt.AlignTop)
        self.text = QLabel(text)
        self.text.setFont(ui_font(F11))
        self.text.setStyleSheet(f"color:{C['muted']};")
        self.text.setWordWrap(True)
        lay.addWidget(self.text, 1)


class Chip(QWidget):
    """胶囊筛选片：26 高，可选计数。"""

    clicked = Signal(bool)

    def __init__(self, text: str, count: str = "", on: bool = False,
                 parent: QWidget | None = None):
        super().__init__(parent)
        self._text, self._count, self._on = text, count, on
        self._hover = False
        self.setFixedHeight(26)
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_Hover, True)
        fm = QFontMetrics(ui_font(F12, W_UI))
        w = fm.horizontalAdvance(text) + 20
        if count:
            w += QFontMetrics(ui_font(F11)).horizontalAdvance(count) + 12
        self.setFixedWidth(w)

    def is_on(self) -> bool:
        return self._on

    def set_on(self, on: bool):
        self._on = on
        self.update()

    def set_text(self, text: str, count: str = ""):
        """改文字时同步重算宽度，避免字被裁。"""
        self._text = text
        self._count = count
        fm = QFontMetrics(ui_font(F12, W_UI))
        w = fm.horizontalAdvance(text) + 20
        if count:
            w += QFontMetrics(ui_font(F11)).horizontalAdvance(count) + 12
        self.setFixedWidth(w)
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
            self.clicked.emit(not self._on)
        super().mouseReleaseEvent(e)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        path = QPainterPath()
        path.addRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 13, 13)
        if self._on:
            p.fillPath(path, qc("ink900"))
            p.setPen(Qt.NoPen)
        else:
            p.fillPath(path, qc("surface"))
            p.setPen(QPen(qc("line2" if self._hover else "line"), 1))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)
        p.setFont(ui_font(F12, W_UI))
        p.setPen(QColor("#ffffff") if self._on else qc("text"))
        p.drawText(QRectF(10, 0, self.width() - 20, self.height()),
                   int(Qt.AlignLeft | Qt.AlignVCenter), self._text)
        if self._count:
            cf = ui_font(F11, W_BODY)
            fm = QFontMetrics(cf)
            cw = fm.horizontalAdvance(self._count)
            p.setFont(cf)
            p.setPen(QColor(255, 255, 255, 180) if self._on else qc("faint"))
            p.drawText(QRectF(self.width() - 10 - cw, 0, cw, self.height()),
                       int(Qt.AlignRight | Qt.AlignVCenter), self._count)
        p.end()


# ---------------- Hero（概览页深色区） ----------------
class Hero(QWidget):
    """深墨底 + 点阵 + 右上青柠光斑的信息区。子控件用 layout 叠在上面。"""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._glow = 1.0

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        body = QPainterPath()
        body.addRoundedRect(r, RAD_XL, RAD_XL)
        p.fillPath(body, qc("ink900"))

        p.save()
        p.setClipPath(body)
        # 点阵，向右淡出
        p.setPen(Qt.NoPen)
        for y in range(int(r.top()) + 8, int(r.bottom()) - 4, 14):
            for x in range(int(r.left()) + 10, int(r.left()) + 470, 14):
                a = int(22 * max(0.0, 1 - (x - r.left()) / 470))
                if a <= 0:
                    continue
                p.setBrush(QColor(255, 255, 255, a))
                p.drawEllipse(QRectF(x, y, 1.5, 1.5))
        # 右上青柠光斑
        glow = QRadialGradient(QPointF(r.right() - 40, r.top() + 20), 260)
        glow.setColorAt(0.0, QColor(198, 242, 78, 68))
        glow.setColorAt(0.5, QColor(198, 242, 78, 20))
        glow.setColorAt(1.0, QColor(198, 242, 78, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(glow)
        p.drawEllipse(QPointF(r.right() - 40, r.top() + 20), 260, 260)
        p.restore()

        p.setPen(QPen(qc("ink700"), 1))
        p.setBrush(Qt.NoBrush)
        p.drawPath(body)
        p.end()


def chip_row(items: Iterable[tuple[str, str]], current: str = "") -> QWidget:
    """一组胶囊筛选片。"""
    w = QWidget()
    lay = QHBoxLayout(w)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(8)
    for text, count in items:
        lay.addWidget(Chip(text, count))
    return w


# ---------------- 横向步进器 ----------------
def _paint_dot_state(p: QPainter, c: QPointF, r: float, st: str):
    """步进器圆点：done 墨底青柠字，now 青柠底加光圈，todo 浅底灰字。"""
    if st == "now":
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(198, 242, 78, 71))
        p.drawEllipse(c, r + 4, r + 4)


class Steps(QWidget):
    """横向步进器：序号圆 + 名称 + 提示，中间连接线。"""

    H = 66

    def __init__(self, steps: Sequence[tuple[str, str]], parent: QWidget | None = None):
        super().__init__(parent)
        self.steps = list(steps)
        self.states = ["todo"] * len(self.steps)
        self.setFixedHeight(self.H)

    def set_states(self, states: Sequence[str]):
        self.states = list(states)
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        n = len(self.steps)
        if not n:
            p.end()
            return
        pad = 18
        span = self.width() - pad * 2
        seg = span / n
        for i, (name, hint) in enumerate(self.steps):
            st = self.states[i] if i < len(self.states) else "todo"
            cx = pad + seg * i + 12
            cy = 24.0
            if st == "now":
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(198, 242, 78, 71))
                p.drawEllipse(QPointF(cx, cy), 16, 16)

            p.setPen(QPen(qc("lime700") if st == "now" else
                          (qc("ink900") if st == "done" else qc("line")), 1))
            p.setBrush(qc("primary") if st == "now" else
                       (qc("ink900") if st == "done" else qc("surface2")))
            p.drawEllipse(QPointF(cx, cy), 12, 12)

            p.setFont(mono_font(F11, W_STRONG))
            p.setPen(qc("primary_ink") if st == "now" else
                     (qc("primary") if st == "done" else qc("muted")))
            p.drawText(QRectF(cx - 12, cy - 12, 24, 24), int(Qt.AlignCenter), str(i + 1))

            # 名称
            nx = cx + 20
            avail = max(40.0, seg - 26)
            p.setFont(ui_font(F12, W_STRONG if st == "now" else W_UI))
            p.setPen(qc("text") if st == "now" else
                     (qc("muted") if st == "done" else qc("muted")))
            fm = QFontMetrics(ui_font(F12, W_UI))
            p.drawText(QRectF(nx, 14, avail, 20),
                       int(Qt.AlignLeft | Qt.AlignVCenter),
                       fm.elidedText(name, Qt.ElideRight, int(avail)))
            p.setFont(ui_font(F11))
            p.setPen(qc("faint"))
            p.drawText(QRectF(nx, 33, avail, 16),
                       int(Qt.AlignLeft | Qt.AlignVCenter),
                       QFontMetrics(ui_font(F11)).elidedText(hint, Qt.ElideRight, int(avail)))

            # 连接线
            if i < n - 1:
                p.setPen(QPen(qc("line2") if st == "done" else qc("line"), 1))
                p.drawLine(QPointF(cx + 14, cy), QPointF(pad + seg * (i + 1) - 2, cy))
        p.end()


# ---------------- 单选卡 ----------------
class VersionCard(QWidget):
    """驱动镜像之类的大块单选项：radio + 名称 + 说明。"""

    clicked = Signal()

    H = 58

    def __init__(self, name: str, desc: str = "", on: bool = False,
                 parent: QWidget | None = None):
        super().__init__(parent)
        self._name, self._desc, self._on = name, desc, on
        self._hover = False
        self.setFixedHeight(self.H)
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_Hover, True)

    def is_on(self) -> bool:
        return self._on

    def set_on(self, on: bool):
        self._on = on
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
        r = QRectF(self.rect()).adjusted(1.5, 1.5, -1.5, -1.5)
        path = QPainterPath()
        path.addRoundedRect(r, RAD_MD, RAD_MD)
        p.fillPath(path, QColor("#FBFEF1") if self._on else qc("surface"))
        if self._on:
            p.setPen(QPen(qc("lime700"), 1))
        else:
            p.setPen(QPen(qc("line2") if self._hover else qc("line"), 1))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)

        # radio
        c = QPointF(20, self.H / 2)
        p.setPen(QPen(qc("lime700") if self._on else qc("line2"), 1.5))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(c, 7.5, 7.5)
        if self._on:
            p.setPen(Qt.NoPen)
            p.setBrush(qc("lime700"))
            p.drawEllipse(c, 3.5, 3.5)

        p.setFont(ui_font(F13, W_UI))
        p.setPen(qc("text"))
        p.drawText(QRectF(38, 10, self.width() - 50, 19),
                   int(Qt.AlignLeft | Qt.AlignVCenter), self._name)
        p.setFont(ui_font(F11))
        p.setPen(qc("muted"))
        p.drawText(QRectF(38, 29, self.width() - 50, 17),
                   int(Qt.AlignLeft | Qt.AlignVCenter), self._desc)
        p.end()


# ---------------- 统计条 ----------------
class StatRow(QWidget):
    """一组「大数字 + 小标题」，中间细分隔线。"""

    def __init__(self, items: Sequence[tuple[str, str]], parent: QWidget | None = None):
        super().__init__(parent)
        self.items = list(items)
        self.setFixedHeight(38)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        x = 0.0
        for i, (value, cap) in enumerate(self.items):
            if i:
                p.setPen(QPen(qc("line"), 1))
                p.drawLine(QPointF(x, 6), QPointF(x, self.height() - 6))
                x += 18
            p.setFont(mono_font(F16, W_STRONG))
            p.setPen(qc("text"))
            vw = QFontMetrics(mono_font(F16, W_STRONG)).horizontalAdvance(value)
            p.drawText(QRectF(x, 0, vw + 4, 22),
                       int(Qt.AlignLeft | Qt.AlignVCenter), value)
            x += vw + 6
            p.setFont(ui_font(F11))
            p.setPen(qc("muted"))
            cw = QFontMetrics(ui_font(F11)).horizontalAdvance(cap)
            p.drawText(QRectF(x, 2, cw + 4, 20),
                       int(Qt.AlignLeft | Qt.AlignVCenter), cap)
            x += cw + 18
        p.end()


# ---------------- 表单行 ----------------
class SetRow(QWidget):
    """设置项行：左标题+说明，右控件。行与行之间只有上边框。"""

    H = 46

    def __init__(self, title: str, desc: str, control: QWidget,
                 parent: QWidget | None = None, first: bool = False):
        super().__init__(parent)
        self._first = first
        self.setFixedHeight(self.H)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(16)
        box = QVBoxLayout()
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(2)
        box.addStretch(1)
        # 标题与说明都用可省略标签：设置页是双栏，长标题不能把卡片撑宽
        self._title = ElideLabel(title, F13, "text", W_UI)
        box.addWidget(self._title)
        if desc:
            self._desc = ElideLabel(desc, F11, "muted", mono=False)
            box.addWidget(self._desc)
        box.addStretch(1)
        lay.addLayout(box, 1)
        lay.addWidget(control, 0, Qt.AlignVCenter)

    def paintEvent(self, _e):
        if self._first:
            return
        p = QPainter(self)
        p.setPen(QPen(qc("line"), 1))
        p.drawLine(QPointF(0, 0.5), QPointF(self.width(), 0.5))
        p.end()


class CompRow(QWidget):
    """组件状态行：图标块 + 名称 + 元信息 + 右侧胶囊。相邻行上边框。"""

    H = 52

    def __init__(self, icon: str, name: str, meta: str, tag: QWidget | None = None,
                 tone: str = "", parent: QWidget | None = None, first: bool = False):
        super().__init__(parent)
        self._icon, self._tone, self._first = icon, tone, first
        self._hover = False
        self.setFixedHeight(self.H)
        self.setAttribute(Qt.WA_Hover, True)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(11)

        self._ico = QWidget(self)
        self._ico.setFixedSize(30, 30)
        self._ico.paintEvent = self._paint_ico   # type: ignore[assignment]
        lay.addWidget(self._ico)

        box = QVBoxLayout()
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(1)
        self.title = label(name, F13, "text", W_UI)
        box.addWidget(self.title)
        self.meta = label(meta, F11, "muted")
        box.addWidget(self.meta)
        lay.addLayout(box, 1)
        self.tag = tag
        if tag is not None:
            lay.addWidget(tag, 0, Qt.AlignVCenter)

    def enterEvent(self, e):
        self._hover = True
        self.update()
        self._ico.update()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hover = False
        self.update()
        self._ico.update()
        super().leaveEvent(e)

    def set_meta(self, text: str):
        self.meta.setText(text)

    def _tone_colors(self) -> tuple[str, str]:
        if self._tone == "lime":
            return ("primary_soft", "#5F7A0E")
        if self._tone == "coral":
            return ("accent_soft", "accent")
        return ("surface2", "text2" if self._hover else "muted")

    def _paint_ico(self, _e):
        bg, fg = self._tone_colors()
        if self._tone == "" and self._hover:
            bg, fg = "primary_soft", "#5F7A0E"
        p = QPainter(self._ico)
        p.setRenderHint(QPainter.Antialiasing, True)
        path = QPainterPath()
        path.addRoundedRect(QRectF(self._ico.rect()), RAD_SM, RAD_SM)
        p.fillPath(path, qc(bg))
        paint_icon(p, self._icon, QRectF(6, 6, 18, 18), qc(fg))
        p.end()

    def paintEvent(self, _e):
        p = QPainter(self)
        if self._hover:
            p.fillRect(self.rect(), qc("surface_hover"))
        if not self._first:
            p.setPen(QPen(qc("line"), 1))
            p.drawLine(QPointF(0, 0.5), QPointF(self.width(), 0.5))
        p.end()


class CheckLine(QWidget):
    """体检行：圆底勾/叹 + 名称 + 右侧值。虚线分隔。"""

    H = 32

    def __init__(self, name: str, value: str, ok: bool = True,
                 parent: QWidget | None = None, first: bool = False):
        super().__init__(parent)
        self._name, self._value, self._ok, self._first = name, value, ok, first
        self.setFixedHeight(self.H)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        if not self._first:
            pen = QPen(qc("line"), 1)
            pen.setStyle(Qt.DashLine)
            p.setPen(pen)
            p.drawLine(QPointF(0, 0.5), QPointF(self.width(), 0.5))

        c = QPointF(8, self.H / 2)
        p.setPen(Qt.NoPen)
        p.setBrush(qc("ok_soft" if self._ok else "warn_soft"))
        p.drawEllipse(c, 8, 8)
        paint_icon(p, "i-check" if self._ok else "i-alert",
                   QRectF(c.x() - 6, c.y() - 6, 12, 12),
                   qc("ok" if self._ok else "warn"))

        p.setFont(ui_font(F12))
        p.setPen(qc("text2"))
        p.drawText(QRectF(24, 0, self.width() - 24 - 60, self.H),
                   int(Qt.AlignLeft | Qt.AlignVCenter), self._name)

        f = mono_font(F11)
        fm = QFontMetrics(f)
        w = fm.horizontalAdvance(self._value) + 2
        p.setFont(f)
        p.setPen(qc("faint"))
        p.drawText(QRectF(self.width() - w, 0, w, self.H),
                   int(Qt.AlignRight | Qt.AlignVCenter), self._value)
        p.end()


class ActLine(QWidget):
    """活动行：等宽时间 + 说明。"""

    H = 34

    def __init__(self, clock: str, text: str, parent: QWidget | None = None,
                 first: bool = False):
        super().__init__(parent)
        self._clock, self._text, self._first = clock, text, first
        self.setFixedHeight(self.H)

    def set_text(self, text: str):
        self._text = text
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        if not self._first:
            p.setPen(QPen(qc("line"), 1))
            p.drawLine(QPointF(0, 0.5), QPointF(self.width(), 0.5))
        p.setFont(mono_font(F11))
        p.setPen(qc("faint"))
        p.drawText(QRectF(0, 0, 34, self.H), int(Qt.AlignLeft | Qt.AlignVCenter), self._clock)
        p.setFont(ui_font(F12))
        p.setPen(qc("text2"))
        fm = QFontMetrics(ui_font(F12))
        p.drawText(QRectF(44, 0, self.width() - 44, self.H),
                   int(Qt.AlignLeft | Qt.AlignVCenter),
                   fm.elidedText(self._text, Qt.ElideRight, self.width() - 44))
        p.end()


# ---------------- 深色终端 ----------------
class TermHead(QWidget):
    """终端窗口标题条：三个圆点 + 等宽标题 + 右侧动作。"""

    def __init__(self, title: str = "运行输出", parent: QWidget | None = None):
        super().__init__(parent)
        self._title = title
        self.setFixedHeight(32)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 0, 10, 0)
        lay.setSpacing(8)
        dots = QWidget(self)
        dots.setFixedSize(36, 8)
        dots.paintEvent = lambda _e, w=dots: self._paint_dots(w)
        lay.addWidget(dots)
        lay.addWidget(label(title, F11, "term_dim", mono=True))
        lay.addStretch(1)
        self.right = QHBoxLayout()
        self.right.setContentsMargins(0, 0, 0, 0)
        self.right.setSpacing(6)
        lay.addLayout(self.right)

    def _paint_dots(self, w: QWidget):
        p = QPainter(w)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#3C4553"))
        for i in range(3):
            p.drawEllipse(QPointF(4 + i * 12, 4), 3.5, 3.5)
        p.end()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(255, 255, 255, 9))
        p.setPen(QPen(rgba("line_dark", .55), 1))
        p.drawLine(QPointF(0, self.height() - 0.5),
                   QPointF(self.width(), self.height() - 0.5))
        p.end()


class TermWave(QWidget):
    """装饰性波形（右下角的示波器暗示）。"""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setFixedHeight(28)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)

    def paintEvent(self, _e):
        import math
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        pen = QPen(QColor(198, 242, 78, 60), 1.2)
        p.setPen(pen)
        path = QPainterPath()
        w, h = self.width(), self.height()
        for i in range(0, w, 2):
            y = h / 2 + math.sin(i / 9.0) * (h * .28) + math.sin(i / 3.1) * 1.5
            if i == 0:
                path.moveTo(i, y)
            else:
                path.lineTo(i, y)
        p.drawPath(path)
        p.end()


# ---------------- 全局轻提示 ----------------
TOAST_STYLE = {
    "ok":    ("ok_soft", "ok", "i-check"),
    "info":  ("primary_soft", "primary_ink", "i-info"),
    "warn":  ("warn_soft", "warn", "i-alert"),
    "error": ("danger_soft", "danger", "i-alert"),
    "done":  ("ok_soft", "ok", "i-check"),
}


class Toast(QWidget):
    """右下角浮出的短提示，3 秒后自动收起。叠在父窗口上，不吃鼠标。"""

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self._text, self._kind = "", "ok"
        self._tick = QTimer(self)
        self._tick.setInterval(100)
        self._tick.timeout.connect(self._on_tick)
        self._left = 0
        self.hide()

    def pop(self, text: str, kind: str = "ok", hold_ms: int = 2800):
        self._text = text
        self._kind = kind if kind in TOAST_STYLE else "ok"
        fm = QFontMetrics(ui_font(F12, W_UI))
        wid = min(440, max(196, fm.horizontalAdvance(text) + 68))
        self.resize(wid, 42)
        self._place()
        self._left = max(600, hold_ms)
        self.show()
        self.raise_()
        self._tick.start()
        self.update()

    def _place(self):
        par = self.parentWidget()
        if par is None:
            return
        self.move(max(12, par.width() - self.width() - 22),
                  max(12, par.height() - self.height() - 44))

    def _on_tick(self):
        self._left -= 100
        if self._left <= 0:
            self._tick.stop()
            self.hide()

    def paintEvent(self, _e):
        bg, fg, icon = TOAST_STYLE[self._kind]
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(r, RAD_MD, RAD_MD)
        p.fillPath(path, qc("ink900"))
        p.setPen(QPen(QColor(255, 255, 255, 26), 1))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)

        cy = self.height() / 2
        p.setPen(Qt.NoPen)
        p.setBrush(qc(bg))
        p.drawEllipse(QPointF(24, cy), 10, 10)
        paint_icon(p, icon, QRectF(16, cy - 8, 16, 16), qc(fg))

        f = ui_font(F12, W_UI)
        p.setFont(f)
        p.setPen(qc("on_dark"))
        fm = QFontMetrics(f)
        p.drawText(QRectF(40, 0, self.width() - 52, self.height()),
                   int(Qt.AlignLeft | Qt.AlignVCenter),
                   fm.elidedText(self._text, Qt.ElideRight, self.width() - 52))
        p.end()



