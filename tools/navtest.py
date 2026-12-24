import sys, traceback
sys.path.insert(0,'src')
from PySide6.QtWidgets import QApplication, QPushButton, QFileDialog, QMessageBox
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
import widgets, parts, shell as sh

QFileDialog.getExistingDirectory = staticmethod(lambda *a, **k: "")
QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: ("", ""))
for n in ("information","warning","question","critical"):
    setattr(QMessageBox, n, staticmethod(lambda *a, **k: 0))
import core
core.open_path = lambda p: core.RunResult(True, "stub")
core.run_plain = lambda p, params="": core.RunResult(True, "stub")

app=QApplication([]); app.setStyleSheet(BASE_QSS+button_qss())
st=Store(); st.refresh_env()
w=MainWindow(st); w.resize(1280,800); w.show()
for cls in (HomePage,KeilPage,PackagesPage,DriverPage,LogPage,SettingsPage,ToolsPage):
    w.register(cls.key, cls(st,w))
for _ in range(5): app.processEvents()
w.navigate('home'); [app.processEvents() for _ in range(3)]

from PySide6.QtGui import QMouseEvent
def tap(widget):
    c = QPoint(widget.width()//2, widget.height()//2)
    for t in (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonRelease):
        ev = QMouseEvent(t, c, widget.mapToGlobal(c), Qt.LeftButton,
                         Qt.LeftButton, Qt.NoModifier)
        app.sendEvent(widget, ev)
    app.processEvents()

print("== NavItem ==", flush=True)
for k, it in w.sidebar.items.items():
    w.navigate('home'); app.processEvents()
    tap(it); [app.processEvents() for _ in range(2)]
    print(f'  {k:9s} -> current={w.current!r}', flush=True)

print("== TitleBar 系统按钮 ==", flush=True)
tb = w.titlebar
for name, x in (("min", tb.width()-138+23), ("max", tb.width()-92+23), ("close", tb.width()-46+23)):
    from PySide6.QtGui import QMouseEvent
    g = tb.mapToGlobal(QPoint(x, 22))
    ev = QMouseEvent(QEvent.Type.MouseButtonRelease, QPoint(x,22), g, Qt.LeftButton, Qt.LeftButton, Qt.NoModifier)
    before = (w.isMinimized(), w.isMaximized())
    if name != "close":
        tb.mouseReleaseEvent(ev)
        [app.processEvents() for _ in range(3)]
        print(f'  {name}: before={before} after_min={w.isMinimized()} after_max={w.isMaximized()}', flush=True)
    else:
        print(f'  close: (skip, would exit)', flush=True)

print("== 全局搜索 ==", flush=True)
w.navigate('tools'); app.processEvents()
tap(tb.search); [app.processEvents() for _ in range(2)]
print(f'  current={w.current!r}', flush=True)
