import sys; sys.path.insert(0,'src')
from PySide6.QtWidgets import QApplication, QLabel, QWidget, QPushButton
from PySide6.QtGui import QFontMetrics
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
from widgets import ElideLabel
print('=== QLabel 被压缩（文字放不下）===')
for k in ('home','keil','packages','driver','log','settings','tools'):
    w.navigate(k)
    for _ in range(4): app.processEvents()
    for lb in w.pages[k].findChildren(QLabel):
        if not lb.isVisible(): continue
        if isinstance(lb, ElideLabel): continue
        t=lb.text()
        if not t or '\n' in t or lb.wordWrap(): continue
        fm=QFontMetrics(lb.font())
        need=fm.horizontalAdvance(t)
        if need > lb.width()+1:
            p=lb.mapTo(w, lb.rect().topLeft())
            print(f'  {k:9s} y={p.y():4d} 宽{lb.width():4d} 需{need:4d} 「{t[:44]}」')
print('=== QPushButton 文字溢出 ===')
for k in ('home','keil','packages','driver','log','settings','tools'):
    w.navigate(k)
    for _ in range(4): app.processEvents()
    for b in w.pages[k].findChildren(QPushButton):
        if not b.isVisible(): continue
        t=b.text()
        if not t: continue
        fm=QFontMetrics(b.font())
        need=fm.horizontalAdvance(t)
        if need > b.width()-8:
            p=b.mapTo(w, b.rect().topLeft())
            print(f'  {k:9s} y={p.y():4d} 宽{b.width():4d} 需{need:4d} 「{t}」')
