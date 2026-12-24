"""逐个图标体检：包围盒是否越界、14px 下的实心率、并按 14/16/20 三档渲染对照图。

    python tools/icontest.py [out.png]

实心率 = 完全不透明的像素 / 所有沾墨像素。指标越接近 1，说明细线越少、
在小尺寸下越不容易糊成一团灰。低于 0.35 基本就是"看不清"。
"""
import sys
sys.path.insert(0, 'src')
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QImage, QPainter, QColor, QFont
from PySide6.QtCore import QRectF
import icon_data
from icons import paint_icon, stroke_for
from theme import ui_font, F11

OUT = sys.argv[1] if len(sys.argv) > 1 else '.shots/_icons.png'
app = QApplication([])


def ink(name, size):
    img = QImage(size, size, QImage.Format_ARGB32)
    img.fill(QColor(255, 255, 255))
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing, True)
    paint_icon(p, name, QRectF(0, 0, size, size), QColor(16, 20, 27))
    p.end()
    core = total = 0
    x0, y0, x1, y1 = size, size, -1, -1
    for y in range(size):
        for x in range(size):
            a = 255 - img.pixelColor(x, y).red()
            if a:
                total += 1
                if a >= 170:
                    core += 1
                x0, y0 = min(x0, x), min(y0, y)
                x1, y1 = max(x1, x), max(y1, y)
    return core, total, (core / total if total else 0.0), (x0, y0, x1, y1)


names = list(icon_data.ICONS)
bad = 0
rows = []
for n in names:
    c, t, r, box = ink(n, 14)
    rows.append((n, r, t, box))
    # 14px 画布上图形应落在 0..13 之间（0 是圆头笔帽的抗锯齿溢出，允许）
    if box[0] < 0 or box[1] < 0 or box[2] > 13 or box[3] > 13:
        bad += 1
        print(f'  越界 {n:12s} box={box}')

rows.sort(key=lambda r: r[1])
for n, r, t, box in rows:
    print(f'  {n:12s} 实心率={r:.2f}  墨量={t:3d}  box={box}')
print(f'\n共 {len(names)} 个图标，越界 {bad} 个')

# 对照图：每个图标三档
cell, pad, label_h = 26, 12, 16
cols = 13
rowsn = (len(names) + cols - 1) // cols
W = cols * (cell + pad) + pad
H = rowsn * (cell * 3 + label_h + pad) + pad + 24
img = QImage(W, H, QImage.Format_ARGB32)
img.fill(QColor(246, 245, 241))
p = QPainter(img)
p.setRenderHint(QPainter.Antialiasing, True)
p.setPen(QColor(90, 98, 112))
p.setFont(ui_font(F11))
p.drawText(QRectF(pad, 6, W - pad * 2, 16), 0, f'stroke_for(14)={stroke_for(14):.2f}  stroke_for(20)={stroke_for(20):.2f}')
for i, n in enumerate(names):
    cx = pad + (i % cols) * (cell + pad)
    cy = 24 + pad + (i // cols) * (cell * 3 + label_h + pad)
    for k, sz in enumerate((14, 16, 20)):
        paint_icon(p, n, QRectF(cx, cy + k * cell, sz, sz), QColor(16, 20, 27))
    p.setPen(QColor(122, 131, 148))
    p.drawText(QRectF(cx - 4, cy + cell * 3, cell + 8, label_h), 0, n[2:])
p.end()
img.save(OUT)
print(f'对照图 -> {OUT}  {W}x{H}')
