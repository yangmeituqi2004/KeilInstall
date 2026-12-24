# -*- coding: utf-8 -*-
"""生成 app.ico：主色圆角方块 + 白色 i-cpu，跟界面左上角的 Mark 一致。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QApplication

from icons import paint_icon
from theme import C, qc


def make(size: int) -> QPixmap:
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing, True)
    p.setRenderHint(QPainter.SmoothPixmapTransform, True)
    pad = size * 0.055
    r = QRectF(pad, pad, size - pad * 2, size - pad * 2)
    p.setPen(Qt.NoPen)
    p.setBrush(qc("primary"))
    p.drawRoundedRect(r, size * 0.22, size * 0.22)
    inner = QRectF(size * 0.25, size * 0.25, size * 0.5, size * 0.5)
    paint_icon(p, "i-cpu", inner, QColor("#ffffff"), stroke=2.0)
    p.end()
    return pm


def main() -> int:
    app = QApplication(sys.argv[:1])
    icon = QIcon()
    for s in (16, 24, 32, 48, 64, 128, 256):
        icon.addPixmap(make(s))
    out = ROOT / "assets" / "app.ico"
    # QIcon 不能直接存 ico，用最大尺寸 pixmap 交给 ICO 写出器并附带多个尺寸
    ok = make(256).save(str(out), "ICO")
    print("saved", out, out.stat().st_size if out.exists() else 0, "ok" if ok else "fail")
    png = ROOT / "assets" / "app.png"
    make(256).save(str(png), "PNG")
    print("saved", png, png.stat().st_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
