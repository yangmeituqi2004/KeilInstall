import sys; sys.path.insert(0,'src')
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
app=QApplication([]); app.setStyleSheet(BASE_QSS+button_qss())
st=Store(); st.refresh_env()
w=MainWindow(st); w.resize(1280,800); w.show()
for cls in (HomePage,KeilPage,PackagesPage,DriverPage,LogPage,SettingsPage,ToolsPage):
    w.register(cls.key, cls(st,w))
for _ in range(8): app.processEvents()
w.navigate('settings')
for _ in range(6): app.processEvents()
pg=w.pages['settings']
print('inner', pg.inner.size(), 'minHint', pg.inner.minimumSizeHint())
for k,v in pg.sections.items():
    print(f'  {k:9s} w={v.width():4d} minHint={v.minimumSizeHint().width():4d} h={v.height()}')
print('--- 各 section 内最宽的子控件 ---')
for k,v in pg.sections.items():
    worst=[]
    for c in v.findChildren(QWidget):
        m=c.minimumSizeHint().width()
        if m>240: worst.append((m, type(c).__name__, (c.text()[:28] if hasattr(c,'text') and c.text() else '')))
    worst.sort(reverse=True)
    if worst: print(f'  {k}: {worst[:3]}')
