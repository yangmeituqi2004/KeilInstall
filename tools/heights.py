import sys
sys.path.insert(0,'src')
from PySide6.QtWidgets import QApplication, QWidget
from state import Store
from shell import MainWindow
from theme import BASE_QSS, button_qss
from pages.home import HomePage
from pages.keil import KeilPage
from pages.packages import PackagesPage
from pages.driver import DriverPage
from pages.log import LogPage
from pages.settings import SettingsPage
from pages.tools import ToolsPage
import widgets
app=QApplication([]); app.setStyleSheet(BASE_QSS+button_qss())
st=Store(); st.refresh_env()
w=MainWindow(st); w.resize(1280,800); w.show()
for cls in (HomePage,KeilPage,PackagesPage,DriverPage,LogPage,SettingsPage,ToolsPage):
    w.register(cls.key, cls(st,w))
for k in ('home','keil','driver','settings'):
    w.navigate(k)
    for _ in range(6): app.processEvents()
    pg=w.pages[k]
    print(f'--- {k}: inner={pg.inner.height()} vp={pg.scroll.area.viewport().height()}')
    lay=pg.root
    for i in range(lay.count()):
        it=lay.itemAt(i); wd=it.widget()
        if wd is not None: print(f'    [{i}] {type(wd).__name__:12s} h={wd.height():4d} min={wd.minimumSizeHint().height():4d}')
        else: print(f'    [{i}] {type(it).__name__}')
