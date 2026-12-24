import sys
sys.path.insert(0,'src')
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox
from PySide6.QtCore import Qt, QPoint, QEvent
from PySide6.QtGui import QMouseEvent
from shell import MainWindow
from state import Store
from theme import BASE_QSS, button_qss
from pages.home import HomePage
from pages.keil import KeilPage
from pages.packages import PackagesPage
from pages.driver import DriverPage
from pages.log import LogPage
from pages.settings import SettingsPage
from pages.tools import ToolsPage
import core, widgets, parts
QFileDialog.getExistingDirectory = staticmethod(lambda *a, **k: "")
QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: ("", ""))
for n in ("information","warning","question","critical"):
    setattr(QMessageBox, n, staticmethod(lambda *a, **k: 0))
app=QApplication([]); app.setStyleSheet(BASE_QSS+button_qss())
st=Store(); st.refresh_env()
w=MainWindow(st); w.resize(1280,800); w.show()
for cls in (HomePage,KeilPage,PackagesPage,DriverPage,LogPage,SettingsPage,ToolsPage):
    w.register(cls.key, cls(st,w))
for _ in range(8): app.processEvents()

def tap(wd, pos=None):
    pos = pos or QPoint(wd.width()//2, wd.height()//2)
    for t in (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonRelease):
        app.sendEvent(wd, QMouseEvent(t, pos, wd.mapToGlobal(pos), Qt.LeftButton, Qt.LeftButton, Qt.NoModifier))
    for _ in range(3): app.processEvents()

for key in ('home','keil','packages','driver','log','settings','tools'):
    w.navigate(key)
    for _ in range(5): app.processEvents()
    pg=w.pages[key]
    segs=pg.findChildren(parts.Seg); chips=pg.findChildren(widgets.Chip)
    sws=pg.findChildren(widgets.Switch); steps=pg.findChildren(widgets.Steps)
    tags=pg.findChildren(widgets.Tag)
    print(f'== {key}: Seg={len(segs)} Chip={len(chips)} Switch={len(sws)} Steps={len(steps)} Tag={len(tags)}', flush=True)
    for s in segs:
        b=s.current()
        for r in s._rects():
            tap(s, QPoint(int(r[0].center().x()), int(r[0].center().y())))
        print(f'   Seg {b} -> {s.current()}  {"OK" if s.current()!=b else "DEAD"}', flush=True)
    for c in chips:
        b=getattr(c,'_on',None); tap(c)
        print(f'   Chip {b} -> {getattr(c,"_on",None)}', flush=True)
    for s in sws:
        b=s.is_on(); tap(s)
        print(f'   Switch {b} -> {s.is_on()}  {"OK" if s.is_on()!=b else "DEAD"}', flush=True)
    for stp in steps:
        print(f'   Steps has set_states={hasattr(stp,"set_states")}', flush=True)
