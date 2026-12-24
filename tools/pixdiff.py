# -*- coding: utf-8 -*-
"""通用像素对比：两张同尺寸图片切 16×10 格，逐格平均色差，列出最差区块。

用法：
    python tools/pixdiff.py A.png B.png [标签A] [标签B]

与 diff.py 的区别：diff.py 固定对比 handoff 里的 jpg 参考图（1280×800）；
本脚本可对比任意两张图，用来对比「设计稿 HTML 在 1440×900 的渲染」和
「实现渲染」，从而在非 1280 宽度下也能判断版式是否对齐。
"""
from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtGui import QColor, QImage

COLS, ROWS = 16, 10
THRESHOLD = 26.0


def load(path: Path) -> QImage:
    img = QImage(str(path))
    if img.isNull():
        raise SystemExit(f"无法读取图片：{path}")
    return img


def grid(img: QImage, cols: int = COLS, rows: int = ROWS):
    w, h = img.width(), img.height()
    out = []
    for ry in range(rows):
        line = []
        for rx in range(cols):
            x0, x1 = w * rx // cols, w * (rx + 1) // cols
            y0, y1 = h * ry // rows, h * (ry + 1) // rows
            sr = sg = sb = 0
            n = 0
            step = max(1, (x1 - x0) // 12)
            ystep = max(1, (y1 - y0) // 12)
            for y in range(y0, y1, ystep):
                for x in range(x0, x1, step):
                    c = img.pixelColor(x, y)
                    sr += c.red()
                    sg += c.green()
                    sb += c.blue()
                    n += 1
            n = max(1, n)
            line.append((sr / n, sg / n, sb / n))
        out.append(line)
    return out


def main(argv: list[str]) -> int:
    if len(argv) < 3:
        print(__doc__)
        return 2
    pa, pb = Path(argv[1]), Path(argv[2])
    la = argv[3] if len(argv) > 3 else pa.stem
    lb = argv[4] if len(argv) > 4 else pb.stem
    a, b = load(pa), load(pb)
    if (a.width(), a.height()) != (b.width(), b.height()):
        print(f"尺寸不同：{a.width()}x{a.height()} vs {b.width()}x{b.height()}")
        b = b.scaled(a.size())
    ga, gb = grid(a), grid(b)
    bad = []
    for ry in range(ROWS):
        for rx in range(COLS):
            d = sum(abs(ga[ry][rx][i] - gb[ry][rx][i]) for i in range(3))
            if d > THRESHOLD:
                bad.append((d, rx, ry, ga[ry][rx], gb[ry][rx]))
    bad.sort(reverse=True)
    print(f"=== {la} vs {lb}  差异格 {len(bad)}/{COLS * ROWS}")
    for d, rx, ry, ca, cb in bad[:12]:
        col_a = "#%02x%02x%02x" % tuple(int(v) for v in ca)
        col_b = "#%02x%02x%02x" % tuple(int(v) for v in cb)
        print(f"  格({rx:2d},{ry}) Δ{d:5.0f}  {la}{col_a} vs {lb}{col_b}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
