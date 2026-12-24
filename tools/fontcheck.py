import sys; sys.path.insert(0,'src')
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QFont, QFontInfo
from theme import ui_font, mono_font, UI_FAMILIES
app=QApplication([])
print('UI_FAMILIES =', UI_FAMILIES)
for sz,w in ((11,400),(12,400),(13,400),(13,500),(13,600),(16,600),(27,700)):
    f=ui_font(sz,w); fi=QFontInfo(f)
    print(f'  ui {sz}px w{w} -> family="{fi.family()}" exact={fi.exactMatch()} weight={fi.weight()} pixel={fi.pixelSize()}')
f=mono_font(11); fi=QFontInfo(f); print(f'  mono 11 -> "{fi.family()}" exact={fi.exactMatch()}')
# 分页面统计实际使用的字体族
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
app.setStyleSheet(BASE_QSS+button_qss())
st=Store(); st.refresh_env()
w=MainWindow(st); w.resize(1280,800); w.show()
for cls in (HomePage,KeilPage,PackagesPage,DriverPage,LogPage,SettingsPage,ToolsPage):
    w.register(cls.key, cls(st,w))
for _ in range(8): app.processEvents()
from PySide6.QtWidgets import QWidget
fams={}
for ch in w.findChildren(QWidget):
    fi=QFontInfo(ch.font()); fams[fi.family()]=fams.get(fi.family(),0)+1
print('窗口内控件字体分布:', fams)
