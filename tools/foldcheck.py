import sys; sys.path.insert(0,'src')
from PySide6.QtWidgets import QApplication, QPushButton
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
app=QApplication([]); app.setStyleSheet(BASE_QSS+button_qss())
st=Store(); st.refresh_env()
w=MainWindow(st); w.resize(1280,800); w.show()
for cls in (HomePage,KeilPage,PackagesPage,DriverPage,LogPage,SettingsPage,ToolsPage):
    w.register(cls.key, cls(st,w))
for _ in range(8): app.processEvents()
print('1280x800 首屏被裁掉（需要滚动才能看到）的按钮：')
total=0
for k in ('home','keil','packages','driver','log','settings','tools'):
    w.navigate(k)
    for _ in range(5): app.processEvents()
    pg=w.pages[k]
    bad=[]
    for b in pg.findChildren(QPushButton):
        if not b.isVisible() or not b.text().strip(): continue
        vr = b.visibleRegion()
        if vr.isEmpty() or vr.boundingRect().height() < b.height():
            bad.append(b.text().strip())
    total += len(bad)
    print(f'  {k:9s} {"无" if not bad else " / ".join(bad)}')
print('合计', total, '个')
