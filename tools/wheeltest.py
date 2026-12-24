import sys
sys.path.insert(0,'src')
from PySide6.QtWidgets import QApplication, QApplication as A
from PySide6.QtCore import QPoint, QEvent, Qt
from PySide6.QtGui import QWheelEvent
from state import Store
from shell import MainWindow
from pages.home import HomePage
from pages.keil import KeilPage
from pages.packages import PackagesPage
from pages.driver import DriverPage
from pages.log import LogPage
from pages.settings import SettingsPage
from pages.tools import ToolsPage
app=QApplication([])
st=Store(); st.refresh_env()
w=MainWindow(st); w.resize(1280,800); w.show()
for cls in (HomePage,KeilPage,PackagesPage,DriverPage,LogPage,SettingsPage,ToolsPage):
    w.register(cls.key, cls(st,w))
for k in ('home','keil','driver','settings'):
    w.navigate(k)
    for _ in range(6): app.processEvents()
    pg=w.pages[k]; bar=pg.scroll.area.verticalScrollBar()
    v0=bar.value()
    # 发滚轮事件给 viewport 与 inner
    for target in (pg.scroll.area.viewport(), pg.inner):
        ev=QWheelEvent(QPoint(200,200), target.mapToGlobal(QPoint(200,200)),
                       QPoint(0,0), QPoint(0,-120), Qt.NoButton, Qt.NoModifier,
                       Qt.NoScrollPhase, False)
        app.sendEvent(target, ev)
        for _ in range(3): app.processEvents()
    print(f'{k}: max={bar.maximum()} {v0} -> {bar.value()}  wheel={"OK" if bar.value()!=v0 else "DEAD"}')
