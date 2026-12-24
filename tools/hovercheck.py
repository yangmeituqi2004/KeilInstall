import sys, hashlib
sys.path.insert(0,'src')
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QImage, QPainter, QColor
from PySide6.QtCore import Qt, QPoint, QEvent
from PySide6.QtGui import QMouseEvent
from theme import BASE_QSS, button_qss
import widgets
app=QApplication([]); app.setStyleSheet(BASE_QSS+button_qss())

def shot(b):
    b.resize(b.sizeHint()); b.show()
    for _ in range(3): app.processEvents()
    img=QImage(b.size(), QImage.Format_ARGB32); img.fill(QColor('#F6F5F1'))
    p=QPainter(img); b.render(p, QPoint(0,0)); p.end()
    return hashlib.md5(bytes(img.constBits())).hexdigest()[:8], img

for label, kw in (("normal+icon", dict(kind="normal", icon="i-refresh")),
                  ("normal", dict(kind="normal")),
                  ("primary+icon", dict(kind="primary", icon="i-play")),
                  ("primary", dict(kind="primary")),
                  ("ghost+icon", dict(kind="ghost", icon="i-terminal")),
                  ("onDark+icon", dict(kind="onDark", icon="i-terminal"))):
    b0=widgets.btn("重新检查", **kw); h0,_=shot(b0)
    b1=widgets.btn("重新检查", **kw); b1.resize(b1.sizeHint()); b1.show()
    for _ in range(3): app.processEvents()
    pos=QPoint(b1.width()//2, b1.height()//2)
    app.sendEvent(b1, QMouseEvent(QEvent.Type.Enter, pos, b1.mapToGlobal(pos), Qt.NoButton, Qt.NoButton, Qt.NoModifier))
    app.sendEvent(b1, QMouseEvent(QEvent.Type.MouseMove, pos, b1.mapToGlobal(pos), Qt.NoButton, Qt.NoButton, Qt.NoModifier))
    for _ in range(3): app.processEvents()
    img=QImage(b1.size(), QImage.Format_ARGB32); img.fill(QColor('#F6F5F1'))
    p=QPainter(img); b1.render(p, QPoint(0,0)); p.end()
    h1=hashlib.md5(bytes(img.constBits())).hexdigest()[:8]
    # hover 中心像素 + 左上角像素
    print(f'{label:14s} base={h0} hover={h1} {"HOVER_OK" if h0!=h1 else "HOVER_MISS"}  '
          f'corner={img.pixelColor(2,2).name()} center={img.pixelColor(b1.width()//2, b1.height()//2).name()}')
