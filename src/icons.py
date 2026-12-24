# -*- coding: utf-8 -*-
"""图标绘制：几何在 icon_data.py 里用 Python 写好，这里只负责解析与落笔。

两种来源：
- icon_data.ICONS（运行时优先，几何由代码生成，圆角与圆弧都是精确贝塞尔）
- 随包分发的 icons.svg（万一要换整套图形，改 SVG 即可，不用动 Python）

线宽不再由调用方逐处指定：统一按「图标尺寸的 11%」算，且不低于 1.5 设备像素，
保证 14px 的小图标既不会糊成一团，也不会细到看不见。
"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen

from icon_data import ICONS, MIN_DEV_STROKE

NUM = r"[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?"
_TOKEN = re.compile(rf"([MmLlHhVvCcSsQqTtAaZz])|({NUM})")


def _icon_svg() -> Path:
    """可选的 SVG 覆盖文件：开发时用 design/ 里的原件，打包后用 data/icons.svg。"""
    import sys

    here = Path(__file__).resolve().parent
    cands = [here / "data" / "icons.svg"]
    bundle = getattr(sys, "_MEIPASS", None)
    if bundle:
        cands.insert(0, Path(bundle) / "icons.svg")
        cands.insert(1, Path(bundle) / "data" / "icons.svg")
    cands.append(here.parent / "design" / "keil-assistant" / "icons.svg")
    for cand in cands:
        if cand.exists():
            return cand
    return cands[0]


ICON_SVG = _icon_svg()


def stroke_for(size: float) -> float:
    """给定图标边长，返回合适的线宽（设备像素）。"""
    return max(MIN_DEV_STROKE, size * 0.11)


def _parse(d: str) -> QPainterPath:
    """把 SVG path 数据解析成 QPainterPath（支持 M L H V C S Q T A Z）。"""
    path = QPainterPath()
    tokens = [(m.group(1), m.group(2)) for m in _TOKEN.finditer(d)]
    i = 0
    cur = QPointF(0, 0)
    start = QPointF(0, 0)
    cmd = "M"
    last_ctrl: QPointF | None = None

    def nums(n: int):
        nonlocal i
        out = []
        for _ in range(n):
            while i < len(tokens) and tokens[i][0] is not None:
                i += 1
            if i >= len(tokens):
                return None
            out.append(float(tokens[i][1]))
            i += 1
        return out

    while i < len(tokens):
        if tokens[i][0] is not None:
            cmd = tokens[i][0]
            i += 1
            if cmd in "Zz":
                path.closeSubpath()
                cur = QPointF(start)
                last_ctrl = None
                continue
        rel = cmd.islower()
        c = cmd.upper()
        base = cur if rel else QPointF(0, 0)

        if c == "M":
            v = nums(2)
            if v is None:
                break
            cur = QPointF(base.x() + v[0], base.y() + v[1])
            start = QPointF(cur)
            path.moveTo(cur)
            last_ctrl = None
            cmd = "l" if rel else "L"
        elif c == "L":
            v = nums(2)
            if v is None:
                break
            cur = QPointF(base.x() + v[0], base.y() + v[1])
            path.lineTo(cur)
            last_ctrl = None
        elif c == "H":
            v = nums(1)
            if v is None:
                break
            cur = QPointF((cur.x() if rel else 0) + v[0], cur.y())
            path.lineTo(cur)
            last_ctrl = None
        elif c == "V":
            v = nums(1)
            if v is None:
                break
            cur = QPointF(cur.x(), (cur.y() if rel else 0) + v[0])
            path.lineTo(cur)
            last_ctrl = None
        elif c == "C":
            v = nums(6)
            if v is None:
                break
            p1 = QPointF(base.x() + v[0], base.y() + v[1])
            p2 = QPointF(base.x() + v[2], base.y() + v[3])
            p3 = QPointF(base.x() + v[4], base.y() + v[5])
            path.cubicTo(p1, p2, p3)
            cur, last_ctrl = p3, p2
        elif c == "S":
            v = nums(4)
            if v is None:
                break
            p1 = (QPointF(2 * cur.x() - last_ctrl.x(), 2 * cur.y() - last_ctrl.y())
                  if last_ctrl is not None else QPointF(cur))
            p2 = QPointF(base.x() + v[0], base.y() + v[1])
            p3 = QPointF(base.x() + v[2], base.y() + v[3])
            path.cubicTo(p1, p2, p3)
            cur, last_ctrl = p3, p2
        elif c == "Q":
            v = nums(4)
            if v is None:
                break
            p1 = QPointF(base.x() + v[0], base.y() + v[1])
            p2 = QPointF(base.x() + v[2], base.y() + v[3])
            path.quadTo(p1, p2)
            cur, last_ctrl = p2, p1
        elif c == "T":
            v = nums(2)
            if v is None:
                break
            p1 = (QPointF(2 * cur.x() - last_ctrl.x(), 2 * cur.y() - last_ctrl.y())
                  if last_ctrl is not None else QPointF(cur))
            p2 = QPointF(base.x() + v[0], base.y() + v[1])
            path.quadTo(p1, p2)
            cur, last_ctrl = p2, p1
        elif c == "A":
            v = nums(7)
            if v is None:
                break
            end = QPointF(base.x() + v[5], base.y() + v[6])
            mid = QPointF((cur.x() + end.x()) / 2, (cur.y() + end.y()) / 2)
            bulge = QPointF(mid.x() + (cur.y() - end.y()) * 0.18,
                            mid.y() + (end.x() - cur.x()) * 0.18)
            path.quadTo(bulge, end)
            cur, last_ctrl = end, None
        else:
            i += 1
    return path


def _from_svg(key: str) -> QPainterPath:
    if not ICON_SVG.exists():
        return QPainterPath()
    text = ICON_SVG.read_text(encoding="utf-8")
    m = re.search(rf'<symbol id="{re.escape(key)}"[^>]*>(.*?)</symbol>', text, re.S)
    if not m:
        return QPainterPath()
    body = m.group(1)
    combined = QPainterPath()
    for pm in re.finditer(r'<path[^>]*\sd="([^"]+)"', body):
        combined.addPath(_parse(pm.group(1)))
    for rm in re.finditer(r"<rect([^>]*)/>", body):
        attrs = rm.group(1)

        def g(k, d=0.0):
            mm = re.search(rf'{k}="([-\d.]+)"', attrs)
            return float(mm.group(1)) if mm else d

        r = QRectF(g("x"), g("y"), g("width"), g("height"))
        rr = g("rx")
        sub = QPainterPath()
        if rr:
            sub.addRoundedRect(r, rr, rr)
        else:
            sub.addRect(r)
        combined.addPath(sub)
    for cm in re.finditer(r"<circle([^>]*)/>", body):
        attrs = cm.group(1)

        def g2(k, d=0.0):
            mm = re.search(rf'{k}="([-\d.]+)"', attrs)
            return float(mm.group(1)) if mm else d

        sub = QPainterPath()
        sub.addEllipse(QPointF(g2("cx"), g2("cy")), g2("r"), g2("r"))
        combined.addPath(sub)
    return combined


@lru_cache(maxsize=96)
def icon_path(name: str) -> QPainterPath:
    """name 形如 i-box（或直接写 box）；返回 24×24 坐标系下的路径。"""
    key = name if name.startswith("i-") else f"i-{name}"
    parts = ICONS.get(key)
    if parts:
        path = QPainterPath()
        for d in parts:
            path.addPath(_parse(d))
        return path
    return _from_svg(key)


def paint_icon(painter: QPainter, name: str, rect: QRectF, color: QColor,
               stroke: float | None = None) -> None:
    """把图标画进 rect。stroke 传 None 时按尺寸自动取值。"""
    path = icon_path(name)
    if path.isEmpty():
        return
    w = rect.width()
    if stroke is None:
        stroke = stroke_for(w)
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing, True)
    painter.translate(rect.topLeft())
    s = w / 24.0
    painter.scale(s, s)
    pen = QPen(color, stroke / s if s else stroke)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)
    painter.drawPath(path)
    painter.restore()


def icon_svg_markup() -> str:
    """把 ICON_DATA 导回 SVG（供设计稿与实现共用同一份几何）。"""
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" style="display:none">']
    for name, parts in ICONS.items():
        lines.append(f'  <symbol id="{name}" viewBox="0 0 24 24">')
        for d in parts:
            lines.append(f'    <path d="{d}"/>')
        lines.append("  </symbol>")
    lines.append("</svg>")
    return "\n".join(lines) + "\n"
