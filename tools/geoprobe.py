import sys
sys.path.insert(0,'src')
from PySide6.QtWidgets import QApplication, QPushButton, QFileDialog, QMessageBox, QWidget
from PySide6.QtCore import Qt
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
QFileDialog.getExistingDirectory = staticmethod(lambda *a, **k: "")
QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: ("", ""))
for n in ("information","warning","question","critical"):
    setattr(QMessageBox, n, staticmethod(lambda *a, **k: 0))
import core
core.open_path = lambda p: core.RunResult(True,"stub")
core.run_plain = lambda p, params="": core.RunResult(True,"stub")
app=QApplication([]); app.setStyleSheet(BASE_QSS+button_qss())
st=Store(); st.refresh_env()
w=MainWindow(st); w.resize(1280,800); w.show()
for cls in (HomePage,KeilPage,PackagesPage,DriverPage,LogPage,SettingsPage,ToolsPage):
    w.register(cls.key, cls(st,w))
for _ in range(6): app.processEvents()

for key in ('home','keil','packages','driver','log','settings','tools'):
    w.navigate(key)
    for _ in range(4): app.processEvents()
    pg=w.pages[key]
    print(f'== {key}  page geo={pg.geometry().getRect()}  visible={pg.isVisible()}')
    for other in w.pages:
        if other!=key:
            o=w.pages[other]
            if o.isVisible(): print(f'   !! {other} still visible geo={o.geometry().getRect()}')
    out=0
    for b in [x for x in pg.findChildren(QPushButton) if x.isVisible()]:
        c=b.mapTo(w, b.rect().center())
        inside = w.rect().contains(c)
        top=w.childAt(c)
        if not inside or top is not b:
            out+=1
            print(f'   {b.text()!r:22s} center={c.x()},{c.y()} inside={inside} hit={type(top).__name__ if top else None}')
    print(f'   -> 异常 {out}')
